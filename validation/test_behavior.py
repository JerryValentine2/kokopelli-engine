import json
import os
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "application"
sys.path.insert(0, str(APP_DIR))

from mercury_runtime import MercuryRuntime, RuntimeErrorPublic

CARTRIDGE = json.loads((Path(__file__).resolve().parents[1] / "product_contracts_seed" / "mathematics_AI_program.json").read_text(encoding="utf-8"))


def response(message, explanation="Definition: A fraction represents part of a whole. Essential terminology: numerator and denominator name selected and total equal parts. Example: one slice from four equal pizza slices is one fourth."):
    return json.dumps({
        "session_status": "active",
        "learning_objective": "Understand fractions as equal parts of a whole.",
        "feedback": None,
        "brief_explanation": explanation,
        "instructional_action": "ask_question",
        "learner_message": message,
        "evidence_of_understanding": [],
        "identified_misconceptions": []
    })


class ScriptedRuntime(MercuryRuntime):
    def __init__(self, outputs):
        super().__init__(CARTRIDGE, "test-model", project="test-project", max_behavior_attempts=3)
        self.outputs = iter(outputs)
        self.calls = []

    def _call_model(self, normalized, failure_evidence=None, attempt=1):
        self.calls.append({"attempt": attempt, "failures": list(failure_evidence or [])})
        return next(self.outputs)


def new_payload():
    return {
        "session_status": "new",
        "prompt": "Explain fractions.",
        "learner_response": None,
        "history": [{"role": "learner", "message": "Explain fractions."}],
        "learning_objective": None,
    }


def run():
    runtime = ScriptedRuntime([
        response("Explain fractions."),
        response("If you eat 1 of 4 equal pizza slices, what fraction did you eat?")
    ])
    result = runtime.respond(new_payload())
    assert result["validation"]["behavioral_status"] == "PASS"
    assert result["validation"]["attempts"] == 2
    assert runtime.calls[1]["failures"]

    runtime = ScriptedRuntime([response("Explain fractions."), response("Explain fractions."), response("Explain fractions.")])
    try:
        runtime.respond(new_payload())
        raise AssertionError("Expected behavioral STOP")
    except RuntimeErrorPublic as exc:
        assert exc.code == "BEHAVIORAL_VALIDATION_FAILURE"

    runtime = ScriptedRuntime([json.dumps({"session_status": "active"})])
    normalized = runtime._validate(new_payload())
    try:
        runtime._normalize_output(next(runtime.outputs), normalized)
        raise AssertionError("Expected output contract failure")
    except RuntimeErrorPublic as exc:
        assert exc.code == "OUTPUT_CONTRACT_FAILURE"

    instructions = runtime._instructions([], 1)
    assert "Mathematics AI Program" in instructions
    assert "authoritative behavioral contract" in instructions
    print("4 behavioral/runtime validation tests passed")


if __name__ == "__main__":
    run()
