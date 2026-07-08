import argparse
from tools_augmented import (
    list_award_categories,
    get_vested_fair_value,
    add_numbers,
)


def _select_relevant_categories() -> list:
    """Identify which award categories mentioned in the DB correspond to the
    narrative phrase «incentive/performance unit share awards and restricted
    stock/unit awards».

    Heuristic:
        1. The *incentive* part should contain the word "incentive" in its
           machine-readable *name* (the first element returned by
           list_award_categories).
        2. The *restricted stock* part should contain the word "restricted".

    This keeps the code flexible if the numeric identifiers change but the
    naming convention stays similar.
    """

    relevant = []
    for cat in list_award_categories(with_description=False):
        lowered = cat.lower()
        if "incentive" in lowered or "restricted" in lowered:
            relevant.append(cat)
    # Sanity-check: we expect exactly two categories – incentive & restricted
    if len(relevant) != 2:
        raise RuntimeError(
            "Could not uniquely identify the two relevant award categories. "
            f"Found: {relevant}"
        )
    return relevant


def compute_answer() -> str:
    # 1. Determine which categories we need.
    incentive_cat, restricted_cat = sorted(_select_relevant_categories())

    # 2. Retrieve vested fair-value numbers for 2013 and 2012 for *each* category.
    numbers = []
    for yr in (2013, 2012):
        numbers.append(get_vested_fair_value(incentive_cat, yr))
        numbers.append(get_vested_fair_value(restricted_cat, yr))

    # 3. Aggregate – we perform pair-wise additions to showcase multi-hop tool use.
    partial_sum_2013 = add_numbers(numbers[0], numbers[1])  # incentive2013 + restricted2013
    partial_sum_2012 = add_numbers(numbers[2], numbers[3])  # incentive2012 + restricted2012
    grand_total = add_numbers(partial_sum_2013, partial_sum_2012)

    # 4. Convert to canonical string representation (e.g. 118 not 118.0).
    if grand_total.is_integer():
        return str(int(grand_total))
    return str(grand_total)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
