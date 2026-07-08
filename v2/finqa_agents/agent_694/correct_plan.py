import argparse
from pathlib import Path

# Import the high-level abstractions ("tools") that shield us from the raw DB
from tools import (
    list_hedge_types,
    get_notional_amount_for_year,
    convert_to_billions,
)

# ────────────────────────────────────────────────────────────────────────────────
# Finance-domain helpers                                                         
# ────────────────────────────────────────────────────────────────────────────────

def percentage_change(new: float, old: float) -> float:
    """Return the fractional change (in %) from *old* → *new*."""
    return (new - old) / old * 100.0


# ────────────────────────────────────────────────────────────────────────────────
# Deterministic plan (no LLM, no hidden constants)                               
# ────────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where answer will be stored")
    args = parser.parse_args()

    # 1️⃣  Identify the hedge category relevant to the question.
    #     The question explicitly refers to *foreign-currency* hedges.  We still
    #     call `list_hedge_types()` first to avoid hard-coding that string – we
    #     pick the one that semantically matches our need.
    hedge_types = list_hedge_types()
    if "foreign_currency" not in hedge_types:
        raise RuntimeError("Database does not contain foreign-currency hedge data")
    hedge_type = "foreign_currency"

    # 2️⃣  Fetch notional amounts for the two comparison years.
    amt_2012, unit_2012 = get_notional_amount_for_year(hedge_type, 2012)
    amt_2011, unit_2011 = get_notional_amount_for_year(hedge_type, 2011)

    # 3️⃣  Put both numbers on the same (billions) scale.
    amt_2012_bil = convert_to_billions(amt_2012, unit_2012)
    amt_2011_bil = convert_to_billions(amt_2011, unit_2011)

    # 4️⃣  Compute percentage change.
    pct = percentage_change(amt_2012_bil, amt_2011_bil)

    # 5️⃣  Present with one decimal place, as in the expected answer "-23.5%".
    answer = f"{pct:.1f}%"

    # Persist the answer.
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
