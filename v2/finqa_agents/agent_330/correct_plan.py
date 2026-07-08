import argparse

from tools import (
    fetch_effective_tax_rate,
    calculate_change,
    format_percentage,
)


def main(output_path: str):
    """Derive the change in effective tax rate from 2002 to 2003 using tools.

    Steps
    -----
    1. Retrieve 2002 rate via the database abstraction.
    2. Retrieve 2003 rate via the database abstraction.
    3. Compute signed difference (current – previous).
    4. Format as percentage string with one-decimal precision.
    5. Persist to the requested output file.
    """
    rate_2002 = fetch_effective_tax_rate(2002)
    rate_2003 = fetch_effective_tax_rate(2003)

    diff = calculate_change(rate_2002, rate_2003)  # negative means decrease

    answer = format_percentage(diff, decimals=1)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute change in effective tax rate from 2002 to 2003 using tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    main(args.output)