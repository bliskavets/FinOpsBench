import argparse
from tools import (
    list_available_nol_periods,
    get_federal_nol_amount,
    calculate_percentage,
)


def solve() -> str:
    """Implements the multi-step logic to answer the question:

    "At December 31, 2003 what was the percent of the total company’s
    federal net operating loss carry-forwards set to expire between
    2009 to 2013?"

    Steps (explicitly using the public tools):
        1. Ask the database which NOL expiry periods exist (excluding the
           aggregate "total" row).  This makes the solution agnostic to
           hard-coded labels.
        2. Identify the target label that covers 2009-2013.
        3. Retrieve the federal NOL amount for that target period.
        4. Retrieve the federal NOL amount for the special label
           "total".
        5. Compute the percentage and format it with two decimals.
    """

    # 1. Obtain all available period labels first – demonstrates one hop.
    periods = list_available_nol_periods()

    # 2. Find the label that corresponds to 2009-2013.  Do not assume
    #    order – search explicitly so that the code still works if extra
    #    periods are inserted in the future.
    target_label = None
    for label in periods:
        if label.startswith("2009") and label.endswith("2013"):
            target_label = label
            break

    if target_label is None:
        raise ValueError("Could not find NOL period for 2009-2013 in DB")

    # 3. Fetch the federal NOL amount for the target period.
    federal_target = get_federal_nol_amount(target_label)

    # 4. Fetch the federal NOL grand total.
    federal_total = get_federal_nol_amount("total")

    # 5. Convert to percentage.
    return calculate_percentage(federal_target, federal_total, ndigits=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()