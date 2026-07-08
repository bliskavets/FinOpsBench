import argparse
from pathlib import Path

# Import the high-level helpers created in tools.py.  We *only* talk to the
# database through these functions so that an agent (or any caller) need not
# know SQL.
from tools import (
    get_share_based_compensation_net,
    get_share_based_compensation_pre_tax,  # imported but not strictly used
)

# -----------------------------------------------------------------------------
# Helper logic (domain-agnostic)
# -----------------------------------------------------------------------------

def pct_change(old: float, new: float) -> int:
    """Return the percent change from *old* to *new* rounded to nearest int."""
    if old == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of 0.")
    return round((new - old) / old * 100)


# -----------------------------------------------------------------------------
# Main orchestration – this is effectively the *gold reference* plan that an
# agent is expected to discover, albeit maybe with different intermediate
# thoughts.  The steps are:
#   1) Fetch 2011 net-of-tax expense.
#   2) Fetch 2012 net-of-tax expense.
#   3) Compute the percent change and format it.
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute correct answer and write it to file.")
    parser.add_argument("--output", required=True, help="Path to output file where answer will be stored.")
    args = parser.parse_args()

    # Step 1 & 2: data retrieval (two separate calls – two hops)
    net_2011 = get_share_based_compensation_net(2011)
    net_2012 = get_share_based_compensation_net(2012)

    # (Optional) Distraction call – shows caller *could* access other info, but
    # result is intentionally unused.  Keeps the interface realistic.
    _ = get_share_based_compensation_pre_tax(2012)  # ignored on purpose

    # Step 3: analytical calculation
    change_percent = pct_change(net_2011, net_2012)

    answer = f"{change_percent}%"  # Required output format

    # Persist the answer so the evaluation harness can read it.
    output_path = Path(args.output)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()