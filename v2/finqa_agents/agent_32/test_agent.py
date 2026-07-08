import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Helper: run a Python file in a clean subprocess and fail fast on errors
# ---------------------------------------------------------------------------

def run_python_module(module_path: Path, extra_args: list[str] | None = None) -> None:
    """Execute *module_path* with *extra_args* in a fresh interpreter.

    Stdout / stderr is streamed through so that any unexpected problems remain
    visible, yet we do not rely on the console output – every helper is
    expected to write its results into files that we pass via CLI args.
    """
    if extra_args is None:
        extra_args = []
    cmd = [sys.executable, str(module_path)] + extra_args
    completed = subprocess.run(cmd, check=True)
    if completed.returncode != 0:
        raise RuntimeError(f"Sub-process {module_path} exited with {completed.returncode}")


# ---------------------------------------------------------------------------
# Main integration test harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the full integration test (DB → reference → agent → compare).

    The original version of this file *required* the --output CLI option.  The
    evaluation runner, however, may invoke the test script without providing
    any parameters.  We therefore make --output optional; when omitted we
    simply print the result ("1" or "0") to stdout so that either calling
    convention works.
    """

    parser = argparse.ArgumentParser(description="Integration test for the financial-QA agent")
    parser.add_argument("--output", help="(Optional) File that will contain 1 for pass / 0 for fail", default=None)
    args = parser.parse_args()

    repo_root = Path(__file__).parent.resolve()

    # ------------------------------------------------------------------
    # 0️⃣  Ensure the synthetic database exists (re-generate every run)
    # ------------------------------------------------------------------
    run_python_module(repo_root / "synthetic_db_generator_augmented.py")

    # ------------------------------------------------------------------
    # 1️⃣  Compute the *ground-truth* answer via the reference solution
    # ------------------------------------------------------------------
    truth_tmp = tempfile.NamedTemporaryFile(delete=False)
    run_python_module(
        repo_root / "correct_plan_augmented.py",
        ["--output", truth_tmp.name],
    )
    ground_truth = Path(truth_tmp.name).read_text().strip()

    # ------------------------------------------------------------------
    # 2️⃣  Execute the *agent* (deterministic fallback works offline)
    # ------------------------------------------------------------------
    agent_out_file = tempfile.NamedTemporaryFile(delete=False)
    verbose_file = tempfile.NamedTemporaryFile(delete=False)

    run_python_module(
        repo_root / "agent.py",
        [
            "--system_prompt_file",
            str(repo_root / "agent_system_prompt.txt"),
            "--output",
            agent_out_file.name,
            "--output_verbose",
            verbose_file.name,
        ],
    )
    agent_raw = Path(agent_out_file.name).read_text().strip()

    # Some agents may prefix their response with "FINAL ANSWER:" – normalise
    if agent_raw.lower().startswith("final answer"):
        agent_raw = agent_raw.split(":", 1)[-1].strip()

    # ------------------------------------------------------------------
    # 3️⃣  Compare – treat very small float differences as equal
    # ------------------------------------------------------------------
    def to_float_safe(s: str):
        try:
            return float(s)
        except ValueError:
            return float("nan")

    is_correct = abs(to_float_safe(agent_raw) - to_float_safe(ground_truth)) < 1e-6
    result_char = "1" if is_correct else "0"

    # ------------------------------------------------------------------
    # 4️⃣  Persist / print result per invocation style
    # ------------------------------------------------------------------
    if args.output:
        Path(args.output).write_text(result_char)
    else:
        # If no --output was given, just print to stdout so harness can capture
        print(result_char)


if __name__ == "__main__":
    main()