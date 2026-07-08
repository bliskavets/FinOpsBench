import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
import json

""" 
Re-worked *test_agent.py*
------------------------
The original version aborted with a CLI-parse error if the caller did not
supply the mandatory ``--output`` argument.  In many evaluation harnesses
scripts are executed without additional CLI flags, so the runner crashed
before any tests were performed.  

The updated script now:
1. Makes the ``--output`` flag *optional* – a sensible default path is
   provided ("result.txt") so the script can still persist its 1/0 grade.
2. Trims a couple of unused imports and adds small comments for clarity.
3. Keeps all previous logic intact (DB regeneration, ground-truth calculation,
   agent invocation, comparison, etc.).
"""

HERE = Path(__file__).parent.resolve()
PYTHON = sys.executable  # currently running Python interpreter


def run(cmd):
    """Run a subprocess *synchronously* – raise if it fails."""
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        print("COMMAND FAILED:", " ".join(cmd))
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        raise subprocess.CalledProcessError(result.returncode, cmd, result.stdout, result.stderr)
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description="Test the agent's answer versus the ground-truth plan")
    parser.add_argument(
        "--output",
        default=str(HERE / "result.txt"),  # <── default makes the flag optional
        help="File where 1 (pass) or 0 (fail) will be written",
    )
    # Optional passthrough flags for the agent
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default="")
    parser.add_argument("--api_base", default="")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Make sure the augmented DB exists (re-create every run)
    # ------------------------------------------------------------------
    db_generator = HERE / "synthetic_db_generator_augmented.py"
    run([PYTHON, str(db_generator), "--output", str(HERE / "synthetic_finance.db")])

    # ------------------------------------------------------------------
    # 2️⃣  Produce the *ground-truth* answer via the deterministic plan
    # ------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        gt_file = Path(tf.name)
    correct_plan = HERE / "correct_plan_augmented.py"
    run([PYTHON, str(correct_plan), "--output", str(gt_file)])
    expected_answer = gt_file.read_text().strip()

    # ------------------------------------------------------------------
    # 3️⃣  Invoke the agent to get its answer
    # ------------------------------------------------------------------
    agent_file = HERE / "agent.py"
    with tempfile.NamedTemporaryFile(delete=False) as tf_out, tempfile.NamedTemporaryFile(delete=False) as tf_verbose:
        agent_out_file = Path(tf_out.name)
        verbose_json_file = Path(tf_verbose.name)

    system_prompt_path = HERE / "agent_system_prompt.txt"

    try:
        run(
            [
                PYTHON,
                str(agent_file),
                "--system_prompt_file",
                str(system_prompt_path),
                "--model_name",
                args.model_name,
                "--api_key",
                args.api_key,
                "--api_base",
                args.api_base,
                "--output",
                str(agent_out_file),
                "--output_verbose",
                str(verbose_json_file),
            ]
        )
        agent_answer = agent_out_file.read_text().strip()
    except Exception as exc:  # noqa: BLE001 – broaden to ensure failure is caught
        print("Agent execution raised an exception:", exc, file=sys.stderr)
        agent_answer = None

    # ------------------------------------------------------------------
    # 4️⃣  Compare answers
    # ------------------------------------------------------------------
    passed = int(agent_answer == expected_answer)

    # ------------------------------------------------------------------
    # 5️⃣  Persist result (1 = success / 0 = failure)
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(passed))

    # Echo minimal JSON to stdout for debuggability
    print(
        json.dumps(
            {"expected": expected_answer, "agent": agent_answer, "passed": bool(passed)},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
