import argparse
from typing import Optional

# Import the higher-level abstractions that wrap DB access for the augmented DB
from tools_augmented import (
    get_event_id_by_exact_name,
    get_single_impact_amount,
    compute_net_income_change,
)


# ---------------------------------------------------------------------------
# Core computation helpers
# ---------------------------------------------------------------------------

def get_income_tax_benefit_2011() -> Optional[float]:
    """Locate the IRS settlement event and return its income-tax benefit (in millions)."""
    # 1st hop – identify the exact event.
    event_id = get_event_id_by_exact_name("IRS mark-to-market settlement")
    if event_id is None:
        return None

    # 2nd hop – pull the specific impact amount.
    return get_single_impact_amount(event_id, "income_tax_benefit")


def get_net_income_increase_2011() -> Optional[float]:
    """Compute the Δ net income between 2010 and 2011 (in millions)."""
    return compute_net_income_change(2010, 2011)


def compute_ratio_2011() -> Optional[float]:
    """Return the desired ratio (benefit / increase) rounded to two decimals."""
    benefit = get_income_tax_benefit_2011()
    increase = get_net_income_increase_2011()

    if benefit is None or increase is None or increase == 0:
        return None

    return round(benefit / increase, 2)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of the 2011 income-tax benefit to the increase in net income using the AUGMENTED toolset.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    ratio = compute_ratio_2011()
    if ratio is None:
        raise RuntimeError("Could not compute the ratio – required data missing in the synthetic DB.")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
