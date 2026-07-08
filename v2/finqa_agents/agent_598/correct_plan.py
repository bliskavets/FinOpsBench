import argparse

# Import the abstracted tools that query the SQLite database
from tools import (
    get_asset_amount_thousands,
    get_asset_amortization_years,
)

def compute_yearly_amortization(asset_name: str) -> float:
    """Helper that pulls the two needed numbers and performs the calculation."""
    amount_thousands = get_asset_amount_thousands(asset_name)
    years = get_asset_amortization_years(asset_name)

    if amount_thousands is None:
        raise ValueError(f"Amount for asset '{asset_name}' not found in DB.")
    if years in (None, 0):
        # If years is 0 or missing, amortization is not applicable
        raise ValueError(f"Amortization period for asset '{asset_name}' is invalid (years={years}).")

    # Yearly amortization expense (already expressed in thousands)
    yearly_expense = amount_thousands / years
    # Round to one decimal as per expected answer format
    return round(yearly_expense, 1)

def main():
    parser = argparse.ArgumentParser(description="Calculate yearly amortization expense for a given asset type.")
    parser.add_argument("--output", required=True, help="Path to write the answer (plain text)")
    args = parser.parse_args()

    asset = "customer-related intangible assets"
    yearly_amort = compute_yearly_amortization(asset)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(yearly_amort))

if __name__ == "__main__":
    main()
