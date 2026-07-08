import argparse
from tools_augmented import (
    list_revenue_sources,
    get_revenue_amount,
    list_investments_by_type,
    get_investment_gain,
)

###############################################################################
# Correct plan (augmented version)                                            #
###############################################################################
# We purposefully use several tools – even when the outcome could be obtained #
# with fewer direct queries – to demonstrate a full multi-hop reasoning chain #
# that an agent is expected to replicate.                                     #
###############################################################################


def _find_equity_revenue_2017() -> float:
    """Step 1 – From the list of *all* revenue sources recorded for 2017 pick
    the one that corresponds to net revenues from equity securities and fetch
    its amount (in billions)."""
    sources_2017 = list_revenue_sources(2017)

    # The wording in the scenario/table uses exactly this label – we therefore
    # look for it.  An agent would need to inspect the list first; we do this
    # programmatically here.
    target_label = "net_revenues_from_equity_securities"
    if target_label not in sources_2017:
        raise ValueError("Expected revenue source label missing from DB – check generator!")

    return get_revenue_amount(2017, target_label)


def _compute_private_equity_gains_2017() -> float:
    """Step 2 – Identify every *private_equity* investment and sum their gains
    for 2017 (values are stored individually in a different table)."""
    private_eq_ids = list_investments_by_type("private_equity")
    if not private_eq_ids:
        raise ValueError("Database contains no private-equity investments – cannot continue.")

    total_gain = 0.0
    for inv_id in private_eq_ids:
        gain = get_investment_gain(inv_id, 2017)
        total_gain += gain
    return total_gain


def compute_answer() -> str:
    """Overall reasoning chain combining the two intermediate results."""
    equity_revenue = _find_equity_revenue_2017()
    private_eq_gain = _compute_private_equity_gains_2017()

    final = equity_revenue + private_eq_gain
    # Present with one decimal place as in the reference answer ("8.4")
    return f"{final:.1f}"


def main():
    parser = argparse.ArgumentParser(
        description="Correct augmented plan for GS question – uses tools_augmented"
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()