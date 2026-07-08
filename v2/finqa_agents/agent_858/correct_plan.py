import argparse
from tools import (
    get_adverse_after_tax_impact,
    get_positive_after_tax_impact,
)

"""
correct_plan.py
---------------
Computes the *net* foreign-exchange rate impact on after-tax earnings for 2015.
The net figure is defined as:

    net = positive_impact_2015  –  |adverse_impact_2015|

All magnitudes are expressed in millions of U.S. dollars.
The script retrieves the two individual components via the high-level helper
functions exposed in ``tools.py`` (which themselves abstract away the SQL
layer).  No hard-coded numeric constants from the narrative are used – all
figures are fetched from the synthetic database through the authorised tools.
"""

RISK_TYPE = "foreign exchange rates"
YEAR = 2015


def compute_net_fx_2015() -> int:
    """Return the net foreign-exchange impact for 2015 (in millions)."""
    adverse = get_adverse_after_tax_impact(RISK_TYPE, YEAR)
    positive = get_positive_after_tax_impact(RISK_TYPE, YEAR)

    if adverse is None or positive is None:
        raise ValueError(
            f"Missing data for {RISK_TYPE!r} in {YEAR}. Cannot compute result."
        )

    # The adverse value is stored as a negative integer.  The *magnitude* of the
    # adverse impact is therefore ``abs(adverse)``.
    net = positive - abs(adverse)
    return net


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    net_fx_2015_mn = compute_net_fx_2015()

    # Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(net_fx_2015_mn))


if __name__ == "__main__":
    main()