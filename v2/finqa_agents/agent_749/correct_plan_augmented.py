import argparse
from tools_augmented import (
    list_fiscal_years,
    find_metric_id,
    get_year_id,
    get_metric_value_by_ids,
    calculate_difference,
)


def main():
    """Compute the change in DSO (2006 – 2005) using the *augmented* tool set.

    Reference multi-hop plan:
    1. Verify that fiscal years 2005 and 2006 exist (list_fiscal_years).
    2. Resolve the internal IDs:
       • metric_id  for "Days Sales Outstanding"         (find_metric_id)
       • year_id    for fiscal years 2005 and 2006        (get_year_id)
    3. Fetch raw metric values                           (get_metric_value_by_ids).
    4. Perform arithmetic                                 (calculate_difference).
    5. Persist the result provided via --output.
    """

    parser = argparse.ArgumentParser(
        description="Derive the year-over-year change in Days Sales Outstanding between 2005 and 2006."
    )
    parser.add_argument("--output", required=True, help="Path to write the computed answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Ensure the required fiscal years are present.
    # ------------------------------------------------------------------
    available_years = list_fiscal_years()
    if not {2005, 2006}.issubset(available_years):
        raise RuntimeError("Database lacks necessary fiscal years (2005, 2006).")

    # ------------------------------------------------------------------
    # Step 2: Resolve IDs.
    # ------------------------------------------------------------------
    metric_id = find_metric_id("Days Sales Outstanding")
    year_id_2005 = get_year_id(2005)
    year_id_2006 = get_year_id(2006)

    # ------------------------------------------------------------------
    # Step 3: Fetch metric values.
    # ------------------------------------------------------------------
    dso_2005 = get_metric_value_by_ids(year_id_2005, metric_id)
    dso_2006 = get_metric_value_by_ids(year_id_2006, metric_id)

    # ------------------------------------------------------------------
    # Step 4: Compute the delta (2006 − 2005).
    # ------------------------------------------------------------------
    change = calculate_difference(dso_2006, dso_2005)

    # ------------------------------------------------------------------
    # Step 5: Persist.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        # Convert to int if both numbers are integral (which they are here)
        if change == int(change):
            fh.write(str(int(change)))
        else:
            fh.write(str(change))


if __name__ == "__main__":
    main()
