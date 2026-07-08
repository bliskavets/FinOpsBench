import argparse
from pathlib import Path

# Import the task-oriented helper functions ("tools") we exposed earlier.
from tools import (
    get_available_years,
    get_operating_profit,
    calculate_average,
)


def main() -> None:
    """Compute the required answer and write it to --output.

    Question we need to solve:
        "What was the average aeronautics 2019 operating profit from 2013 to 2015?"

    Available abstractions (from tools.py):
        1. get_available_years()      -> List[int]
        2. get_operating_profit(year) -> float
        3. calculate_average(list)    -> float rounded to 1 decimal place

    High-level plan implemented below:
        • Ask the DB which financial years exist.
        • Select the relevant slice 2013-2015 (inclusive).
        • Pull each year’s operating-profit via the dedicated tool.
        • Hand the list of profits to the averaging helper.
        • Persist the result as a string to the requested output file.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Discover the years we can work with ---------------------------
    # ------------------------------------------------------------------
    available_years = get_available_years()  # e.g. [2013, 2014, 2015]

    # We only care about 2013, 2014, 2015 (inclusive).
    target_years = [year for year in available_years if 2013 <= year <= 2015]
    if len(target_years) != 3:
        raise RuntimeError(
            "Database does not contain exactly the three required years. "
            f"Found: {target_years}"
        )

    # ------------------------------------------------------------------
    # 2) Gather operating-profit figures for each year ------------------
    # ------------------------------------------------------------------
    profits = [get_operating_profit(year) for year in target_years]

    # ------------------------------------------------------------------
    # 3) Compute the arithmetic mean -----------------------------------
    # ------------------------------------------------------------------
    avg_profit = calculate_average(profits)  # already rounded to 1 decimal

    # ------------------------------------------------------------------
    # 4) Persist the answer --------------------------------------------
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(str(avg_profit))


if __name__ == "__main__":
    main()
