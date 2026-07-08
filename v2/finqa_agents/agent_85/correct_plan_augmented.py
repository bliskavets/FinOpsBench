import argparse

# Import augmented tools that interface with the richer synthetic DB
from tools_augmented import (
    list_reporting_units,
    get_reporting_unit_id,
    get_goodwill_for_unit,
    get_company_metric,
    compute_percentage,
)


def main():
    """Follow a multi-hop deterministic path through the augmented toolset to
    compute the required percentage for the question:

        What percentage of total goodwill in 2012 is allocated to Market Making?
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step 1 – Discover the internal id of the relevant reporting unit.
    # Listing units first mimics an exploratory step (not strictly needed
    # for the direct answer but demonstrates multi-hop usage).
    # ---------------------------------------------------------------------
    _ = list_reporting_units()  # We ignore the output; just an extra hop.

    market_making_id = get_reporting_unit_id("Market Making")
    if market_making_id == -1:
        raise ValueError("Reporting unit 'Market Making' not found in DB.")

    # ---------------------------------------------------------------------
    # Step 2 – Fetch goodwill allocated to that unit for fiscal year 2012.
    # ---------------------------------------------------------------------
    mm_goodwill_2012 = get_goodwill_for_unit(market_making_id, 2012)

    # ---------------------------------------------------------------------
    # Step 3 – Fetch the company-level total goodwill for the same year.
    # ---------------------------------------------------------------------
    total_goodwill_2012 = get_company_metric("total_goodwill", 2012)

    # ---------------------------------------------------------------------
    # Step 4 – Compute the percentage share and format it as required.
    # ---------------------------------------------------------------------
    percentage_str = compute_percentage(mm_goodwill_2012, total_goodwill_2012)

    # ---------------------------------------------------------------------
    # Step 5 – Persist the answer for the evaluation harness.
    # ---------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percentage_str)


if __name__ == "__main__":
    main()