import argparse
from tools_augmented import (
    list_all_obligations,
    get_total_amount_for_obligation,
    calculate_percentage,
)

def _find_exact_name(target_keyword: str) -> str:
    """Return the *exact* obligation name that matches the target keyword.

    Because the augmented DB contains extra obligations (including distractors),
    we first fetch the universe of obligation names and then determine which
    one corresponds to the keyword we care about (case-insensitive exact match).
    """
    keyword_lc = target_keyword.lower()
    for name in list_all_obligations():
        if name.lower() == keyword_lc:
            return name
    raise ValueError(f"Obligation with keyword '{target_keyword}' not found.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of total contractual cash obligations represented by operating leases using augmented tools."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover the proper obligation names present in the database.
    # ------------------------------------------------------------------
    operating_leases_name = _find_exact_name("operating leases")
    total_cash_name = _find_exact_name("total contractual cash obligations")

    # ------------------------------------------------------------------
    # 2. Retrieve TOTAL period amounts for each obligation.
    # ------------------------------------------------------------------
    operating_leases_total = get_total_amount_for_obligation(operating_leases_name)
    total_contractual_cash = get_total_amount_for_obligation(total_cash_name)

    # ------------------------------------------------------------------
    # 3. Compute the percentage & format the answer as an integer percentage.
    # ------------------------------------------------------------------
    pct_val = calculate_percentage(operating_leases_total, total_contractual_cash, decimals=0)
    answer = f"{int(pct_val)}%"

    # ------------------------------------------------------------------
    # 4. Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
