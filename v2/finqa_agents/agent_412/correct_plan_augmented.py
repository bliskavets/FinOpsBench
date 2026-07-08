import argparse
from typing import List

from tools_augmented import (
    list_instruments_by_rate_type,
    list_instruments_maturing_in,
    aggregate_payments,
    compute_ratio,
)


def intersect(a: List[str], b: List[str]) -> List[str]:
    """Return the intersection of two lists preserving the order of *a*."""
    b_set = set(b)
    return [x for x in a if x in b_set]


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the ratio of floating-rate note payments due in 2016 "
            "to those due in 2017 using the augmented tool set."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify all instruments that have a *floating* rate type.
    # ------------------------------------------------------------------
    floating_instruments = list_instruments_by_rate_type("floating")

    # ------------------------------------------------------------------
    # 2. Within those, find instruments that mature in 2016 and 2017.
    #    (The question is specifically about the floating-rate notes whose
    #     payments are due in those years.)
    # ------------------------------------------------------------------
    mature_2016 = intersect(floating_instruments, list_instruments_maturing_in(2016))
    mature_2017 = intersect(floating_instruments, list_instruments_maturing_in(2017))

    # ------------------------------------------------------------------
    # 3. Sum the scheduled payments for each cohort in its respective year.
    # ------------------------------------------------------------------
    total_2016 = aggregate_payments(mature_2016, 2016)
    total_2017 = aggregate_payments(mature_2017, 2017)

    # ------------------------------------------------------------------
    # 4. Compute the requested ratio and format to two decimals.
    # ------------------------------------------------------------------
    ratio = compute_ratio(total_2016, total_2017)
    answer = f"{ratio:.2f}"

    # ------------------------------------------------------------------
    # 5. Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
