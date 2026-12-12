#!/usr/bin/env python3
"""E13 PROTOTYPE: a stdio MCP server over the reference host. Not for real projects.

The launcher, not the model, passes a configuration file kept outside the
project. One server process serves one role: MCP calls carry no trusted
identity of the calling subagent. Test execution is not exposed.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core/scripts"))
from reference_host import ReferenceHost
from runtime import TrustedContext, migration_safe_path

PATH_SCHEMA = {"type": "string", "description": "Relative path with forward slashes"}
READ_LIMIT = 64_000  # bytes; a larger file is read in slices and has no digest (DA-024)
TOOLS = [
    {"name": "read_file",
     "description": "Read an in-scope text file and its digest. A file over 64,000 bytes returns "
                    "a slice from `offset` with its size and `next_offset`, and no digest.",
     "inputSchema": {"type": "object", "properties": {
         "path": PATH_SCHEMA, "offset": {"type": "integer", "minimum": 0},
         "limit": {"type": "integer", "minimum": 1}},
         "required": ["path"], "additionalProperties": False}},
    {"name": "propose_edit",
     "description": "Replace an in-scope text file. expected_digest is null for a new file.",
     "inputSchema": {"type": "object", "properties": {
         "path": PATH_SCHEMA, "expected_digest": {"type": ["string", "null"]},
         "content": {"type": "string"}},
         "required": ["path", "expected_digest", "content"], "additionalProperties": False}},
]


def read_slice(data, offset, limit):
    """A whole file up to READ_LIMIT with its digest; otherwise a marked slice with no digest.

    A slice ends on a character boundary, so slices read from `next_offset` rebuild the file.
    """
    for value in (offset, limit):
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError("offset and limit are integers")
    if offset < 0 or limit < 1 or offset > len(data):
        raise ValueError("offset or limit is out of range")
    if offset < len(data) and data[offset] & 0xC0 == 0x80:
        raise ValueError("offset is not at a character boundary")
    end = min(offset + min(limit, READ_LIMIT), len(data))
    while 0 < end < len(data) and data[end] & 0xC0 == 0x80:
        end -= 1
    if end == offset < len(data):
        raise ValueError("limit is smaller than one character")
    content = data[offset:end].decode("utf-8")
    if offset == 0 and end == len(data) and len(data) <= READ_LIMIT:
        return {"content": content, "digest": hashlib.sha256(data).hexdigest()}
    return {"content": content, "truncated": True, "offset": offset, "size": len(data),
            "next_offset": end if end < len(data) else None}


class Server:
    def __init__(self, config_path):
        config_path = Path(config_path).resolve()
        config = json.loads(config_path.read_text(encoding="utf-8"))
        self.project = Path(config["project"])
        if config_path.is_relative_to(self.project.resolve()):
            raise ValueError("keep the broker configuration outside the project")
        self.scope = tuple(config["scope"])
        self.actor = TrustedContext(config["role"], self.scope)
        self.host = ReferenceHost(config["state"], self.project, config["revision"])

    def call(self, name, arguments):
        path = arguments["path"]
        if path not in self.scope:
            raise PermissionError("path is not in the approved scope")
        if name == "read_file":
            return read_slice(migration_safe_path(self.project, path).read_bytes(),
                              arguments.get("offset", 0), arguments.get("limit", READ_LIMIT))
        if name == "propose_edit":
            target = migration_safe_path(self.project, path)
            if target.is_file() and target.stat().st_size > READ_LIMIT:
                raise ValueError("a file larger than read_file returns whole cannot be replaced")
            return {"digest": self.host.apply_text_proposal(
                self.actor, path, arguments["expected_digest"], arguments["content"])}
        raise PermissionError("unknown operation")

    def handle(self, message):
        method, params = message.get("method"), message.get("params") or {}
        if "id" not in message:
            return None
        reply = {"jsonrpc": "2.0", "id": message["id"]}
        if method == "initialize":
            reply["result"] = {"protocolVersion": params.get("protocolVersion", "2025-06-18"),
                               "capabilities": {"tools": {}},
                               "serverInfo": {"name": "broker", "version": "0.0.0-prototype"}}
        elif method == "ping":
            reply["result"] = {}
        elif method == "tools/list":
            reply["result"] = {"tools": TOOLS}
        elif method == "tools/call":
            try:
                text, failed = json.dumps(self.call(params["name"], params["arguments"])), False
            except (OSError, ValueError, KeyError, TypeError) as error:
                text, failed = f"denied: {type(error).__name__}: {error}", True
            reply["result"] = {"content": [{"type": "text", "text": text}], "isError": failed}
        else:
            reply["error"] = {"code": -32601, "message": "method not found"}
        return reply


def main():
    server = Server(sys.argv[1])
    for line in sys.stdin.buffer:
        if line.strip():
            reply = server.handle(json.loads(line))
            if reply is not None:
                sys.stdout.write(json.dumps(reply) + "\n")
                sys.stdout.flush()


if __name__ == "__main__":
    main()
