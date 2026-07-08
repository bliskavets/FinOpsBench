import argparse

from tools import (
    list_award_shares_by_status,
    get_award_fair_value,
    calculate_dollar_value,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the total value (in millions USD) of granted shares of Everest Re during 2015."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be written."
    )
    args = parser.parse_args()

    # Step-1: Identify the year we care about
    target_year = 2015

    # Step-2: How many shares were granted in that year?
    shares_by_status = list_award_shares_by_status(target_year)
    granted_shares = shares_by_status.get("Granted")
    if granted_shares is None:
        raise ValueError(f"No 'Granted' record found for {target_year} in the database.")

    # Step-3: What was the grant-date fair value per share?
    fair_value_per_share = get_award_fair_value(target_year, "Granted")

    # Step-4: Dollar value of all granted shares
    total_dollar_value = calculate_dollar_value(granted_shares, fair_value_per_share)

    # Step-5: Convert to millions and round to one decimal place, as in the reference answer
    total_value_millions = round(total_dollar_value / 1_000_000, 1)

    # Write the answer out as a simple string (e.g., "1.9")
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_value_millions))


if __name__ == "__main__":
    main()
