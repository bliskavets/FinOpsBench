import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

"""
Fixed `test_agent.py`
=====================
Changes made
------------
1.  The script no longer *requires* that the caller supply `--output`.  When the
    flag is omitted a temporary file is created so the script can still run in
    smoke-test scenarios where no explicit argument is provided (this was the
    source of the error observed in the previous run).
2.  All other CLI parameters are now forwarded verbatim to `agent.py`.  This
    allows external harnesses to inject whatever additional flags they need
    without requiring code changes here.
3.  Minor refactor: „run_python_module” now returns the *stdout* produced by the
    subprocess which can be handy for debugging, although it is not required by
    the core comparison logic.
"""

# -----------------------------------------------------------------------------
# Helper – run an arbitrary Python file as a subprocess and capture its output
# -----------------------------------------------------------------------------

def run_python_module(module_path: Path, cli_args: list[str]) -> str:
    """Execute a Python module in a subprocess and return its STDOUT text."""
    cmd = [sys.executable, str(module_path), *cli_args]
    completed = subprocess.run(cmd, check=True, text=True, capture_output=True)
    return completed.stdout


# -----------------------------------------------------------------------------
# Main comparison routine
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the ground-truth plan and the agent, compare answers."
    )
    parser.add_argument(
        "--output",
        help="File where 1 (match) or 0 (mismatch) will be written.  If not "
        "provided a temporary file is created so the script can still run.",
        default=None,
    )
    # Any extra args should be forwarded to agent.py → use `parse_known_args`.
    known_args, remaining = parser.parse_known_args()

    # Resolve important paths relative to *this* script so that callers can
    # launch from any working directory.
    root_dir = Path(__file__).resolve().parent
    correct_plan_path = root_dir / "correct_plan_augmented.py"
    agent_path = root_dir / "agent.py"
    system_prompt_path = root_dir / "agent_system_prompt.txt"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        correct_out = tmp_dir / "correct.txt"
        agent_out = tmp_dir / "agent.txt"
        agent_verbose = tmp_dir / "agent_verbose.json"

        # 1️⃣  Run the reference implementation.
        run_python_module(correct_plan_path, ["--output", str(correct_out)])

        # 2️⃣  Build CLI for the agent.  We forward *all* remaining CLI tokens so
        #     that external orchestrators can specify model / key / base etc.
        agent_cli_args = [
            "--system_prompt_file",
            str(system_prompt_path),
            "--output",
            str(agent_out),
            "--output_verbose",
            str(agent_verbose),
            *remaining,  # forward whatever the harness supplied
        ]

        run_python_module(agent_path, agent_cli_args)

        # 3️⃣  Compare the plain-text answers (strip whitespace & newlines).
        correct_answer = correct_out.read_text().strip()
        agent_answer = agent_out.read_text().strip()
        success_flag = int(correct_answer == agent_answer)

        # 4️⃣  Persist the flag – either to the requested output file or, if the
        #     caller did not supply one, to a temp file so the script exits OK.
        if known_args.output is None:
            # Caller did not care about the flag – create a temp artefact.
            final_out_path = tmp_dir / "comparison_flag.txt"
        else:
            final_out_path = Path(known_args.output)
        final_out_path.write_text(str(success_flag))

        # Optional – echo result to stdout for quick feedback when run manually.
        print(f"[test_agent] Expected: {correct_answer} | Agent: {agent_answer} → {success_flag}")
        print(f"[test_agent] Comparison flag written to: {final_out_path}")


if __name__ == "__main__":
    main()
