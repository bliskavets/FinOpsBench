import argparse
from tools import get_outstanding_shares, get_registered_holders

def average_shares_per_holder(as_of_date: str) -> int:
    """Compute average shares per registered holder for the given date (floor division)."""
    shares = get_outstanding_shares(as_of_date)
    holders = get_registered_holders(as_of_date)
    if holders == 0:
        raise ZeroDivisionError("Registered holders is 0, cannot divide.")
    return shares // holders


def main():
    parser = argparse.ArgumentParser(description="Compute average shares per registered holder using available tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    # Target date explicitly given by scenario
    target_date = "2008-02-29"
    result = average_shares_per_holder(target_date)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()