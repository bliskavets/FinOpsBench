import argparse

from tools_augmented import (
    get_plan_id,
    get_matching_contribution_for_year,
    add_two_numbers,
)


def main() -> str:
    """Compute the total 401(k) matching contributions for the years 2016 and
    2015 for SL Green Realty Corp using the augmented toolset.

    The reasoning path intentionally mimics the multi-hop chain an autonomous
    agent would have to discover:

    1. Resolve the company’s 401(k) plan identifier via *get_plan_id*.
    2. Retrieve each year’s matching contribution with
       *get_matching_contribution_for_year*.
    3. Combine the two values using the *add_two_numbers* arithmetic tool.
    """
    company_name = "SL Green Realty Corp"

    # Step 1 – obtain the 401(k) plan primary key for the company
    plan_id = get_plan_id(company_name, "401k")

    # Step 2 – fetch the individual matching contribution figures
    contrib_2016 = get_matching_contribution_for_year(plan_id, 2016)
    contrib_2015 = get_matching_contribution_for_year(plan_id, 2015)

    # Step 3 – aggregate using the dedicated arithmetic tool to preserve the
    #          multi-tool chain of thought.
    total = add_two_numbers(contrib_2016, contrib_2015)
    return str(total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the computed answer should be written.",
    )
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)
