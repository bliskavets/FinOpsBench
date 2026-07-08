import argparse
from typing import List, Tuple

# Import the *augmented* tool-set (these are the only primitives we allow
# ourselves – no direct SQL access).
from tools_augmented import (
    list_all_instruments,
    get_maturity_amount_for_instrument,
    get_total_debt_maturities,
)


def compute_thereafter_total(instruments: List[Tuple[int, str, str]]) -> int:
    """Aggregate the principal (in thousands USD) scheduled to mature *after* 2011.

    The 10-K groups everything beyond 2011 into a single bucket labelled
    "thereafter".  We therefore need to query each instrument for that bucket
    and sum the results.
    """
    total = 0
    for inst_id, _name, _type in instruments:
        amt = get_maturity_amount_for_instrument(inst_id, "thereafter")
        total += amt
    return total


def main():
    parser = argparse.ArgumentParser(description="Compute answer using augmented tools")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover all financing instruments present in the database
    # ------------------------------------------------------------------
    instruments = list_all_instruments()  # → List[(id, name, type)]

    # ------------------------------------------------------------------
    # 2. Aggregate their exposure in the *thereafter* bucket (post-2011)
    # ------------------------------------------------------------------
    thereafter_total = compute_thereafter_total(instruments)  # in thousands

    # ------------------------------------------------------------------
    # 3. Obtain the disclosed grand total of all maturities (denominator)
    # ------------------------------------------------------------------
    grand_total = get_total_debt_maturities()  # in thousands

    # ------------------------------------------------------------------
    # 4. Compute the percentage and format per filing convention (1 decimal)
    # ------------------------------------------------------------------
    pct = thereafter_total / grand_total * 100
    answer = f"{pct:.1f}%"

    # ------------------------------------------------------------------
    # 5. Persist result so the evaluation harness can pick it up
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
