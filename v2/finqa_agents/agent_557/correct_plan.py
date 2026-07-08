import argparse
from tools import (
    list_contractual_obligation_categories,
    get_obligation_total,
    calculate_percentage,
)


def main(output_path: str):
    # 1) Discover available categories (demonstrates use of discovery tool)
    categories = [c.lower() for c in list_contractual_obligation_categories()]

    # 2) Validate we have the categories we need
    if "operating leases" not in categories:
        raise RuntimeError("Required category 'operating leases' not found in DB.")
    if "total contractual obligations" not in categories:
        raise RuntimeError("Required category 'total contractual obligations' not found in DB.")

    # 3) Retrieve the numeric totals (first hop to the database abstraction)
    operating_total = get_obligation_total("operating leases")
    grand_total = get_obligation_total("total contractual obligations")

    # 4) Compute percentage using the dedicated arithmetic tool (second hop)
    answer = calculate_percentage(operating_total, grand_total, round_to_int=True)

    # 5) Persist the answer for the evaluation harness
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()
    main(args.output)
