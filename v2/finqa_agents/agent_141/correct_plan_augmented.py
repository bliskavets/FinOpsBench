import argparse
from tools_augmented import (
    list_property_types_for_year,
    get_num_properties,
)

TARGET_YEAR = 2016  # Explicit in the scenario description
TARGET_TYPE = "triple-net"

def compute_percentage(part: int, whole: int, precision: int = 1) -> float:
    """Return *part* as a percentage of *whole*, rounded to *precision* decimals."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with zero denominator.")
    return round((part / whole) * 100, precision)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – enumerate property categories for the target fiscal year.
    # ------------------------------------------------------------------
    property_types = [p.lower() for p in list_property_types_for_year(TARGET_YEAR)]
    if TARGET_TYPE not in property_types:
        raise RuntimeError(f"Property type '{TARGET_TYPE}' not found for year {TARGET_YEAR}.")

    # ------------------------------------------------------------------
    # Step 2 – obtain the raw counts required for the calculation.
    # ------------------------------------------------------------------
    triple_net_count = get_num_properties(TARGET_YEAR, TARGET_TYPE)
    total_properties = sum(get_num_properties(TARGET_YEAR, p) for p in property_types)

    # ------------------------------------------------------------------
    # Step 3 – compute the desired percentage.
    # ------------------------------------------------------------------
    portion = compute_percentage(triple_net_count, total_properties, precision=1)

    answer = f"{portion}%"

    # ------------------------------------------------------------------
    # Step 4 – persist the result.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()