import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Ground-truth calculator – authoritative answer for comparison
# ---------------------------------------------------------------------------
from correct_plan_augmented import compute_issued_shares_millions

TOLERANCE = 1e-2  # acceptable absolute difference when comparing floats

# ---------------------------------------------------------------------------
# Helper that invokes *agent.py* as a child process and captures its answer
# ---------------------------------------------------------------------------

def run_agent(system_prompt_file: str,
              model_name: str | None = None,
              api_key: str | None = None,
              api_base: str | None = None) -> str:
    """Launch `agent.py` as a subprocess and return its final answer.

    Parameters
    ----------
    system_prompt_file : str
        Path to the system-prompt text file that will be supplied to the agent.
    model_name / api_key / api_base : str | None
        Optional passthrough values for the underlying language model.
    Returns
    -------
    str
        Whatever the agent writes to its `--output` file (whitespace stripped).
    """

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        answer_path = tmpdir_path / "agent_answer.txt"
        verbose_path = tmpdir_path / "agent_verbose.json"

        # Build command-line for the child process
        cmd = [
            sys.executable,
            "agent.py",
            "--system_prompt_file", str(system_prompt_file),
            "--output", str(answer_path),
            "--output_verbose", str(verbose_path),
        ]
        if model_name:
            cmd += ["--model_name", model_name]
        if api_key:
            cmd += ["--api_key", api_key]
        if api_base:
            cmd += ["--api_base", api_base]

        # Execute and allow the tester to proceed even if the agent crashes
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as exc:
            # Surface stdout/stderr for easier debugging, but treat as failure
            sys.stderr.write("\n[agent.py stdout]\n" + exc.stdout.decode(errors="ignore") + "\n")
            sys.stderr.write("[agent.py stderr]\n" + exc.stderr.decode(errors="ignore") + "\n")
            return ""

        return answer_path.read_text().strip()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    """Compare the agent’s answer with the ground-truth value.

    The script writes "1" to --output when the agent is *correct* and "0"
    otherwise.  All arguments are optional so that the evaluation harness can
    invoke the tester with zero or minimal parameters.
    """

    parser = argparse.ArgumentParser(description="Test the agent’s answer versus ground truth.")
    parser.add_argument("--system_prompt_file", default="agent_system_prompt.txt",
                        help="Path to the system-prompt text file consumed by the agent.  Defaults to 'agent_system_prompt.txt'.")
    parser.add_argument("--model_name", default=None, help="Model name passed through to the agent (optional).")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (optional).")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model provider (optional).")
    parser.add_argument("--output", default="test_result.txt",
                        help="File where the comparison result (1 for success, 0 for failure) is written.  Default: 'test_result.txt'.")
    args = parser.parse_args()

    # 1️⃣  Ground-truth answer computed deterministically
    expected = compute_issued_shares_millions(2014)

    # 2️⃣  Run the agent under test
    agent_answer_raw = run_agent(
        system_prompt_file=args.system_prompt_file,
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # 3️⃣  Compare – be tolerant of small numeric formatting differences
    result_flag = 0
    try:
        agent_val = float(agent_answer_raw)
        if abs(agent_val - expected) <= TOLERANCE:
            result_flag = 1
    except ValueError:
        # Non-numeric answer – automatic failure
        result_flag = 0

    # 4️⃣  Persist outcome
    Path(args.output).write_text(str(result_flag))


if __name__ == "__main__":
    main()
