import argparse
from tools_augmented import (
    get_contract_type_id,
    get_notional_amount,
    list_all_contract_type_ids,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write final answer")
    args = parser.parse_args()

    target_year = 2012

    # Step 1: Resolve the internal identifier for the desired contract type.
    interest_id = get_contract_type_id("interest rate contracts")

    # Step 2: Fetch its annual notional amount for the year in question.
    interest_notional = get_notional_amount(target_year, interest_id)

    # Step 3: Enumerate all contract types that have data for the same year.
    contract_ids = list_all_contract_type_ids(target_year)

    # Step 4: Aggregate their notionals to obtain the year-total.
    total_notional = sum(get_notional_amount(target_year, cid) for cid in contract_ids)

    # Step 5: Compute the percentage share of the interest-rate contracts.
    percent = calculate_percentage(interest_notional, total_notional)

    answer = f"{percent:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
