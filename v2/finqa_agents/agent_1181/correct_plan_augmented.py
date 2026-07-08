import argparse
from tools_augmented import list_components_in_group, get_aoci_value

"""correct_plan_augmented.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Deterministic reference solution for the **augmented** environment.

Goal
-----
Answer the question:
    "what was the net three-year change in the AOCI balance for all derivatives
    and marketable securities?"

Interpretation
--------------
"All derivatives and marketable securities" corresponds to the database group
code ``'DMS'`` (Derivatives & Marketable Securities).  The three-year horizon is
from 31-Dec-2014 to 31-Dec-2017, therefore the desired quantity is::

    total_DMS_2017 − total_DMS_2014

The augmented environment purposely splits the total into three separate
components stored in the ``aoci_values`` table.  The reference plan therefore
requires multiple tool invocations:

1. Discover the component codes that belong to group **DMS** via
   ``list_components_in_group``.
2. For each component code, fetch the amount for 2014 and 2017 using
   ``get_aoci_value``.
3. Aggregate per-year totals in Python.
4. Subtract to obtain the net change.

All monetary amounts are stored in **thousands** of USD in the DB; the final
answer must be reported in the same unit (an integer string).
"""

GROUP_CODE = "DMS"
START_YEAR = 2014
END_YEAR = 2017


def compute_group_total(year: int, group_code: str) -> int:
    """Return the sum of all component amounts for *group_code* in *year*."""
    total = 0
    for component_code, _ in list_components_in_group(group_code):
        total += get_aoci_value(year, component_code)
    return total


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # Step 1: aggregate year-end balances for the target group
    # --------------------------------------------------------------
    start_balance = compute_group_total(START_YEAR, GROUP_CODE)
    end_balance = compute_group_total(END_YEAR, GROUP_CODE)

    # --------------------------------------------------------------
    # Step 2: compute the net three-year change
    # --------------------------------------------------------------
    net_change = end_balance - start_balance  # still in thousands USD

    # --------------------------------------------------------------
    # Step 3: persist result as a plain integer string
    # --------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()