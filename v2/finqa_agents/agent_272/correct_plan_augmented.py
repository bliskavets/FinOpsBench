import argparse
from tools_augmented import (
    get_acquisition_id,
    get_total_purchase_allocation,
    get_intangible_breakdown,
)


def main(output_path: str):
    """Compute the percentage of identifiable intangible assets relative to the
    total purchase allocation for Synopsys' acquisition of Magma.

    Logical steps (all fulfilled via abstracted tools):
    1. Resolve the acquisition_id for ("Synopsys, Inc.", "Magma Design Automation, Inc.").
    2. Fetch the overall total purchase-allocation amount for that deal.
    3. Pull the full breakdown of identifiable intangibles and aggregate it.
    4. Derive the percentage (rounded to the nearest whole number) and persist.
    """

    # 1. Locate the correct acquisition
    acquisition_id = get_acquisition_id(
        "Synopsys, Inc.", "Magma Design Automation, Inc."
    )

    # 2. Retrieve total purchase allocation (in thousands)
    total_allocation = get_total_purchase_allocation(acquisition_id)

    # 3. Sum all identifiable intangible sub-categories
    intangible_rows = get_intangible_breakdown(acquisition_id)
    intangible_total = sum(amount for _category, amount in intangible_rows)

    # 4. Calculate the percentage and round
    percentage = round((intangible_total / total_allocation) * 100)
    answer = f"{int(percentage)}%"

    # 5. Write result
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
