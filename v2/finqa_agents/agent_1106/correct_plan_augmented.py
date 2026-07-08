import argparse

# Import the augmented toolset
from tools_augmented import (
    get_last_snapshot_in_year,
    get_share_count_on_date,
)


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def compute_change_in_2011() -> int:
    """Compute the change in *non-vested incentive/performance unit shares*
    (code: "NIPU") that occurred during the fiscal year 2011.

    The required figures are the share counts (in thousands) at the end of
    2010 and 2011.  Using the augmented tools we:
        1. fetch the **latest** snapshot in 2010 and 2011 for the share type;
        2. look up the share counts for those two dates; and
        3. subtract to obtain the net change.
    """
    share_code = "NIPU"  # database identifier for the relevant share type

    # 1) Locate the closing snapshots for 2010 and 2011
    date_2010 = get_last_snapshot_in_year(share_code, 2010)  # expected -> 2010-12-31
    date_2011 = get_last_snapshot_in_year(share_code, 2011)  # expected -> 2011-12-31

    # 2) Retrieve share counts for those dates
    shares_2010 = get_share_count_on_date(share_code, date_2010)
    shares_2011 = get_share_count_on_date(share_code, date_2011)

    # 3) Compute and return the change (in thousands of shares)
    return shares_2011 - shares_2010


# ---------------------------------------------------------------------------
# CLI entry-point – mirrors the behaviour expected by the evaluation harness
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Compute the 2011 change in NIPU shares using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    change = compute_change_in_2011()

    # write the result as a plain string so that the harness can read it back
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(change))


if __name__ == "__main__":
    main()
