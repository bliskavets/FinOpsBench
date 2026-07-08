import argparse
from typing import List

from tools_augmented import (
    find_obligation_categories,
    get_obligation_total_by_category,
    get_total_contractual_obligations,
    compute_percentage,
)


def _resolve_operating_leases_category() -> str:
    """Search the DB for a category whose name matches our target pattern."""
    # 1) Discover every category whose name mentions "operating leases".
    candidates: List[str] = find_obligation_categories("operating leases")

    # 2) Among those, pick the one that also contains the keyword
    #    "noncancelable" – this is the canonical row we need.
    for name in candidates:
        if "noncancelable" in name.lower():
            return name

    raise RuntimeError(
        "Could not locate the obligation category for non-cancelable operating leases."
    )


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute what percent of total contractual obligations is "
            "represented by non-cancelable operating leases using augmented tools."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Resolve the exact category name for operating leases.
    # ------------------------------------------------------------------
    leases_category = _resolve_operating_leases_category()

    # ------------------------------------------------------------------
    # Step 2: Fetch the total amount for that category.
    # ------------------------------------------------------------------
    leases_total = get_obligation_total_by_category(leases_category)
    if leases_total is None:
        raise RuntimeError(
            f"Database did not return a total amount for category '{leases_category}'."
        )

    # ------------------------------------------------------------------
    # Step 3: Obtain the *overall* total of contractual obligations.
    # ------------------------------------------------------------------
    overall_total = get_total_contractual_obligations()
    if overall_total is None:
        raise RuntimeError("Failed to retrieve the roll-up total of contractual obligations.")

    # ------------------------------------------------------------------
    # Step 4: Compute the percentage.
    # ------------------------------------------------------------------
    answer = compute_percentage(leases_total, overall_total, round_to_int=True)

    # ------------------------------------------------------------------
    # Step 5: Persist answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
