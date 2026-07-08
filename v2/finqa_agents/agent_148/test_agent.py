import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

###############################################################################
# test_agent.py – verify that the LLM agent produces the expected answer      #
###############################################################################
# The script performs the following steps:
#   1. (Re-)generate the *augmented* synthetic database so we start from a    #
#      clean, known state every run.
#   2. Derive the ground-truth answer by executing `correct_plan_augmented.py`#
#      which is 100 % deterministic.
#   3. Launch `agent.py`, capture its final answer, and compare it with the   #
#      previously computed ground-truth.                                      #
#   4. Write “1” to the --output file if answers match, otherwise “0”.        #
###############################################################################

THIS_DIR = Path(__file__).resolve().parent
PYTHON_BIN = sys.executable  # use the same Python interpreter running this file

DB_GENERATOR = THIS_DIR / "synthetic_db_generator_augmented.py"
CORRECT_PLAN = THIS_DIR / "correct_plan_augmented.py"
AGENT_SCRIPT = THIS_DIR / "agent.py"
SYSTEM_PROMPT = THIS_DIR / "agent_system_prompt.txt"

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _run(cmd):
    """Run *cmd* via `subprocess.check_call`, forwarding stdio to parent."""
    subprocess.check_call(cmd)


###############################################################################
# main entry-point                                                            #
###############################################################################


def main():
    parser = argparse.ArgumentParser(
        description="Run the agent and compare its answer to the ground-truth one."
    )
    # NOTE: We make --output optional with a default so the script can also be
    # executed interactively without arguments (avoids the `argparse` error
    # observed previously).
    parser.add_argument(
        "--output",
        default="test_agent_result.txt",
        help="Path to the file where 1 (pass) or 0 (fail) will be written.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Ensure a fresh augmented database exists
    # ---------------------------------------------------------------------
    _run([PYTHON_BIN, str(DB_GENERATOR), "--output", "synthetic_finance.db"])

    # ---------------------------------------------------------------------
    # 2️⃣  Compute the ground-truth answer using the *deterministic* plan
    # ---------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        gt_file = tmp_path / "gt.txt"
        _run([PYTHON_BIN, str(CORRECT_PLAN), "--output", str(gt_file)])
        ground_truth = gt_file.read_text(encoding="utf-8").strip()

        # -----------------------------------------------------------------
        # 3️⃣  Run the LLM agent
        # -----------------------------------------------------------------
        agent_answer_path = tmp_path / "agent.txt"
        verbose_path = tmp_path / "verbose.json"

        agent_cmd = [
            PYTHON_BIN,
            str(AGENT_SCRIPT),
            "--system_prompt_file",
            str(SYSTEM_PROMPT),
            "--output",
            str(agent_answer_path),
            "--output_verbose",
            str(verbose_path),
            "--model_name",
            args.model_name,
        ]
        if args.api_key is not None:
            agent_cmd.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            agent_cmd.extend(["--api_base", args.api_base])

        # In case the agent crashes we treat the result as incorrect.
        try:
            _run(agent_cmd)
            agent_answer = agent_answer_path.read_text(encoding="utf-8").strip()
        except subprocess.CalledProcessError:
            agent_answer = ""

    # ---------------------------------------------------------------------
    # 4️⃣  Compare answers and write result (1 = pass, 0 = fail)
    # ---------------------------------------------------------------------
    result_flag = "1" if agent_answer == ground_truth else "0"
    Path(args.output).write_text(result_flag, encoding="utf-8")


if __name__ == "__main__":
    main()
