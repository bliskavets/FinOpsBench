import argparse
from pathlib import Path

# Import augmented high-level tools
from tools_augmented import (
    list_subsidiaries_in_region,
    get_statutory_capital_surplus_for_subsidiary,
    get_statutory_net_income_for_subsidiary,
    compute_income_to_capital_ratio,
)


def main(output_path: Path):
    """Derive the 2009 income-to-capital ratio for ALL Bermuda subsidiaries.

    The procedure intentionally mirrors the multi-hop reasoning that an agent is
    expected to perform:
        1. Discover which subsidiaries belong to the Bermuda region.
        2. For each of those subsidiaries, retrieve its 2009 statutory metrics.
        3. Aggregate the values across the region (sum).
        4. Compute the ratio and save as a percentage string.
    """

    target_region = "Bermuda"
    fiscal_year = 2009

    # ------------------------------------------------------------------
    # 1) Discover subsidiaries operating in Bermuda
    # ------------------------------------------------------------------
    bermuda_subs = list_subsidiaries_in_region(target_region)
    if not bermuda_subs:
        raise RuntimeError("No Bermuda subsidiaries found – database inconsistent.")

    # ------------------------------------------------------------------
    # 2) Gather each subsidiary's 2009 capital & net income
    # ------------------------------------------------------------------
    total_capital = 0.0
    total_income = 0.0
    for sub in bermuda_subs:
        capital = get_statutory_capital_surplus_for_subsidiary(sub, fiscal_year)
        income = get_statutory_net_income_for_subsidiary(sub, fiscal_year)
        total_capital += capital
        total_income += income

    # ------------------------------------------------------------------
    # 3) Compute region-level income-to-capital ratio (percentage string)
    # ------------------------------------------------------------------
    ratio_str = compute_income_to_capital_ratio(total_income, total_capital, as_string=True)

    # ------------------------------------------------------------------
    # 4) Persist answer for evaluator
    # ------------------------------------------------------------------
    with open(output_path, "w") as f:
        f.write(ratio_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute Bermuda income-to-capital ratio (augmented DB)")
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    main(Path(args.output))
