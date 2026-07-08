import argparse
from tools_augmented import (
    get_goodwill_allocations_for_company,
    sum_amounts,
    calculate_absolute_difference,
)


def _total_goodwill(company: str) -> int:
    """Helper that wraps the two-hop process needed to obtain total goodwill.

    1. Retrieve the allocation mapping for *company* (tool #1).
    2. Extract the integer amounts and aggregate them via *sum_amounts* (tool #2).
    """
    allocations = get_goodwill_allocations_for_company(company)  # dict {unit: amount}
    return sum_amounts(list(allocations.values()))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the absolute difference between Firth Rixson's and RTI's goodwill (augmented plan)."
    )
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: obtain *total* goodwill recognised for each relevant company
    #         via the helper that internally uses two dedicated tools.
    # ------------------------------------------------------------------
    firth_rixson_total = _total_goodwill("Firth Rixson")
    rti_total = _total_goodwill("RTI")

    # ------------------------------------------------------------------
    # Step-2: compute the required absolute difference using the arithmetic
    #         utility tool.
    # ------------------------------------------------------------------
    difference = calculate_absolute_difference(firth_rixson_total, rti_total)

    # ------------------------------------------------------------------
    # Step-3: persist the result as a plain string (no extra formatting).
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(difference))


if __name__ == "__main__":
    main()
