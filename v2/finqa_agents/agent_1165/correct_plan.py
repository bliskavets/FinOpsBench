import argparse
from typing import Optional

# Import the abstractions ("tools") that were created in step-3
from tools import get_risk_free_rate, compute_percentage_change


def format_pct(value: float) -> str:
    """Return a human-friendly percentage string.

    * If the value is effectively an integer (|x − round(x)| < 1e-6) it is
      rendered with no decimal places, e.g. 8%.
    * Otherwise it is rendered with two decimals, e.g. 8.33%.
    """
    if abs(value - round(value)) < 1e-6:
        return f"{int(round(value))}%"
    return f"{value:.2f}%"


def solve() -> str:
    """Core logic for answering the question using the provided tools."""
    # 1. Fetch both yearly rates via the database abstraction.
    rate_2010: Optional[float] = get_risk_free_rate(2010)
    rate_2009: Optional[float] = get_risk_free_rate(2009)

    # Basic validation – if for some reason the DB does not contain the years
    # we rely on, raise an explicit error so that the failure is obvious.
    if rate_2010 is None or rate_2009 is None:
        raise ValueError("Missing one or both risk-free rates in the database.")

    # 2. Compute the percentage change using the dedicated helper.
    pct_change = compute_percentage_change(rate_2010, rate_2009)

    # 3. Format the answer exactly as expected by the evaluation harness.
    return format_pct(pct_change)


def main(output_path: str):
    answer = solve()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the correct answer using tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
