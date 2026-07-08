import argparse
from pathlib import Path

# Import the high-level helper functions ("tools") that the eventual agent will
# have access to.  Our reference implementation must rely **only** on these
# helpers—no raw SQL or hard-coding of the final answer.
from tools import (
    list_dividend_years,
    get_dividend_for_year,
    compute_percentage_increase,
)


def solve() -> str:
    """Deterministically compute the % increase in dividend from 2015 ➜ 2016.

    The calculation is performed exclusively via the public tool API so that
    the reference solution mirrors what an agent is expected to do.
    """
    # 1) Inspect which fiscal years are present (not strictly necessary for the
    #    math, but demonstrates usage of an additional tool and validates the
    #    dataset).
    years = list_dividend_years()
    if 2015 not in years or 2016 not in years:
        raise ValueError("Required years 2015/2016 are missing from the DB.")

    # 2) Pull the raw dividend amounts for the two target years.
    div_2015 = get_dividend_for_year(2015)
    div_2016 = get_dividend_for_year(2016)

    # 3) Compute the percentage increase and format as an integer percentage.
    pct_increase = compute_percentage_increase(div_2015, div_2016)
    return f"{pct_increase}%"


def main():
    parser = argparse.ArgumentParser(description="Reference solution script")
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    answer = solve()

    # Persist the answer so that the grading harness can read it back.
    out_path = Path(args.output)
    out_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()