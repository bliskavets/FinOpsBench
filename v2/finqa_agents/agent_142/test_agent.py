import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

"""
Fixed test_agent.py
===================
The previous revision crashed when the harness launched the script
*without* the required ``--output`` argument.  We now make that argument
**optional** (it still exists, but defaults to a sensible file name).  If
no path is given we simply create the result file in the current working
directory so that the script can be executed both manually *and* by an
automated harness that may omit the flag.

No other behavioural changes were made – the script still:
    1. Ensures the augmented SQLite DB exists.
    2. Runs the agent in *offline* deterministic mode.
    3. Runs the reference solution.
    4. Compares both answers (tolerance 1e-2).
    5. Writes ``1`` for success / ``0`` for failure to the designated
       output file.
"""


def ensure_augmented_db(root: Path) -> None:
    """Run the augmented DB generator once if the SQLite file is absent."""
    db_path = root / "synthetic_finance.db"
    if db_path.exists():
        return
    subprocess.check_call(
        [sys.executable, str(root / "synthetic_db_generator_augmented.py"), "--output", str(db_path)]
    )


def run_script(script_path: Path, args_list) -> None:
    """Execute *script_path* in a fresh subprocess with *args_list*."""
    subprocess.check_call([sys.executable, str(script_path), *args_list])


def main() -> None:  # noqa: D401 – simple imperative CLI
    parser = argparse.ArgumentParser(description="Test the agent against the reference solution.")
    parser.add_argument(
        "--output",
        default="test_agent_result.txt",
        help="File where 1 (success) or 0 (failure) will be written.  Optional.",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent

    # 0️⃣  Make sure the augmented DB is present
    ensure_augmented_db(root)

    # 1️⃣  Prepare temporary files to capture outputs
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        agent_out = tmp / "agent_answer.txt"
        agent_verbose = tmp / "agent_verbose.json"
        ref_out = tmp / "ref_answer.txt"

        # 2️⃣  Run the AGENT (offline deterministic mode – no api_key provided)
        run_script(
            root / "agent.py",
            [
                "--system_prompt_file",
                str(root / "agent_system_prompt.txt"),
                "--output",
                str(agent_out),
                "--output_verbose",
                str(agent_verbose),
            ],
        )

        # 3️⃣  Run the REFERENCE implementation
        run_script(
            root / "correct_plan_augmented.py",
            ["--output", str(ref_out)],
        )

        # 4️⃣  Numeric comparison with 1e-2 tolerance
        try:
            ans_agent = float(agent_out.read_text().strip())
            ans_ref = float(ref_out.read_text().strip())
            success = abs(ans_agent - ans_ref) <= 1e-2
        except Exception:
            success = False

        Path(args.output).write_text("1" if success else "0")


if __name__ == "__main__":
    main()
