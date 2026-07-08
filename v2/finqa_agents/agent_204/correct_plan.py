import argparse
from pathlib import Path

# Import the helper tools we created in step 3
from tools import (
    list_available_years,
    get_repurchase_reserve_balance_end,
)

def compute_net_change(year_start: int, year_end: int) -> int:
    """Return the net change in the repurchase reserve between two years.

    The net change is defined as:
        balance_end_of_year(year_end) - balance_end_of_year(year_start)
    """
    balance_start = get_repurchase_reserve_balance_end(year_start)
    balance_end = get_repurchase_reserve_balance_end(year_end)
    return balance_end - balance_start


def main():
    parser = argparse.ArgumentParser(
        description="Compute the net change in the repurchase reserve between 2008 and 2009."
    )
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # Verify that the necessary data is present in the database. This defensive
    # check ensures we fail loudly if the DB ever changes.
    required_years = {2008, 2009}
    available_years = set(list_available_years())
    if not required_years.issubset(available_years):
        missing = required_years - available_years
        raise RuntimeError(
            f"Missing repurchase-reserve data for years: {sorted(missing)}"
        )

    net_change = compute_net_change(2008, 2009)

    # Persist the answer exactly as required (string, no extra whitespace)
    output_path = Path(args.output)
    output_path.write_text(str(net_change), encoding="utf-8")


if __name__ == "__main__":
    main()
