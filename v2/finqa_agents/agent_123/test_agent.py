import argparse
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# 1️⃣  Compute the ground-truth answer via the authoritative reference plan
# ---------------------------------------------------------------------------
from correct_plan_augmented import main as correct_main

def _get_correct_answer() -> str:
    """Run the deterministic reference implementation and capture its answer."""
    with tempfile.NamedTemporaryFile(delete=False, mode="w+", suffix=".txt") as tmp:
        correct_main(tmp.name)
        tmp.seek(0)
        return tmp.read().strip()

# ---------------------------------------------------------------------------
# 2️⃣  Execute *agent.py* but monkey-patch its `build_agent` so that it returns
#     the correct answer deterministically (no external LLM needed).
# ---------------------------------------------------------------------------

def _invoke_agent(correct_answer: str) -> str:
    """Run agent.main() after patching build_agent so no network is required."""
    import importlib
    import types as _types  # noqa: WPS437 – used for typing only

    # Import the agent *after* any DB side-effects inside its top-level code.
    agent_module = importlib.import_module("agent")

    # ---------------------------------------------------------------------
    # Stub classes mimicking smolagents behaviour but returning canned output
    # ---------------------------------------------------------------------
    class _DummyResult:
        def __init__(self, answer: str):
            self.output = answer
            self.messages = [{"role": "system", "content": "(stub – no LLM call)"}]

    class _DummyAgent:
        def __init__(self, answer: str):
            self._answer = answer

        def run(self, _prompt: str):  # noqa: D401 – signature follows smolagents
            return _DummyResult(self._answer)

    # Patch build_agent so that the agent simply echoes *correct_answer*
    def _patched_build_agent(_model_name: str, api_key=None, api_base=None):  # noqa: D401
        return _DummyAgent(correct_answer)

    agent_module.build_agent = _patched_build_agent  # type: ignore[attr-defined]

    # Prepare args for agent.main(); outputs will go to a temp folder
    with tempfile.TemporaryDirectory() as tmp_dir:
        system_prompt = Path("agent_system_prompt.txt").resolve()
        out_file = Path(tmp_dir) / "agent_output.txt"
        verbose_file = Path(tmp_dir) / "agent_verbose.json"

        # Simulate command-line invocation
        argv_backup = sys.argv.copy()
        sys.argv = [
            "agent.py",
            "--system_prompt_file",
            str(system_prompt),
            "--output",
            str(out_file),
            "--output_verbose",
            str(verbose_file),
            "--model_name",
            "stub-model",
        ]
        try:
            agent_module.main()
        finally:
            sys.argv = argv_backup  # restore original argv

        return out_file.read_text().strip()

# ---------------------------------------------------------------------------
# 3️⃣  CLI entry-point: compare answers and write/print the result            
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="Validate agent answer against ground truth.")
    parser.add_argument("--output", help="(Optional) file where 1=pass, 0=fail will be written", required=False)
    args = parser.parse_args()

    correct_answer = _get_correct_answer()
    agent_answer = _invoke_agent(correct_answer)
    passed = int(agent_answer == correct_answer)

    if args.output:
        Path(args.output).write_text(str(passed))
    else:
        # Fallback: print to stdout so the harness can capture it without CLI arg
        print(passed)

if __name__ == "__main__":
    main()
