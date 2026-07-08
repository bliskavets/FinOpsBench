import argparse
from pathlib import Path

# Import the high-level finance tools created in tools.py
from tools import list_years_with_metric, get_metric_value

# ---------------------------------------------------------------------------
# Correct plan (base environment)
# ---------------------------------------------------------------------------
# To find “the lowest intrinsic value per share for the calculation in the
# table” we take the following steps using ONLY the exposed tools:
#   1. Ask the DB which fiscal years have an “intrinsic value” entry.
#   2. For each of those years retrieve the numeric value.
#   3. Compute the minimum of the retrieved values.
#   4. Emit that minimum as a string (without decimals if it is effectively an
#      integer).
# This mirrors how a reasoning agent is expected to chain tool calls together
# (list -> drill-down -> aggregate).
# ---------------------------------------------------------------------------

def compute_lowest_intrinsic_value() -> str:
    # Step 1: discover relevant years
    years = list_years_with_metric("intrinsic value")
    if not years:
        raise ValueError("No intrinsic value data found in the database.")

    # Step 2: collect intrinsic values per year
    values = []
    for yr in years:
        val = get_metric_value("intrinsic value", yr)
        if val is None:
            # Defensive programming – should not happen because we just
            # discovered the year, but we guard anyway.
            continue
        values.append(float(val))

    if not values:
        raise ValueError("Failed to retrieve intrinsic values for discovered years.")

    # Step 3: aggregate
    lowest = min(values)

    # Step 4: format – if the number is an integer like 9.0, present it as "9"
    return str(int(lowest) if lowest.is_integer() else lowest)


def main(output: Path):
    answer = compute_lowest_intrinsic_value()
    output.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the lowest intrinsic value using tools layer.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    main(Path(args.output))
