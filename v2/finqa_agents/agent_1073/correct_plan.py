import argparse
from tools import compute_intersegment_share


def percentual_reduction(start_year: int, end_year: int, precision: int = 2) -> str:
    """Return the percentual reduction of the intersegment‐sales share (vs. total sales)
    between *start_year* and *end_year* as a string with the requested precision
    followed by the percent sign.  A positive value means the share decreased
    (i.e. was higher in *start_year* than in *end_year*).
    """
    share_start = compute_intersegment_share(start_year)  # e.g. 40.1906
    share_end = compute_intersegment_share(end_year)      # e.g. 35.6147

    reduction = round(share_start - share_end, precision)
    # Format with the exact number of decimals requested
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(reduction)


def main(output_path: str):
    # According to the business question we need the reduction *from* 2013 *to* 2014
    answer = percentual_reduction(2013, 2014, precision=2)
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()
    main(args.output)
