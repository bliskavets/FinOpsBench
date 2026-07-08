import argparse

# Import only through the public tool API exposed to the agent
from tools_augmented import (
    list_all_segment_names,
    get_segment_id_by_name,
    get_segment_net_sales,
    get_segment_share_fraction,
    multiply_numbers,
    percentage_change,
)

"""
correct_plan_augmented.py
~~~~~~~~~~~~~~~~~~~~~~~~~
Gold (reference) chain-of-thought for the *augmented* environment.  It solves

    "Did consolidated net sales grow from 2007 to 2009 and what was this growth in a percentage?"

using *only* the officially exposed tools contained in `tools_augmented.py`.
The augmented DB no longer stores consolidated figures directly usable for the
answer; instead they must be *derived* in three conceptual hops:

1. Discover the internal `segment_id` for the **Enterprise Mobility Solutions**
   (EMS) segment.  We do that through the helper `get_segment_id_by_name`.
2. Retrieve the EMS segment’s net-sales numbers for 2007 and 2009.
3. Retrieve what fraction of consolidated net sales those amounts represented
   in the same years.
4. Multiply to reconstruct a proxy for consolidated net sales in the two
   years.
5. Compute the percentage change.  If it is positive → “yes”, otherwise “no”.
6. Write the formatted answer to the path supplied via `--output`.

The formatter must match the evaluation string exactly, namely:

    "yes , 38.2%"

Note: we round to *one* decimal place, replicating the behaviour of the initial
(correct) environment.
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the Enterprise Mobility Solutions segment_id
    # ------------------------------------------------------------------
    # We search by partial name to purposefully exercise the discovery tools.
    segment_id = get_segment_id_by_name("Enterprise Mobility Solutions")

    # ------------------------------------------------------------------
    # 2) Retrieve segment net-sales for 2007 and 2009
    # ------------------------------------------------------------------
    seg_sales_2007 = get_segment_net_sales(segment_id, 2007)
    seg_sales_2009 = get_segment_net_sales(segment_id, 2009)

    # ------------------------------------------------------------------
    # 3) Retrieve segment share fractions for the same years
    # ------------------------------------------------------------------
    share_2007 = get_segment_share_fraction(segment_id, 2007)
    share_2009 = get_segment_share_fraction(segment_id, 2009)

    # ------------------------------------------------------------------
    # 4) Reconstruct consolidated net-sales proxies
    # ------------------------------------------------------------------
    cons_2007 = multiply_numbers(seg_sales_2007, share_2007)
    cons_2009 = multiply_numbers(seg_sales_2009, share_2009)

    # ------------------------------------------------------------------
    # 5) Compute growth percentage & decide direction
    # ------------------------------------------------------------------
    growth_pct = percentage_change(cons_2007, cons_2009)
    increased = growth_pct > 0

    # Round to one decimal place per requirements
    growth_str = f"{round(growth_pct, 1)}%"
    answer = f"{'yes' if increased else 'no'} , {growth_str}"

    # ------------------------------------------------------------------
    # 6) Persist answer for the evaluator
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
