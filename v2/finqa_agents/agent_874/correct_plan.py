import argparse
from pathlib import Path

# Import the high-level tools the agent will also receive
from tools import (
    get_obligation_amount_millions,
    get_total_contractual_obligations,
)


def compute_percentage(part: int, total: int) -> str:
    """Return a rounded whole-number percentage string like '18%'."""
    if total == 0:
        raise ValueError("Total amount cannot be zero when computing a percentage.")
    pct = round((part / total) * 100)
    return f"{pct}%"


def main(output_path: str):
    """Derive the answer using only the exposed tool functions."""
    # Step 1: Retrieve the capital purchase obligations amount (in millions).
    capital_mn = get_obligation_amount_millions("capital purchase obligations")
    if capital_mn is None:
        raise RuntimeError("Could not locate capital purchase obligations in DB.")

    # Step 2: Retrieve the grand total of contractual obligations (in millions).
    total_mn = get_total_contractual_obligations()
    if total_mn is None:
        raise RuntimeError("Could not locate total contractual obligations in DB.")

    # Step 3: Compute the percentage contribution of capital purchase obligations.
    answer = compute_percentage(capital_mn, total_mn)

    # Step 4: Persist the answer for the evaluation harness.
    Path(output_path).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan to compute the requested percentage.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
