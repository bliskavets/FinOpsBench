import argparse
from tools import (
    get_cumulative_value,
    percentage_change,
    difference_between_returns,
)

# -----------------------------------------------------------------------------
# Correct plan for answering the question
# -----------------------------------------------------------------------------
# Question restated (for developer reference):
#   "What was the difference in percentage of cumulative return for LKQ
#    Corporation and the peer group for the five years ended 12/31/2012?"
#
# Interpretation:
#   • Five-year window ends on 2012-12-31 and therefore starts on 2007-12-31.
#   • We need cumulative-return % for each entity from 2007-12-31 → 2012-12-31.
#   • Then produce the arithmetic difference: LKQ % − PeerGroup %.
#   • Return formatted as, e.g., "-9%" (no “+” for positive, include sign for
#     negative).
#
# Tools available (imported above):
#   • get_cumulative_value(entity, report_date)
#   • percentage_change(initial_value, final_value)
#   • difference_between_returns(return_a, return_b)
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Constants for the calculation
    INIT_DATE = "2007-12-31"
    FINAL_DATE = "2012-12-31"

    # Fetch starting and ending dollar values for each entity
    lkq_start = get_cumulative_value("lkq corporation", INIT_DATE)
    lkq_end = get_cumulative_value("lkq corporation", FINAL_DATE)

    peer_start = get_cumulative_value("peer group", INIT_DATE)
    peer_end = get_cumulative_value("peer group", FINAL_DATE)

    # Compute percentage cumulative returns over the 5-year span
    lkq_return_pct = percentage_change(lkq_start, lkq_end)
    peer_return_pct = percentage_change(peer_start, peer_end)

    # Compute the arithmetic difference LKQ – PeerGroup
    diff_pct = difference_between_returns(lkq_return_pct, peer_return_pct)

    # Format: include minus sign if negative; omit plus sign if positive
    answer_str = f"{diff_pct}%" if diff_pct < 0 else f"{diff_pct}%".lstrip("+")

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
