import argparse
import subprocess
import sys
import tempfile
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Import the ground-truth reference implementation
# ---------------------------------------------------------------------------
from correct_plan_augmented import compute_change_in_carrying_amount


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _parse_int(text: str):
    """Return the first signed integer embedded in *text* (or ``None``)."""
    match = re.search(r"[-+]?\d+", text)
    return int(match.group(0)) if match else None


# ---------------------------------------------------------------------------
# Main driver
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Run the agent and compare its answer with the ground-truth value."
    )
    parser.add_argument(
        "--output", required=True, help="Destination file. Will contain '1' (pass) or '0' (fail)."
    )

    # All other parameters are optional and default to sensible values so that a
    # minimal invocation such as
    #     python test_agent.py --output result.txt
    # works out of the box.
    parser.add_argument(
        "--system_prompt_file",
        default="agent_system_prompt.txt",
        help="Path to the system-prompt file fed to the LLM agent (default: agent_system_prompt.txt).",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="Chat-model identifier forwarded to agent.py (default: gpt-3.5-turbo-0613).",
    )
    parser.add_argument("--api_key", default=None, help="Provider API key (optional).")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional).")
    parser.add_argument(
        "--output_verbose",
        default=None,
        help="If supplied, agent's verbose trace will be written here. Otherwise a temporary file is used.",
    )
    args = parser.parse_args()

    # -------------------------------------------------------------------
    # 1. Compute the expected (ground-truth) answer using the authoritative plan
    # -------------------------------------------------------------------
    expected_answer = compute_change_in_carrying_amount()  # e.g. ‑2119 (int)

    # -------------------------------------------------------------------
    # 2. Execute the agent in a separate process so our environment remains clean
    # -------------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmpdir:
        final_out_path = Path(tmpdir) / "agent_final.txt"
        verbose_out_path = (
            Path(args.output_verbose) if args.output_verbose else Path(tmpdir) / "agent_verbose.json"
        )

        cmd = [
            sys.executable,
            "agent.py",
            "--system_prompt_file",
            args.system_prompt_file,
            "--output",
            str(final_out_path),
            "--output_verbose",
            str(verbose_out_path),
            "--model_name",
            args.model_name,
        ]
        # Pass through optional API parameters only if provided.
        if args.api_key is not None:
            cmd.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            cmd.extend(["--api_base", args.api_base])

        # Any execution failure bubbles up and results in a failed (0) outcome.
        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError:
            Path(args.output).write_text("0")
            return

        # ----------------------------------------------------------------
        # 3. Read the agent's answer and compare with expected
        # ----------------------------------------------------------------
        agent_raw = final_out_path.read_text().strip()
        agent_int = _parse_int(agent_raw)

        passed = agent_int == expected_answer

    # --------------------------------------------------------------------
    # 4. Persist binary result: "1" for success, "0" for failure
    # --------------------------------------------------------------------
    Path(args.output).write_text("1" if passed else "0")


if __name__ == "__main__":
    main()
