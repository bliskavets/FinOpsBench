import argparse
from pathlib import Path

# Augmented, higher-level tools built on top of the star-schema DB
from tools_augmented import (
    list_lease_metric_names,
    get_final_metric_amount,
    calculate_percentage_change,
)


def _identify_minimum_rental_metric() -> str:
    """Search through all metric names exposed by *list_lease_metric_names()*
    and return the exact DB spelling for *minimum rental* (case-insensitive).

    The augmented database keeps the precise label "minimum rental", but we
    future-proof the logic by scanning instead of hard-coding the name so that
    the script would still work if the notes contained something like
    "Minimum Rental (a)" or similar.
    """
    for name in list_lease_metric_names():
        if "minimum rental" in name.lower():
            return name
    raise ValueError("No metric containing the phrase 'minimum rental' found.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the % increase in minimum rental from 2006 to 2008 "
        "using the *augmented* DB abstractions (tools_augmented)."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1️⃣  Detect how the metric is spelled inside the DB
    metric = _identify_minimum_rental_metric()

    # 2️⃣  Fetch the *fully-adjusted* amounts for 2006 and 2008
    amt_2006 = get_final_metric_amount(2006, metric)
    amt_2008 = get_final_metric_amount(2008, metric)

    # 3️⃣  Calculate the percentage change (rounded to 1 decimal place)
    pct_increase = calculate_percentage_change(amt_2006, amt_2008)

    # 4️⃣  Format exactly as expected, e.g. "42.4%"
    answer_str = f"{pct_increase}%"

    # 5️⃣  Persist
    Path(args.output).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
