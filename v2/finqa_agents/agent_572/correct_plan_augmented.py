import argparse
from tools_augmented import (
    lookup_metric_id,
    get_metric_value_by_id,
    get_delta_between_years,
    convert_value,
)

def compute_2007_investment_advisory_revenue() -> int:
    """Derive 2007 investment-advisory revenues (in millions of dollars)
    using ONLY the public tools from tools_augmented.py.

    Logical steps (each step corresponds to at least one tool call):
        1. Resolve the internal metric_id for the human label.
        2. Fetch the 2008 revenue figure (value + unit).
        3. Convert that 2008 figure to *millions* so it is commensurable with
           the delta that is stored in millions.
        4. Fetch the absolute year-over-year delta (2008 – 2007).
        5. Algebraically back out the 2007 value:      2007 = 2008 – delta
           Recall the delta is negative because revenues DECREASED in 2008.
    """

    # ------------------------------------------------------------------
    # 1. Metric ID resolution (adds an indirection hop).
    # ------------------------------------------------------------------
    metric_id = lookup_metric_id("investment_advisory_revenue")

    # ------------------------------------------------------------------
    # 2. 2008 value retrieval (value + unit).
    # ------------------------------------------------------------------
    value_2008, unit_2008 = get_metric_value_by_id(2008, metric_id)

    # ------------------------------------------------------------------
    # 3. Unit normalisation → millions of dollars.
    # ------------------------------------------------------------------
    value_2008_mn = convert_value(value_2008, from_unit=unit_2008, to_unit="million")

    # ------------------------------------------------------------------
    # 4. Fetch the YOY delta (already expressed in millions).
    # ------------------------------------------------------------------
    delta_07_08, delta_unit = get_delta_between_years(metric_id, 2007, 2008)

    if delta_unit != "million":
        # Guard for future schema changes.
        delta_07_08 = convert_value(delta_07_08, from_unit=delta_unit, to_unit="million")

    # ------------------------------------------------------------------
    # 5. Algebra –  delta = 2008 − 2007   ⇒   2007 = 2008 − delta
    # ------------------------------------------------------------------
    value_2007_mn = value_2008_mn - delta_07_08

    return int(round(value_2007_mn))


def main():
    parser = argparse.ArgumentParser(description="Compute 2007 investment advisory revenues via augmented tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    answer = compute_2007_investment_advisory_revenue()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
