import argparse

from tools_augmented import (
    find_company_id,
    get_commitment_type_id,
    get_schedule_amount,
    total_commitment_amount,
)


# -----------------------------------------------------------------------------
# Helper utilities
# -----------------------------------------------------------------------------

def compute_percentage(part: float, whole: float) -> str:
    """Return an integer percentage string such as "47%".

    The problem statement (and the non-augmented solution) rounds to the
    nearest whole number.  We replicate that behaviour here.
    """
    if whole == 0 or whole is None or part is None:
        raise ValueError("Invalid input values for percentage computation")

    pct = round((part / whole) * 100)
    return f"{pct}%"


# -----------------------------------------------------------------------------
# Core logic that chains several tool calls (multi-hop reasoning)
# -----------------------------------------------------------------------------

def solve() -> str:
    """Compute the answer to: "What percentage of capital leases are due in 2016?"""  # noqa: E501

    # 1. Resolve the internal company ID for NIKE, Inc.
    company_name = "NIKE, Inc."
    company_id = find_company_id(company_name)
    if company_id is None:
        raise RuntimeError(f"Company '{company_name}' not found in DB")

    # 2. Obtain the commitment_type_id for the description "capital leases"
    desc = "capital leases"
    ctype_id = get_commitment_type_id(company_id, desc)
    if ctype_id is None:
        raise RuntimeError("Capital-leases commitment type not present for NIKE")

    # 3. Fetch the numeric amount scheduled specifically for fiscal year 2016
    amount_2016 = get_schedule_amount(ctype_id, 2016)

    # 4. Fetch the total scheduled amount across *all* fiscal years
    total_amount = total_commitment_amount(ctype_id)

    # 5. Compute the requested percentage (rounded to whole number)
    answer = compute_percentage(amount_2016, total_amount)
    return answer


# -----------------------------------------------------------------------------
# Script entry-point (CLI wrapper)
# -----------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute answer for: What percentage of capital leases are due in 2016?"
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    result = solve()
    with open(args.output, "w") as fp:
        fp.write(result)
