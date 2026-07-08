import argparse

from tools import get_segment_income, calculate_percentage_change


def main(output_path: str):
    """Compute the percentage increase in segment income from 2017 to 2018
    using the high-level tools provided in tools.py and write the formatted
    answer (e.g. "41.2%") to *output_path*.
    """
    # Step 1 – Retrieve the two data points we need via the abstraction layer
    income_2018 = get_segment_income(2018)
    income_2017 = get_segment_income(2017)

    # Step 2 – Calculate the percentage change (increase) using the helper tool
    pct_increase = calculate_percentage_change(income_2018, income_2017, decimals=1)

    # Step 3 – Format the answer exactly as required and persist it
    answer = f"{pct_increase}%"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan to compute percentage increase in segment income.")
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()
    main(args.output)