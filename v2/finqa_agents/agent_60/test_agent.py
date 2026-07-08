import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
AGENT_FILE = THIS_DIR / "agent.py"
SYSTEM_PROMPT_FILE = THIS_DIR / "agent_system_prompt.txt"
CORRECT_PLAN_FILE = THIS_DIR / "correct_plan_augmented.py"
DB_FILE = THIS_DIR / "synthetic_finance.db"
DB_GENERATOR = THIS_DIR / "synthetic_db_generator_augmented.py"

###############################################################################
# Helper utilities
###############################################################################

def run_subprocess(cmd):
    """Run *cmd* via :pyfunc:`subprocess.run` and return (returncode, stdout, stderr)."""
    completed = subprocess.run(cmd, text=True, capture_output=True)
    return completed.returncode, completed.stdout, completed.stderr


def ensure_database_exists():
    """Create the synthetic database if it does not yet exist."""
    if DB_FILE.exists():
        return
    code, out, err = run_subprocess([sys.executable, str(DB_GENERATOR), "--output", str(DB_FILE)])
    if code != 0:
        raise RuntimeError(
            f"Database generator failed (code={code}).\nSTDOUT:\n{out}\nSTDERR:\n{err}"
        )


def compute_correct_answer() -> str:
    """Run *correct_plan_augmented.py* and return the authoritative answer string."""
    with tempfile.NamedTemporaryFile("r", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    code, out, err = run_subprocess([sys.executable, str(CORRECT_PLAN_FILE), "--output", str(tmp_path)])
    if code != 0:
        raise RuntimeError(
            f"correct_plan_augmented.py failed (code={code}).\nSTDOUT:\n{out}\nSTDERR:\n{err}"
        )
    answer = tmp_path.read_text().strip()
    tmp_path.unlink(missing_ok=True)
    return answer


def compute_agent_answer(model_name: str | None, api_key: str | None, api_base: str | None) -> str | None:
    """Run *agent.py* and capture its final answer string.  Returns ``None`` if the
    agent fails for any reason (non-zero exit code, empty output, etc.)."""
    with tempfile.NamedTemporaryFile("r", delete=False) as tmp_out, tempfile.NamedTemporaryFile(
        "w", delete=False
    ) as tmp_verbose:
        out_path = Path(tmp_out.name)
        verbose_path = Path(tmp_verbose.name)

    cmd = [
        sys.executable,
        str(AGENT_FILE),
        "--system_prompt_file",
        str(SYSTEM_PROMPT_FILE),
        "--output",
        str(out_path),
        "--output_verbose",
        str(verbose_path),
    ]
    if model_name is not None:
        cmd.extend(["--model_name", model_name])
    if api_key is not None:
        cmd.extend(["--api_key", api_key])
    if api_base is not None:
        cmd.extend(["--api_base", api_base])

    code, stdout, stderr = run_subprocess(cmd)
    if code != 0:
        # Clean up temp files and signal failure
        out_path.unlink(missing_ok=True)
        verbose_path.unlink(missing_ok=True)
        return None

    answer = out_path.read_text().strip()

    # House-keeping
    out_path.unlink(missing_ok=True)
    verbose_path.unlink(missing_ok=True)

    return answer if answer else None

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Evaluate the agent's answer against the ground-truth value."
    )
    parser.add_argument(
        "--output",
        help="Path of the file that will receive '1' (success) or '0' (failure). If not provided, the result is printed to stdout.",
        default=None,
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the agent")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL, if any")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 0️⃣  Ensure the synthetic database exists for both correct plan & agent
    # ---------------------------------------------------------------------
    try:
        ensure_database_exists()
    except Exception as exc:  # pragma: no cover – DB creation failure ⇒ auto-fail
        result_str = "0"
        if args.output:
            Path(args.output).write_text(result_str)
        else:
            print(result_str)
        sys.exit(0)

    # ---------------------------------------------------------------------
    # 1️⃣  Ground-truth answer
    # ---------------------------------------------------------------------
    try:
        true_answer = compute_correct_answer()
    except Exception:
        # If we cannot get the ground truth, deem evaluation failed
        result_str = "0"
        if args.output:
            Path(args.output).write_text(result_str)
        else:
            print(result_str)
        sys.exit(0)

    # ---------------------------------------------------------------------
    # 2️⃣  Agent answer
    # ---------------------------------------------------------------------
    agent_answer = compute_agent_answer(args.model_name, args.api_key, args.api_base)

    result_str = "1" if (agent_answer and agent_answer.strip() == true_answer) else "0"

    if args.output:
        Path(args.output).write_text(result_str)
    else:
        print(result_str)


if __name__ == "__main__":
    main()
