import argparse

from tools import get_reorganization_amount, calculate_percentage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer should be written.")
    args = parser.parse_args()

    year = 2013

    # Step 1 – fetch the specific numeric figures from the database via tools
    professional_fees = get_reorganization_amount(year, "professional fees")
    total_reorg_costs = get_reorganization_amount(year, "total reorganization items net")

    # Defensive check: ensure the required figures exist
    if professional_fees is None:
        raise ValueError("Could not locate the professional fees amount for 2013 in the database.")
    if total_reorg_costs is None:
        raise ValueError("Could not locate the total re-organization amount for 2013 in the database.")

    # Step 2 – compute the percentage using the dedicated helper tool
    answer = calculate_percentage(part=professional_fees, whole=total_reorg_costs)

    # Step 3 – persist the answer
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
