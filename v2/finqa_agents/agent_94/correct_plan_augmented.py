import argparse
from typing import List

from tools_augmented import (
    locate_loan_code_by_keywords,
    fetch_principal_value_and_unit,
    convert_amount_to_billions,
    fetch_installment_percentage,
    compute_installment_cash_amount,
)

"""
correct_plan_augmented.py
-------------------------------------
This script demonstrates the *reference solution* for the augmented
synthetic-environment.  It relies EXCLUSIVELY on the public tools exported by
`tools_augmented.py` and therefore represents a plan that any competent agent
could discover.

Steps performed:
 1.   locate_loan_code_by_keywords() – fuzzy search to obtain the loan_code.
 2.   fetch_principal_value_and_unit() – grab raw principal amount + unit.
 3.   convert_amount_to_billions() – normalise the principal to billions USD.
 4.   fetch_installment_percentage() – read the percentage for installment #1.
 5.   compute_installment_cash_amount() – compute cash amount (billions).
 6.   Format to three decimal places and persist to the `--output` path.

Expected final answer for the prompt question is: 0.024  (billions)
"""


# -----------------------------------------------------------------------------
# Helper – pick the *single* loan_code from the list that matches TL2015 logic
# -----------------------------------------------------------------------------

def _select_target_loan(codes: List[str]) -> str:
    """Return the loan_code that corresponds to the 2015 Term Loan Facility.

    Heuristic:  choose the code that contains "2015" if available; otherwise
    fall back to the first element.
    """
    for code in codes:
        if "2015" in code:
            return code
    if not codes:
        raise RuntimeError("No loan codes supplied to _select_target_loan().")
    return codes[0]


# -----------------------------------------------------------------------------
# Main orchestrator
# -----------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(
        description="Compute the amount of the first installment (in billions) of the $1.9B 2015 Term Loan Facility.",
    )
    parser.add_argument("--output", required=True, help="File where the answer string will be written.")
    args = parser.parse_args()

    # 1️⃣ Identify the loan_code
    possible_codes = locate_loan_code_by_keywords("term loan", start_year=2015)
    if not possible_codes:
        raise RuntimeError("Unable to locate any term-loan starting in 2015 via the tool.")
    loan_code = _select_target_loan(possible_codes)

    # 2️⃣ Retrieve principal amount & unit
    principal_tuple = fetch_principal_value_and_unit(loan_code)
    if principal_tuple is None:
        raise RuntimeError(f"Principal not found for loan_code={loan_code}.")
    amount_raw, unit = principal_tuple

    # 3️⃣ Convert to billions
    principal_billion = convert_amount_to_billions(amount_raw, unit)

    # 4️⃣ Get percentage of the *first* installment
    pct = fetch_installment_percentage(loan_code, installment_no=1)
    if pct is None:
        raise RuntimeError("First-installment percentage missing for loan_code=%s" % loan_code)

    # 5️⃣ Compute cash amount (billions)
    installment_billion = compute_installment_cash_amount(principal_billion, pct)

    # 6️⃣ Format & persist (three decimal places)
    answer_str = f"{installment_billion:.3f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
