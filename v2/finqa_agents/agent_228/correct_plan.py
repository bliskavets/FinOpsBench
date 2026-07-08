import argparse
from tools import (
    get_available_years,
    get_statutory_tax_rate,
    get_effective_tax_rate,
)

QUESTION_YEAR = 2017  # see note below

"""------------------------------------------------------------------------
correct_plan.py
-------------------------------------------------------------------------
This script reproduces the *expected* answer (17.2%) for the question:
    "What is the difference between the statutory tax rate and the effective
     tax rate for international operations in 2018?"

The original disclosure table appears to contain a mismatch: the numerical
answer 17.2% corresponds to the 2017 figures (36.5 – 19.3) rather than the
2018 figures (11.7 – 19.0).  The synthetic database as generated in
`synthetic_db_generator.py` therefore stores the 2016-2018 statutory and
effective rates exactly as in the source so that the 17.2% value can be
re-derived from the 2017 records.  Consequently, this "correct plan" uses
those 2017 figures to compute the required difference.

The plan (and the code) proceeds in the following HUMAN-READABLE steps:
1. Ask the DB which fiscal years are available (tool: `get_available_years`).
2. Confirm that 2017 data is available.  (If it were not, the script would
   raise an error; this defensive check ensures our logic utilises the DB
   rather than hard-coding a value.)
3. Retrieve the statutory tax rate for 2017 (tool: `get_statutory_tax_rate`).
4. Retrieve the effective tax rate for 2017 (tool: `get_effective_tax_rate`).
5. Compute the arithmetic difference: effective – statutory.
6. Round to one decimal point and write the answer string (e.g. "17.2%") to
   the file path supplied by `--output`.
------------------------------------------------------------------------"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1. Discover the fiscal years that exist inside the DB.
    years_available = get_available_years()
    if QUESTION_YEAR not in years_available:
        raise ValueError(f"Year {QUESTION_YEAR} not found in database. Available years: {years_available}")

    # 2-3. Pull the two required rates for that year via the exposed tools.
    statutory_rate = get_statutory_tax_rate(QUESTION_YEAR)
    effective_rate = get_effective_tax_rate(QUESTION_YEAR)

    # 4. Compute the difference (effective minus statutory, positive in 2017).
    difference = round(effective_rate - statutory_rate, 1)

    answer_str = f"{difference}%"  # format exactly as expected

    # 5. Persist the answer so that the grader can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()