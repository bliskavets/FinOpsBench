import argparse
from typing import List

from tools_augmented import (
    get_date_id,
    list_instrument_ids_for_metric_on_date,
    get_impact_value,
)

def compute_total_fair_value(date_iso: str) -> float:
    """Compute the total *fair-value* impact across *all* instruments on a date.

    The augmented DB is organised as a star-schema, so we need to:
      1. Resolve the ISO date (YYYY-MM-DD) into its surrogate *date_id*.
      2. Retrieve every *instrument_id* that has a `metric_type = 'fair_value'`
         row recorded on that date.
      3. For every instrument/date combination fetched in step-2, obtain the
         corresponding `impact_millions` value.
      4. Aggregate the individual impacts to arrive at the total.
    """
    # Step-1: date → date_id
    date_id = get_date_id(date_iso)
    if date_id is None:
        raise ValueError(f"Date {date_iso} not found in dim_date table")

    # Step-2: list all instrument surrogate keys that have a fair-value metric
    instrument_ids: List[int] = list_instrument_ids_for_metric_on_date(
        date_id, metric_type="fair_value"
    )

    # Step-3 & 4: fetch individual impacts and sum them up
    total = 0.0
    for inst_id in instrument_ids:
        impact_val = get_impact_value(
            inst_id, date_id, metric_type="fair_value"
        )
        if impact_val is None:
            # Defensive coding – every id from step-2 should have a value, but
            # skip just in case the synthetic DB is inconsistent.
            continue
        total += impact_val

    return total


def main():
    parser = argparse.ArgumentParser(
        description="Compute total fair-value impact for 2006-05-28 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    target_date = "2006-05-28"
    total = compute_total_fair_value(target_date)

    # Present as integer if no fractional component, e.g. 13.0 → '13'
    answer_str = str(int(total) if total.is_integer() else total)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
