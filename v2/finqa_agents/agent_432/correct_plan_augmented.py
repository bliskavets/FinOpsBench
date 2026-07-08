import argparse
from typing import List

from tools_augmented import (
    list_obligation_categories,
    get_obligation_amount,
    get_total_pe_commitment,
    get_funded_pe_commitment,
)


COMPANY_NAME = "Acme Corp"
TARGET_YEAR = 2019


def compute_2019_obligation_total() -> int:
    """Reconstruct Acme Corp’s 2019 contractual-obligation *total*.

    Multi-hop reasoning steps:
    1. Ask the DB which obligation *categories* Acme Corp reports for 2019.
    2. Retrieve the numeric amount for each individual (category, year).
    3. Sum the per-category amounts to obtain the consolidated 2019 figure
       (expected: 1,023 in millions).
    """
    categories: List[str] = list_obligation_categories(COMPANY_NAME, TARGET_YEAR)

    if not categories:
        raise RuntimeError("No obligation categories returned for company/year; database error?")

    total = 0
    for cat in categories:
        amount = get_obligation_amount(COMPANY_NAME, cat, TARGET_YEAR)
        if amount is None:
            raise RuntimeError(f"Missing amount for category '{cat}'.")
        total += amount
    return total


def compute_remaining_pe_commitment() -> int:
    """Calculate the unfunded portion of the private-equity commitment.

    Remaining = authorised total – funded-to-date.
    According to the dataset this should evaluate to 42 (in millions).
    """
    total_commitment = get_total_pe_commitment(COMPANY_NAME)
    funded = get_funded_pe_commitment(COMPANY_NAME)

    if total_commitment is None or funded is None:
        raise RuntimeError("Private-equity commitment data incomplete for company.")

    remaining = total_commitment - funded
    if remaining < 0:
        raise ValueError("Funded amount exceeds total commitment; data corrupt.")
    return remaining


def main(output_path: str):
    scheduled_total = compute_2019_obligation_total()
    remaining_pe = compute_remaining_pe_commitment()

    revised_2019_total = scheduled_total + remaining_pe  # 1,023 + 42 = 1,065

    with open(output_path, "w") as f:
        f.write(str(revised_2019_total))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute revised 2019 commitment for Acme Corp.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()
    main(args.output)
