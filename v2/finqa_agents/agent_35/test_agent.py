import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def ensure_database():
    """Create the augmented synthetic DB if it does not yet exist."""
    db_path = Path("synthetic_finance.db")
    if not db_path.exists():
        # Lazy import so that sqlite3 is not touched unless necessary
        from synthetic_db_generator_augmented import create_augmented_db

        create_augmented_db(str(db_path))


def get_reference_answer() -> str:
    """Run the ground-truth deterministic plan and return the expected answer."""
    from correct_plan_augmented import main as correct_plan_main

    with tempfile.NamedTemporaryFile(delete=False, mode="w", encoding="utf-8") as tf:
        ref_path = tf.name

    try:
        correct_plan_main(ref_path)
        answer = Path(ref_path).read_text(encoding="utf-8").strip()
    finally:
        try:
            os.remove(ref_path)
        except FileNotFoundError:
            pass

    return answer


def get_agent_answer(system_prompt_file: str) -> str:
    """Launch the agent via a subprocess, capture and return its final answer."""

    # Create individual temp files for answer and verbose payload
    with tempfile.NamedTemporaryFile(delete=False, mode="w", encoding="utf-8") as tf_ans:
        ans_path = tf_ans.name
    with tempfile.NamedTemporaryFile(delete=False, mode="w", encoding="utf-8") as tf_verbose:
        verbose_path = tf_verbose.name

    cmd = [
        sys.executable,
        "agent.py",
        "--system_prompt_file",
        system_prompt_file,
        "--output",
        ans_path,
        "--output_verbose",
        verbose_path,
        "--model_name",
        os.getenv("MODEL_NAME", "gpt-3.5-turbo-0613"),
    ]

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        agent_answer = Path(ans_path).read_text(encoding="utf-8").strip()
    except Exception:
        agent_answer = ""  # Any failure => treat as incorrect
    finally:
        # Clean-up temp files created for the agent
        for p in (ans_path, verbose_path):
            try:
                os.remove(p)
            except FileNotFoundError:
                pass

    return agent_answer


def main():
    parser = argparse.ArgumentParser(description="Compare agent output with reference answer")
    parser.add_argument("--output", required=True, help="Path to write 1 (pass) or 0 (fail)")
    args = parser.parse_args()

    # 1️⃣  Ensure DB exists
    ensure_database()

    # 2️⃣  Compute reference & agent answers
    reference_answer = get_reference_answer()
    agent_answer = get_agent_answer("agent_system_prompt.txt")

    # 3️⃣  Write comparison result
    result = "1" if agent_answer == reference_answer else "0"
    Path(args.output).write_text(result)


if __name__ == "__main__":
    main()