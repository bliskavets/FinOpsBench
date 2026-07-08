import argparse
import re

SCENARIO_TEXT = """
the following is a schedule of future minimum rental payments required under long-term operating leases at october 30 , 2010 : fiscal years operating leases .

----
Table:

|fiscal years|operating leases|
|-|-|
|2011|$ 21871|
|2012|12322|
|2013|9078|
|2014|6381|
|2015|5422|
|later years|30655|
|total|$ 85729|
----

12 .
commitments and contingencies from time to time in the ordinary course of the company 2019s business , various claims , charges and litigation are asserted or commenced against the company arising from , or related to , contractual matters , patents , trademarks , personal injury , environmental matters , product liability , insurance coverage and personnel and employment disputes .
as to such claims and litigation , the company can give no assurance that it will prevail .
the company does not believe that any current legal matters will have a material adverse effect on the company 2019s financial position , results of operations or cash flows .
13 .
retirement plans the company and its subsidiaries have various savings and retirement plans covering substantially all employees .
the company maintains a defined contribution plan for the benefit of its eligible u.s .
employees .
this plan provides for company contributions of up to 5% ( 5 % ) of each participant 2019s total eligible compensation .
in addition , the company contributes an amount equal to each participant 2019s pre-tax contribution , if any , up to a maximum of 3% ( 3 % ) of each participant 2019s total eligible compensation .
the total expense related to the defined contribution plan for u.s .
employees was $ 20.5 million in fiscal 2010 , $ 21.5 million in fiscal 2009 and $ 22.6 million in fiscal 2008 .
the company also has various defined benefit pension and other retirement plans for certain non-u.s .
employees that are consistent with local statutory requirements and practices .
the total expense related to the various defined benefit pension and other retirement plans for certain non-u.s .
employees was $ 11.7 million in fiscal 2010 , $ 10.9 million in fiscal 2009 and $ 13.9 million in fiscal 2008 .
during fiscal 2009 , the measurement date of the plan 2019s funded status was changed from september 30 to the company 2019s fiscal year end .
non-u.s .
plan disclosures the company 2019s funding policy for its foreign defined benefit pension plans is consistent with the local requirements of each country .
the plans 2019 assets consist primarily of u.s .
and non-u.s .
 equity securities , bonds , property and cash .
the benefit obligations and related assets under these plans have been measured at october 30 , 2010 and october 31 , 2009 .
analog devices , inc .
notes to consolidated financial statements 2014 ( continued ) .
"""


def extract_numbers(text: str):
    """Extract 2010 and 2009 expenses for non-U.S. employees from the scenario text."""
    # Remove line breaks for easier regex search
    cleaned = " ".join(text.split())
    pattern = (r"total expense related to the various defined benefit pension and other retirement plans "
               r"for certain non-u\.s .*? was \$ ?([\d.]+) million in fiscal 2010 ?[,;] ?\$ ?([\d.]+) million in fiscal 2009")
    match = re.search(pattern, cleaned, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not find the required figures in the scenario text.")
    expense_2010 = float(match.group(1))
    expense_2009 = float(match.group(2))
    return expense_2010, expense_2009


def calculate_percentage_change(value_new: float, value_old: float) -> float:
    """Return percentage change rounded to one decimal place."""
    if value_old == 0:
        raise ZeroDivisionError("Old value is zero – cannot compute percentage change.")
    change = (value_new - value_old) / value_old * 100
    return round(change, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in expenses for non-U.S. employees.")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    value_2010, value_2009 = extract_numbers(SCENARIO_TEXT)
    pct_change = calculate_percentage_change(value_2010, value_2009)
    answer = f"{pct_change}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
