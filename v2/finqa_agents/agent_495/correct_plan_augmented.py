import argparse
from tools_augmented import (
    get_company_id,
    get_declaration_ids,
    get_per_share_from_declaration,
    get_payment_info,
    calculate_number_of_stockholders,
)


def main():
    """Derive the answer using the augmented tools layer.

    Logical route (all carried out via helper tools):
        1. Resolve company_id for "Humana Inc.".
        2. Find dividend declaration(s) whose *record date* is 2017-01-12.
        3. From that declaration obtain (a) per-share amount, (b) payment info
           that contains the aggregate amount in millions.
        4. Convert the two monetary figures into the disclosed share count
           (rounded to whole millions).
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Step-1: resolve the company ID of interest
    company_name = "Humana Inc."
    company_id = get_company_id(company_name)
    if company_id is None:
        raise RuntimeError(f"Company '{company_name}' not found in database. Have you generated the DB?")

    # Step-2: locate dividend declaration(s) for the specific record date
    record_date = "2017-01-12"
    declaration_ids = get_declaration_ids(company_id, record_date)
    if not declaration_ids:
        raise RuntimeError(f"No dividend declaration found for record date {record_date}.")

    # In practice there should be exactly one, but we guard against multiples
    declaration_id = declaration_ids[0]

    # Step-3: fetch monetary inputs
    per_share = get_per_share_from_declaration(declaration_id)
    payment_info = get_payment_info(declaration_id)
    if per_share is None or payment_info is None:
        raise RuntimeError("Incomplete dividend information for declaration ID {declaration_id}.")

    aggregate_million = payment_info["aggregate_million"]

    # Step-4: compute the share count (rounded millions)
    num_stockholders_mil = calculate_number_of_stockholders(per_share, aggregate_million)

    answer = str(num_stockholders_mil)

    # Persist answer for the evaluation harness
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
