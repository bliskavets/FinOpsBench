import argparse

from tools_augmented import (
    get_company_id_by_name,
    list_fvo_years_for_company,
    get_fvo_total,
)

"""
correct_plan_augmented.py
--------------------------------
Reference implementation that demonstrates the *minimal* sequence of tool
invocations needed to answer the business question in the richer / augmented
synthetic environment.

Business question (unchanged):
    "By what amount is the total gains/(losses) on financial assets and
     financial liabilities at fair value at 2018 different from 2017?"

High-level reasoning path implemented below:
1. Resolve the textual company name to its internal surrogate key
   (get_company_id_by_name).
2. Discover which fiscal years have FVO totals for that company to verify that
   both 2017 and 2018 are present (list_fvo_years_for_company).
3. Retrieve the total for each of the two years (get_fvo_total).
4. Compute the arithmetic difference: 2018 total minus 2017 total.
5. Persist / return the result as a plain string so that the grader can compare
   it with ground-truth.

For the seeded synthetic data the relevant numbers are:
    2017 total = +3,000 (millions)
    2018 total = −4,761 (millions)
Hence: −4,761 − 3,000  =  −7,761
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Company lookup
    company_name = "Goldman Sachs"
    company_id = get_company_id_by_name(company_name)

    # 2. Ensure the relevant fiscal years exist
    available_years = list_fvo_years_for_company(company_id)
    if 2017 not in available_years or 2018 not in available_years:
        raise ValueError("Required fiscal years are missing for Goldman Sachs")

    # 3. Pull the yearly totals
    total_2017 = get_fvo_total(company_id, 2017)
    total_2018 = get_fvo_total(company_id, 2018)

    # 4. Compute difference (2018 minus 2017)
    difference = total_2018 - total_2017

    # 5. Output
    with open(args.output, "w") as f_out:
        f_out.write(str(difference))


if __name__ == "__main__":
    main()
