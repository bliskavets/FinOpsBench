import argparse

from tools_augmented import (
    list_available_segments,
    resolve_segment_alias,
    get_financial_metric,
    calculate_percentage_change,
)


"""
Correct plan (augmented environment)
===================================
Goal:  "what was the percentage change in operating income from 2005 to 2006?"

We purposefully go through several hops to mirror how an agent would need to
reason with the available tools:

1. The real business segment is *Transaction Processing Services* (TPS).  We
   pretend we only know the common alias "tps".  Therefore, first resolve the
   alias to the canonical segment name with `resolve_segment_alias()`.

2. With the canonical name in hand, retrieve the *operating_income* metric for
   2006 and 2005 via `get_financial_metric()`.

3. Finally, derive the requested percentage change using the arithmetic helper
   `calculate_percentage_change()`.

No hidden constants – every numeric value is fetched from the DB through the
public tools.
"""

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in operating income from 2005 to 2006 using AUGMENTED tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # --- Step 1: Resolve business segment via an alias to demonstrate multi-hop usage
    segment_alias = "tps"  # common shorthand for Transaction Processing Services
    segment_name = resolve_segment_alias(segment_alias)
    if not segment_name:
        raise RuntimeError(f"Could not resolve segment alias '{segment_alias}'.")

    # --- Step 2: Pull the raw operating income figures for the two years
    metric_name = "operating_income"
    op_income_2006 = get_financial_metric(segment_name, metric_name, 2006)
    op_income_2005 = get_financial_metric(segment_name, metric_name, 2005)

    if op_income_2006 is None or op_income_2005 is None:
        raise RuntimeError("Required operating income data missing from the database.")

    # --- Step 3: Compute the percentage change
    answer = calculate_percentage_change(op_income_2006, op_income_2005, digits=0)

    # --- Output
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
