import argparse

from tools import (
    find_credit_facilities_by_keyword,
    get_facility_net_proceeds,
    get_amount_used_to_repay_previous_facility,
    calculate_percentage,
)


def locate_may_2004_facility() -> int:
    """Use a keyword search to retrieve the loan facility closed in May 2004.

    The synthetic DB only contains one relevant facility.  We search by the
    month-year substring "may 2004" in the facility name and return its id.
    """
    facilities = find_credit_facilities_by_keyword("may 2004")
    if not facilities:
        raise ValueError("Could not find the May 2004 credit facility in the database")
    # If multiple rows were to match, prioritise the first one.
    return facilities[0]["id"]


def compute_processing_fee_percent(facility_id: int) -> float:
    """Derive the percentage of processing fees & expenses for the specified facility."""
    net_proceeds = get_facility_net_proceeds(facility_id)
    amount_repaid = get_amount_used_to_repay_previous_facility(facility_id)

    fees_and_expenses = net_proceeds - amount_repaid  # in millions of dollars
    percent = calculate_percentage(fees_and_expenses, net_proceeds, decimals=1)
    return percent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    facility_id = locate_may_2004_facility()
    percent = compute_processing_fee_percent(facility_id)

    answer = f"{percent}%"  # Match the formatting of the expected answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()