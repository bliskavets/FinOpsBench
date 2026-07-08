import argparse

from tools_augmented import (
    get_company_id,
    compute_bucket_total,
    compute_company_total_maturities,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of total maturities falling in 2019 for American Airlines Group."
    )
    parser.add_argument(
        "--output", required=True, help="File where the computed answer will be written"
    )
    args = parser.parse_args()

    # 1. Resolve the primary key of the company referenced in the disclosure.
    company_name = "American Airlines Group"
    company_id = get_company_id(company_name)

    # 2. Fetch the aggregate amount that matures in the 2019 bucket.
    amount_2019 = compute_bucket_total(company_id, "2019")

    # 3. Fetch the company's grand-total future maturities.
    total_maturities = compute_company_total_maturities(company_id)

    # 4. Express the 2019 slice as a percentage of the total schedule.
    answer = compute_percentage(amount_2019, total_maturities, decimals=1)

    # 5. Persist the answer for the evaluator.
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
