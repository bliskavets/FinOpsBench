import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

###############################################################################
# Helper utilities
###############################################################################

def _numeric_from_percentage(txt: str):
    """Convert strings like '56.25%' to floats (56.25)."""
    txt = txt.strip()
    if txt.endswith("%"):
        txt = txt[:-1]
    return float(txt)


def _run_python(script_path: Path, extra_args: list):
    """Synchronous helper to run another python script with *extra_args*."""
    cmd = [sys.executable, str(script_path)] + extra_args
    subprocess.run(cmd, check=True)

###############################################################################
# Main test harness
###############################################################################

def main():  # noqa: D401 – imperative mood is fine
    parser = argparse.ArgumentParser(
        description="Compare the agent's answer against the ground-truth produced by correct_plan_augmented.py."
    )
    # NOTE: --output is **optional** now – if not supplied we simply print to stdout.
    parser.add_argument("--output", help="File where 1 (pass) / 0 (fail) will be written", default=None)
    parser.add_argument(
        "--system_prompt_file",
        default="./agent_system_prompt.txt",
        help="System prompt file provided to the agent",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key (optional)")
    parser.add_argument("--api_base", default=None, help="Alternate base URL (optional)")
    args = parser.parse_args()

    here = Path(__file__).resolve().parent

    # ------------------------------------------------------------------
    # Step 1️⃣  Obtain ground-truth answer programmatically
    # ------------------------------------------------------------------
    correct_plan_script = here / "correct_plan_augmented.py"
    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tf:
        gt_path = Path(tf.name)
    _run_python(correct_plan_script, ["--output", str(gt_path)])
    ground_truth_raw = gt_path.read_text().strip()

    # ------------------------------------------------------------------
    # Step 2️⃣  Invoke the *agent*
    # ------------------------------------------------------------------
    agent_script = here / "agent.py"
    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tf_ans, tempfile.NamedTemporaryFile(
        delete=False, suffix=".json"
    ) as tf_verbose:
        agent_out_path = Path(tf_ans.name)
        agent_verbose_path = Path(tf_verbose.name)

    try:
        _run_python(
            agent_script,
            [
                "--system_prompt_file",
                args.system_prompt_file,
                "--output",
                str(agent_out_path),
                "--output_verbose",
                str(agent_verbose_path),
                "--model_name",
                args.model_name,
                *(["--api_key", args.api_key] if args.api_key is not None else []),
                *(["--api_base", args.api_base] if args.api_base is not None else []),
            ],
        )
    except subprocess.CalledProcessError:
        # Agent crashed – automatically wrong.
        result_flag = "0"
    else:
        agent_raw = agent_out_path.read_text().strip()
        try:
            gt_val = _numeric_from_percentage(ground_truth_raw)
            agent_val = _numeric_from_percentage(agent_raw)
            result_flag = "1" if abs(gt_val - agent_val) < 1e-6 else "0"
        except Exception:
            result_flag = "0"

    # ------------------------------------------------------------------
    # Step 3️⃣  Persist / print the result
    # ------------------------------------------------------------------
    if args.output:
        Path(args.output).write_text(result_flag)
    else:
        print(result_flag)


if __name__ == "__main__":
    main()