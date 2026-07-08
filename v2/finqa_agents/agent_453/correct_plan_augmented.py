import argparse

from tools_augmented import (
    get_venture_id_by_name,
    get_dividend_local,
    convert_to_usd,
    calculate_percentage_growth,
)


TARGET_VENTURE_NAME = "Chinese Acetate Ventures"


def main(output_path: str):
    """Derive the required percentage growth in cash dividends between
    2010 and 2011 for the Chinese Acetate Ventures by orchestrating the
    high-level domain tools exposed in tools_augmented.py.
    """

    # 1. Resolve the primary-key ID of the venture we care about.
    venture_id = get_venture_id_by_name(TARGET_VENTURE_NAME)

    # 2. Obtain local-currency dividend figures for the two years.
    div_2010_local, ccy_2010 = get_dividend_local(venture_id, 2010)
    div_2011_local, ccy_2011 = get_dividend_local(venture_id, 2011)

    # 3. Convert both amounts to USD using the annual FX rates stored.
    div_2010_usd = convert_to_usd(div_2010_local, ccy_2010, 2010)
    div_2011_usd = convert_to_usd(div_2011_local, ccy_2011, 2011)

    # 4. Compute the percentage growth between the two USD amounts.
    growth_pct = calculate_percentage_growth(div_2010_usd, div_2011_usd)

    # 5. Format exactly as expected by the evaluation harness.
    answer = f"{growth_pct}%"

    # 6. Persist to the designated output file.
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path where the answer will be written"
    )
    args = parser.parse_args()

    main(args.output)
