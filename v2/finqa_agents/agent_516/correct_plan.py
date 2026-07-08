import argparse
from tools import get_credit_limit_by_facility, get_total_credit_line_limit


def compute_portion() -> str:
    """Compute the share (percentage) of the overall credit-line limits that
    belongs to the *Syndicated Letter of Credit Facility*.

    Steps (explicit so that an agent can replicate them with the public tools):
      1. Obtain the credit-line limit for the specific facility via
         `get_credit_limit_by_facility`.
      2. Obtain the aggregate limit across *all* facilities via
         `get_total_credit_line_limit`.
      3. Calculate the ratio and format it with one decimal place followed by
         a percent sign, mirroring the style used in the financial narrative
         (e.g. "41.7%").
    """
    syndicated_limit = get_credit_limit_by_facility("Syndicated Letter of Credit Facility")
    total_limit = get_total_credit_line_limit()

    if total_limit == 0:
        raise ZeroDivisionError("Total credit line limit is zero – cannot compute percentage.")

    portion_pct = syndicated_limit / total_limit * 100.0
    return f"{portion_pct:.1f}%"  # e.g. "41.7%"


def main():
    parser = argparse.ArgumentParser(
        description="Derive the portion of total credit-line limits coming from the syndicated LOC facility."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    answer = compute_portion()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
