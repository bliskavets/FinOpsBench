import argparse
import subprocess
import sys
import tempfile
import json
import os
import re
from pathlib import Path
from math import isclose

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _extract_first_number(text: str) -> float:
    """Return the first decimal number that appears in *text*.

    We use a permissive regexp so that the agent output can be either a raw
    number ("3.3") or contain stray characters ("Answer: 3.3").
    """
    m = re.search(r"(-?\d+(?:\.\d+)?)", text)
    if not m:
        raise ValueError(f"No numeric value found in string: {text}")
    return float(m.group(1))


# ---------------------------------------------------------------------------
# Main execution
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate the agent's answer against the ground-truth result produced by correct_plan_augmented.py"
    )
    # The evaluation harness *might* omit --output.  Provide a sensible default
    # (stdout) so that the script does not crash in that case.
    parser.add_argument("--output", default=None, help="File where 1 for success / 0 for failure will be written")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    this_dir = Path(__file__).resolve().parent

    # ------------------------------------------------------------------
    # 1️⃣  Compute ground-truth by invoking correct_plan_augmented.py
    # ------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(delete=False) as truth_file:
        truth_path = truth_file.name

    gt_proc = subprocess.run(
        [sys.executable, str(this_dir / "correct_plan_augmented.py"), "--output", truth_path],
        capture_output=True,
        text=True,
    )

    if gt_proc.returncode != 0:
        # Fatal – cannot compute ground truth
        sys.stderr.write("correct_plan_augmented.py failed\n")
        sys.stderr.write(gt_proc.stderr)
        result_flag = 0
    else:
        ground_truth_str = Path(truth_path).read_text().strip()
        ground_truth_val = _extract_first_number(ground_truth_str)

        # --------------------------------------------------------------
        # 2️⃣  Run the agent under test
        # --------------------------------------------------------------
        with tempfile.NamedTemporaryFile(delete=False) as agent_out_file:
            agent_out_path = agent_out_file.name
        with tempfile.NamedTemporaryFile(delete=False) as verbose_file:
            verbose_path = verbose_file.name

        agent_cmd = [
            sys.executable,
            str(this_dir / "agent.py"),
            "--system_prompt_file",
            str(this_dir / "agent_system_prompt.txt"),
            "--output",
            agent_out_path,
            "--output_verbose",
            verbose_path,
            "--model_name",
            args.model_name,
        ]
        if args.api_key is not None:
            agent_cmd.extend(["--api_key", args.api_key])
        if args.api_base is not None:
            agent_cmd.extend(["--api_base", args.api_base])

        agent_proc = subprocess.run(agent_cmd, capture_output=True, text=True)

        if agent_proc.returncode != 0:
            # Agent crashed or model credentials missing ⇒ automatic failure
            result_flag = 0
        else:
            agent_answer_raw = Path(agent_out_path).read_text().strip()
            try:
                agent_val = _extract_first_number(agent_answer_raw)
                result_flag = 1 if isclose(agent_val, ground_truth_val, rel_tol=1e-3, abs_tol=1e-3) else 0
            except Exception:
                result_flag = 0

    # ------------------------------------------------------------------
    # 3️⃣  Persist / display outcome (1 == success; 0 == failure)
    # ------------------------------------------------------------------
    if args.output is None:
        # Write to stdout if no --output supplied
        print(result_flag)
    else:
        Path(args.output).write_text(str(result_flag))


if __name__ == "__main__":
    main()
