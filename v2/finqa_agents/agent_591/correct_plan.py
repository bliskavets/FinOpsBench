import argparse
from tools import (
    get_projects_acquired_in_year,
    get_project_gross_mw,
)


def compute_ballylumford_share(year: int = 2010) -> str:
    """Compute percentage share (rounded) of Ballylumford MW among projects acquired in given year."""
    # 1. Retrieve list of projects for the specified year.
    projects = get_projects_acquired_in_year(year)
    if not projects:
        raise ValueError(f"No projects found for the year {year} in the database.")

    # 2. Calculate total MW of all those projects.
    total_mw = 0
    for proj in projects:
        total_mw += get_project_gross_mw(proj)

    if total_mw == 0:
        raise ValueError("Total MW calculated as zero, cannot compute percentage.")

    # 3. Get Ballylumford MW (case-insensitive lookup).
    ballylumford_mw = get_project_gross_mw("ballylumford")

    # 4. Compute share and format as a percentage string.
    percentage = round(ballylumford_mw / total_mw * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer to.")
    args = parser.parse_args()

    answer = compute_ballylumford_share()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()