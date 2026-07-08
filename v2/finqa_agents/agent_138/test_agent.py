import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
DB_FILE = THIS_DIR / "synthetic_finance.db"
DB_GENERATOR = THIS_DIR / "synthetic_db_generator_augmented.py"
CORRECT_PLAN = THIS_DIR / "correct_plan_augmented.py"
AGENT_SCRIPT = THIS_DIR / "agent.py"
SYSTEM_PROMPT = THIS_DIR / "agent_system_prompt.txt"


def ensure_database():
    """Create the augmented SQLite DB if it does not exist yet."""
    if DB_FILE.exists():
        return
    subprocess.run([sys.executable, str(DB_GENERATOR), "--output", str(DB_FILE)], check=True)


def run_correct_plan() -> str:
    """Execute the reference solution and return the answer string."""
    with tempfile.NamedTemporaryFile(delete=False, mode="r+") as tf:
        subprocess.run([sys.executable, str(CORRECT_PLAN), "--output", tf.name], check=True)
        tf.seek(0)
        return tf.read().strip()


def run_agent(model_name: str | None, api_key: str | None, api_base: str | None) -> str:
    """Execute agent.py and return its answer string."""
    with tempfile.NamedTemporaryFile(delete=False, mode="r+") as out_tf, \
            tempfile.NamedTemporaryFile(delete=False, mode="w+") as verbose_tf:
        cmd = [
            sys.executable,
            str(AGENT_SCRIPT),
            "--system_prompt_file",
            str(SYSTEM_PROMPT),
            "--output",
            out_tf.name,
            "--output_verbose",
            verbose_tf.name,
        ]
        if model_name:
            cmd += ["--model_name", model_name]
        if api_key:
            cmd += ["--api_key", api_key]
        if api_base:
            cmd += ["--api_base", api_base]

        # If agent crashes we allow exception to propagate so that caller marks failure
        subprocess.run(cmd, check=True)
        out_tf.seek(0)
        return out_tf.read().strip()


def main():
    parser = argparse.ArgumentParser(description="Validate agent answer against reference solution.")
    parser.add_argument("--output", required=True, help="File where 1 (pass) or 0 (fail) will be written")
    parser.add_argument("--model_name", default=None, help="Chat model name for agent (optional)")
    parser.add_argument("--api_key", default=None, help="API key for model (optional)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for model (optional)")
    args = parser.parse_args()

    # 1) Prepare environment (DB)
    ensure_database()

    # 2) Reference answer
    reference_answer = run_correct_plan()

    # 3) Agent answer (in try/except so that ANY failure counts as 0)
    try:
        agent_answer = run_agent(args.model_name, args.api_key, args.api_base)
    except Exception:
        result = 0
    else:
        result = 1 if agent_answer.strip() == reference_answer.strip() else 0

    # 4) Persist result
    Path(args.output).write_text(str(result))


if __name__ == "__main__":
    main()