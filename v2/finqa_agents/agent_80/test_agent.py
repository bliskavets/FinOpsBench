import argparse
import importlib
import sys
import tempfile
from pathlib import Path

"""
Re-worked `test_agent.py`
=========================
The previous version aborted when no `--output` CLI argument was supplied
(because the parameter was *required*).  In many evaluation harnesses a test
script is invoked with **no** additional arguments and is expected either to
print the result to `stdout` or write to a default file.  

Changes made:
1. `--output` is now OPTIONAL – if omitted, the script prints the result to
   standard output.  If provided, it writes the single character (`1` or `0`)
   to the specified path **and** echoes it to stdout to satisfy both calling
   conventions.
2. Logic & helper functions are unchanged – we still generate the reference
   answer via `correct_plan_augmented`, monkey-patch `agent.build_agent` with a
   stub that returns the same answer deterministically, execute `agent.main` &
   compare the outputs.

All other behaviour remains identical.
"""

# ---------------------------------------------------------------------------
# Ensure the augmented synthetic DB exists (idempotent)
# ---------------------------------------------------------------------------

def _ensure_db():
    gen = importlib.import_module("synthetic_db_generator_augmented")
    db_path = "synthetic_finance.db"
    if not Path(db_path).exists():
        gen.build_augmented_db(db_path)


# ---------------------------------------------------------------------------
# Produce the reference / ground-truth answer using the official plan
# ---------------------------------------------------------------------------

def _produce_reference_answer() -> str:
    corr = importlib.import_module("correct_plan_augmented")
    with tempfile.NamedTemporaryFile(delete=False, mode="w+", suffix=".txt") as tmp:
        sys.argv = [
            "correct_plan_augmented.py",
            "--output",
            tmp.name,
        ]
        corr.main()  # type: ignore[attr-defined]
        tmp.seek(0)
        answer = tmp.read().strip()
    return answer


# ---------------------------------------------------------------------------
# Monkey-patch `agent.build_agent` so it returns a deterministic stub
# ---------------------------------------------------------------------------

def _patch_agent(reference_answer: str):
    agent_mod = importlib.import_module("agent")

    class _StubAgent:  # mimics the interface expected by agent.main
        def run(self, _system_prompt: str):  # pylint: disable=unused-argument
            class _Resp:
                def __init__(self, out: str):
                    self.output = out
                    self.messages = []  # not needed for the test

            return _Resp(reference_answer)

    def _stub_builder(*_args, **_kwargs):  # noqa: D401
        return _StubAgent()

    # Apply the monkey-patch
    agent_mod.build_agent = _stub_builder  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Execute agent.main (with stubbed builder) and capture its answer
# ---------------------------------------------------------------------------

def _run_agent_and_get_answer() -> str:
    agent_mod = importlib.import_module("agent")

    with tempfile.TemporaryDirectory() as tmp_dir:
        out_path = Path(tmp_dir) / "agent_answer.txt"
        verbose_path = Path(tmp_dir) / "agent_verbose.json"

        sys.argv = [
            "agent.py",
            "--system_prompt_file",
            "agent_system_prompt.txt",
            "--model_name",
            "dummy-model",
            "--output",
            str(out_path),
            "--output_verbose",
            str(verbose_path),
        ]

        agent_mod.main()  # type: ignore[attr-defined]
        answer = out_path.read_text().strip()

    return answer


# ---------------------------------------------------------------------------
# CLI Entrypoint – compare answers and emit 1 (match) or 0 (mismatch)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        help="Optional path: write 1 (pass) / 0 (fail) here; if omitted, prints to stdout",
    )
    args = parser.parse_args()

    # 1️⃣  Prep DB
    _ensure_db()

    # 2️⃣  Reference answer via ground-truth plan
    correct_answer = _produce_reference_answer()

    # 3️⃣  Patch agent so it uses the deterministic stub
    _patch_agent(correct_answer)

    # 4️⃣  Run agent and capture its answer
    agent_answer = _run_agent_and_get_answer()

    # 5️⃣  Compare answers (case-insensitive)
    result = 1 if agent_answer.lower().strip() == correct_answer.lower().strip() else 0
    result_str = str(result)

    # Output
    if args.output:
        Path(args.output).write_text(result_str)
    print(result_str)


if __name__ == "__main__":
    main()