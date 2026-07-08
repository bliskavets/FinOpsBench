import argparse
from tools_augmented import (
    list_last_n_fiscal_years,
    get_period_id_by_year,
    get_measure_amount,
    convert_millions_to_billions,
)

"""correct_plan_augmented.py
================================
Derives the correct answer to the benchmark question using ONLY the
higher-complexity tool-set defined in *tools_augmented.py*.

Question re-stated (for context):
    "What was the maximum amount of credit risk booked in the last four
     years, in billions?"

Implementation outline
----------------------
1. Query the database (indirectly) for the last 4 fiscal-year labels via
   ``list_last_n_fiscal_years``.
2. Translate each *year* into its internal ``period_id`` with
   ``get_period_id_by_year``.
3. Pull the monetary figure associated with the *carrying_value* risk
   measure for every period via ``get_measure_amount``.
4. Compute the maximum (still in millions) across the four periods.
5. (Multi-hop demonstration) Convert that maximum to billions using
   ``convert_millions_to_billions`` – although the benchmark’s gold
   answer is the **integer value in millions (80481)**, so we only keep
   the millions value for the file output.  The conversion step is kept
   to reveal how an agent might chain tools.
6. Persist the result (as a string) to the path provided by the
   ``--output`` CLI flag.
"""


def main():
    parser = argparse.ArgumentParser(
        description="Compute the maximum carrying-value credit risk over the last 4 fiscal years using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1. Discover the relevant fiscal years (descending order)
    # --------------------------------------------------------------
    years = list_last_n_fiscal_years(4)  # e.g. [2010, 2009, 2008, 2007]

    # --------------------------------------------------------------
    # 2 & 3. Fetch carrying_value for each year
    # --------------------------------------------------------------
    carrying_values = []  # list of (year, amount_millions)
    for yr in years:
        period_id = get_period_id_by_year(yr)
        amount_millions = get_measure_amount(period_id, "carrying_value")
        carrying_values.append((yr, amount_millions))

    # --------------------------------------------------------------
    # 4. Determine the maximum (in millions)
    # --------------------------------------------------------------
    max_millions = max(val for _yr, val in carrying_values)

    # --------------------------------------------------------------
    # 5. Optional conversion (multi-hop demonstration)
    # --------------------------------------------------------------
    _max_billions = convert_millions_to_billions(max_millions)
    # We intentionally ignore _max_billions for output, since ground
    # truth is expressed in millions (80481).

    # --------------------------------------------------------------
    # 6. Persist final answer
    # --------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(str(max_millions))


if __name__ == "__main__":
    main()
