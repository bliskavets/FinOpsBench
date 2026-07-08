import argparse

# Import the public tools that were defined in tools.py
from tools import (
    get_atoi_for_year,
    calculate_difference,
    calculate_percentage_of_base,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Gather the raw ATOI values for the two years in question
    # ------------------------------------------------------------------
    atoi_2014 = get_atoi_for_year(2014)
    atoi_2013 = get_atoi_for_year(2013)

    # ------------------------------------------------------------------
    # Step-2: Compute the absolute change (delta) between the two years
    # ------------------------------------------------------------------
    delta_atoi = calculate_difference(atoi_2014, atoi_2013)

    # ------------------------------------------------------------------
    # Step-3: Transform the absolute change into a percentage relative to
    #         the 2013 base.  The helper truncates to one decimal place.
    # ------------------------------------------------------------------
    percent_improvement = calculate_percentage_of_base(delta_atoi, atoi_2013)

    # Format as string with one decimal place followed by the percent sign
    answer = f"{percent_improvement}%"

    # ------------------------------------------------------------------
    # Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
