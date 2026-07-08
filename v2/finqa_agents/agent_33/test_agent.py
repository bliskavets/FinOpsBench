import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Local imports – these modules are part of the synthetic environment
# ---------------------------------------------------------------------------
# We rely on the *augmented* ground-truth implementation to compute the
# reference answer.
from correct_plan_augmented import compute_required_ratio

# If the SQLite DB has not yet been created, build it on-the-fly so that the
# reference code *and* the LLM agent share the exact same data source.
try:
    from synthetic_db_generator_augmented import build_database as _build_db
except ImportError:  # pragma: no cover – should never happen
    _build_db = None

DB_FILE = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def ensure_database_present() -> None:
    """Create the augmented SQLite database if it does not already exist."""
    if DB_FILE.exists():
        return

    if _build_db is None:
        raise RuntimeError("Database not found and build routine unavailable.")

    _build_db(DB_FILE)


def run_agent(system_prompt: Path, model_name: str, api_key: str | None, api_base: str | None) -> str:
    """Invoke *agent.py* as a subprocess and return its final answer string."""
    with tempfile.TemporaryDirectory() as tmp:
        agent_output = Path(tmp) / "agent_answer.txt"
        verbose_output = Path(tmp) / "agent_verbose.json"

        cmd: list[str] = [
            sys.executable,
            "agent.py",
            "--system_prompt_file",
            str(system_prompt),
            "--output",
            str(agent_output),
            "--output_verbose",
            str(verbose_output),
            "--model_name",
            model_name,
        ]
        if api_key is not None:
            cmd.extend(["--api_key", api_key])
        if api_base is not None:
            cmd.extend(["--api_base", api_base])

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            # Surface the stderr for easier debugging, then mark as failure.
            sys.stderr.write("\n[TEST] agent.py failed with stderr:\n" + result.stderr + "\n")
            raise RuntimeError("agent.py execution failed.")

        # Read and return the agent's raw answer string (whitespace stripped)
        return agent_output.read_text(encoding="utf-8").strip()


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate the LLM agent against the reference implementation and output 1 (pass) or 0 (fail).",
    )
    parser.add_argument(
        "--output",
        required=False,  # <-- Make optional so the script can still run ad-hoc without CLI args
        default="evaluation_result.txt",
        help="File to write 1 (correct) or 0 (incorrect). If omitted, a default file is created in the CWD.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name forwarded to agent.py")
    parser.add_argument("--api_key", default=None, help="API key forwarded to agent.py (optional)")
    parser.add_argument("--api_base", default=None, help="Alternative API base forwarded to agent.py (optional)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Ensure DB exists so that both reference & agent find the data.
    # ---------------------------------------------------------------------
    ensure_database_present()

    # ---------------------------------------------------------------------
    # 2️⃣  Compute the ground-truth answer via the reference implementation.
    # ---------------------------------------------------------------------
    reference_answer_str: str = compute_required_ratio(2015)
    try:
        reference_val = float(reference_answer_str)
    except ValueError:
        sys.stderr.write("Reference answer is not a float: " + reference_answer_str + "\n")
        Path(args.output).write_text("0", encoding="utf-8")
        return

    # ---------------------------------------------------------------------
    # 3️⃣  Execute the agent under evaluation.
    # ---------------------------------------------------------------------
    try:
        agent_answer_raw: str = run_agent(
            system_prompt=Path("agent_system_prompt.txt"),
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
        agent_val = float(agent_answer_raw)
    except Exception as exc:
        # Any failure (tool errors, non-numeric output, etc.) ⇒ test fails.
        sys.stderr.write(f"Agent execution or parsing failed: {exc}\n")
        Path(args.output).write_text("0", encoding="utf-8")
        return

    # ---------------------------------------------------------------------
    # 4️⃣  Numerical comparison (tolerance ±0.01 to allow rounding).
    # ---------------------------------------------------------------------
    is_correct = abs(agent_val - reference_val) < 1e-2

    # ---------------------------------------------------------------------
    # 5️⃣  Persist the binary result expected by the grading harness.
    # ---------------------------------------------------------------------
    Path(args.output).write_text("1" if is_correct else "0", encoding="utf-8")


if __name__ == "__main__":
    main()
