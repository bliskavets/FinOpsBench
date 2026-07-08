import argparse
from typing import List

# Import the augmented toolset that an agent is expected to exploit
from tools_augmented import (
    list_segments,
    list_years_with_backlog,
    get_monthly_backlog,
    average,
)


SEGMENT_OF_INTEREST = "Aeronautics"  # Human-readable business segment name
TARGET_START_YEAR = 2013
TARGET_END_YEAR = 2015
TARGET_MONTH = 12  # December – year-end backlog figure


def compute_average_aeronautics_backlog() -> int:
    """Follow the same multi-hop reasoning path an agent should execute using
    the public tools declared in *tools_augmented.py* and return the final
    integer answer (average backlog in millions).
    """

    # ------------------------------------------------------------------
    # 1) Discover which segments exist so we do not assume Aeronautics is
    #    always present. This mimics an agent that first explores the DB.
    # ------------------------------------------------------------------
    available_segments: List[str] = list_segments()
    if SEGMENT_OF_INTEREST not in available_segments:
        raise ValueError(
            f"Required segment '{SEGMENT_OF_INTEREST}' not found in database."
        )

    # ------------------------------------------------------------------
    # 2) Ask for the calendar years that contain a DECEMBER backlog entry for
    #    the Aeronautics segment. We only want 2013-2015 inclusive.
    # ------------------------------------------------------------------
    aeronautics_years: List[int] = list_years_with_backlog(SEGMENT_OF_INTEREST)
    target_years: List[int] = [
        y for y in aeronautics_years if TARGET_START_YEAR <= y <= TARGET_END_YEAR
    ]
    if len(target_years) != (TARGET_END_YEAR - TARGET_START_YEAR + 1):
        raise ValueError(
            "Database does not contain all required backlog entries for 2013-2015"
        )

    # ------------------------------------------------------------------
    # 3) Retrieve the December (month = 12) backlog figures for those years.
    # ------------------------------------------------------------------
    backlog_values: List[int] = [
        get_monthly_backlog(SEGMENT_OF_INTEREST, year, TARGET_MONTH)
        for year in target_years
    ]

    # ------------------------------------------------------------------
    # 4) Compute the arithmetic mean using the helper tool.
    # ------------------------------------------------------------------
    avg_backlog: float = average(backlog_values)

    # Convert to *int* because the expected answer is an integer number of
    # millions with no decimals (per the ground-truth answer).
    return int(avg_backlog)


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented DB) – average Aeronautics backlog 2013-2015"
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_average_aeronautics_backlog()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
