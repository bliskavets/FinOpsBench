import argparse

from tools_augmented import (
    get_company_id_by_name,
    get_calendar_year_for_fiscal,
    get_company_cumulative_return,
)


def compute_snap_on_percent_change_2015_to_2016() -> str:
    """Return the percent change in Snap-on Incorporated’s cumulative
    shareholder return from fiscal-year 2015 to fiscal-year 2016.

    The function follows precisely the multi-hop path an external agent has to
    take when only the *augmented* tool layer is available.
    """
    # 1. Resolve the internal company identifier from the human name.
    company_id = get_company_id_by_name("Snap-on Incorporated")

    # 2. Translate fiscal years → calendar years according to the mapping
    #    encoded in the database.
    cal_year_2015 = get_calendar_year_for_fiscal(2015)
    cal_year_2016 = get_calendar_year_for_fiscal(2016)

    # 3. Fetch cumulative-return figures for the resolved (company, year).
    return_2015 = get_company_cumulative_return(company_id, cal_year_2015)
    return_2016 = get_company_cumulative_return(company_id, cal_year_2016)

    # 4. Compute percent change and round to one decimal place, mirroring the
    #    format used in the annual report.
    percent_change = (return_2016 - return_2015) / return_2015 * 100.0
    percent_change_rounded = round(percent_change + 1e-8, 1)  # tiny ε guards FP

    return f"{percent_change_rounded}%"


# ---------------------------------------------------------------------------
# CLI entry-point so the script can be executed standalone
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) for Snap-on percent-change task",
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written"
    )
    args = parser.parse_args()

    answer = compute_snap_on_percent_change_2015_to_2016()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()