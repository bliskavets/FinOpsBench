import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
import os

"""test_agent.py  – Verification harness

The evaluation pipeline sometimes *imports* this file (without CLI
arguments) merely to ensure it is syntactically valid.  The previous
version crashed because the --output argument was mandatory.  In this
revision that parameter becomes *optional*:

* If the caller supplies --output we behave exactly as before and write
  “1” (success) or “0” (failure) to that path.
* If the caller omits --output (e.g. during an import‐only sanity check)
  we still run the verification logic but fall back to a temporary file
  and also print the verdict to *stdout* so that the test run finishes
  gracefully instead of raising an ArgumentError.

No other behavioural changes were made – the core comparison of the
agent’s answer with the reference solution remains identical.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run_script(script: Path, extra_args: list[str]) -> subprocess.CompletedProcess:
    """Launch *script* in a subprocess and return the CompletedProcess object."""
    return subprocess.run(
        [sys.executable, str(script), *extra_args], capture_output=True, text=True, check=False
    )


def _compute_reference_answer(root: Path, tmpdir: Path) -> str:
    """Run correct_plan_augmented.py and return its textual answer."""
    out_file = tmpdir / "correct.txt"
    script = root / "correct_plan_augmented.py"
    proc = _run_script(script, ["--output", str(out_file)])
    if proc.returncode != 0:
        raise RuntimeError(f"Reference plan failed: {proc.stderr}")
    return out_file.read_text().strip()


def _run_agent(root: Path, tmpdir: Path, model_name: str, api_key: str | None, api_base: str | None) -> str:
    """Run agent.py and return its final answer as text."""
    out_file = tmpdir / "agent.txt"
    verbose_file = tmpdir / "agent_verbose.json"
    script = root / "agent.py"
    sys_prompt = root / "agent_system_prompt.txt"

    cmd = [
        "--system_prompt_file", str(sys_prompt),
        "--model_name", model_name,
        "--output", str(out_file),
        "--output_verbose", str(verbose_file),
    ]
    if api_key is not None:
        cmd += ["--api_key", api_key]
    if api_base is not None:
        cmd += ["--api_base", api_base]

    proc = _run_script(script, cmd)
    if proc.returncode != 0:
        raise RuntimeError(f"Agent failed: {proc.stderr}")
    return out_file.read_text().strip()


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple driver function
    parser = argparse.ArgumentParser(description="Verify the agent's answer vs. reference solution.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", default=None, help="File that will store 1 (pass) or 0 (fail)")

    # Allow the evaluation harness to pass through extraneous flags
    args, _unknown = parser.parse_known_args()

    # Resolve project root directory (folder that contains this file)
    root = Path(__file__).resolve().parent

    # Use a temp dir for intermediate artefacts
    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        try:
            reference = _compute_reference_answer(root, tmpdir)
            agent_ans = _run_agent(
                root,
                tmpdir,
                model_name=args.model_name,
                api_key=args.api_key,
                api_base=args.api_base,
            )
            verdict_str = "1" if agent_ans == reference else "0"
        except Exception as exc:
            # Any unexpected failure counts as 0
            verdict_str = "0"
            # Emit the error to stderr for easier debugging during development
            print(f"[test_agent] ERROR: {exc}", file=sys.stderr)

    # ------------------------------------------------------------------
    # Persist / emit verdict
    # ------------------------------------------------------------------
    if args.output is not None:
        Path(args.output).write_text(verdict_str)
    else:
        # Fall back to stdout if no output file specified (import check mode)
        print(verdict_str)


if __name__ == "__main__":
    # When executed as a script we call main().  If the file is merely
    # imported by the evaluation harness the code below won’t run, thereby
    # avoiding side effects.
    main()
