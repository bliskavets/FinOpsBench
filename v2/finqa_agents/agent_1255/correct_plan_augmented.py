import argparse

# Import high-level tools exposed to the agent / solver
from tools_augmented import (
    canonical_asset_name,
    year_end_period_id,
    fetch_reported_amount,
    compute_difference,
    format_financial_delta,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Resolve the asset name to its canonical form (defensive step).
    # ------------------------------------------------------------------
    asset_canonical = canonical_asset_name("available-for-sale securities")

    # ------------------------------------------------------------------
    # 2️⃣  Locate the period IDs for year-end 2007 and 2008.
    # ------------------------------------------------------------------
    pid_2007 = year_end_period_id(2007)
    pid_2008 = year_end_period_id(2008)

    # ------------------------------------------------------------------
    # 3️⃣  Pull the reported amounts for those two periods.
    # ------------------------------------------------------------------
    amount_2007 = fetch_reported_amount(asset_canonical, pid_2007)
    amount_2008 = fetch_reported_amount(asset_canonical, pid_2008)

    # ------------------------------------------------------------------
    # 4️⃣  Compute the year-over-year change and format per disclosure style.
    # ------------------------------------------------------------------
    delta = compute_difference(amount_2008, amount_2007)
    answer_str = format_financial_delta(delta)

    # ------------------------------------------------------------------
    # 5️⃣  Persist answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
