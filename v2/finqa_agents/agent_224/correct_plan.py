import argparse
from pathlib import Path
import math

# Import the abstraction layer (tools) that talks to the SQLite DB
from tools import (
    get_total_authorized_shares_for_year,
    get_shares_issued_from_treasury_for_year,
)

def compute_percentage(issued: int, total: int) -> float:
    """Return the percentage (0-100) with one-decimal precision."""
    if total == 0:
        raise ValueError("Total number of shares is zero – cannot divide.")
    return round(issued / total * 100, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer text")
    args = parser.parse_args()

    fiscal_year = 2011

    # Step 1: Retrieve the necessary raw figures via the tools layer.
    total_authorized = get_total_authorized_shares_for_year(fiscal_year)
    issued_from_treasury = get_shares_issued_from_treasury_for_year(fiscal_year)

    if total_authorized is None or issued_from_treasury is None:
        raise RuntimeError(
            f"Missing data for fiscal year {fiscal_year}: "
            f"total_authorized={total_authorized}, issued={issued_from_treasury}"
        )

    # Step 2: Compute the desired metric – the proportion of issued shares.
    percentage = compute_percentage(issued_from_treasury, total_authorized)

    # Step 3: Format as a human-readable percentage string.
    answer = f"{percentage}%"

    # Persist the answer so the evaluation harness can read it.
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
