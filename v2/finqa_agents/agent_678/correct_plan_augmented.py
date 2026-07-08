import argparse
from tools_augmented import (
    get_entity_id,
    list_debt_instruments,
    get_instrument_maturity,
    calculate_percent_change,
    format_percentage,
)

"""
correct_plan_augmented.py
---------------------------------
Gold reference implementation that solves the task *using only the augmented
tool set*.  The reasoning chain intentionally mirrors what we expect a capable
agent to reconstruct:

1. Look-up the numeric ID for "Citigroup Parent Company".
2. Enumerate every debt instrument issued by that entity.
3. For each relevant year (2010 and 2011) sum the maturity amounts across
   every instrument (some may lack data for a given year; these are skipped).
4. Compute the percentage change from 2010 → 2011.
5. Present the result as a percentage string with one decimal – e.g. "13.3%".
"""

def aggregate_entity_maturity(entity_id: int, year: int) -> int:
    """Return the *total* maturity amount (in millions USD) for the entity.

    The function iterates over all debt instruments belonging to *entity_id*
    and sums their reported maturity amounts for *year*.  Instruments that do
    not have a row for the requested year are silently ignored (this matches
    real-world sparse reporting).
    """
    total = 0
    for instr_id, _ in list_debt_instruments(entity_id):
        try:
            amt = get_instrument_maturity(instr_id, year)
        except ValueError:
            # No data for that instrument/year; safely skip.
            continue
        total += amt
    return total


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    # Step 1. Resolve entity → id
    entity_name = "Citigroup Parent Company"
    entity_id = get_entity_id(entity_name)

    # Step 2/3. Aggregate maturities for 2010 and 2011
    maturity_2010 = aggregate_entity_maturity(entity_id, 2010)
    maturity_2011 = aggregate_entity_maturity(entity_id, 2011)

    # Sanity check (optional – useful during development)
    # Uncomment the assert if you want the script to guarantee expected totals.
    # assert maturity_2010 == 18030 and maturity_2011 == 20435

    # Step 4. Compute percentage change
    pct_change = calculate_percent_change(maturity_2010, maturity_2011)

    # Step 5. Human-friendly formatting
    answer = format_percentage(pct_change)

    # Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
