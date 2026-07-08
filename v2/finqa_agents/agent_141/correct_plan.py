import argparse
from tools import (
    list_property_types,
    get_properties_count_for_type,
    get_total_properties_count,
)


def compute_percentage(part, whole, precision=1):
    """Helper to compute *part* as a percentage of *whole*, rounded to *precision* decimals."""
    if whole == 0:
        raise ZeroDivisionError("Total property count is zero; cannot compute percentage.")
    return round((part / whole) * 100, precision)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – discover available property categories.                  
    # ------------------------------------------------------------------
    property_types = [p.lower() for p in list_property_types()]

    # We expect "triple-net" to be present in the data set. Validate.
    target_type = "triple-net"
    if target_type not in property_types:
        raise RuntimeError(f"Expected property type '{target_type}' not found. Available types: {property_types}")

    # ------------------------------------------------------------------
    # Step 2 – fetch granular figures required for the calculation.     
    # ------------------------------------------------------------------
    triple_net_count = get_properties_count_for_type(target_type)
    total_count = get_total_properties_count()

    # ------------------------------------------------------------------
    # Step 3 – calculate the desired metric.                            
    # ------------------------------------------------------------------
    percentage = compute_percentage(triple_net_count, total_count, precision=1)

    answer = f"{percentage}%"

    # ------------------------------------------------------------------
    # Step 4 – persist the result.                                      
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
