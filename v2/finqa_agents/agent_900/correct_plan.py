import argparse
from pathlib import Path

# Import the public tool functions created in tools.py
from tools import (
    get_units_thousands,
    get_fair_value_per_unit,
    calculate_total_rsu_value,
)


def main():
    """Run the deterministic plan that solves the task using only the tools."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the final answer will be written as plain text.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the two key numerical inputs from the database via tools.
    # ------------------------------------------------------------------
    target_label = "nonvested"           # row label we care about
    target_date = "2009-12-31"           # specific as-of date

    units_thousands = get_units_thousands(target_label, target_date)
    if units_thousands is None:
        raise RuntimeError("Failed to retrieve units_thousands from the DB.")

    fair_value_per_unit = get_fair_value_per_unit(target_label, target_date)
    if fair_value_per_unit is None:
        raise RuntimeError("Failed to retrieve fair_value_per_unit from the DB.")

    # ------------------------------------------------------------------
    # 2. Compute the total value using the dedicated calculation tool.
    # ------------------------------------------------------------------
    total_value_thousands = calculate_total_rsu_value(
        units_thousands, fair_value_per_unit
    )

    # Format to one decimal place so the string matches disclosure style.
    answer_str = f"{total_value_thousands:.1f}"

    # ------------------------------------------------------------------
    # 3. Persist the answer to the requested output path.
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer_str)


if __name__ == "__main__":
    main()
