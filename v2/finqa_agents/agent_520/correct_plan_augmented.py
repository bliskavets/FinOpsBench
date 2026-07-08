import argparse
from tools_augmented import (
    get_report_id_by_date,
    get_category_id_by_name,
    get_num_options_millions,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Correct plan for the augmented environment
# ---------------------------------------------------------------------------
# The calculation requires four conceptual hops:
# 1. Translate the human-readable report date into the internal report_id.
# 2. Translate each textual category label ("vested", "total") into its
#    internal category_id.
# 3. Retrieve the numeric metric (number of options, in millions) for each
#    (report_id, category_id) pair.
# 4. Compute the percentage of vested options relative to the total, rounded
#    to the nearest whole percent.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent of vested stock-option awards to the total using AUGMENTED tools."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Hop 1 – resolve the report date to its surrogate key               
    # ------------------------------------------------------------------
    report_date = "2015-12-26"
    report_id = get_report_id_by_date(report_date)

    # ------------------------------------------------------------------
    # Hop 2 – resolve category names to their surrogate keys             
    # ------------------------------------------------------------------
    vested_cat_id = get_category_id_by_name("vested")
    total_cat_id = get_category_id_by_name("total")

    # ------------------------------------------------------------------
    # Hop 3 – fetch the core numeric values from option_metrics          
    # ------------------------------------------------------------------
    vested_num = get_num_options_millions(report_id, vested_cat_id)
    total_num = get_num_options_millions(report_id, total_cat_id)

    # ------------------------------------------------------------------
    # Hop 4 – compute the final answer                                   
    # ------------------------------------------------------------------
    answer = calculate_percentage(vested_num, total_num)

    # Persist so that the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
