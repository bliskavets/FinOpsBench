import argparse
from tools import (
    get_securities_to_be_issued,
    get_securities_remaining_available,
)


def decide_answer(year: int) -> str:
    """Determine whether more shares have been issued than remain in the plan.

    According to the sample disclosure, we compare:
      • column (c) – securities remaining available for future issuance
      • column (a) – securities to be issued upon exercise of outstanding options

    If column-(c) value is greater than column-(a), we interpret that *more*
    shares have already been issued/allocated than are still waiting to be
    distributed, therefore answer "yes"; otherwise "no".
    """
    # We work with the aggregate ("total") line for the requested fiscal year.
    to_be_issued = get_securities_to_be_issued(year, "total")
    remaining_available = get_securities_remaining_available(year, "total")

    if to_be_issued is None or remaining_available is None:
        raise ValueError("Required figures not found in the database for year " f"{year}.")

    return "yes" if remaining_available > to_be_issued else "no"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    final_answer = decide_answer(2006)

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(final_answer)


if __name__ == "__main__":
    main()
