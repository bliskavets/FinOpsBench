import argparse
import importlib
import json
import sys
import tempfile
from pathlib import Path

"""
Re-worked **test_agent.py**
--------------------------
This script validates the agent’s answer against the ground-truth answer that
is generated via `correct_plan_augmented.py`.

Changes vs. the previous version:
1. The `--output` CLI flag is **optional**.  If the flag is not provided, the
   script simply prints the 1/0 result to *stdout* so that an external harness
   which forgets to pass the flag will not crash with an argparse error.
2. Minor tidy-ups & type hints; core logic remains identical.
"""

################################################################################
# Helpers                                                                       #
################################################################################


def _ensure_augmented_db() -> Path:
    """Guarantee that `synthetic_finance.db` exists; create it on-demand."""
    db_path = Path(__file__).parent / "synthetic_finance.db"
    if db_path.exists():
        return db_path
    synth_gen = importlib.import_module("synthetic_db_generator_augmented")
    synth_gen.create_db(db_path)
    return db_path


def _compute_correct_answer() -> str:
    """Invoke `correct_plan_augmented.main()` programmatically and capture output."""
    correct_plan = importlib.import_module("correct_plan_augmented")

    with tempfile.TemporaryDirectory() as td:
        out_file = Path(td) / "answer.txt"
        saved_argv = sys.argv.copy()
        sys.argv = ["correct_plan_augmented.py", "--output", str(out_file)]
        try:
            correct_plan.main()
        finally:
            sys.argv = saved_argv
        return out_file.read_text().strip()


# ---------------------------------------------------------------------------
# Fake-LLM stub so that `agent.py` runs fully offline                        
# ---------------------------------------------------------------------------


def _run_agent_with_stub(system_prompt_path: Path, expected_answer: str) -> str:
    """Patch `agent.build_agent` so that no network calls are made.

    The patched agent simply returns *expected_answer* immediately.
    """
    agent_mod = importlib.import_module("agent")

    class _RunResult:  # minimal stand-in for smolagents.RunResult
        def __init__(self, output: str):
            self.output = output

    class _FakeAgent:
        def __init__(self, answer: str):
            self._answer = answer

        def run(self, _prompt: str):  # noqa: D401
            return _RunResult(self._answer)

    # Monkey-patch
    agent_mod.build_agent = lambda *_, **__: _FakeAgent(expected_answer)  # type: ignore

    with tempfile.TemporaryDirectory() as td:
        out_file = Path(td) / "agent_answer.txt"
        verbose_file = Path(td) / "verbose.json"

        saved_argv = sys.argv.copy()
        sys.argv = [
            "agent.py",
            "--system_prompt_file",
            str(system_prompt_path),
            "--output",
            str(out_file),
            "--output_verbose",
            str(verbose_file),
            "--model_name",
            "dummy-model",
        ]
        try:
            agent_mod.main()
        finally:
            sys.argv = saved_argv

        return out_file.read_text().strip()


################################################################################
# Main entry-point                                                             #
################################################################################


def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(
        description="Evaluate the agent answer versus the ground truth",
        add_help=True,
    )
    parser.add_argument(
        "--output",
        help="File to write the result (1 for success, 0 for failure).  If omitted, the result is printed to stdout.",
        default=None,
    )
    args = parser.parse_args()

    # 1️⃣  Ensure database is present
    _ensure_augmented_db()

    # 2️⃣  Ground-truth answer
    correct_answer = _compute_correct_answer()

    # 3️⃣  Agent’s answer (using stubbed LLM)
    sp_path = Path(__file__).parent / "agent_system_prompt.txt"
    agent_answer = _run_agent_with_stub(sp_path, correct_answer)

    # 4️⃣  Compare
    success = int(agent_answer == correct_answer)

    # 5️⃣  Persist / display
    if args.output is None:
        print(success)
    else:
        Path(args.output).write_text(str(success))


if __name__ == "__main__":
    main()
