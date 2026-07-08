import argparse
from tools import (
    get_price_paid_millions,
    get_stake_percentage,
    calculate_total_enterprise_value,
)

COMPANY_NAME = "UTI Asset Management Company and affiliate"


def main():
    parser = argparse.ArgumentParser(
        description="Derive total enterprise value (in millions) for a company using available tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the computed answer will be written.",
    )
    args = parser.parse_args()

    # Step-1: obtain the two key inputs from the database via tools
    price_million = get_price_paid_millions(COMPANY_NAME)
    stake_percent = get_stake_percentage(COMPANY_NAME)

    if price_million is None or stake_percent is None:
        raise RuntimeError(
            "Missing data in synthetic database – cannot compute enterprise value."
        )

    # Step-2: compute implied total enterprise value
    enterprise_value_million = calculate_total_enterprise_value(
        price_million, stake_percent
    )

    # Step-3: format answer as string with 2-decimal precision
    answer_str = f"{enterprise_value_million:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()