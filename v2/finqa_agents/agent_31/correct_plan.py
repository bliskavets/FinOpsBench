import argparse
from statistics import mean

from tools import list_available_quarters, get_revenue_percentage

def compute_average_revenue_percentage(year: int) -> str:
    """Compute the average quarterly revenue percentage for the given *year*.

    The function performs two distinct tool-calls (multi-hop):
      1. `list_available_quarters` – to discover which quarters have data.
      2. `get_revenue_percentage` – once per quarter, to retrieve the numbers.

    It then returns the rounded integer percentage followed by the "%" sign.
    """

    quarters = list_available_quarters(year)
    if not quarters:
        raise ValueError(f"No revenue data found for year {year}.")

    pct_values = [get_revenue_percentage(year, q) for q in quarters]

    avg_pct = mean(pct_values)
    # The table contains whole-number percentages; round accordingly.
    return f"{int(round(avg_pct))}%"


def main():
    parser = argparse.ArgumentParser(description="Derive average revenue percentage for a year using provided tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    answer = compute_average_revenue_percentage(2016)

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
