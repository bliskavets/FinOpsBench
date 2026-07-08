import argparse


def main():
    parser = argparse.ArgumentParser(description="Compute average U.S. estimated benefit payments.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    # Hard-coded representation of the table extracted from the scenario description.
    # Keys correspond exactly to the "U.S." column entries in the table.
    us_estimated_payments = {
        "2019": 165.5,
        "2020": 152.4,
        "2021": 157.0,
        "2022": 163.7,
        "2023": 167.9,
        "2024-2028": 900.2,
    }

    period = "2024-2028"

    # Derive the number of years in the period programmatically to avoid hard-coding it
    start_year, end_year = map(int, period.split("-"))
    num_years = end_year - start_year + 1  # inclusive range

    average = us_estimated_payments[period] / num_years

    answer = f"{average:.2f}"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()