import argparse
from tools_augmented import (
    list_companies,
    list_programmes_for_company,
    list_period_labels_for_programme,
    get_period_id,
    get_average_price,
    get_remaining_authorised_usd,
    calculate_possible_share_count,
)


def derive_answer() -> int:
    """Compute the approximate number of Motorola shares that could be purchased
    with the remaining authorised amount for the 10/2/05–10/29/05 period.

    The logic purposefully walks through several helper tools so that an agent
    would need to perform comparable multi-hop reasoning:

    1. Discover that Motorola is one of the companies.
    2. Obtain the repurchase programme(s) for Motorola and pick the relevant one.
    3. List all period labels for that programme and locate the target label.
    4. Resolve the label into a period_id.
    5. Fetch the needed numeric values (remaining USD and average price).
    6. Compute the share count using the domain-agnostic calculator tool.
    """

    target_company = "Motorola"
    target_period_label = "10/2/05 to 10/29/05"

    # Step 1 – ensure the target company exists in the catalogue.
    companies = list_companies()
    if target_company not in companies:
        raise RuntimeError(f"Company '{target_company}' not found in DB (companies={companies}).")

    # Step 2 – fetch Motorola's programme list.  For this synthetic DB there is
    # only one relevant programme, so we can safely take the first one returned.
    programmes = list_programmes_for_company(target_company)
    if not programmes:
        raise RuntimeError(f"No repurchase programmes recorded for {target_company}.")
    programme_id, _programme_name = programmes[0]

    # Step 3 – list all reporting periods within that programme and make sure
    # the target period exists.
    period_labels = list_period_labels_for_programme(programme_id)
    if target_period_label not in period_labels:
        raise RuntimeError(
            f"Target period '{target_period_label}' absent for programme id={programme_id}."
        )

    # Step 4 – resolve label → internal PK.
    period_id = get_period_id(target_period_label)
    if period_id is None:
        raise RuntimeError(f"Could not resolve period ID for label '{target_period_label}'.")

    # Step 5 – retrieve the numeric inputs.
    avg_price = get_average_price(period_id)
    remaining_usd = get_remaining_authorised_usd(period_id)

    # Step 6 – core financial computation.
    possible_shares = calculate_possible_share_count(remaining_usd, avg_price)
    return possible_shares


def main():
    parser = argparse.ArgumentParser(
        description="Compute the Motorola buy-back share count using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer_int = derive_answer()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(answer_int))


if __name__ == "__main__":
    main()
