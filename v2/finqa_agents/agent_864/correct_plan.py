import argparse

from tools import (
    get_other_assets_amount,
    calculate_percentage_change,
)

def main():
    """Compute Adobe's growth (actually decline) rate in 'other assets' from
    fiscal-year 2008 to 2009 using the abstractions provided in tools.py.
    The result is rounded to one decimal place and written to the file
    specified by --output.
    """
    parser = argparse.ArgumentParser(
        description="Derive the percentage change in 'other assets' from 2008 to 2009"
    )
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # 1. Retrieve the two data points via the dedicated database-access tool.
    other_assets_2008 = get_other_assets_amount(2008)
    other_assets_2009 = get_other_assets_amount(2009)

    # 2. Use the helper tool to calculate percent change.
    percent_change = calculate_percentage_change(
        new_value=other_assets_2009, old_value=other_assets_2008
    )

    # 3. Round to one decimal place to match reporting convention.
    percent_change_rounded = round(percent_change, 1)

    # 4. Format as a percentage string.
    answer = f"{percent_change_rounded}%"

    # 5. Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
