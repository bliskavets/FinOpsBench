import argparse

# Import the richer, multi-step toolset purposely crafted for the
# *augmented* database.
from tools_augmented import (
    list_metric_codes,
    get_metric_id,
    get_raw_metric_value,
    get_unit_code_for_metric_value,
    convert_unit,
    calculate_percent_change,
)


# ---------------------------------------------------------------------------
# Strategy (documented for clarity)
# ---------------------------------------------------------------------------
# 1. Discover the canonical metric code for Average DE@R by scanning all
#    available codes.  (This is not strictly required because we already know
#    the string, but it demonstrates a realistic discovery hop.)
# 2. Translate that metric code into its internal *metric_id*.
# 3. For both 2001 and 2002:
#       a. Obtain the *raw* numeric value.
#       b. Determine the unit in which the raw value is expressed.
#       c. Convert the amount into *USD millions* so that the two numbers are
#          expressed in the same unit.
# 4. Compute the percent change (rounded to one decimal place).
# 5. Persist the result to the designated output file.
# ---------------------------------------------------------------------------


def main(output_path: str) -> None:
    # 1. Identify the metric code we are interested in via discovery.
    metric_code_candidates = list_metric_codes()  # e.g. ['average_dear', ...]
    if "average_dear" not in metric_code_candidates:
        raise RuntimeError("The required metric 'average_dear' is missing from the catalog.")
    metric_code = "average_dear"

    # 2. Resolve to metric_id.
    metric_id = get_metric_id(metric_code)

    # 3. Pull and harmonise numeric values for both fiscal years.
    values_millions = {}
    for yr in (2001, 2002):
        raw_val = get_raw_metric_value(metric_id, yr)
        unit_code = get_unit_code_for_metric_value(metric_id, yr)
        val_mn = convert_unit(raw_val, unit_code, "USD_MILLIONS")
        values_millions[yr] = val_mn

    dear_2001 = values_millions[2001]
    dear_2002 = values_millions[2002]

    # 4. Compute percent change.
    pct_change = calculate_percent_change(dear_2001, dear_2002, precision=1)

    # 5. Write answer as a string with percent sign.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"{pct_change}%")


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percent change in average DE@R from 2001 to 2002 using the augmented toolset",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the computed answer will be stored.",
    )
    args = parser.parse_args()

    main(args.output)
