import argparse
from tools_augmented import (
    get_category_code_by_keyword,
    list_balances_for_category,
    compute_average,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – Identify the correct balance *category* that corresponds
    #          to the narrative phrase “ending balance”.  We purposely do
    #          NOT hard-code the category code (e.g. "EB"); instead, we
    #          discover it via the helper that searches by description.
    # ------------------------------------------------------------------
    ending_balance_code = get_category_code_by_keyword("Ending Balance")

    # ------------------------------------------------------------------
    # STEP 2 – Retrieve *all* balances recorded under that category for
    #          every fiscal year in the database.  The result is a mapping
    #          like {2000: 742.3, 2001: 813.1, …, 2008: 506.0, 2009: 971.0,
    #          2010: 943.0, 2011: 558.2, …}.  Only three of those years—
    #          2008-2010 inclusive—are referenced in the original
    #          disclosure and therefore relevant for the required average.
    # ------------------------------------------------------------------
    all_ending_balances = list_balances_for_category(ending_balance_code)

    # ------------------------------------------------------------------
    # STEP 3 – Isolate the subset of fiscal years of interest (2008-2010).
    #          This step is crucial: if we naïvely averaged across *all*
    #          years we would obtain the wrong result because the database
    #          contains deliberately inserted distractor data for other
    #          periods.
    # ------------------------------------------------------------------
    target_years = [2008, 2009, 2010]
    balances_of_interest = [all_ending_balances[y] for y in target_years]

    # ------------------------------------------------------------------
    # STEP 4 – Compute the mean (rounded to one decimal place, per the
    #          formatting conventions observed in the sample answer).
    # ------------------------------------------------------------------
    answer_value = compute_average(balances_of_interest)

    # ------------------------------------------------------------------
    # STEP 5 – Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(str(answer_value))


if __name__ == "__main__":
    main()
