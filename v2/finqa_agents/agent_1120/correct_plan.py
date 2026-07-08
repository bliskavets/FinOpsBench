import argparse
from tools import get_risk_free_rate, compute_percent_change


def main():
    # Years we need to compare
    base_year = 2003
    new_year = 2004

    # Retrieve the risk-free rates (in percentage points, e.g. 4.23 for 4.23%)
    base_rate = get_risk_free_rate(base_year)
    new_rate = get_risk_free_rate(new_year)

    if base_rate is None or new_rate is None:
        raise ValueError("Could not retrieve necessary risk-free rates from the database.")

    # Compute percent change from 2003 to 2004
    pct_change = compute_percent_change(base_rate, new_rate)

    # Round to one decimal place and format as a percentage string
    answer = f"{round(pct_change, 1)}%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
