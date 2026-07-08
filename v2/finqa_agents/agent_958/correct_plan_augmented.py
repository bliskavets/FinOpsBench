import argparse

# Import augmented tools
from tools_augmented import (
    list_all_indices,
    get_index_id,
    get_year_end_value,
    get_available_years_for_index,
    percentage_return,
)

TARGET_INDEX_NAME = "s&p financial index"
START_YEAR = 2010
END_YEAR = 2015


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 5-year cumulative return for the S&P Financial Index using the augmented tool set."
    )
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Confirm the target index exists among all indices (sanity check)
    # ------------------------------------------------------------------
    indices = [name.lower() for name in list_all_indices()]
    if TARGET_INDEX_NAME not in indices:
        raise ValueError("Target index not found in database: %s" % TARGET_INDEX_NAME)

    # ------------------------------------------------------------------
    # 2. Resolve the internal ID, then check which years we actually have
    #    data for.  We expect both 2010 and 2015 to be present.
    # ------------------------------------------------------------------
    idx_id = get_index_id(TARGET_INDEX_NAME)

    years_available = get_available_years_for_index(idx_id)
    if START_YEAR not in years_available or END_YEAR not in years_available:
        raise ValueError("Database does not contain the required start/end years for computation.")

    # ------------------------------------------------------------------
    # 3. Retrieve the year-end value for both the start and end year.
    # ------------------------------------------------------------------
    initial_val = get_year_end_value(idx_id, START_YEAR)
    final_val = get_year_end_value(idx_id, END_YEAR)

    # ------------------------------------------------------------------
    # 4. Convert to percentage return.
    # ------------------------------------------------------------------
    answer = percentage_return(initial_val, final_val)

    # ------------------------------------------------------------------
    # 5. Write answer to the designated output file.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()