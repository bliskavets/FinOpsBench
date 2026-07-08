import argparse
import subprocess
import sys
from pathlib import Path
import tempfile

# Local truth-generating function
from correct_plan_augmented import decide_answer

#######################################################################
# Helper to launch the agent as a subprocess and capture its answer.  #
#######################################################################

def run_agent(system_prompt_file: str, model_name: str | None, api_key: str | None, api_base: str | None) -> str:
    """Execute *agent.py* and return the textual answer it produces.

    The agent is run in a temporary directory so that its output files do not
    pollute the working tree.  Only the final answer (stripped of whitespace)
    is returned to the caller.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_dir_path = Path(tmp_dir)
        answer_path = tmp_dir_path / "agent_answer.txt"
        verbose_path = tmp_dir_path / "agent_verbose.json"

        cmd: list[str] = [
            sys.executable,
            Path(__file__).with_name("agent.py"),
            "--system_prompt_file",
            system_prompt_file,
            "--output",
            str(answer_path),
            "--output_verbose",
            str(verbose_path),
        ]

        # Forward optional runtime parameters only when they are provided.
        if model_name:
            cmd.extend(["--model_name", model_name])
        if api_key:
            cmd.extend(["--api_key", api_key])
        if api_base:
            cmd.extend(["--api_base", api_base])

        subprocess.run(cmd, check=True)
        return answer_path.read_text(encoding="utf-8").strip()


########################################
# CLI – used by the automated evaluator #
########################################

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Test the LLM-driven agent by comparing its answer against the "
            "ground-truth answer derived from *correct_plan_augmented.py*."
        )
    )

    parser.add_argument(
        "--output",
        required=True,
        help="Path where the comparison result (1 for correct, 0 for incorrect) will be written.",
    )
    # The following parameters are optional so that the harness can omit them.
    parser.add_argument(
        "--system_prompt_file",
        default="agent_system_prompt.txt",
        help="Path to the system-prompt file consumed by the agent (default: agent_system_prompt.txt).",
    )
    parser.add_argument("--model_name", default=None, help="Chat-model name to forward to the agent (optional).")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (optional).")
    parser.add_argument("--api_base", default=None, help="Base URL for the LLM endpoint (optional).")
    args = parser.parse_args()

    # 1️⃣  Compute the reference answer deterministically.
    correct_answer = decide_answer().strip().lower()

    # 2️⃣  Invoke the tool-using agent to obtain its prediction.
    try:
        agent_answer = run_agent(
            system_prompt_file=args.system_prompt_file,
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        ).lower()
    except Exception as exc:  # noqa: BLE001 – broad except acceptable for test harness
        # Any crash is treated as an incorrect answer.
        print(f"Agent execution failed: {exc}", file=sys.stderr)
        agent_answer = "__error__"

    # 3️⃣  Compare and serialise result.
    comparison_result = 1 if agent_answer == correct_answer else 0
    Path(args.output).write_text(str(comparison_result), encoding="utf-8")


if __name__ == "__main__":
    main()