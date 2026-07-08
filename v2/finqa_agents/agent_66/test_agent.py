import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
import json

# ---------------------------------------------------------------------------
# Local module imports (relative to the repo root)
# ---------------------------------------------------------------------------
import synthetic_db_generator_augmented as db_gen  # type: ignore
import correct_plan_augmented  # type: ignore

###############################################################################
# Helper functions                                                             
###############################################################################

def _ensure_database_exists(db_path: Path) -> None:
    """Create the augmented SQLite DB if it does not yet exist."""
    if not db_path.exists():
        # Run the generator in-process so we do not have to spawn a subprocess
        db_gen.create_augmented_db(str(db_path))


def _compute_expected_answer() -> str:
    """Run the reference solution and return its answer as a trimmed string."""
    with tempfile.NamedTemporaryFile(mode="r", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    # Execute the reference plan so it writes into *tmp_path*
    sys_argv_backup = sys.argv.copy()
    try:
        sys.argv = [sys.argv[0], "--output", str(tmp_path)]
        correct_plan_augmented.main()
    finally:
        sys.argv = sys_argv_backup
    answer = tmp_path.read_text(encoding="utf-8").strip()
    tmp_path.unlink(missing_ok=True)
    return answer


def _run_agent(system_prompt_path: Path, model_name: str, api_key: str | None, api_base: str | None) -> str:
    """Spawn the agent as a subprocess and capture its final answer."""
    # Create temp files for agent outputs
    with tempfile.NamedTemporaryFile(mode="r", delete=False) as out_f:
        out_path = Path(out_f.name)
    with tempfile.NamedTemporaryFile(mode="r", delete=False) as verbose_f:
        verbose_path = Path(verbose_f.name)

    # Build subprocess command
    cmd = [
        sys.executable,
        str(Path(__file__).parent / "agent.py"),
        "--system_prompt_file",
        str(system_prompt_path),
        "--output",
        str(out_path),
        "--output_verbose",
        str(verbose_path),
        "--model_name",
        model_name,
    ]
    if api_key is not None:
        cmd.extend(["--api_key", api_key])
    if api_base is not None:
        cmd.extend(["--api_base", api_base])

    # Run the agent; if it crashes we treat as failure (no stdout capture needed)
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError:
        return ""

    # Read the answer it produced
    try:
        answer = out_path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        answer = ""

    # Cleanup temp files
    out_path.unlink(missing_ok=True)
    verbose_path.unlink(missing_ok=True)

    return answer

###############################################################################
# CLI entry-point                                                             
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Test the agent's answer against the reference solution."
    )
    parser.add_argument(
        "--output",
        help="Optional file where the test result (1/0) will be written. If omitted the result is printed to stdout.",
        default=None,
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name forwarded to agent")
    parser.add_argument("--api_key", default=None, help="API key forwarded to agent (optional)")
    parser.add_argument("--api_base", default=None, help="Custom API base forwarded to agent (optional)")
    args = parser.parse_args()

    repo_root = Path(__file__).parent
    db_path = repo_root / "synthetic_finance.db"
    system_prompt_path = repo_root / "agent_system_prompt.txt"

    # 1️⃣  Ensure DB exists ------------------------------------------------------
    _ensure_database_exists(db_path)

    # 2️⃣  Reference answer ------------------------------------------------------
    expected_answer = _compute_expected_answer()

    # 3️⃣  Run agent -------------------------------------------------------------
    actual_answer = _run_agent(system_prompt_path, args.model_name, args.api_key, args.api_base)

    # 4️⃣  Compare ---------------------------------------------------------------
    result_int = 1 if expected_answer.lower() == actual_answer.lower() else 0
    result_str = str(result_int)

    if args.output:
        Path(args.output).write_text(result_str, encoding="utf-8")
    else:
        # If no output path supplied, fall back to stdout to keep CLI forgiving
        print(result_str)


if __name__ == "__main__":
    main()