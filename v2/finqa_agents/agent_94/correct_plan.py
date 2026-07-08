import argparse

from tools import (
    get_loan_id_by_name_year,
    get_principal_in_billions,
    get_first_installment_percentage,
    calculate_installment_amount,
)

# -----------------------------------------------------------------------------
# correct_plan.py
# -----------------------------------------------------------------------------
# This script reproduces – using ONLY the public tool abstractions – the
# calculation of the amount of the first installment of the $1.9 billion 2015
# term-loan facility that was due on 27-Jun-2016.  The result must be expressed
# in *billions* of USD.
# -----------------------------------------------------------------------------


def main():  # noqa: D401
    """Orchestrate tool calls to obtain the final answer and write it out."""

    parser = argparse.ArgumentParser(
        description="Compute the first-installment amount on the 2015 term-loan facility (in billions).",
    )
    parser.add_argument("--output", required=True, help="Path where the answer string will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣ Locate the loan in the database
    # ------------------------------------------------------------------
    loan_id = get_loan_id_by_name_year("term loan", 2015)
    if loan_id is None:
        raise RuntimeError("Unable to find the 2015 term-loan facility in the database.")

    # ------------------------------------------------------------------
    # 2️⃣ Fetch the principal (in billions) and the percentage of the first
    #    installment.
    # ------------------------------------------------------------------
    principal_billion = get_principal_in_billions(loan_id)
    if principal_billion is None:
        raise RuntimeError("Principal amount not found for loan_id=%s" % loan_id)

    first_pct = get_first_installment_percentage(loan_id)
    if first_pct is None:
        raise RuntimeError("First-installment percentage not found for loan_id=%s" % loan_id)

    # ------------------------------------------------------------------
    # 3️⃣ Calculate the cash amount of the first installment.
    # ------------------------------------------------------------------
    installment_billion = calculate_installment_amount(principal_billion, first_pct)

    # ------------------------------------------------------------------
    # 4️⃣ Format and persist the result (three decimal places like the expected
    #    answer "0.024").
    # ------------------------------------------------------------------
    answer_str = f"{installment_billion:.3f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
