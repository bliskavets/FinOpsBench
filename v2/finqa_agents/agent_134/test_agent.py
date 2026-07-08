import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

# ----------------------------------------------------------------------------
# Helper utilities
# ----------------------------------------------------------------------------

THIS_DIR = Path(__file__).resolve().parent
AGENT_FILE = THIS_DIR / "agent.py"
SYSTEM_PROMPT_FILE = THIS_DIR / "agent_system_prompt.txt"
CORRECT_PLAN_MODULE = "correct_plan_augmented"


def run_correct_plan() -> str:
    """Execute the reference deterministic solution and return the answer as *str*."""
    import importlib
    ref_mod = importlib.import_module(CORRECT_PLAN_MODULE)

    if hasattr(ref_mod, "compute_kili_total_notes_thousand"):
        answer = ref_mod.compute_kili_total_notes_thousand()
    else:
        with tempfile.NamedTemporaryFile("w+", delete=False) as tmp_fp:
            tmp_path = Path(tmp_fp.name)
        subprocess.check_call([sys.executable, ref_mod.__file__, "--output", str(tmp_path)])
        answer = tmp_path.read_text().strip()
    return str(answer).strip()


def run_agent() -> str:
    """Launch agent.py as a subprocess and capture its textual answer."""
    with tempfile.NamedTemporaryFile("w+", delete=False) as out_fp:
        out_path = Path(out_fp.name)
    with tempfile.NamedTemporaryFile("w+", delete=False) as verbose_fp:
        verbose_path = Path(verbose_fp.name)

    cmd = [
        sys.executable,
        str(AGENT_FILE),
        "--system_prompt_file",
        str(SYSTEM_PROMPT_FILE),
        "--model_name",
        "gpt-3.5-turbo-0613",  # default stub – ignored by offline stubs
        "--output",
        str(out_path),
        "--output_verbose",
        str(verbose_path),
    ]

    subprocess.check_call(cmd, timeout=180)
    return out_path.read_text().strip()


# ----------------------------------------------------------------------------
# Main CLI – compare answers
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Evaluate agent answer vs. reference answer (writes 1 = pass, 0 = fail)."
    )
    parser.add_argument(
        "--output",
        default=str(Path.cwd() / "result.txt"),
        help="Path where the pass/fail flag will be written (default: ./result.txt)",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Obtain reference answer
    # ---------------------------------------------------------------------
    correct_answer = run_correct_plan()

    # ---------------------------------------------------------------------
    # 2️⃣  Run agent & compare
    # ---------------------------------------------------------------------
    try:
        agent_answer = run_agent()
    except Exception:
        Path(args.output).write_text("0")
        return

    Path(args.output).write_text("1" if agent_answer == correct_answer else "0")


if __name__ == "__main__":
    main()