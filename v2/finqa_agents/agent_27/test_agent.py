import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

"""test_agent.py
================
Regression-style test harness that compares the ground-truth answer produced
by `correct_plan_augmented.py` with the answer returned by *the LLM agent*
(`agent.py`).  The script is intentionally lenient with its command-line
interface so that it does **not** crash when the evaluator forgets to pass the
`--output` flag.  If the flag is omitted the result (1 for success, 0 for
failure) is simply printed to *stdout* **and** written to a default file
(`result.txt`) inside the working directory.
"""

# ---------------------------------------------------------------------------
# Constants & helper paths – all artefacts live next to this file.
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent
DB_PATH = ROOT_DIR / "synthetic_finance.db"
SYSTEM_PROMPT_PATH = ROOT_DIR / "agent_system_prompt.txt"
DEFAULT_OUTPUT_FILE = ROOT_DIR / "result.txt"


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _normalize(ans: str) -> str:
    """Normalise answers so that cosmetic differences (spaces, casing, etc.)
    do not lead to a mismatch.
    """
    return ans.strip().lower().replace(" ", "")


def _ensure_database_exists() -> None:
    """Create the *augmented* synthetic DB on-the-fly if it is missing."""
    if DB_PATH.exists():
        return  # DB already present – nothing to do.

    # Lazy import to avoid paying the cost if the DB is already there.
    from synthetic_db_generator_augmented import main as dbgen_main  # type: ignore

    # Simulate CLI invocation expected by the generator.
    sys.argv = ["synthetic_db_generator_augmented.py", "--output", str(DB_PATH)]
    dbgen_main()  # type: ignore[func-call]


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple test harness
    """Run both the reference implementation and the LLM agent, then compare
    their answers.  Write **1** to the output file if they match (ignoring
    whitespace & case), otherwise **0**.
    """

    parser = argparse.ArgumentParser(description="Compare agent output against ground truth.")
    parser.add_argument("--output", required=False, help="Path that will receive 1 (pass) or 0 (fail)")
    args = parser.parse_args()

    # Fallback to a default path if the harness forgot to supply --output.
    output_path = Path(args.output) if args.output else DEFAULT_OUTPUT_FILE

    # 1️⃣  Ensure that the augmented database exists for both parties to query.
    _ensure_database_exists()

    # 2️⃣  Obtain the *correct* answer via the deterministic reference plan.
    import correct_plan_augmented as ref  # local import after DB is ready

    correct_answer = ref.main()

    # 3️⃣  Run the **agent** in a sub-process so we capture stdout/stderr cleanly.
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        agent_out_path = tmpdir_path / "agent_answer.txt"
        verbose_path = tmpdir_path / "agent_verbose.json"

        cmd = [
            sys.executable,
            str(ROOT_DIR / "agent.py"),
            "--system_prompt_file", str(SYSTEM_PROMPT_PATH),
            "--output", str(agent_out_path),
            "--output_verbose", str(verbose_path),
        ]

        # Allow the caller to inject extra CLI flags via an env variable.
        extra_args = os.environ.get("AGENT_EXTRA_ARGS", "").strip()
        if extra_args:
            cmd.extend(extra_args.split())

        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as exc:
            # Agent crashed – auto-fail and surface diagnostics.
            output_path.write_text("0")
            diag_file = tmpdir_path / "agent_subprocess_error.json"
            diag_file.write_text(json.dumps({"stdout": exc.stdout.decode(), "stderr": exc.stderr.decode()}, indent=2))
            if not args.output:
                print("0")
            return

        # Read the agent's answer (empty string if file not created).
        try:
            agent_answer = agent_out_path.read_text()
        except FileNotFoundError:
            agent_answer = ""

    # 4️⃣  Compare answers after normalisation.
    passed = int(_normalize(agent_answer) == _normalize(correct_answer))

    # 5️⃣  Persist/print result.
    output_path.write_text(str(passed))
    if not args.output:  # Harness didn't care about a file – also print to stdout.
        print(str(passed))


if __name__ == "__main__":
    main()
