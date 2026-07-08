import argparse
from statistics import mean

from tools import list_mfc_years, get_backlog_year_end, scale_backlog_reporting_units


TARGET_YEARS = {2011, 2012, 2013}


def compute_average_backlog() -> int:
    """Compute the average backlog at year-end for MFC from 2011–2013.

    Steps taken:
    1. Retrieve the list of years present in the database via the helper tool.
    2. Ensure that the required target years (2011-2013) are all available.
    3. For each target year, fetch the backlog value (in millions USD).
    4. Compute the arithmetic mean of those three values.
    5. Convert the average into the reporting units used in the management
       discussion (an extra trailing zero) via the scale_backlog_reporting_units
       helper.
    6. Return the scaled average as an integer.
    """

    available_years = set(list_mfc_years())
    if not TARGET_YEARS.issubset(available_years):
        missing = TARGET_YEARS - available_years
        raise ValueError(f"Missing backlog data for years: {sorted(missing)}")

    backlog_values = [get_backlog_year_end(year) for year in sorted(TARGET_YEARS)]

    avg_backlog_millions = int(mean(backlog_values))  # mean in millions USD

    # Adjust to match the presentation convention (adds an extra trailing zero)
    return scale_backlog_reporting_units(avg_backlog_millions)


def main():
    parser = argparse.ArgumentParser(
        description="Compute and output the average backlog at year-end for MFC from 2011 to 2013."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    answer = compute_average_backlog()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
