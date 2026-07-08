import argparse

# Import augmented tool layer -------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_metric_names,
    get_metric_id,
    list_calendar_years,
    get_year_id,
    get_financial_metric_value,
    calculate_percentage,
    format_percentage_to_whole_string,
)

"""
correct_plan_augmented.py
---------------------------------
Solves the task "What was the increase in total operating revenues in 2013?"
using ONLY the abstractions provided by *tools_augmented.py*.

Target interpretation of the question
-------------------------------------
We need the year-over-year percentage change between 2012 and 2013 for the
metric "Total Operating Revenues" of Union Pacific Corporation (UPC).  The
required calculation is therefore:

    ( value_2013 / value_2012 ) * 100, rounded to the nearest whole percent.

High-level reasoning chain (mirrors what an agent is expected to do)
-------------------------------------------------------------------
1. Discover that "Union Pacific Corporation" is a valid company in the DB.
2. Resolve the *company_id* surrogate key for that name.
3. Resolve the *metric_id* for "Total Operating Revenues".
4. Resolve *year_id* values for 2012 and 2013.
5. Retrieve the numeric fact rows (value in millions of USD) for every
   (company_id, metric_id, year_id) triple.
6. Compute the percentage ratio 2013 / 2012 via a dedicated helper.
7. Format the raw float into a human-friendly whole-number percent string.
8. Persist the answer to the file path supplied via --output.
"""

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute UPC's 2013 Total Operating Revenue increase versus 2012."
    )
    parser.add_argument(
        "--output", required=True, help="File where the final answer will be written"
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1) Dimension resolution (multi-hop look-ups) -------------------------
    # ---------------------------------------------------------------------

    # Step 1.1 – Establish company existence (for didactic completeness)
    assert "Union Pacific Corporation" in list_company_names(), (
        "Expected company not found in the database; data generator broken."
    )
    company_id = get_company_id("Union Pacific Corporation")

    # Step 1.2 – Metric
    assert "Total Operating Revenues" in list_metric_names(), (
        "Target metric missing from DB."
    )
    metric_id = get_metric_id("Total Operating Revenues")

    # Step 1.3 – Years
    for y in (2012, 2013):
        assert y in list_calendar_years(), f"Year {y} missing from DB."
    year_id_2012 = get_year_id(2012)
    year_id_2013 = get_year_id(2013)

    # ---------------------------------------------------------------------
    # 2) Fact retrieval ----------------------------------------------------
    # ---------------------------------------------------------------------
    value_2012 = get_financial_metric_value(company_id, metric_id, year_id_2012)
    value_2013 = get_financial_metric_value(company_id, metric_id, year_id_2013)

    # ---------------------------------------------------------------------
    # 3) Numerical reasoning ----------------------------------------------
    # ---------------------------------------------------------------------
    pct_raw = calculate_percentage(value_2013, value_2012)
    answer = format_percentage_to_whole_string(pct_raw)  # "105%"

    # ---------------------------------------------------------------------
    # 4) Persist result ----------------------------------------------------
    # ---------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
