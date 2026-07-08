import argparse
from tools import list_junk_rating_categories, get_percentage_for_category_year


def main(output_path: str):
    """Compute the share of 2017 derivative receivables that are junk rated.

    Steps of the deterministic plan:
    1. Ask the "list_junk_rating_categories" tool for every bucket that is
       below investment-grade.
    2. For every bucket returned, call the
       "get_percentage_for_category_year(category, 2017)" tool to obtain the
       2017 percentage figure.
    3. Add all figures together; the result is the answer required by the
       question.
    4. Persist the answer as a string to the file supplied via --output.
    """

    # 1. Retrieve junk buckets
    junk_buckets = list_junk_rating_categories()

    # 2. Aggregate the 2017 percentages for those buckets
    total_pct_2017 = 0
    for bucket in junk_buckets:
        pct = get_percentage_for_category_year(bucket, 2017)
        total_pct_2017 += pct

    # 3. Convert to string – the evaluation harness expects a bare number
    answer = str(total_pct_2017)

    # 4. Write answer to disk
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()
    main(args.output)
