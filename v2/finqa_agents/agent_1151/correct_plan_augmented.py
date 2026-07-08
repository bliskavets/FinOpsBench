import argparse

from tools_augmented import (
    get_financial_item_id,
    get_yearly_amount_thousands,
    convert_units,
    get_amortisation_schedule_id,
    get_amortisation_expense_millions,
    add_numbers,
)

"""
correct_plan_augmented.py
=========================
Derives the accumulated amortisation balance that will exist at 31-Dec-2006
assuming the intangible assets will continue to be amortised (no disposals).

The path deliberately touches several abstraction layers so that an agent must
chain multiple tool invocations.

Steps
-----
1. Translate the human-readable financial item name ("Accumulated Amortisation")
   to its surrogate `item_id`.
2. Obtain the closing 2005 balance for that item (stored in *thousands* of $).
3. Convert the 2005 balance from thousands → millions so it can be summed with
   the forecast, which is already expressed in millions.
4. Translate the amortisation schedule description ("Intangible Assets
   Amortisation Forecast") to its `schedule_id`.
5. Fetch the forecast amortisation expense for 2006 (millions of $).
6. Add the 2005 closing balance (millions) and the 2006 expense (millions).
7. Output the resulting 2006 accumulated amortisation, rounded to one decimal
   place.
"""


def main():
    parser = argparse.ArgumentParser(
        description="Compute accumulated amortisation at the end of 2006 via augmented tools"
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1 – financial item id
    acc_amort_item_id = get_financial_item_id("Accumulated Amortisation")

    # Step 2 – raw amount for 2005 (thousands of $)
    acc_2005_thousands = get_yearly_amount_thousands(year=2005, item_id=acc_amort_item_id)

    # Step 3 – convert thousands → millions (rounded to 1 dp)
    acc_2005_millions = convert_units(acc_2005_thousands, from_unit="thousands", to_unit="millions", rounding=1)

    # Step 4 – amortisation schedule id
    intang_sched_id = get_amortisation_schedule_id("Intangible Assets Amortisation Forecast")

    # Step 5 – forecast expense for 2006 (millions)
    exp_2006_millions = get_amortisation_expense_millions(schedule_id=intang_sched_id, year=2006)

    # Step 6 – combine
    acc_2006_millions = add_numbers(acc_2005_millions, exp_2006_millions)

    # Step 7 – final answer (round just in case)
    answer = round(acc_2006_millions, 1)

    with open(args.output, "w") as fp:
        fp.write(str(answer))


if __name__ == "__main__":
    main()
