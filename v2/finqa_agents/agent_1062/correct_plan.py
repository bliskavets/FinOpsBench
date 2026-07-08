import argparse
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

# Import the public tools that were exposed in tools.py
from tools import (
    fetch_total_debt_figure,
    fetch_cash_and_equivalents_figure,
    calculate_ratio,
)

def main(output_path: Path):
    """Orchestrates the multi-step plan that obtains individual metrics and
    derives the required ratio for the year 2007.
    The logic purposefully uses the available tools (rather than re-implementing
    SQL or arithmetic) so that an agent can later replicate the same sequence
    of calls.
    """
    target_year = 2007

    # --- Step 1: Retrieve the individual components using appropriate tools ---
    total_debt = fetch_total_debt_figure(target_year)
    cash_equiv = fetch_cash_and_equivalents_figure(target_year)

    # --- Step 2: Compute the ratio using the dedicated helper tool ---
    ratio = calculate_ratio(total_debt, cash_equiv, decimal_places=2)

    # --- Step 3: Persist the answer exactly as a string (no extra formatting) ---
    with open(output_path, "w") as fout:
        # The required answer format is a plain number such as "1.66"
        fout.write(str(ratio))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Produce the correct answer for the financial ratio task.")
    parser.add_argument("--output", required=True, help="File where the computed answer will be written.")
    args = parser.parse_args()

    main(Path(args.output))