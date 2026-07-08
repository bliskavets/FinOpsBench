import argparse

from tools_augmented import (
    get_projects_acquired_or_commenced,
    get_total_capacity,
    get_project_capacity,
)


def compute_ballylumford_share(year: int = 2010) -> str:
    """Return Ballylumford MW share (rounded %) among projects acquired/commenced in *year*."""
    # 1. Gather relevant projects (those either acquired or commenced operations that year)
    projects = get_projects_acquired_or_commenced(year)
    if not projects:
        raise ValueError(f"No acquired/commenced projects found for year {year}.")

    # 2. Total capacity (MW) for this cohort
    total_capacity = get_total_capacity(projects, record_year=year)
    if total_capacity == 0:
        raise ValueError("Total capacity is zero; cannot compute percentage.")

    # 3. Capacity of Ballylumford for the same year
    ballylumford_capacity = get_project_capacity("ballylumford", record_year=year)

    # 4. Compute percentage (rounded to nearest whole number)
    percentage = round(ballylumford_capacity / total_capacity * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    answer = compute_ballylumford_share()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
