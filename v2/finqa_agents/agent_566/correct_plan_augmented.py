import argparse
from pathlib import Path

# Import augmented, higher-level tools (no raw SQL exposed)
from tools_augmented import (
    list_payment_categories,
    get_category_code,
    list_operating_companies,
    get_company_payments,
)


def _discover_intra_sys_code() -> str:
    """Find the payment *category_code* that corresponds to the intra-system bill
    rerun allocation.  We purposefully avoid hard-coding the code (``INTRA_SYS``)
    so the logic is more general and demonstrates an additional reasoning hop.
    """
    # First, attempt a direct lookup via helper (single hop)
    code = get_category_code("intra-system")
    if code is not None:
        return code

    # Fallback: iterate over all categories and look for a descriptive match
    for cat_code, desc in list_payment_categories():
        if "intra-system" in desc.lower():
            return cat_code

    raise RuntimeError("Could not locate category code for intra-system payments.")


def _find_company(companies: list[str], keyword: str) -> str:
    """Return the *single* company name that contains *keyword* (case-insensitive)."""
    matches = [c for c in companies if keyword.lower() in c.lower()]
    if not matches:
        raise ValueError(f"No company found containing '{keyword}'.")
    if len(matches) > 1:
        raise ValueError(f"Multiple companies match keyword '{keyword}': {matches}")
    return matches[0]


def _get_single_payment(company: str, category_code: str) -> float:
    """Return the *amount* (in millions) for the unique intra-system payment row.

    If more than one row exists, we raise to avoid silent mistakes.  (In the
    augmented DB only one such row exists per company.)
    """
    rows = get_company_payments(company, category_code)
    if not rows:
        raise RuntimeError(f"No payments found for {company} in category {category_code}.")
    if len(rows) > 1:
        raise RuntimeError(
            f"Unexpected: multiple intra-system payments for {company}: {rows}"
        )
    _date, amount = rows[0]
    return amount


def _compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")
    pct = numerator / denominator * 100.0
    return f"{pct:.{decimals}f}%"


def main(output: Path):
    # ------------------------------------------------------------------
    # 1. Determine the relevant *category_code* for intra-system payments
    # ------------------------------------------------------------------
    intra_sys_code = _discover_intra_sys_code()

    # ------------------------------------------------------------------
    # 2. Identify the exact company names present in the DB
    # ------------------------------------------------------------------
    companies = list_operating_companies()
    new_orleans = _find_company(companies, "new orleans")
    texas = _find_company(companies, "texas")

    # ------------------------------------------------------------------
    # 3. Retrieve the payment amounts for each company (in millions)
    # ------------------------------------------------------------------
    new_orleans_amt = _get_single_payment(new_orleans, intra_sys_code)
    texas_amt = _get_single_payment(texas, intra_sys_code)

    # ------------------------------------------------------------------
    # 4. Compute the desired percentage and persist the result
    # ------------------------------------------------------------------
    answer = _compute_percentage(new_orleans_amt, texas_amt, decimals=1)
    output.write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Execute the correct multi-hop plan using augmented tools to solve the Entergy payments task."
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Destination file where the final answer will be written.",
    )
    args = parser.parse_args()
    main(args.output)