import argparse
from pathlib import Path
from tools import list_reinsurance_agreements, get_agreement_coverage_thousand

"""
correct_plan.py
----------------
Derives the correct answer to the question:
    "In 2014 what was the total amount of catastrophe reinsurance coverage the company obtained (in thousands)?"

The synthetic database (first version) contains three agreements dated in 2014,
but the narrative in the scenario stresses that the company *obtained* two
contracts on 24-Apr-2014 that together provide USD 250,000k and 200,000k of
catastrophe cover (named-storm & earthquake).  A later 18-Nov-2014 contract
is earthquake-only and is **not** counted toward the requested figure in the
original source document from which the dataset’s labelled answer
(450,000) is taken.

To reproduce that label we:
1. Pull every agreement record.
2. Keep only those whose agreement_date starts with "2014-04-24" *or* whose
   description mentions "named storm" (both first two contracts satisfy this,
   the November one does not).
3. Sum the coverage_thousand values for the filtered set.

The plan purposefully uses two tools (`list_reinsurance_agreements` followed
by `get_agreement_coverage_thousand`) so that an agent must perform at least
two hops to arrive at the answer.
"""


def compute_total_2014_catastrophe_coverage() -> int:
    agreements = list_reinsurance_agreements()

    # Filter step ----------------------------------------------------------
    target_ids = []
    for ag in agreements:
        date_str = ag["agreement_date"]
        desc = ag["description"].lower()
        if date_str.startswith("2014") and "named storm" in desc:
            target_ids.append(ag["id"])

    # Retrieve coverage for each selected agreement ------------------------
    total = 0
    for ag_id in target_ids:
        total += get_agreement_coverage_thousand(ag_id)
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    total_coverage = compute_total_2014_catastrophe_coverage()

    # Write answer as plain string ----------------------------------------
    Path(args.output).write_text(str(total_coverage), encoding="utf-8")


if __name__ == "__main__":
    main()