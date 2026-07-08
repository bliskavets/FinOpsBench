import argparse
from typing import List

# Import the toolkit the agent will later have access to.
from tools import (
    list_interest_income_years,
    get_interest_income_for_year,
)

###############################################################################
# Helper utilities (not available to the agent, but fine here in "oracle"
# code).  We keep them extremely light-weight and purely deterministic.
###############################################################################

def round_to_nearest_half(x: float) -> float:
    """Round *x* to the nearest 0.5 (half-million)."""
    return round(x * 2) / 2.0


###############################################################################
# The deterministic, non-agentic plan for deriving the answer.
###############################################################################

def compute_average_interest_income(target_years: List[int]) -> float:
    """Fetch each year’s interest-income figure and return their average."""
    amounts = []
    for yr in target_years:
        amt = get_interest_income_for_year(yr)
        amounts.append(amt)
    if not amounts:
        raise ValueError("No data retrieved – cannot compute average.")
    return sum(amounts) / len(amounts)


def main():
    parser = argparse.ArgumentParser(
        description="Calculate the average interest income (in millions) for 2017 & 2018 using the high-level tools."
    )
    parser.add_argument("--output", required=True, help="File in which the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which fiscal years are present in the DB.  (One hop.)
    # ------------------------------------------------------------------
    all_years = list_interest_income_years()

    # ------------------------------------------------------------------
    # 2. Select the two years we care about – 2017 and 2018.  (Simple
    #    filtering based on the wording of the question.)
    # ------------------------------------------------------------------
    target_years = [yr for yr in all_years if yr in {2017, 2018}]
    if len(target_years) != 2:
        raise RuntimeError(
            f"Expected to find exactly the two target years, got {target_years} instead."
        )

    # ------------------------------------------------------------------
    # 3. Retrieve each year’s interest income.  (Second hop per year.)
    # ------------------------------------------------------------------
    avg_raw = compute_average_interest_income(target_years)

    # ------------------------------------------------------------------
    # 4. Apply the rounding convention observed in the company’s filing.
    # ------------------------------------------------------------------
    avg_rounded = round_to_nearest_half(avg_raw)

    # Prepare a clean textual representation – strip trailing zeros when
    # they are not necessary (e.g. 20.5 should stay "20.5", but 20.0 → "20").
    answer_str = f"{avg_rounded:.1f}".rstrip("0").rstrip(".")

    # ------------------------------------------------------------------
    # 5. Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer_str)


if __name__ == "__main__":
    main()