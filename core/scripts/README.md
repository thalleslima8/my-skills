# Host runtime

Use the broker from a trusted host process. The host establishes actor and
scope, provisions isolation and synthetic data, and supplies narrow handlers.
An agent request cannot set its own role or attest to isolation. Never expose
the broker beside an unrestricted shell with the same permissions. This
library does not provision an OS sandbox; a caller must arrange the boundary.

The host assembles evidence from verified runs and current revision, not by
accepting a model claim at face value. Only a separate authorized approval
service may create a signature after authenticating a human and recording a
specific decision. It signs the canonical approval payload using HMAC-SHA256
with a host-held key of 32 bytes or more. Do not share the key with role
processes. An unsigned file or a role label is not approval. Configure the
maintainer allowlist outside the served workspace.

Checkpoint writes use a lock and expected digest. On a crash that leaves a
lock, confirm the writer is no longer active, inspect the checkpoint, and have
the trusted host remove the stale lock before retry. Use an isolated workspace
which agents cannot mutate concurrently with trusted operations.

`engine.py` exposes host-driven stage requests, evidence-bound advancement
and explicit reopening after a blocked result or handoff. Keep the returned
run artifact in trusted storage; store its reference with the durable workflow
checkpoint. The host is responsible for providing distinct sessions for the
initial opinions and withholding each initial result from the other. Do not
provide the same accumulated context to both. Provider token input follows the
bounded request; it is not estimated from the total transcript.

`reference_host.py` gives maintainers a reference for persisted role handoffs,
a tightly scoped text-edit proposal and fixture dispatch. Store its state in
a separate host-owned directory. Run it only in an environment that prevents
others from changing files concurrently. The reference does not authenticate
provider models, provision isolation or grant native agents write tools.
