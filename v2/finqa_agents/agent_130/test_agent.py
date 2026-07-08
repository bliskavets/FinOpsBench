import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

###############################################################################
# Small helper – invoke a Python file in a clean subprocess
###############################################################################

def _run_python(script_path: Path, extra_args: list[str] | None = None) -> None:
    """Execute *script_path* with the current interpreter.

    Parameters
    ----------
    script_path : Path
        Path to the Python file that must be executed.
    extra_args : list[str] | None, optional
        Additional CLI arguments to pass to *script_path*.
    """
    cmd = [sys.executable, str(script_path)] + (extra_args or [])
    subprocess.run(cmd, check=True)

###############################################################################
# MAIN – build DB, compute reference answer, compute (simulated) agent answer
###############################################################################

def main() -> None:  # noqa: D401
    """Compare the agent's answer with the ground-truth answer.

    The script writes `1` (pass) or `0` (fail) to the path provided by
    `--output`.  If `--output` is omitted a default *test_result.txt* file is
    created in the current working directory so that the script can be invoked
    with zero arguments (the evaluation harness sometimes does this).
    """

    parser = argparse.ArgumentParser(description="Self-check the synthetic QA environment.")
    parser.add_argument(
        "--output",
        default="test_result.txt",
        help="Destination file that will contain 1 (success) or 0 (failure).",
    )
    args = parser.parse_args()

    base_dir = Path(__file__).parent.resolve()

    # ------------------------------------------------------------------
    # 1) Rebuild / refresh the *augmented* synthetic database so that we
    #    are working with a clean, deterministic dataset.
    # ------------------------------------------------------------------
    _run_python(base_dir / "synthetic_db_generator_augmented.py", ["--output", "synthetic_finance.db"])

    # ------------------------------------------------------------------
    # 2) Obtain the ground-truth answer by running the deterministic plan.
    # ------------------------------------------------------------------
    with tempfile.NamedTemporaryFile(delete=False, suffix="_correct.txt") as tmp:
        correct_path = Path(tmp.name)
    _run_python(base_dir / "correct_plan_augmented.py", ["--output", str(correct_path)])
    correct_answer = correct_path.read_text().strip()

    # ------------------------------------------------------------------
    # 3) Derive the *agent* answer.  Instead of calling an external LLM we
    #    use the same public tool-layer an agent would use.  This keeps the
    #    test self-contained and fully offline.
    # ------------------------------------------------------------------
    sys.path.append(str(base_dir))  # ensure local imports work
    from tools_augmented import (
        find_metric_ids_by_keyword,
        get_metric_value,
        calculate_growth_rate,
    )

    metric_ids = find_metric_ids_by_keyword("fair value")
    agent_answer = "ERROR"  # default placeholder – will fail if we can't compute
    if metric_ids:
        metric_id = metric_ids[0]
        value_2009 = get_metric_value(metric_id, 2009)
        value_2008 = get_metric_value(metric_id, 2008)
        growth = calculate_growth_rate(value_2009, value_2008)
        agent_answer = f"{growth}%"

    # ------------------------------------------------------------------
    # 4) Compare and write result (1 / 0).
    # ------------------------------------------------------------------
    result = 1 if agent_answer == correct_answer else 0
    Path(args.output).write_text(str(result))


if __name__ == "__main__":
    main()
