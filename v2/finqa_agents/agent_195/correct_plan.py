import argparse
from tools import (
    list_available_balance_sheet_dates,
    get_total_nol_billion,
    get_option_related_nol_billion,
    calculate_percentage,
)


def main(output_path: str):
    """Compute the required percentage for 2010-12-31 using the provided tools and
    write it to *output_path*.
    """
    # 1. Determine which dates are available and pick the one that corresponds to
    #    "December 31, 2010". We assume exact ISO match in the DB.
    all_dates = list_available_balance_sheet_dates()
    target_date = "2010-12-31"
    if target_date not in all_dates:
        raise ValueError(
            f"Required date {target_date} not present in database. Available: {all_dates}"
        )

    # 2. Retrieve total NOL and the portion related to employee stock-option exercises
    total_nol = get_total_nol_billion(target_date)
    option_nol = get_option_related_nol_billion(target_date)

    # 3. Calculate the percentage (rounded to nearest whole number, per tools implementation)
    percent = calculate_percentage(option_nol, total_nol)

    # 4. Write the formatted answer to the specified output file
    answer = f"{percent}%"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to store the answer")
    args = parser.parse_args()
    main(args.output)
