import argparse

# Import augmented toolbox
from tools_augmented import (
    list_companies,
    get_obligation_amount,
    compute_total_contractual_obligations,
    compute_percentage,
)

def main() -> str:
    """Compute the share of Citigroup's 2009 long-term debt within its total contractual obligations."""
    target_company = "Citigroup"
    target_year = 2009

    # 1) Verify that the expected company is present (defensive / demo of tool usage)
    companies = list_companies()  # ["Bank of Example", "Citigroup", ...]
    if not any(c.lower() == target_company.lower() for c in companies):
        raise RuntimeError(f"{target_company} not found in DB – cannot proceed")

    # 2) Retrieve the *part* – long-term debt obligations amount for 2009
    long_term_debt = get_obligation_amount(
        company_name=target_company,
        obligation_type="long-term debt obligations",
        year=target_year,
    )

    # 3) Retrieve / compute the *whole* – total contractual obligations for 2009.
    #    Instead of reading the pre-computed "total" line we recompute the sum
    #    of every obligation type using the dedicated helper, creating an extra hop.
    total_contractual = compute_total_contractual_obligations(
        company_name=target_company,
        year=target_year,
    )

    # 4) Convert to percentage with single-decimal formatting.
    answer = compute_percentage(long_term_debt, total_contractual, decimals=1)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the augmented-plan answer and write it to a file"
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be written"
    )
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as fh:
        fh.write(result)
