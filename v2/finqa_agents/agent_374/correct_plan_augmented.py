import argparse

from tools_augmented import (
    lookup_company_id,
    get_dividend_amount,
    compute_percentage_change,
)

# ---------------------------------------------------------------------------
# Correct plan (augmented environment)
# ---------------------------------------------------------------------------
# Steps an agent – or in this case, this oracle script – must follow:
#   1. Resolve the internal company id for "Celanese Corporation" present in the
#      scenario narrative.  This prevents us from hard-coding the id which may
#      differ run-to-run depending on how the DB was seeded.
#   2. Using that id, fetch the *cash* dividend amounts for fiscal-year 2009 and
#      2010.
#   3. Compute the percentage growth from 2009 → 2010.
#   4. Format the result with a single decimal place followed by a percent sign.
# ---------------------------------------------------------------------------

def main() -> str:
    # 1️⃣  Resolve company id for the narrative company name
    company_name = "Celanese Corporation"
    cel_id = lookup_company_id(company_name)

    # 2️⃣  Pull the required cash-dividend amounts
    amt_2009 = get_dividend_amount(cel_id, 2009, dividend_type="cash")
    amt_2010 = get_dividend_amount(cel_id, 2010, dividend_type="cash")

    # 3️⃣  Compute growth rate
    growth_pct = compute_percentage_change(amt_2009, amt_2010)

    # 4️⃣  Return nicely formatted answer
    return f"{growth_pct:.1f}%"


# ---------------------------------------------------------------------------
# CLI entry-point – used by the evaluation harness
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where to write the answer")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)
