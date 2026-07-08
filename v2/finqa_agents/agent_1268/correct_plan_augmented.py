import argparse
from typing import Dict, List

from tools_augmented import (
    filter_investments,
    list_fiscal_years_for_investment,
    get_closing_amount,
    sum_amounts,
    compute_difference,
)


def aggregate_amounts_by_year(investment_ids: List[int]) -> Dict[int, int]:
    """Return a mapping {fiscal_year -> aggregated_closing_amount_thousands}
    for the provided *investment_ids*.
    """
    # Discover the full set of fiscal years that appear across the given investments
    all_years: set[int] = set()
    for inv_id in investment_ids:
        years = list_fiscal_years_for_investment(inv_id)
        all_years.update(years)

    # For each year, sum the closing amounts across *all* relevant investments
    year_to_sum: Dict[int, int] = {}
    for year in sorted(all_years):
        amounts: List[int] = []
        for inv_id in investment_ids:
            try:
                amt = get_closing_amount(inv_id, year)
                amounts.append(amt)
            except ValueError:
                # This investment has no position for the given year -> skip
                pass
        year_to_sum[year] = sum_amounts(amounts)
    return year_to_sum


def main():
    """Compute the net change (2009 − 2008) in the carrying amount of minority
    cost-method equity investments in non-publicly traded securities.
    
    The calculation follows these logical steps using the *augmented* tool set:
        1. Select the universe of investments that are BOTH (a) non-publicly
           traded AND (b) accounted for using the cost method.
        2. For that restricted universe, aggregate each investment’s closing
           amount per fiscal year.
        3. Derive the oldest and newest fiscal year in that aggregated series
           (expected to be 2008 and 2009 in the synthetic DB).
        4. Compute the net change as `newer_amount − older_amount`.
    """

    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – compute net change using multi-hop tool calls.")
    parser.add_argument("--output", required=True, help="Path to file where the final answer will be written")
    args = parser.parse_args()

    # 1. Identify relevant investment_ids
    relevant_ids = filter_investments(
        liquidity="non_publicly_traded", accounting_method="cost"
    )
    if not relevant_ids:
        raise RuntimeError("No investments matched the required non-public cost-method criteria.")

    # 2. Aggregate closing amounts (thousands USD) by fiscal year across those IDs
    year_totals = aggregate_amounts_by_year(relevant_ids)
    if len(year_totals) < 2:
        raise RuntimeError("Need at least two fiscal years to compute a net change.")

    # 3. Determine chronological order
    older_year = min(year_totals.keys())
    newer_year = max(year_totals.keys())
    older_amount = year_totals[older_year]
    newer_amount = year_totals[newer_year]

    # 4. Compute net change (newer – older)
    net_change = compute_difference(newer_amount, older_amount)

    # 5. Persist the result
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
