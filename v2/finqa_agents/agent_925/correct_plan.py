import argparse
from pathlib import Path

# Import the abstractions (tools) that the agent will eventually use
from tools import (
    get_htm_security_cost_and_fair_value,
    percentage_change,
)


REPORTING_DATE = "2009-01-30"  # ISO format, matches the row inserted by the DB generator


def main(output_path: str) -> None:
    """Compute the required percentage change and write it to *output_path*."""

    # 1. Pull the held-to-maturity balances for the requested date
    cost_mn, fair_mn = get_htm_security_cost_and_fair_value(REPORTING_DATE)

    # 2. Compute the percentage change from cost to fair value
    pct_change = percentage_change(cost_mn, fair_mn)

    # 3. Format following the question’s expectation (single decimal place plus % sign)
    answer = f"{pct_change:.1f}%"

    # 4. Persist the answer
    output_file = Path(output_path)
    output_file.write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    main(args.output)
