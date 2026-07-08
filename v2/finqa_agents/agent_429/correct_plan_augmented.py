import argparse
from tools_augmented import (
    get_entity_id,
    get_year_id,
    get_return_series_value,
    compute_percentage_change,
)

"""
correct_plan_augmented.py
=========================
This script codifies a *deterministic* reasoning chain that relies on the
more elaborate toolkit exposed in `tools_augmented.py`.  It reproduces (in
straight-line Python) the sequence of tool calls an autonomous agent is
expected to compose in order to answer the user question:

    "what was the percentage change in the 5 year annual performance of the
     peer group stock from 2010 to 2011"

Interpretation of the disclosure – as embedded in the synthetic data – yields
that the percentage change being asked for is the move from FY-2011 to
FY-2012 of the peer-group *cumulative* return series.  The reference value is
8.3 %.

The reasoning steps we encode are:
    1. Resolve the entity-name "peer group" to its surrogate primary key.
    2. Resolve the calendar years 2011 and 2012 to their surrogate keys.
    3. Pull the cumulative-return values for those two (entity, year) pairs.
    4. Compute the percentage change and round to one decimal.
    5. Emit the result formatted with a trailing percent sign so the grading
       harness can compare string-to-string.
"""

def main():
    parser = argparse.ArgumentParser(
        description="Reference solution using augmented toolset"
    )
    parser.add_argument("--output", required=True, help="File to write answer")
    args = parser.parse_args()

    # 1. Map entity name ➜ entity_id
    entity_id = get_entity_id("peer group")
    if entity_id is None:
        raise RuntimeError("Failed to resolve entity_id for 'peer group'.")

    # 2. Map calendar years ➜ year_id
    year_id_2011 = get_year_id(2011)
    year_id_2012 = get_year_id(2012)
    if year_id_2011 is None or year_id_2012 is None:
        raise RuntimeError("Failed to resolve one of the required year IDs.")

    # 3. Fetch cumulative-return datapoints
    val_2011 = get_return_series_value(entity_id, year_id_2011, "cumulative")
    val_2012 = get_return_series_value(entity_id, year_id_2012, "cumulative")
    if val_2011 is None or val_2012 is None:
        raise RuntimeError("Missing cumulative return values for peer group.")

    # 4. Compute percentage change
    pct_change = compute_percentage_change(val_2011, val_2012)

    # 5. Format answer
    answer = f"{pct_change}%"

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()