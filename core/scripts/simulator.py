"""Deterministic simulator of the agent side of a workflow.

It plays scripted stage results through the trusted host. It proves ordering,
role binding, context isolation and gates. It is not model evidence.
"""
from __future__ import annotations

import json

import engine
from runtime import TrustedContext


class Simulator:
    def __init__(self, host, script, scopes):
        """`script` maps a stage id to a stage report plus host-verified facts."""
        self.host, self.script, self.scopes = host, script, scopes
        self.seen = {}      # stage id -> the exact request the role received

    def _entry(self, stage):
        entry = self.script[stage]
        if isinstance(entry, list):  # one result for each visit of the stage
            if not entry:
                raise LookupError("no scripted result left for stage " + stage)
            entry = entry.pop(0)
        return entry

    def step(self, context=None):
        """Run every open stage once. Return the stage ids completed or stopped."""
        done = []
        for request in self.host.requests(context or {}, self.scopes):
            stage = request["id"]
            if stage not in self.script:
                raise LookupError("no scripted result for stage " + stage)
            self.seen[stage] = json.loads(json.dumps(request))
            entry = self._entry(stage)
            report = {"revision": request["revision"], "status": entry.get("status", "done"),
                      "evidence": entry.get("evidence", list(request["expected"])),
                      "next_action": entry.get("next_action", "continue")}
            facts = {"trusted_evidence": entry.get("trusted", dict.fromkeys(request["expected"], True))}
            if "gate" in entry:  # "@revision" stands for the revision the host trusts
                branch = self.host.run_state()["branch"]
                facts["gate_context"] = json.loads(json.dumps(entry["gate"]).replace(
                    "@revision", request["revision"]).replace("@branch", branch))
            self.host.complete(stage, TrustedContext(request["role"]), report, **facts)
            done.append(stage)
        return done

    def ci_result(self, actor):
        """Give the scripted `ci` entry to the host as the CI run of the stored revision.

        The result is simulated, not CI evidence: the decision comes back with `"simulated": True`,
        and the host stores it with that marker, so only a simulated host starts a CI fix round from
        it. `"@revision"` in the entry stands for the revision of the stored run.
        """
        if "ci" not in self.script:
            raise LookupError("no scripted CI result")
        entry = self._entry("ci")
        run = None if entry is None else json.loads(json.dumps(entry).replace(
            "@revision", self.host.run_state()["revision"]))
        return {**self.host.ci_result(actor, run, simulated=True), "simulated": True}

    def run_composition(self, actor, context=None, limit=20):
        """Run the open workflow, then advance, until the composition completes or a stage stops."""
        for _ in range(limit):
            self.run(context)
            state = self.host.run_state()
            if state.get("completed"):
                return state
            flow = engine.load_workflow(state["workflow"])
            if any(state["reports"].get(s["id"], {}).get("status") != "done" for s in flow["stages"]):
                return state  # a blocked, handed-off or missing stage stops the run here
            self.host.advance_workflow(actor)
            if "paused" in self.host.run_state():
                self.host.resume_session(actor)  # the scripted run stands for a new session
        raise RuntimeError("composition did not finish within the limit")

    def run(self, context=None, limit=20):
        order = []
        for _ in range(limit):
            step = self.step(context)
            if not step:
                return order
            order += step
        raise RuntimeError("workflow did not finish within the limit")
