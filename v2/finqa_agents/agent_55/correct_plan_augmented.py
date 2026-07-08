import argparse

from tools_augmented import (
    lookup_entity_id,
    get_cumulative_return_by_id,
    compute_difference,
    format_as_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the difference in cumulative total return between A. O. Smith Corp and the S&P SmallCap 600 Index for the 5-year period ending 2007-12-31 using the augmented toolset.")
    parser.add_argument(
        "--output", required=True, help="Path of the file where the answer string will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Resolve the internal database IDs for each entity --------------
    # ------------------------------------------------------------------
    smith_id = lookup_entity_id("a o smith corp")
    sp600_id = lookup_entity_id("s&p smallcap 600 index")

    # ------------------------------------------------------------------
    # 2) Fetch each entity's cumulative return as of 2007-12-31 ----------
    # ------------------------------------------------------------------
    AS_OF_DATE = "2007-12-31"
    smith_return = get_cumulative_return_by_id(smith_id, AS_OF_DATE)
    sp600_return = get_cumulative_return_by_id(sp600_id, AS_OF_DATE)

    # ------------------------------------------------------------------
    # 3) Compute the difference (A.O. Smith – S&P SmallCap 600) ----------
    # ------------------------------------------------------------------
    diff_value = compute_difference(smith_return, sp600_return)

    # ------------------------------------------------------------------
    # 4) Format the numeric difference as a signed percentage string -----
    # ------------------------------------------------------------------
    answer = format_as_percentage(diff_value)

    # ------------------------------------------------------------------
    # 5) Persist the answer to the requested output file -----------------
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
