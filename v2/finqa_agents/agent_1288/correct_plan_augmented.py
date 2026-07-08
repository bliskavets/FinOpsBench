import argparse

# ---------------------------------------------------------------------------
# correct_plan_augmented.py  (Step 7)
# ---------------------------------------------------------------------------
# Reference implementation that follows the *augmented* chain of tools exposed
# in tools_augmented.py to compute the answer to the question
#
#   "What portion of the IPO net proceeds was used for redemptions of class B
#    and class C (series I) common stock on March 2008?"
#
# The chain intentionally touches several helper utilities so that an agent
# must perform multiple hops (IPO id lookup ➜ proceeds fetch ➜ redemption id
# discovery ➜ per-id filtering ➜ summation ➜ percentage calculation).
# ---------------------------------------------------------------------------

from tools_augmented import (
    get_company_ipo_id,
    get_ipo_net_proceeds_billion,
    find_redemption_ids,
    get_redemption_meta,
    sum_amounts,
    calculate_percentage,
)


def compute_answer() -> str:
    """Carry out the full reasoning chain and return the final answer string."""
    # 1) Identify Visa's IPO row and fetch its primary key
    ipo_id = get_company_ipo_id("Visa Inc.")

    # 2) Retrieve the net IPO proceeds (in billions USD)
    net_proceeds_bil = get_ipo_net_proceeds_billion(ipo_id)

    # 3) Locate *all* redemption events that occurred during March-2008
    redemption_ids = find_redemption_ids(
        ipo_id,
        start_date="2008-03-01",
        end_date="2008-03-31",
    )

    # 4) From those events, keep only the class B and class C (series I)
    #    redemptions, and collect their cash outflow figures
    outflow_amounts = []  # list[float]
    for rid in redemption_ids:
        meta = get_redemption_meta(rid)
        cls = meta["share_class"]
        series = meta["series"]
        if cls == "B" or (cls == "C" and series == "I"):
            outflow_amounts.append(meta["cash_outflow_billion"])

    if not outflow_amounts:
        raise RuntimeError("Expected redemption rows not found for March-2008.")

    # 5) Aggregate the (negative) cash outflows
    total_outflow_bil = sum_amounts(outflow_amounts)  # will be negative

    # 6) Convert to percentage of net proceeds  (use absolute value of part)
    answer_str = calculate_percentage(total_outflow_bil, net_proceeds_bil)

    return answer_str


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
