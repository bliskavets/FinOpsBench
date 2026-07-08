import argparse
from tools_augmented import (
    get_risk_id,
    get_year_id,
    get_impact_type_id,
    get_impact_amount,
)

"""
correct_plan_augmented.py
-------------------------
Derives the **net** foreign-exchange after-tax impact for 2015 (in millions of
USD) by navigating the *augmented* synthetic database through the higher-level
helpers exposed in ``tools_augmented.py``.  Each helper delivers only one piece
of the puzzle, compelling a multi-step retrieval chain:

    1. Translate the textual descriptors (risk name, year, impact label)
       into their respective surrogate keys.
    2. Fetch the signed numeric amounts for both the adverse *and* positive
       impact lines.
    3. Compute the net figure as:

           net = positive_impact  –  |adverse_impact|

No hard-coded monetary values appear in the script; everything is sourced via
API-level calls to the authorised toolkit.
"""

RISK_NAME = "foreign exchange rates"
YEAR = 2015


def compute_net_fx_2015() -> int:
    """Return the net FX after-tax impact for 2015 (millions USD)."""

    # ------------------------------------------------------------------
    # 1) Resolve natural keys ➔ surrogate IDs
    # ------------------------------------------------------------------
    risk_id = get_risk_id(RISK_NAME)
    if risk_id is None:
        raise ValueError(f"Risk name {RISK_NAME!r} not found in DB")

    year_id = get_year_id(YEAR)
    if year_id is None:
        raise ValueError(f"Year {YEAR} not present in DB")

    adverse_type_id = get_impact_type_id("adverse")
    positive_type_id = get_impact_type_id("positive")
    if adverse_type_id is None or positive_type_id is None:
        raise RuntimeError("Impact-type IDs missing from DB schema")

    # ------------------------------------------------------------------
    # 2) Retrieve the numeric figures (signed integers, millions USD)
    # ------------------------------------------------------------------
    adverse_amt = get_impact_amount(risk_id, year_id, adverse_type_id)
    positive_amt = get_impact_amount(risk_id, year_id, positive_type_id)

    if adverse_amt is None or positive_amt is None:
        raise ValueError("Incomplete data for computing the net impact")

    # ------------------------------------------------------------------
    # 3) Compute net: positive minus absolute adverse magnitude
    # ------------------------------------------------------------------
    net_amt = positive_amt - abs(adverse_amt)
    return net_amt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to write the computed answer"
    )
    args = parser.parse_args()

    result = compute_net_fx_2015()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(result))


if __name__ == "__main__":
    main()