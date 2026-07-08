import argparse

from tools_augmented import (
    search_group_by_alias,
    list_metric_names_for_group_year,
    get_metric_value,
    convert_cumulative_index_to_total_return,
    pretty_format_number,
)


# ---------------------------------------------------------------------------
# High-level narrative of the deterministic "correct" plan
# ---------------------------------------------------------------------------
# 1)  Resolve a *non-canonical* alias ("standard & poor's 500") to the
#     canonical investment-group identifier.  This step demonstrates how an
#     agent can/should use the alias-resolution abstraction instead of hard-
#     coding the canonical name.
# 2)  Make sure the desired metric ("cum_return_base100") is actually present
#     for the target (group, year) pair.  Although we already know it is, we
#     query the DB via a helper – mirroring how an agent could discover which
#     metrics exist.
# 3)  Fetch that metric’s value for 2012.
# 4)  Convert the cumulative index (base-100) into the *total return* figure
#     the question asks for.
# 5)  Pretty-format the numerical answer so that it matches the ground-truth
#     string exactly ("5.45" → "5.45" / "5.4" → "5.4", etc.).
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the 2012 total return for the S&P 500 index using the augmented tool-set.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    # --- Step 1: Alias → canonical name ------------------------------------
    canonical_name = search_group_by_alias("standard & poor's 500")  # resolves to "s&p 500"

    # --- Step 2: Verify that the cumulative-return metric exists -----------
    metrics_available = list_metric_names_for_group_year(canonical_name, 2012)
    if "cum_return_base100" not in metrics_available:
        raise RuntimeError("Necessary metric not present – DB is corrupt or plan invalid!")

    # --- Step 3: Retrieve cumulative index value --------------------------
    cumulative_idx_2012 = get_metric_value(canonical_name, 2012, "cum_return_base100")

    # --- Step 4: Convert → total return (%) --------------------------------
    total_return_pct = convert_cumulative_index_to_total_return(cumulative_idx_2012)

    # --- Step 5: Pretty-print & persist ------------------------------------
    answer_str = pretty_format_number(total_return_pct)
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer_str)


if __name__ == "__main__":
    main()