import argparse
from typing import Dict

from tools_augmented import (
    find_company_by_keyword,
    get_exit_cost_payment_ids,
    get_payment_year,
    get_payment_amount,
)


# ---------------------------------------------------------------------------
# Helper logic (multi-hop on purpose)
# ---------------------------------------------------------------------------

def _locate_pmi_company_id() -> int:
    """Return the *company_id* that corresponds to Philip Morris International.

    The company is searched for by keyword so that the agent (or, in this
    ground-truth script, the deterministic logic) performs an additional hop
    instead of hard-coding the ID.
    """
    matches = find_company_by_keyword("morris")  # returns list of (id, name)
    if not matches:
        raise RuntimeError("PMI not found in companies table.")

    # Among potential matches choose the one whose name contains the full phrase
    # "Philip Morris International" to be extra-defensive.
    for cid, name in matches:
        if "philip morris international" in name.lower():
            return cid

    # Fall back to the first match if the stricter search failed.
    return matches[0][0]


def _collect_payments(company_id: int, start_year: int, end_year: int) -> Dict[int, int]:
    """Return a mapping of year -> amount for the given window (inclusive)."""
    payment_ids = get_exit_cost_payment_ids(company_id, start_year, end_year)
    if not payment_ids:
        raise RuntimeError("No payment records found for given range.")

    year_to_amount: Dict[int, int] = {}
    for pid in payment_ids:
        yr = get_payment_year(pid)
        amt = get_payment_amount(pid)
        if yr is None or amt is None:
            continue  # corrupt row – ignore for safety
        year_to_amount[yr] = amt
    return year_to_amount


def compute_difference_2014_2015() -> int:
    company_id = _locate_pmi_company_id()

    # Retrieve payment amounts for both years via several tool hops
    payments = _collect_payments(company_id, 2014, 2015)

    if 2014 not in payments or 2015 not in payments:
        raise ValueError("Required years missing in payment mapping.")

    return payments[2015] - payments[2014]


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the difference in PMI exit-cost cash payments (2015 − 2014)."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    diff = compute_difference_2014_2015()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(diff))


if __name__ == "__main__":
    main()
