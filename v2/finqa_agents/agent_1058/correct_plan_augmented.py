import argparse

from tools_augmented import (
    get_total_enforceable_by_period,
    PERIODS,
)

"""correct_plan_augmented.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Reference implementation that solves the augmented environment by
leveraging ONLY the public tools in *tools_augmented.py*.

Task
----
Compute:
    percentage = (payments deferred until *After 2023*) / (total enforceable
                  contractual obligations) * 100
rounded to two decimal places and presented with a trailing percent sign,
for example "40.31%".

Rationale
~~~~~~~~~
1. Use `get_total_enforceable_by_period()` to obtain the aggregate amount for
   each period.
2. The amount for period "After_2023" serves as the numerator.
3. Sum the amounts for *all* periods to form the denominator.
4. Compute and format the percentage.

This mirrors the multi-step path an autonomous agent should follow while
remaining deterministic and easily testable.
"""


AFTER_2023_PERIOD = "After_2023"  # constant for clarity

def main() -> str:
    # 1) Retrieve enforceable totals for every period
    period_totals = {p: get_total_enforceable_by_period(p) for p in PERIODS}

    # 2) Compute numerator & denominator
    deferred_after_23 = period_totals[AFTER_2023_PERIOD]
    grand_total = sum(period_totals.values())

    if grand_total == 0:
        raise ZeroDivisionError("Total enforceable obligations is zero; cannot compute percentage.")

    pct = round((deferred_after_23 / grand_total) * 100, 2)
    return f"{pct}%"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Calculate percent of payments deferred until after 2023 (augmented DB).")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written.")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
