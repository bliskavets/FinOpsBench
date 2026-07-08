import argparse
from tools import (
    get_units_string_for_row,
    get_fair_value_string_for_row,
    parse_absolute_thousand_units,
    parse_fair_value_as_float,
    compute_total_value,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1. Fetch the raw disclosure strings for the forfeited row
    units_str = get_units_string_for_row("forfeited")
    fv_str = get_fair_value_string_for_row("forfeited")

    # 2. Parse the numeric components
    units_thousands = parse_absolute_thousand_units(units_str)
    fair_value_per_unit = parse_fair_value_as_float(fv_str)

    # 3. Compute the monetary total (still in thousands)
    total_value = compute_total_value(units_thousands, fair_value_per_unit)

    # 4. Format to two-decimal precision as shown in filings
    answer = f"{total_value:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()