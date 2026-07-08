import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

# Ground-truth answer (deterministic, computed via reference implementation)
from correct_plan_augmented import compute_percentage

###############################################################################
# Helper – spawn agent.py in a subprocess                                      
###############################################################################

def _run_agent(system_prompt_path: Path, model_name: str | None, api_key: str | None, api_base: str | None) -> str:
    """Run agent.py and return its **textual** answer.

    The helper creates two temporary files – one for the concise answer and one
    for the verbose JSON trace – so we do not pollute the repo.
    """
    cmd = [
        sys.executable,
        str(Path(__file__).parent / "agent.py"),
        "--system_prompt_file",
        str(system_prompt_path),
        "--output",
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        answer_file = Path(tmpdir) / "answer.txt"
        verbose_file = Path(tmpdir) / "trace.json"

        cmd.append(str(answer_file))
        cmd.extend(["--output_verbose", str(verbose_file)])

        if model_name:
            cmd.extend(["--model_name", model_name])
        if api_key:
            cmd.extend(["--api_key", api_key])
        if api_base:
            cmd.extend(["--api_base", api_base])

        completed = subprocess.run(cmd, capture_output=True, text=True)
        if completed.returncode != 0:
            raise RuntimeError(
                f"agent.py exited with code {completed.returncode}: {completed.stderr.strip()}"
            )

        return answer_file.read_text().strip()

###############################################################################
# CLI                                                                         
###############################################################################

def main() -> None:  # noqa: D401 – imperative CLI
    parser = argparse.ArgumentParser(
        description="Compare agent answer with ground-truth percentage.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path where 1 (success) or 0 (failure) will be written",
    )
    # Optional knobs passed through to the underlying agent
    parser.add_argument("--model_name", default=None)
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    # Make the *system prompt* optional – default to the canonical file that
    # ships with the repo so that the evaluation harness does not need to pass
    # it explicitly.
    parser.add_argument(
        "--system_prompt_file",
        default=str(Path(__file__).parent / "agent_system_prompt.txt"),
        help="Path to system-prompt text (default: agent_system_prompt.txt)",
    )
    args = parser.parse_args()

    expected = compute_percentage().strip()

    try:
        actual = _run_agent(
            system_prompt_path=Path(args.system_prompt_file),
            model_name=args.model_name,
            api_key=args.api_key,
            api_base=args.api_base,
        )
    except Exception:
        result = 0
    else:
        result = 1 if actual == expected else 0

    Path(args.output).write_text(str(result))


if __name__ == "__main__":
    main()
