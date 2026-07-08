import argparse

from tools import (
    list_property_categories,
    get_property_details,
    calculate_ratio,
)


def main():
    parser = argparse.ArgumentParser(description="Compute required ratio using available tools")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1. Inspect available property categories (not strictly necessary but part of a multi-hop plan)
    categories = list_property_categories()
    # Ensure the categories we need exist (defensive programming)
    if "call center" not in [c.lower() for c in categories]:
        raise ValueError("Call center category not found in database")
    if "switching centers" not in [c.lower() for c in categories]:
        raise ValueError("Switching centers category not found in database")

    # 2. Fetch details for each category
    call_center_details = get_property_details("call center")
    switching_center_details = get_property_details("switching centers")

    # 3. Extract square-footage values
    call_sqft = call_center_details["size_sqft"]
    switch_sqft = switching_center_details["size_sqft"]

    # 4. Compute ratio (call center sqft / switching center sqft)
    ratio = calculate_ratio(call_sqft, switch_sqft)

    # 5. Write the formatted answer to file (two decimal places)
    answer_str = f"{ratio:.2f}"
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
