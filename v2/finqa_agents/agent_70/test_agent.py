import argparse
import subprocess
import sys
import os
import tempfile
import pathlib
import re

THIS_DIR = pathlib.Path(__file__).resolve().parent

DB_PATH = THIS_DIR / "synthetic_finance.db"
GEN_DB_SCRIPT = THIS_DIR / "synthetic_db_generator_augmented.py"
CORRECT_PLAN_SCRIPT = THIS_DIR / "correct_plan_augmented.py"
AGENT_SCRIPT = THIS_DIR / "agent.py"
SYSTEM_PROMPT_FILE = THIS_DIR / "agent_system_prompt.txt"

###############################################################################
# Helpers                                                                     #
###############################################################################

def ensure_database() -> None:
    """Create (or recreate) the augmented synthetic DB if it does not exist."""
    if DB_PATH.exists():
        return
    subprocess.check_call([sys.executable, str(GEN_DB_SCRIPT), "--output", str(DB_PATH)])


def run_correct_plan(ref_path: pathlib.Path) -> None:
    subprocess.check_call([sys.executable, str(CORRECT_PLAN_SCRIPT), "--output", str(ref_path)])


def run_agent(agent_path: pathlib.Path, verbose_path: pathlib.Path, model_name: str, api_key: str, api_base: str) -> None:
    cmd = [
        sys.executable,
        str(AGENT_SCRIPT),
        "--system_prompt_file",
        str(SYSTEM_PROMPT_FILE),
        "--model_name",
        model_name,
        "--output",
        str(agent_path),
        "--output_verbose",
        str(verbose_path),
    ]
    if api_key:
        cmd.extend(["--api_key", api_key])
    if api_base:
        cmd.extend(["--api_base", api_base])

    # Ensure the agent sees the correct DB location
    env = os.environ.copy()
    env["FINANCE_DB_PATH"] = str(DB_PATH)

    subprocess.check_call(cmd, env=env)


def _extract_float(pct_str: str) -> float:
    match = re.search(r"(-?\d+(?:\.\d+)?)", pct_str)
    if not match:
        raise ValueError(f"Cannot parse percentage from '{pct_str}'")
    return float(match.group(1))


def compare_answers(ref_str: str, agent_str: str) -> bool:
    """Return True iff the two percentage strings match within 0.01%."""
    try:
        ref_val = _extract_float(ref_str)
        agent_val = _extract_float(agent_str)
        return abs(ref_val - agent_val) < 0.01
    except Exception:
        return ref_str.strip().lower() == agent_str.strip().lower()

###############################################################################
# CLI                                                                         #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Test the agent's answer versus the reference calculation."
    )
    parser.add_argument("--output", help="File to write 1 (pass) or 0 (fail)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key")
    parser.add_argument("--api_base")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Ensure DB exists
    # ---------------------------------------------------------------------
    ensure_database()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = pathlib.Path(tmpdir)
        ref_file = tmpdir_path / "ref.txt"
        agent_file = tmpdir_path / "agent.txt"
        verbose_file = tmpdir_path / "verbose.json"

        # -----------------------------------------------------------------
        # 2️⃣  Run reference calculation (ground-truth answer)
        # -----------------------------------------------------------------
        run_correct_plan(ref_file)

        # -----------------------------------------------------------------
        # 3️⃣  Invoke the agent under test
        # -----------------------------------------------------------------
        run_agent(
            agent_file,
            verbose_file,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )

        # -----------------------------------------------------------------
        # 4️⃣  Compare answers
        # -----------------------------------------------------------------
        ref_answer = ref_file.read_text()
        agent_answer = agent_file.read_text() if agent_file.exists() else ""
        passed = compare_answers(ref_answer, agent_answer)

    # ---------------------------------------------------------------------
    # 5️⃣  Emit result – either write to file (if path provided) or stdout
    # ---------------------------------------------------------------------
    result_str = "1" if passed else "0"
    if args.output:
        pathlib.Path(args.output).write_text(result_str)
    else:
        # Fallback: print to stdout so that the grading harness can capture it.
        print(result_str)


if __name__ == "__main__":
    main()
