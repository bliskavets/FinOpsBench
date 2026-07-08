import argparse
from tools_augmented import (
    list_child_categories,
    get_category_amount,
    calculate_growth_rate,
    format_percentage,
)

"""
correct_plan_augmented.py (FIXED)
================================
Computes the year-over-year growth rate for total Research & Development
expense in 2019 versus 2018 **using only tools from tools_augmented.py**.

Bug-fix rationale
-----------------
In the augmented DB a deliberate noise child category ``rnd_misc_trial`` sits
under the parent ``research_and_development`` but *lacks* a booking for 2019/
2018.  The original implementation tried to fetch an amount for *every* child
and therefore raised a ``ValueError`` when it encountered that missing data.

The corrected plan now:
    1. Enumerates R&D child categories.
    2. Attempts to pull the amount for each one; if that specific year is
       absent we skip the child (it is noise for our purposes).
    3. Sums the available amounts per year.
    4. Calculates and formats the growth rate.

This yields the intended –7.5 % answer.
"""


def total_rnd_amount(year: int) -> float:
    """Return the aggregated R&D spend for *year* summing valid child rows.

    Child categories that do **not** have a direct booking in the requested
    year are silently ignored – they are considered extraneous noise added
    to complicate the environment.
    """

    children = list_child_categories("research_and_development")
    if not children:
        raise RuntimeError("Database schema changed: no children under R&D.")

    total = 0.0
    for child in children:
        try:
            amt = get_category_amount(child, year)
            total += amt
        except ValueError:
            # No booking for this (child, year) ⇒ treat as irrelevant noise.
            continue

    if total == 0:
        raise RuntimeError(
            f"Aggregated total for R&D in {year} is zero – likely a schema/data issue."
        )
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1️⃣  Aggregate per-year totals
    rnd_2019 = total_rnd_amount(2019)
    rnd_2018 = total_rnd_amount(2018)

    # 2️⃣  Compute growth
    growth_decimal = calculate_growth_rate(rnd_2019, rnd_2018)
    answer = format_percentage(growth_decimal)

    # 3️⃣  Persist result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
