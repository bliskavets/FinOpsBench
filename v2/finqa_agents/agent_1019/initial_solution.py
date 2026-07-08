import argparse


def compute_percentage():
    """Compute percent of owned facilities square feet to total square feet in the United States.

    Data are taken from the (square feet in millions) table that accompanies the scenario.
    |( square feet in millions )|unitedstates|othercountries|total|
    |owned facilities1|31.5|19.2|50.7|
    |leased facilities2|2.5|7.1|9.6|
    |total facilities|34.0|26.3|60.3|
    """
    # Values (in millions of square feet) extracted from the table above
    owned_us = 31.5      # "owned facilities1" – United States column
    total_us = 34.0      # "total facilities"   – United States column

    # Calculate the percentage
    percentage = (owned_us / total_us) * 100

    # Round to one decimal place, then format with a trailing percent sign
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Initial solution for owned-to-total facility percentage in the U.S.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer should be written.")
    args = parser.parse_args()

    answer = compute_percentage()

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()