import argparse
from tools_augmented import (
    fetch_raw_maturity,
    convert_to_usd,
    calc_percentage_growth,
)


SECTION_NAME = "Debt Maturities"  # canonical wording stored in the DB
START_YEAR = 2008
END_YEAR = 2009


def resolve_amount_in_usd(year: int) -> int:
    """Helper that chains two tool-calls to obtain the clean USD figure for *year*."""
    raw = fetch_raw_maturity(SECTION_NAME, year)
    if raw is None:
        raise ValueError(f"No maturity row for {SECTION_NAME} in {year}")

    amount, unit = raw  # tuple returned by the tool
    amount_usd = convert_to_usd(amount, unit)
    if amount_usd is None:
        raise ValueError(f"Unknown unit '{unit}' when converting to USD for year {year}")
    return amount_usd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the final answer will be written")
    args = parser.parse_args()

    # Step 1 & 2: lookup and convert each year's maturity amount
    start_value_usd = resolve_amount_in_usd(START_YEAR)
    end_value_usd = resolve_amount_in_usd(END_YEAR)

    # Step 3: compute the growth rate (%) via dedicated arithmetic tool
    answer = calc_percentage_growth(start_value_usd, end_value_usd)

    # Step 4: persist answer for automated evaluation
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
