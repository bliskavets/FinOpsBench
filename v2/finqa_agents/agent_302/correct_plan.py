import argparse
from tools import get_wholesale_doors, get_total_wholesale_doors


def calculate_percentage(as_of_date: str = "2014-03-29") -> str:
    """Compute the percentage of wholesale doors located in the Americas.

    Steps:
        1. Retrieve the number of doors in the Americas for the given date.
        2. Retrieve the *stated* worldwide total number of doors for the same date.
        3. Compute the percentage and round it to the nearest whole number (per 10-K convention).
    """
    americas = get_wholesale_doors("the americas", as_of_date)
    total = get_total_wholesale_doors(as_of_date)

    percentage = round(americas / total * 100)
    return f"{percentage}%"


def main(output_path: str):
    answer = calculate_percentage()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percentage of wholesale doors in the Americas as of March 29, 2014."
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()
    main(args.output)