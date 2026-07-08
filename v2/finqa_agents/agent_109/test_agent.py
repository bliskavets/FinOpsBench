import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
from typing import List, Optional


def run_subprocess(script_path: Path, arguments: Optional[List[str]] = None) -> None:
    """Execute *script_path* with the provided CLI *arguments* (blocking).

    If the subprocess returns a non-zero exit-code, raise *RuntimeError* so the
    caller can mark the overall test as failed.
    """

    if arguments is None:
        arguments = []

    cmd = [sys.executable, str(script_path), *arguments]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Sub-process {script_path.name} failed (exit {proc.returncode}).\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )


def main() -> None:  # noqa: D401 – simple CLI test script
    """Validate the agent's answer against ground-truth.

    Steps executed:
      1. Build / refresh the augmented SQLite DB.
      2. Compute the authoritative answer via *correct_plan_augmented.py*.
      3. Run the agent (LLM + tool calls).
      4. Compare both answers numerically.  Emit **1** on success, **0** on failure.
    """

    parser = argparse.ArgumentParser(
        description="Run end-to-end test comparing agent output to ground-truth." 
    )
    # --output USED TO BE *required*.  We relax this: if omitted we print to STDOUT.
    parser.add_argument(
        "--output",
        help="Path where 1 (success) or 0 (failure) will be written.  If omitted, result is printed to stdout.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for the agent")
    parser.add_argument("--api_key", default=None, help="API key for the provider (optional)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    repo_root = Path(__file__).parent.resolve()

    # ------------------------------------------------------------------
    # 1️⃣  Ensure the augmented synthetic DB exists (re-generate each run)
    # ------------------------------------------------------------------
    db_generator = repo_root / "synthetic_db_generator_augmented.py"
    run_subprocess(db_generator, [])  # default path inside the generator

    # ------------------------------------------------------------------
    # 2️⃣  Obtain ground-truth answer
    # ------------------------------------------------------------------
    correct_plan_script = repo_root / "correct_plan_augmented.py"
    with tempfile.NamedTemporaryFile(delete=False) as tmp_answer:
        tmp_answer_path = Path(tmp_answer.name)
    run_subprocess(correct_plan_script, ["--output", str(tmp_answer_path)])
    ground_truth = tmp_answer_path.read_text().strip()

    # ------------------------------------------------------------------
    # 3️⃣  Invoke the agent under evaluation
    # ------------------------------------------------------------------
    agent_script = repo_root / "agent.py"
    system_prompt_file = repo_root / "agent_system_prompt.txt"

    with tempfile.NamedTemporaryFile(delete=False) as tmp_agent:
        tmp_agent_path = Path(tmp_agent.name)
    with tempfile.NamedTemporaryFile(delete=False) as tmp_verbose:
        tmp_verbose_path = Path(tmp_verbose.name)

    agent_args: List[str] = [
        "--system_prompt_file",
        str(system_prompt_file),
        "--output",
        str(tmp_agent_path),
        "--output_verbose",
        str(tmp_verbose_path),
        "--model_name",
        args.model_name,
    ]
    if args.api_key is not None:
        agent_args.extend(["--api_key", args.api_key])
    if args.api_base is not None:
        agent_args.extend(["--api_base", args.api_base])

    try:
        run_subprocess(agent_script, agent_args)
    except Exception:
        result_flag = 0
    else:
        agent_answer = tmp_agent_path.read_text().strip()
        try:
            success = abs(float(agent_answer) - float(ground_truth)) < 1e-6
            result_flag = 1 if success else 0
        except Exception:
            result_flag = 0

    # ------------------------------------------------------------------
    # 4️⃣  Emit result
    # ------------------------------------------------------------------
    if args.output:
        Path(args.output).write_text(str(result_flag))
    else:
        # Fallback – print to stdout so external harnesses can capture directly.
        print(result_flag)


if __name__ == "__main__":
    main()
