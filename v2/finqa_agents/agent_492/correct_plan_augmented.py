import argparse
from tools_augmented import (
    resolve_company_id,
    get_declared_amount,
    list_payment_batches,
    get_batch_tranche_amounts,
    sum_numbers,
    calculate_ratio,
    ratio_to_percentage,
    format_percentage,
)


def compute_total_paid(company_id: int, year: int) -> float:
    """Aggregate *all* dividend payments made for the specified company & year."""
    total = 0.0
    for batch_id in list_payment_batches(company_id, year):
        tranche_amts = get_batch_tranche_amounts(batch_id)
        total += sum_numbers(tranche_amts)
    return total


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of declared dividends that were actually paid in 2004 for The Hartford."
    )
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the company inside the DB
    # ------------------------------------------------------------------
    hartford_id = resolve_company_id("The Hartford")

    # ------------------------------------------------------------------
    # 2) Retrieve declared & paid amounts for 2004
    # ------------------------------------------------------------------
    declared_2004 = get_declared_amount(hartford_id, 2004)
    paid_2004 = compute_total_paid(hartford_id, 2004)

    # ------------------------------------------------------------------
    # 3) Convert to percentage
    # ------------------------------------------------------------------
    pct_ratio = calculate_ratio(paid_2004, declared_2004)
    pct_value = ratio_to_percentage(pct_ratio)
    answer = format_percentage(pct_value)

    # ------------------------------------------------------------------
    # 4) Persist answer where the grader expects it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    main()
