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
TOOLS = [
    {"name": "read_file", "description": "Read an in-scope text file and its digest.",
     "inputSchema": {"type": "object", "properties": {"path": PATH_SCHEMA},
                     "required": ["path"], "additionalProperties": False}},
    {"name": "propose_edit",
     "description": "Replace an in-scope text file. expected_digest is null for a new file.",
     "inputSchema": {"type": "object", "properties": {
         "path": PATH_SCHEMA, "expected_digest": {"type": ["string", "null"]},
         "content": {"type": "string"}},
         "required": ["path", "expected_digest", "content"], "additionalProperties": False}},
]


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
            data = migration_safe_path(self.project, path).read_bytes()
            return {"content": data.decode("utf-8"), "digest": hashlib.sha256(data).hexdigest()}
        if name == "propose_edit":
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
