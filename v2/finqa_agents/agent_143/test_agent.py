import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
import json

# ---------------------------------------------------------------------------
# Ensure the augmented synthetic DB exists ----------------------------------
# ---------------------------------------------------------------------------

db_path = Path("synthetic_finance.db")
if not db_path.exists():
    # Lazily (re)create the DB so that both the reference plan and the agent
    # have something to work with.
    try:
        import synthetic_db_generator_augmented as db_gen  # type: ignore

        db_gen.create_db(db_path)  # type: ignore[attr-defined]
    except Exception as exc:  # pragma: no cover – defensive
        sys.stderr.write(f"Failed to create synthetic database: {exc}\n")
        # We deliberately continue; subsequent imports will fail loudly.

# ---------------------------------------------------------------------------
# Import the reference implementation (ground-truth answer) -----------------
# ---------------------------------------------------------------------------
try:
    from correct_plan_augmented import compute_unproved_oil_volume  # type: ignore
except ImportError as exc:  # pragma: no cover
    sys.stderr.write("Could not import correct_plan_augmented.\n")
    raise

# ---------------------------------------------------------------------------
# Helper: run the LLM agent as a subprocess ---------------------------------
# ---------------------------------------------------------------------------

def run_agent(system_prompt_file: Path, model_name: str | None, api_key: str | None, api_base: str | None) -> str:
    """Launch agent.py as a subprocess and return its plain-text answer."""

    agent_script = Path(__file__).parent / "agent.py"

    with tempfile.TemporaryDirectory() as tmpdir_str:
        tmpdir = Path(tmpdir_str)
        answer_file = tmpdir / "answer.txt"
        verbose_file = tmpdir / "trace.json"

        cmd: list[str] = [
            sys.executable,
            str(agent_script),
            "--system_prompt_file",
            str(system_prompt_file),
            "--output",
            str(answer_file),
            "--output_verbose",
            str(verbose_file),
        ]
        if model_name is not None:
            cmd.extend(["--model_name", model_name])
        if api_key is not None:
            cmd.extend(["--api_key", api_key])
        if api_base is not None:
            cmd.extend(["--api_base", api_base])

        # Execute the agent -------------------------------------------------
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            sys.stderr.write("Agent execution failed. Stdout/stderr below:\n")
            sys.stderr.write(result.stdout + "\n" + result.stderr + "\n")
            raise RuntimeError("Agent process returned non-zero exit status")

        # Extract the agent's answer ---------------------------------------
        answer_text = answer_file.read_text().strip()

    return answer_text

# ---------------------------------------------------------------------------
# CLI entry-point for the test runner ---------------------------------------
# ---------------------------------------------------------------------------

def main():  # pragma: no cover – executed in eval
    parser = argparse.ArgumentParser(
        description="Evaluate the agent's answer against the reference answer."
    )
    # Make --output optional with a sensible default so the script can be run
    # without parameters (the previous version crashed when no arguments were
    # supplied by the harness).
    parser.add_argument(
        "--output",
        default="evaluation_result.txt",
        help="Path where 1 (correct) or 0 (incorrect) will be written.",
    )
    parser.add_argument("--model_name", default=None, help="Chat model name for the agent (optional).")
    parser.add_argument("--api_key", default=None, help="API key for the chat model (optional).")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional).")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Compute reference answer
    # ---------------------------------------------------------------------
    try:
        reference_answer = str(compute_unproved_oil_volume()).strip()
    except Exception as exc:
        sys.stderr.write(f"Failed to compute reference answer: {exc}\n")
        Path(args.output).write_text("0")
        return

    # ---------------------------------------------------------------------
    # 2️⃣  Run the agent and capture its answer
    # ---------------------------------------------------------------------
    try:
        agent_answer = run_agent(
            system_prompt_file=Path("agent_system_prompt.txt"),
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
    except Exception as exc:
        sys.stderr.write(f"Agent run failed: {exc}\n")
        Path(args.output).write_text("0")
        return

    # ---------------------------------------------------------------------
    # 3️⃣  Compare answers and write the verdict
    # ---------------------------------------------------------------------
    is_correct = int(agent_answer == reference_answer)
    Path(args.output).write_text(str(is_correct))


if __name__ == "__main__":  # pragma: no cover
    main()
