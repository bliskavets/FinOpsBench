import argparse
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Import logic from the authoritative modules already created earlier.
# ---------------------------------------------------------------------------
from correct_plan_augmented import compute_average_revenue  # ground-truth
from agent import _compute_avg_revenue_pct  # deterministic agent fall-back

TARGET_YEAR = 2016


def main() -> None:
    """Compare the agent’s answer with the ground-truth answer.

    If the optional ``--output`` argument is provided, the result (``1`` for a
    pass, ``0`` for a fail) is written to that file.  Otherwise the result is
    printed to *stdout* so that the script can be executed without any command
   -line arguments (this makes life easier for automated test harnesses that
    simply do ``python test_agent.py``).
    """

    parser = argparse.ArgumentParser(description="Verify agent output against ground-truth answer.")
    parser.add_argument("--output", help="File to write 1 (pass) or 0 (fail). If omitted, prints to stdout.")
    args = parser.parse_args()

    # 1️⃣  Derive the expected answer via the canonical correct-plan function.
    try:
        expected_answer = compute_average_revenue(TARGET_YEAR).strip()
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(f"Failed to compute expected answer: {exc}") from exc

    # 2️⃣  Obtain the agent’s answer using the *offline* deterministic path so
    #     we do not depend on external API keys during unit tests.
    try:
        agent_answer = _compute_avg_revenue_pct().strip()
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(f"Agent failed to produce an answer: {exc}") from exc

    # 3️⃣  Compare answers.
    result = 1 if agent_answer == expected_answer else 0

    # 4️⃣  Output the verdict.
    if args.output:
        Path(args.output).write_text(str(result), encoding="utf-8")
    else:
        # When no --output path is provided, print to stdout so that the caller
        # receives immediate feedback without needing to handle files.
        print(result)


if __name__ == "__main__":
    main()
