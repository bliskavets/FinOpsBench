import argparse

from tools_augmented import (
    get_segment_id,
    get_segment_sales,
    list_business_units_in_segment,
    get_business_unit_id,
    get_business_unit_sales,
    calculate_percentage,
)

"""correct_plan_augmented.py

Deterministic solver that follows the *augmented* toolchain to answer:
    "What percentage of specialty businesses sales were due to chemicals
    sales in 2004?"

The path intentionally walks through several tools so that an agent would
have to perform comparable multi-hop reasoning:

1. Resolve the segment id for "Specialty Businesses & Other".
2. Fetch that segment's 2004 total sales.
3. Discover (for demonstration) which business units belong to the segment.
4. Resolve the business-unit id for "Chemicals" inside the segment.
5. Fetch that unit's 2004 sales.
6. Compute Chemicals-to-Segment percentage.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True,
                        help="File to write the final answer (e.g., 60%)")
    args = parser.parse_args()

    # ---------------------------------------------------------------
    # Step-1: identify the relevant segment & obtain its 2004 sales
    # ---------------------------------------------------------------
    seg_name = "Specialty Businesses & Other"
    segment_id = get_segment_id(seg_name)
    specialty_sales_2004 = get_segment_sales(segment_id, 2004)

    # ---------------------------------------------------------------
    # Step-2: locate the Chemicals business unit within that segment
    # ---------------------------------------------------------------
    # (Listing units is not strictly required but showcases multi-hop use.)
    _ = list_business_units_in_segment(segment_id)  # discarded; illustrative
    chemicals_unit_id = get_business_unit_id(segment_id, "Chemicals")
    chemicals_sales_2004 = get_business_unit_sales(chemicals_unit_id, 2004)

    # ---------------------------------------------------------------
    # Step-3: compute contribution percentage
    # ---------------------------------------------------------------
    answer = calculate_percentage(chemicals_sales_2004, specialty_sales_2004)

    # ---------------------------------------------------------------
    # Output
    # ---------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
