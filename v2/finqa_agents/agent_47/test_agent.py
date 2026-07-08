import argparse
import os
import subprocess
import sys
from pathlib import Path
import tempfile

###############################################################################
# Utility helpers
###############################################################################

def _run(cmd, env=None):
    """Run *cmd* (list[str]) and raise if non-zero exit status. Return stdout."""
    res = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if res.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(cmd)}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    return res.stdout

###############################################################################
# Main test routine
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Compare the agent's answer with the ground-truth answer."
    )
    parser.add_argument(
        "--output",
        default=None,
        help="File where 1 (match) or 0 (mismatch) will be written. If omitted, result is printed to stdout.",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent

    # ------------------------------------------------------------------
    # 1️⃣  (Re)generate the augmented synthetic database
    # ------------------------------------------------------------------
    db_file = root / "synthetic_finance.db"
    gen_script = root / "synthetic_db_generator_augmented.py"
    _run([sys.executable, str(gen_script), "--output", str(db_file)])

    # ------------------------------------------------------------------
    # 2️⃣  Ground-truth answer via correct_plan_augmented.py
    # ------------------------------------------------------------------
    truth_tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".txt")
    truth_tmp.close()
    correct_script = root / "correct_plan_augmented.py"
    _run([sys.executable, str(correct_script), "--output", truth_tmp.name])
    true_answer = Path(truth_tmp.name).read_text().strip().lower()

    # ------------------------------------------------------------------
    # 3️⃣  Run the agent
    # ------------------------------------------------------------------
    agent_tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".txt")
    agent_tmp.close()
    verbose_tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
    verbose_tmp.close()

    agent_script = root / "agent.py"
    system_prompt_file = root / "agent_system_prompt.txt"

    # Ensure deterministic (offline) mode by clearing OPENAI_API_KEY
    env = dict(os.environ)
    env.pop("OPENAI_API_KEY", None)

    _run(
        [
            sys.executable,
            str(agent_script),
            "--system_prompt_file",
            str(system_prompt_file),
            "--model_name",
            "dummy-model",
            "--output",
            agent_tmp.name,
            "--output_verbose",
            verbose_tmp.name,
        ],
        env=env,
    )

    agent_answer = Path(agent_tmp.name).read_text().strip().lower()

    # ------------------------------------------------------------------
    # 4️⃣  Compare & report
    # ------------------------------------------------------------------
    result_flag = "1" if agent_answer == true_answer else "0"

    if args.output is None:
        # If no output file specified, print result to stdout for convenience
        print(result_flag)
    else:
        Path(args.output).write_text(result_flag)


if __name__ == "__main__":
    main()
