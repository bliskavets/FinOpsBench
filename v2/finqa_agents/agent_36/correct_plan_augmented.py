import argparse

# High-level tool abstractions purposely provided to the agent
from tools_augmented import (
    get_financial_items_for_category,
    extract_metric,
    calculate_percentage_change,
    round_to_half_percent,
    format_percentage,
)

def main() -> None:
    """Derive the % change in A&E net reserves from 2011 → 2012 using the
    *augmented* tool chain.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Pull *all* A&E line-items for 2012 & 2011 (two separate calls)
    # ------------------------------------------------------------------
    ae_items_2012 = get_financial_items_for_category(2012, "A&E")
    ae_items_2011 = get_financial_items_for_category(2011, "A&E")

    # ------------------------------------------------------------------
    # 2️⃣  Extract the *net_reserves* metric from each dictionary
    # ------------------------------------------------------------------
    net_2012 = extract_metric(ae_items_2012, "net_reserves")
    net_2011 = extract_metric(ae_items_2011, "net_reserves")

    # ------------------------------------------------------------------
    # 3️⃣  Compute the raw percentage change            
    # ------------------------------------------------------------------
    raw_pct = calculate_percentage_change(net_2012, net_2011)

    # ------------------------------------------------------------------
    # 4️⃣  Round to the nearest 0.5-percentage point per company policy
    # ------------------------------------------------------------------
    rounded_pct = round_to_half_percent(raw_pct)

    # ------------------------------------------------------------------
    # 5️⃣  Format as a string with one decimal place and a '%' suffix
    # ------------------------------------------------------------------
    answer = format_percentage(rounded_pct)

    # ------------------------------------------------------------------
    # 6️⃣  Persist the answer for the grader / evaluator
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
