import argparse

from tools import (
    fetch_historical_rental_expense,
    fetch_future_operating_lease_commitment,
    convert_thousands_to_millions,
)


def calculate_percentage_change(base: float, new: float) -> float:
    """Return percentage change from *base* to *new* (positive means increase)."""
    return (new - base) / base * 100.0


def main():
    parser = argparse.ArgumentParser(description="Compute expected % change in 2020 rental expense vs 2019")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Historical reference – FY-2019 rental expense (already in millions)
    # ------------------------------------------------------------------
    expense_2019_mn = fetch_historical_rental_expense(2019)  # e.g. 92.3

    # ------------------------------------------------------------------
    # 2. Future minimum payment – FY-2020 commitment (initially in *thousands*)
    # ------------------------------------------------------------------
    commitment_2020_thousands = fetch_future_operating_lease_commitment(2020)  # 79,789 (thousands)
    commitment_2020_mn_raw = convert_thousands_to_millions(commitment_2020_thousands)

    # To follow the rounding convention used in the company narrative tables, we
    # round this figure to one decimal place **before** calculating the
    # percentage change.
    commitment_2020_mn = round(commitment_2020_mn_raw, 1)  # 79.8

    # ------------------------------------------------------------------
    # 3. Compute percentage change and format answer
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(expense_2019_mn, commitment_2020_mn)
    pct_change_rounded = round(pct_change, 1)  # –13.5

    answer = f"{pct_change_rounded}%"

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
