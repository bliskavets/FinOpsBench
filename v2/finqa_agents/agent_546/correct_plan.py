import argparse
from typing import List

# Import tools created in step 3
from tools import (
    list_merger_related_debt,
    get_debt_terms,
    compute_annual_interest,
)


def solve_question() -> str:
    """Implements the multi-hop reasoning chain that an agent is expected to
    discover by itself, using only the exposed tools.

    Steps:
        1. Identify all debt instruments linked to the *Certegy* merger via
           `list_merger_related_debt`.
        2. For every such instrument fetch its principal (in millions) and the
           coupon rate using `get_debt_terms`.
        3. Translate each pair (principal, rate) into a yearly interest expense
           with `compute_annual_interest`.
        4. Aggregate across all instruments (there is only one in the current
           dataset, but the code is written generically).

    The expected numeric answer must be returned as a **string** that matches
    the reference answer formatting (single decimal place, no additional text).
    """

    # 1. Locate debt instruments for the Certegy merger
    debt_ids: List[int] = list_merger_related_debt("Certegy")
    if not debt_ids:
        raise RuntimeError("No debt instruments found for merger 'Certegy'.")

    # 2-3. Compute annual interest for each instrument
    total_interest_musd: float = 0.0
    for debt_id in debt_ids:
        terms = get_debt_terms(debt_id)
        interest = compute_annual_interest(
            principal_musd=terms["principal_musd"],
            coupon_percent=terms["coupon_percent"],
        )
        total_interest_musd += interest

    # Round and format to one decimal place just like the reference answer "9.5"
    return f"{total_interest_musd:.1f}"


def main():
    parser = argparse.ArgumentParser(
        description="Compute yearly interest expense associated with the Certegy merger notes using tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path of the file where the computed answer will be written.",
    )
    args = parser.parse_args()

    answer = solve_question()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
