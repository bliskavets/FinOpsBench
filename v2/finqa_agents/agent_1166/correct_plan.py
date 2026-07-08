import argparse
from pathlib import Path

# Import the high-level finance tools that wrap all DB access.
from tools import (
    get_operating_cash_increase,
    get_working_capital_contribution,
)


def compute_percentage(numerator: float, denominator: float) -> float:
    """Return *numerator / denominator* expressed as a percentage.

    The caller is responsible for ensuring *denominator* is non-zero.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage computation is zero.")
    return (numerator / denominator) * 100.0


def main() -> str:
    """Follow the correct multi-hop plan to reach the answer.

    Plan steps (using only the exposed tools):
      1. Retrieve the *increase* in net operating cash between 2016 and 2017
         via `get_operating_cash_increase` (one hop).
      2. Retrieve the working-capital contribution for 2017 via
         `get_working_capital_contribution` (second hop).
      3. Compute the percentage of the 2016->2017 increase that is explained
         by working-capital changes.
    """
    # ------------------------------------------------------------------
    # Step 1 – derive the total increase in operating cash (2016 ➔ 2017)
    # ------------------------------------------------------------------
    increase_2016_to_2017 = get_operating_cash_increase(2016, 2017)

    # ------------------------------------------------------------------
    # Step 2 – fetch the working-capital contribution for FY-2017
    # ------------------------------------------------------------------
    wc_contribution_2017 = get_working_capital_contribution(2017)

    # ------------------------------------------------------------------
    # Step 3 – compute the percentage share
    # ------------------------------------------------------------------
    percent = compute_percentage(wc_contribution_2017, increase_2016_to_2017)

    # Round to two decimal places (per expected answer format)
    answer_str = f"{round(percent, 2):.2f}%"
    return answer_str


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Deterministic correct plan for the finance QA task.")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()

    result = main()

    # Persist the answer so the test harness can compare it to the agent's output.
    Path(args.output).write_text(result)
