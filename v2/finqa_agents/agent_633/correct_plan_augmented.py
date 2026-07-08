import argparse

from tools_augmented import (
    get_annual_net_revenue,
    compute_raw_percentage,
    get_elimination_adjustment,
    apply_elimination_adjustment,
)


def main():
    """Derive the percentage share of North-American revenues in 2011.

    The computation purposely mirrors the multi-hop reasoning an agent must
    perform with the augmented toolset:

    1. Fetch the relevant annual revenue figures.
    2. Compute the naïve percentage (part / whole).
    3. Retrieve management’s elimination adjustment for the same year.
    4. Apply the adjustment and round to one decimal place.
    """

    # ------------------------------------------------------------------
    # Step 1: pull the raw revenue numbers (in thousands)
    # ------------------------------------------------------------------
    na_2011 = get_annual_net_revenue("North America", 2011)
    total_2011 = get_annual_net_revenue("Total Net Revenues", 2011)

    # ------------------------------------------------------------------
    # Step 2: compute the naïve percentage share
    # ------------------------------------------------------------------
    raw_pct = compute_raw_percentage(na_2011, total_2011, decimals=3)

    # ------------------------------------------------------------------
    # Step 3: fetch the elimination adjustment applicable for 2011
    # ------------------------------------------------------------------
    elim_adj = get_elimination_adjustment(2011)

    # ------------------------------------------------------------------
    # Step 4: apply the adjustment and round to one decimal place
    # ------------------------------------------------------------------
    final_pct = apply_elimination_adjustment(raw_pct, elim_adj, decimals=1)

    answer = f"{final_pct}%"  # formatted as requested

    # ------------------------------------------------------------------
    # CLI plumbing – write result to --output
    # ------------------------------------------------------------------
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
