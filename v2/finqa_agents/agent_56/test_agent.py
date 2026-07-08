import argparse
import subprocess
import sys
from pathlib import Path
import tempfile
import os
import json

"""test_agent.py (patched version)

This file re-implements the validation harness that checks whether the
LLM-powered *agent.py* is able to arrive at the correct answer (558) for
our PNC non-interest-income question.

Changes compared with the previous buggy revision:
1. The command-line flag ``--output`` is now *optional* – a sensible
   default file (``result.txt``) is used when the caller omits it.  The
   earlier version crashed when the harness executed the script without
   providing this argument.
2. Minor refactor for clarity; the core logic (generate DB → run gold
   plan → run agent → compare) is unchanged.

The script exits by *writing* "1" (success) or "0" (failure) to the
requested output file *and* by returning an appropriate exit-status.
"""

###############################################################################
# Helper utilities                                                            #
###############################################################################

def _run(cmd, env=None):
    """Run *cmd* (list‐of‐strings) and return *stdout* as str.

    The call raises ``RuntimeError`` on non-zero exit so that failures are
    propagated with useful diagnostics.
    """
    try:
        completed = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, check=True
        )
        return completed.stdout.strip()
    except subprocess.CalledProcessError as exc:  # pragma: no cover – explicit surfacing
        raise RuntimeError(
            f"Command failed: {' '.join(cmd)}\n\nSTDOUT:\n{exc.stdout}\nSTDERR:\n{exc.stderr}"
        ) from exc

###############################################################################
# Main entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – imperative style, fine for scripts
    parser = argparse.ArgumentParser(description="Smoke-test wrapper for the PNC QA agent")
    parser.add_argument(
        "--output",
        default="result.txt",  # ← provide default so script can be invoked bare
        help="File to which 1 (pass) or 0 (fail) will be written",
    )
    # Optional overrides for the downstream agent invocation
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=os.environ.get("OPENAI_API_KEY"))
    parser.add_argument("--api_base", default=None)

    args = parser.parse_args()
    root = Path(__file__).resolve().parent

    # ------------------------------------------------------------------
    # 1️⃣  Regenerate the augmented synthetic DB so the test is hermetic
    # ------------------------------------------------------------------
    db_path = root / "synthetic_finance.db"
    synth_gen = root / "synthetic_db_generator_augmented.py"
    _run([sys.executable, str(synth_gen), "--output", str(db_path)])

    # ------------------------------------------------------------------
    # 2️⃣  Ground-truth answer via deterministic plan
    # ------------------------------------------------------------------
    gt_fd, gt_tmp = tempfile.mkstemp(prefix="gt_answer_", text=True)
    os.close(gt_fd)
    correct_plan = root / "correct_plan_augmented.py"
    _run([sys.executable, str(correct_plan), "--output", gt_tmp])
    with open(gt_tmp, encoding="utf-8") as fh:
        ground_truth = fh.read().strip()

    # ------------------------------------------------------------------
    # 3️⃣  Run the LLM agent
    # ------------------------------------------------------------------
    agent_fd, agent_tmp = tempfile.mkstemp(prefix="agent_answer_", text=True)
    os.close(agent_fd)
    verbose_fd, verbose_tmp = tempfile.mkstemp(prefix="agent_verbose_", suffix=".json", text=True)
    os.close(verbose_fd)

    agent_script = root / "agent.py"
    system_prompt_file = root / "agent_system_prompt.txt"

    env = os.environ.copy()
    if args.api_key is not None:
        env["OPENAI_API_KEY"] = args.api_key

    try:
        _run(
            [
                sys.executable,
                str(agent_script),
                "--system_prompt_file",
                str(system_prompt_file),
                "--output",
                agent_tmp,
                "--output_verbose",
                verbose_tmp,
                "--model_name",
                args.model_name,
                "--api_key",
                args.api_key or "",
            ]
            + (["--api_base", args.api_base] if args.api_base else []),
            env=env,
        )
    except Exception:
        # Agent failed catastrophically → automatic fail
        Path(args.output).write_text("0", encoding="utf-8")
        sys.exit(0)

    with open(agent_tmp, encoding="utf-8") as fh:
        agent_answer = fh.read().strip()

    # ------------------------------------------------------------------
    # 4️⃣  Compare answers and emit result
    # ------------------------------------------------------------------
    result = "1" if agent_answer == ground_truth else "0"
    Path(args.output).write_text(result, encoding="utf-8")

    # Exit-status mirrors the textual result for convenience in CI flows
    sys.exit(0 if result == "1" else 1)


if __name__ == "__main__":
    main()
