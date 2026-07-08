import argparse
from pathlib import Path

# Import the abstractions that an LLM agent will also have access to
from tools_augmented import (
    get_all_quarterly_report_dates,
    get_cumulative_return,
)


def choose_latest_date(dates):
    """Return the chronologically last ISO-formatted date from *dates*."""
    if not dates:
        raise ValueError("Empty date sequence – cannot determine the latest quarter-end date.")
    # ISO 8601 full dates are lexicographically ordered ⇒ max() gives the latest
    return max(dates)


def main():
    parser = argparse.ArgumentParser(description="Execute the deterministic correct plan (augmented version).")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – obtain *all* quarter-end dates that exist in the database.
    # We do not restrict by company on purpose: this forces the reasoning
    # to pick the correct latest date from a potentially unordered list.
    # ------------------------------------------------------------------
    all_report_dates = get_all_quarterly_report_dates()
    latest_date = choose_latest_date(all_report_dates)

    # ------------------------------------------------------------------
    # STEP 2 – fetch cumulative total returns for the two protagonists on
    # that latest reporting date.
    # ------------------------------------------------------------------
    abiomed_return = get_cumulative_return("abiomed inc", latest_date)
    nasdaq_return = get_cumulative_return("nasdaq composite index", latest_date)

    if abiomed_return is None or nasdaq_return is None:
        raise RuntimeError("Missing cumulative return data for the latest date; DB inconsistent.")

    # ------------------------------------------------------------------
    # STEP 3 – compare and formulate the answer.
    # "Outperform" ⇒ strictly greater cumulative total return.
    # ------------------------------------------------------------------
    answer = "yes" if abiomed_return > nasdaq_return else "no"

    # ------------------------------------------------------------------
    # STEP 4 – persist the answer to the requested output path.
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
