import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
import os


###############################################################################
# Helper functions                                                            #
###############################################################################

def ensure_database():
    """Create the augmented synthetic database if it does not yet exist."""
    db_path = Path("synthetic_finance.db")
    if db_path.exists():
        return  # DB already present

    generator_script = Path(__file__).parent / "synthetic_db_generator_augmented.py"
    subprocess.run([sys.executable, str(generator_script)], check=True)


def run_correct_plan(tmp_dir: Path) -> str:
    """Execute the authoritative ground-truth solution and return the answer."""
    out_file = tmp_dir / "ground_truth.txt"
    correct_plan = Path(__file__).parent / "correct_plan_augmented.py"
    subprocess.run([sys.executable, str(correct_plan), "--output", str(out_file)], check=True)
    return out_file.read_text().strip()


def run_agent(tmp_dir: Path) -> str:
    """Run the agent implementation and capture its response (string)."""
    agent_out = tmp_dir / "agent_answer.txt"
    agent_verbose = tmp_dir / "agent_verbose.json"
    agent_script = Path(__file__).parent / "agent.py"
    system_prompt_file = Path(__file__).parent / "agent_system_prompt.txt"

    cmd = [
        sys.executable,
        str(agent_script),
        "--system_prompt_file",
        str(system_prompt_file),
        "--output",
        str(agent_out),
        "--output_verbose",
        str(agent_verbose),
    ]

    # Propagate optional OpenAI configuration from environment so that the user
    # can steer the underlying model outside of this script.
    if os.getenv("OPENAI_API_KEY"):
        cmd.extend(["--api_key", os.getenv("OPENAI_API_KEY")])
    if os.getenv("OPENAI_API_BASE"):
        cmd.extend(["--api_base", os.getenv("OPENAI_API_BASE")])
    if os.getenv("OPENAI_MODEL_NAME"):
        cmd.extend(["--model_name", os.getenv("OPENAI_MODEL_NAME")])

    subprocess.run(cmd, check=True)
    return agent_out.read_text().strip()


###############################################################################
# Main entry-point                                                            #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Test the agent's answer against the ground-truth solution."
    )
    parser.add_argument(
        "--output",
        default="test_result.txt",
        help="Path to the file where the 1/0 pass-flag will be written (default: test_result.txt)",
    )
    args = parser.parse_args()

    ensure_database()

    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        try:
            gt_answer = run_correct_plan(tmp)
        except subprocess.CalledProcessError as exc:
            # Ground-truth computation failed – automatically fail the test
            Path(args.output).write_text("0")
            print("Ground-truth plan failed:", exc, file=sys.stderr)
            sys.exit(0)

        try:
            agent_answer = run_agent(tmp)
        except subprocess.CalledProcessError as exc:
            Path(args.output).write_text("0")
            print("Agent execution failed:", exc, file=sys.stderr)
            sys.exit(0)

    # Simple string-equality comparison after stripping whitespace
    result_flag = "1" if agent_answer.strip() == gt_answer.strip() else "0"
    Path(args.output).write_text(result_flag)


if __name__ == "__main__":
    main()
