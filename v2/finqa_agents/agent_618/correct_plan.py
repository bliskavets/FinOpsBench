import argparse
from pathlib import Path

from tools import (
    get_incremental_severance_expense,
    get_total_severance_expense,
    calculate_percentage,
)


def main(output_path: str) -> None:
    """Compute the percent of incremental severance expense in 2009.

    The calculation follows three conceptual hops:
    1. Obtain the incremental severance expense for 2009.
    2. Obtain the total severance expense for the same year.
    3. Convert the ratio into a human-readable percentage with one decimal
       place precision.
    """
    year_of_interest = 2009

    # Hop 1 – fetch the incremental component for 2009
    incremental_2009 = get_incremental_severance_expense(year_of_interest)

    # Hop 2 – fetch the total component for 2009
    total_2009 = get_total_severance_expense(year_of_interest)

    # Hop 3 – translate the ratio into a percentage string
    answer = calculate_percentage(incremental_2009, total_2009, decimals=1)

    # Persist result
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()
    main(args.output)
