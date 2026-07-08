import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

"""
Re-worked **test_agent.py**
===========================
1.   Builds the *augmented* synthetic database every time so that subsequent
     scripts (`correct_plan_augmented.py`, `agent.py`) operate on a known
     fresh copy.
2.   Executes the deterministic ground-truth solution *and* the agent.
3.   Compares the two answers.  Writes "1" when they match, otherwise "0" to
     the path supplied via `--output`.

CLI
---
python test_agent.py --output result.txt [--model_name ...] [--api_key ...] [--api_base ...]
"""

################################################################################
#                               helpers                                        #
################################################################################

def _run(cmd: list[str]) -> None:
    """Run *cmd* as a subprocess, streaming I/O and raising on non-zero exit."""
    subprocess.run(cmd, check=True)

################################################################################
#                                 main                                         #
################################################################################

def main() -> None:  # noqa: D401 – imperative entry-point
    parser = argparse.ArgumentParser(description="Run the tool-using agent and compare with ground truth.")
    parser.add_argument("--output", required=True, help="File where 1(success)/0(failure) will be written")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for the agent")
    parser.add_argument("--api_key", default=None, help="API key for the LLM (optional)")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the LLM endpoint (optional)")
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent

    # ------------------------------------------------------------------
    # 1️⃣  Ensure the augmented SQLite database exists (re-create each run)
    # ------------------------------------------------------------------
    _run([
        sys.executable,
        str(base_dir / "synthetic_db_generator_augmented.py"),
        "--output",
        str(base_dir / "synthetic_finance.db"),
    ])

    # Temporary dir for intermediate outputs
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        correct_out = tmp_path / "correct.txt"
        agent_out = tmp_path / "agent.txt"
        agent_verbose = tmp_path / "agent_verbose.json"

        # --------------------------------------------------------------
        # 2️⃣  Ground-truth deterministic solution
        # --------------------------------------------------------------
        _run([
            sys.executable,
            str(base_dir / "correct_plan_augmented.py"),
            "--output",
            str(correct_out),
        ])

        # --------------------------------------------------------------
        # 3️⃣  Agent (LLM + tools)
        # --------------------------------------------------------------
        agent_cmd = [
            sys.executable,
            str(base_dir / "agent.py"),
            "--system_prompt_file",
            str(base_dir / "agent_system_prompt.txt"),
            "--output",
            str(agent_out),
            "--output_verbose",
            str(agent_verbose),
            "--model_name",
            args.model_name,
        ]
        if args.api_key is not None:
            agent_cmd += ["--api_key", args.api_key]
        if args.api_base is not None:
            agent_cmd += ["--api_base", args.api_base]

        _run(agent_cmd)

        # --------------------------------------------------------------
        # 4️⃣  Compare answers (exact string match after strip)
        # --------------------------------------------------------------
        correct = correct_out.read_text(encoding="utf-8").strip()
        got = agent_out.read_text(encoding="utf-8").strip()
        result_flag = "1" if correct == got else "0"

    # ------------------------------------------------------------------
    # 5️⃣  Persist comparison result
    # ------------------------------------------------------------------
    Path(args.output).write_text(result_flag, encoding="utf-8")


if __name__ == "__main__":
    main()
