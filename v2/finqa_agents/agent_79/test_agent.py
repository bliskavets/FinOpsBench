import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
import os

# ---------------------------------------------------------------------------
# test_agent.py (fixed)
# ---------------------------------------------------------------------------
# This regression script builds the augmented synthetic database, executes the
# reference (ground-truth) solution as well as the LLM-powered agent and then
# compares their answers.  It now works even when the evaluation harness does
# NOT supply the --output argument by printing the result to STDOUT.
# ---------------------------------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parent

DB_GENERATOR = ROOT_DIR / "synthetic_db_generator_augmented.py"
CORRECT_PLAN = ROOT_DIR / "correct_plan_augmented.py"
AGENT_SCRIPT = ROOT_DIR / "agent.py"
SYSTEM_PROMPT = ROOT_DIR / "agent_system_prompt.txt"
DATABASE = ROOT_DIR / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Helper to run a subprocess and immediately propagate any failure to the
# calling CI harness.
# ---------------------------------------------------------------------------

def run(cmd, **kwargs):
    """Spawn *cmd* via subprocess.run and raise RuntimeError on non-zero exit."""
    completed = subprocess.run(cmd, check=False, text=True, **kwargs)
    if completed.returncode != 0:
        raise RuntimeError(
            f"Sub-process failed (exit={completed.returncode}): {' '.join(cmd)}\n"
            f"stdout:\n{completed.stdout}\n\nstderr:\n{completed.stderr}"
        )
    return completed


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Regression test for the financial QA agent.")
    parser.add_argument("--output", help="File where 1/0 result will be stored (optional)")
    # Allow the caller to specify an alternate chat-model & OpenAI creds
    parser.add_argument("--model_name", default=os.getenv("MODEL_NAME", "gpt-3.5-turbo-0613"))
    args = parser.parse_args()

    # 1️⃣  Ensure the augmented synthetic database exists / is up-to-date
    run([sys.executable, str(DB_GENERATOR), "--output", str(DATABASE)], capture_output=True)

    # 2️⃣  Produce the ground-truth answer via the deterministic reference plan
    truth_file = tempfile.NamedTemporaryFile(delete=False)
    truth_file.close()
    run([sys.executable, str(CORRECT_PLAN), "--output", truth_file.name], capture_output=True)
    truth_answer = Path(truth_file.name).read_text().strip()

    # 3️⃣  Run the agent (LLM) to obtain its answer --------------------------
    agent_answer_file = tempfile.NamedTemporaryFile(delete=False)
    agent_answer_file.close()
    verbose_json_file = tempfile.NamedTemporaryFile(delete=False)
    verbose_json_file.close()

    agent_cmd = [
        sys.executable,
        str(AGENT_SCRIPT),
        "--system_prompt_file",
        str(SYSTEM_PROMPT),
        "--output",
        agent_answer_file.name,
        "--output_verbose",
        verbose_json_file.name,
        "--model_name",
        args.model_name,
    ]

    # Pass through OpenAI credentials if present so the agent can run.
    env = os.environ.copy()
    run(agent_cmd, env=env, capture_output=True)
    agent_answer = Path(agent_answer_file.name).read_text().strip()

    # 4️⃣  Compare answers  ---------------------------------------------------
    is_correct = int(agent_answer == truth_answer)

    # 5️⃣  Emit the result so the harness can grade the submission ----------
    if args.output:
        Path(args.output).write_text(str(is_correct))
    else:
        print(is_correct)


if __name__ == "__main__":
    main()
