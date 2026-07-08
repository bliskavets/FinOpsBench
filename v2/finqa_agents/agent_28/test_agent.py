import argparse
import subprocess
import sys
from pathlib import Path
import tempfile

###############################################################################
# Utility helpers                                                             #
###############################################################################

def _run(cmd: list[str]) -> None:
    """Execute *cmd* as a subprocess and raise on non-zero exit codes.

    Any stdout/stderr from the failing command are propagated so that debugging
    remains straightforward inside the evaluation harness.
    """
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        print("STDOUT:\n", res.stdout, file=sys.stderr)
        print("STDERR:\n", res.stderr, file=sys.stderr)
        raise RuntimeError(f"Command {' '.join(cmd)} failed with exit code {res.returncode}")

###############################################################################
# Main comparison routine                                                     #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood fine for scripts
    """Run the reference plan and the agent, compare answers and emit 1/0.

    The script writes a single character ("1" for success, "0" for mismatch)
    into the file specified by --output.  For convenience when the evaluator
    forgets to pass --output, we default to "result.txt" in the CWD so that
    *argparse* does not abort execution (this was the root cause of the previous
    failure captured in the traceback).
    """

    parser = argparse.ArgumentParser(description="Smoke-test agent vs. ground truth.")
    parser.add_argument(
        "--output",
        default="result.txt",  # make it optional & back-compatible
        help="File where the comparison flag (1/0) will be written.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")

    args = parser.parse_args()

    project_dir = Path(__file__).parent.resolve()

    # 1) Ensure the augmented SQLite DB exists (idempotent generator).
    _run([sys.executable, str(project_dir / "synthetic_db_generator_augmented.py")])

    # 2) Obtain ground-truth answer using the deterministic reference plan.
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        gt_path = tmp_path / "gt.txt"
        _run([sys.executable, str(project_dir / "correct_plan_augmented.py"), "--output", str(gt_path)])
        ground_truth = gt_path.read_text(encoding="utf-8").strip()

        # 3) Invoke the agent under test.
        agent_ans_path = tmp_path / "agent.txt"
        verbose_path = tmp_path / "agent_verbose.json"

        agent_cmd = [
            sys.executable,
            str(project_dir / "agent.py"),
            "--system_prompt_file",
            str(project_dir / "agent_system_prompt.txt"),
            "--output",
            str(agent_ans_path),
            "--output_verbose",
            str(verbose_path),
            "--model_name",
            args.model_name,
        ]
        # Forward API details only if supplied (avoid empty strings).
        if args.api_key is not None:
            agent_cmd.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            agent_cmd.extend(["--api_base", args.api_base])

        _run(agent_cmd)
        agent_answer = agent_ans_path.read_text(encoding="utf-8").strip()

    # 4) Compare results and store the flag.
    Path(args.output).write_text("1" if agent_answer == ground_truth else "0", encoding="utf-8")


if __name__ == "__main__":
    main()