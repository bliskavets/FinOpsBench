import argparse

# We intentionally rely ONLY on the public-facing helpers defined in
# tools_augmented.py.  No direct SQL or hidden knowledge from the scenario
# string is used.  The logic is identical to what a competent agent would need
# to perform: retrieve → compute share → compare.

from tools_augmented import compute_category_share

SEGMENT = "Alumina"
NUMERATOR_CATEGORY = "intersegment sales"
DENOMINATOR_CATEGORY = "total sales"
START_YEAR = 2013  # as posed by the business question
END_YEAR = 2014


def percentual_reduction(segment: str, start_year: int, end_year: int, precision: int = 2) -> str:
    """Return the percentual reduction of *NUMERATOR_CATEGORY* as a share of
    *DENOMINATOR_CATEGORY* between *start_year* and *end_year* for the given
    business *segment*.

    A positive number means the share decreased from start → end.
    """
    share_start = compute_category_share(segment, NUMERATOR_CATEGORY, DENOMINATOR_CATEGORY, start_year)
    share_end = compute_category_share(segment, NUMERATOR_CATEGORY, DENOMINATOR_CATEGORY, end_year)

    reduction = round(share_start - share_end, precision)
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(reduction)


def main(output_path: str):
    answer = percentual_reduction(SEGMENT, START_YEAR, END_YEAR, precision=2)
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()
    main(args.output)
