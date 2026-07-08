import argparse
from tools import (
    get_shares_issued_for_deal,
    get_total_equity_value_thousands,
    thousands_to_units,
    round_to_single_decimal,
)

# Friendly label that uniquely identifies the row we inserted when building the
# synthetic database.  An agent solving the task would need to first discover
# or guess this string, but in the ground-truth plan we can hard-code it.
_ACQUISITION_NAME = "AEG Acquisition – Hologic common stock issuance"

def compute_fair_value_per_share() -> float:
    """Pull the raw data via tools and derive the per-share fair value.

    Steps (all visible to the agent through the public tool interface):
        1. Fetch the *total* fair value of the equity issued (in thousands).
        2. Convert that figure to plain dollars.
        3. Fetch the *number* of shares that were issued.
        4. Divide dollars by shares to get the per-share amount.
        5. Round to one decimal as is customary in the disclosure.
    """
    total_value_thousands = get_total_equity_value_thousands(_ACQUISITION_NAME)
    total_value_dollars = thousands_to_units(total_value_thousands)

    shares_issued = get_shares_issued_for_deal(_ACQUISITION_NAME)

    if shares_issued == 0:
        raise ZeroDivisionError("Number of shares issued is zero; cannot compute per-share value.")

    per_share_value = total_value_dollars / shares_issued
    return round_to_single_decimal(per_share_value)


def main():
    parser = argparse.ArgumentParser(description="Derive the fair value of Hologic common stock (per share).")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written.")
    args = parser.parse_args()

    answer = compute_fair_value_per_share()

    with open(args.output, "w") as f:
        # Write as a plain number so that the grader can trivially parse it.
        f.write(str(answer))


if __name__ == "__main__":
    main()
