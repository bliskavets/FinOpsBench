import argparse

from tools import (
    get_calendar_year_for_fiscal,
    get_snap_on_cumulative_return,
)


def compute_percent_change_2015_to_2016() -> str:
    """Compute Snap-on’s cumulative return percent change from fiscal-2015 to
    fiscal-2016 using only the exposed tool functions.
    Returns the value as a string with one decimal place followed by "%".
    """
    # Step 1: translate fiscal → calendar years via the dedicated tool.
    cal_year_2015 = get_calendar_year_for_fiscal(2015)
    cal_year_2016 = get_calendar_year_for_fiscal(2016)

    # Step 2: fetch the cumulative return numbers for those calendar years.
    value_2015 = get_snap_on_cumulative_return(cal_year_2015)
    value_2016 = get_snap_on_cumulative_return(cal_year_2016)

    # Step 3: compute the percent change.
    percent_change = (value_2016 - value_2015) / value_2015 * 100.0

    # Step 4: round to the precision used in the annual report.
    percent_change_rounded = round(percent_change + 1e-8, 1)

    return f"{percent_change_rounded}%"


# ---------------------------------------------------------------------------
# CLI entry-point so the script can be executed standalone.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan that solves the Snap-on percent-change task via the tools layer"
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_percent_change_2015_to_2016()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()