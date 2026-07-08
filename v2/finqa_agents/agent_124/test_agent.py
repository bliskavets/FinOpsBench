import argparse
import subprocess
import sys
import tempfile
from pathlib import Path


###############################################################################
# Helper utilities                                                            #
###############################################################################

def _run(cmd, cwd=None):
    """Run *cmd* (list) via ``subprocess`` and raise on non-zero exit code."""
    completed = subprocess.run(cmd, cwd=cwd, text=True)
    if completed.returncode != 0:
        raise RuntimeError(f"Sub-process failed: {' '.join(cmd)}")


def _float_from_file(p: Path) -> float:
    return float(p.read_text().strip())


###############################################################################
# Main comparison routine                                                     #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Run the agent and compare its answer with ground-truth.")
    parser.add_argument(
        "--output",
        default="result.txt",  # Provide a sensible default to avoid CLI errors
        help="Path where the result (1 for success / 0 for failure) will be stored",
    )
    # Passthrough parameters for the underlying agent (optional)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args, unknown = parser.parse_known_args()

    root = Path(__file__).resolve().parent

    # ------------------------------------------------------------------
    # 1️⃣  Ensure the *augmented* synthetic database exists
    # ------------------------------------------------------------------
    _run([sys.executable, str(root / "synthetic_db_generator_augmented.py")])

    # ------------------------------------------------------------------
    # 2️⃣  Compute the gold (reference) answer via the deterministic plan
    # ------------------------------------------------------------------
    gold_path = Path(tempfile.mkstemp(prefix="gold_", suffix=".txt")[1])
    _run([sys.executable, str(root / "correct_plan_augmented.py"), "--output", str(gold_path)])

    # ------------------------------------------------------------------
    # 3️⃣  Invoke the agent
    # ------------------------------------------------------------------
    agent_answer_path = Path(tempfile.mkstemp(prefix="agent_", suffix=".txt")[1])
    verbose_path = Path(tempfile.mkstemp(prefix="agent_verbose_", suffix=".json")[1])

    agent_cmd = [
        sys.executable,
        str(root / "agent.py"),
        "--system_prompt_file",
        str(root / "agent_system_prompt.txt"),
        "--output",
        str(agent_answer_path),
        "--output_verbose",
        str(verbose_path),
        "--model_name",
        args.model_name,
    ]
    if args.api_key:
        agent_cmd += ["--api_key", args.api_key]
    if args.api_base:
        agent_cmd += ["--api_base", args.api_base]

    try:
        _run(agent_cmd)
    except Exception:
        # Agent crashed – automatically incorrect
        Path(args.output).write_text("0")
        return

    # ------------------------------------------------------------------
    # 4️⃣  Compare numeric answers with small tolerance
    # ------------------------------------------------------------------
    try:
        gold_val = _float_from_file(gold_path)
        agent_val = _float_from_file(agent_answer_path)
        correct = abs(gold_val - agent_val) < 1e-3
    except Exception:
        correct = False

    Path(args.output).write_text("1" if correct else "0")


if __name__ == "__main__":
    main()