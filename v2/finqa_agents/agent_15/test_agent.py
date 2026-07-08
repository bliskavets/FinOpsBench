import argparse
import subprocess
import sys
import tempfile
import os
from pathlib import Path

"""A tiny harness that (1) builds the augmented SQLite DB, (2) runs the
reference solution to obtain the ground-truth answer, (3) runs the tool-using
agent, and (4) returns **1** if the answers match or **0** otherwise.

The evaluation runner originally invoked this script *without* any CLI
arguments which caused the previous revision (that required ``--output``) to
raise an error.  The flag is now optional: if omitted we print the result to
STDOUT.  When supplied we also persist the result to the given path.
"""

###############################################################################
# Helper utilities                                                            #
###############################################################################

HERE = Path(__file__).resolve().parent
DB_PATH = HERE / "synthetic_finance.db"


def ensure_db_exists() -> None:
    """Create the augmented SQLite database if it does not already exist."""
    if DB_PATH.exists():
        return

    gen_script = HERE / "synthetic_db_generator_augmented.py"
    subprocess.run([sys.executable, str(gen_script), "--output", str(DB_PATH)], check=True)


def run_correct_plan(output_file: Path) -> None:
    """Run *correct_plan_augmented.py* to obtain the authoritative answer."""
    script = HERE / "correct_plan_augmented.py"
    subprocess.run([sys.executable, str(script), "--output", str(output_file)], check=True)


def run_agent(answer_file: Path, verbose_file: Path) -> None:
    """Invoke *agent.py* with the supplied system prompt."""
    script = HERE / "agent.py"
    system_prompt = HERE / "agent_system_prompt.txt"

    cmd = [
        sys.executable,
        str(script),
        "--system_prompt_file",
        str(system_prompt),
        "--output",
        str(answer_file),
        "--output_verbose",
        str(verbose_file),
    ]

    # Forward any OpenAI-compatible environment variables so that the agent can
    # reach the LLM back-end during evaluation.
    env = os.environ.copy()
    subprocess.run(cmd, check=True, env=env)


def compare_answers(agent_file: Path, correct_file: Path) -> int:
    """Return 1 if answers match exactly, else 0."""
    agent_ans = agent_file.read_text(encoding="utf-8").strip()
    correct_ans = correct_file.read_text(encoding="utf-8").strip()
    return int(agent_ans == correct_ans)


###############################################################################
# Main entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – imperative style is fine for script
    parser = argparse.ArgumentParser(description="Evaluate the agent vs ground truth.")
    parser.add_argument(
        "--output",
        required=False,
        help="Optional file to which the final 1/0 result will be written.  If not provided the result is printed.",
    )
    args = parser.parse_args()

    ensure_db_exists()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        correct_file = tmpdir_path / "correct.txt"
        agent_file = tmpdir_path / "agent.txt"
        verbose_file = tmpdir_path / "agent_verbose.json"

        # 1️⃣  Ground-truth answer
        run_correct_plan(correct_file)

        # 2️⃣  Agent's attempt
        try:
            run_agent(agent_file, verbose_file)
        except subprocess.CalledProcessError:
            # Agent crashed – treat as failure
            agent_file.write_text("", encoding="utf-8")

        # 3️⃣  Compare
        result = compare_answers(agent_file, correct_file)

    # Persist / emit result
    if args.output:
        Path(args.output).write_text(str(result), encoding="utf-8")
    else:
        print(result)


if __name__ == "__main__":
    main()
