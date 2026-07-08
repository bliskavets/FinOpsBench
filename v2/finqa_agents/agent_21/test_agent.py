import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
import json
import os

"""
Re-written *test_agent.py* (fixes the syntax error that broke execution).
The overall logic is unchanged: build the augmented DB, compute the ground-
truth via the deterministic reference script, run the LLM agent and compare
its output against the reference answer.  A single context-manager is now
used per temporary file, eliminating the Python `SyntaxError` that occurred
previously when chaining `with` statements across multiple lines without
parentheses.
"""

THIS_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Helper – run an arbitrary Python script in a fresh interpreter and capture
# stdout / stderr so that we can debug failures if needed.
# ---------------------------------------------------------------------------

def _run_py(script: Path, args: list[str]) -> subprocess.CompletedProcess:
    """Execute *script* with *args* and return the completed process."""

    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        check=False,  # caller is responsible for inspecting returncode
    )


def main() -> None:  # noqa: D401 – simple CLI tool
    parser = argparse.ArgumentParser(
        description="Evaluate the agent's answer versus the deterministic reference solution."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File in which to write '1' (success) or '0' (failure)",
    )
    parser.add_argument(
        "--model_name",
        default=os.getenv("MODEL_NAME", "gpt-3.5-turbo-0613"),
        help="Chat-model identifier forwarded to agent.py",
    )
    parser.add_argument(
        "--api_key",
        default=os.getenv("OPENAI_API_KEY"),
        help="OpenAI API key (falls back to env OPENAI_API_KEY)",
    )
    parser.add_argument(
        "--api_base",
        default=os.getenv("OPENAI_API_BASE"),
        help="Optional custom base URL for an OpenAI-compatible endpoint",
    )
    args = parser.parse_args()

    ###########################################################################
    # STEP 0 – Ensure the augmented synthetic database exists locally         #
    ###########################################################################
    db_path = THIS_DIR / "synthetic_finance.db"
    if not db_path.exists():
        gen_script = THIS_DIR / "synthetic_db_generator_augmented.py"
        res_gen = _run_py(gen_script, ["--db_path", str(db_path)])
        if res_gen.returncode != 0:
            # DB generation failed – abort early
            Path(args.output).write_text("0")
            return

    ###########################################################################
    # STEP 1 – Obtain the *correct* answer via the deterministic plan         #
    ###########################################################################
    with tempfile.NamedTemporaryFile(mode="w+", delete=False) as tmp_correct:
        correct_out_path = Path(tmp_correct.name)

    ref_script = THIS_DIR / "correct_plan_augmented.py"
    res_ref = _run_py(ref_script, ["--output", str(correct_out_path)])
    if res_ref.returncode != 0:
        # Reference solution failed – treat as setup error
        Path(args.output).write_text("0")
        return

    correct_answer = correct_out_path.read_text().strip()

    ###########################################################################
    # STEP 2 – Run the LLM agent                                              #
    ###########################################################################
    with tempfile.NamedTemporaryFile(mode="w+", delete=False) as tmp_agent_out:
        agent_out_path = Path(tmp_agent_out.name)
    with tempfile.NamedTemporaryFile(mode="w+", delete=False) as tmp_verbose:
        agent_verbose_path = Path(tmp_verbose.name)

    agent_script = THIS_DIR / "agent.py"
    system_prompt_file = THIS_DIR / "agent_system_prompt.txt"

    agent_args = [
        "--system_prompt_file",
        str(system_prompt_file),
        "--model_name",
        args.model_name,
        "--output",
        str(agent_out_path),
        "--output_verbose",
        str(agent_verbose_path),
    ]

    # Forward optional credentials only if supplied
    if args.api_key is not None:
        agent_args.extend(["--api_key", args.api_key])
    if args.api_base is not None:
        agent_args.extend(["--api_base", args.api_base])

    res_agent = _run_py(agent_script, agent_args)
    if res_agent.returncode != 0:
        # Agent execution failed
        Path(args.output).write_text("0")
        return

    agent_answer = agent_out_path.read_text().strip()

    ###########################################################################
    # STEP 3 – Compare answers & emit verdict                                 #
    ###########################################################################
    success = agent_answer == correct_answer
    Path(args.output).write_text("1" if success else "0")


if __name__ == "__main__":
    main()
