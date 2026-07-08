import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Import *only* the abstracted helper tools that an agent will also have
# access to.  The logic below mirrors the reasoning steps a competent agent
# should be able to reproduce when calling those very same tools.
# ---------------------------------------------------------------------------
from tools import (
    get_net_income_change_amount,
    get_net_income_change_direction,
    get_net_revenue,
)

# ---------------------------------------------------------------------------
# Utility helpers used in this reference implementation
# ---------------------------------------------------------------------------

def signed_net_income_change(year: int) -> float:
    """Return the **signed** Net-Income change (in millions USD) for *year*."""
    amt = get_net_income_change_amount(year)
    direction = get_net_income_change_direction(year).lower()
    if direction not in {"increase", "decrease"}:
        raise ValueError(f"Unexpected direction value: {direction}")
    return amt if direction == "increase" else -amt


# ---------------------------------------------------------------------------
# Main solving routine (exactly what an agent should conceptually do)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step-1: fetch signed ΔNet-Income for 2011
    delta_net_income_2011 = signed_net_income_change(2011)  # in millions USD

    # Step-2: fetch Net-Revenue for the same year (denominator)
    net_revenue_2011 = get_net_revenue(2011)  # in millions USD

    # Step-3: compute change in net-income margin (percentage-points)
    change_pp = round((delta_net_income_2011 / net_revenue_2011) * 100, 1)

    # Step-4: persist the answer so that the evaluation harness can compare
    output_path = Path(args.output)
    output_path.write_text(str(change_pp))


if __name__ == "__main__":
    main()
