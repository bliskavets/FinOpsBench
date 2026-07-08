import argparse

from tools import (
    get_purchased_common_shares,
    get_reissued_common_shares,
)

def compute_net_purchase(year: int) -> str:
    """Compute net purchase (purchased – re-issued) of common shares for a
    given fiscal year using the abstractions provided in tools.py.

    Args:
        year (int): Fiscal year of interest (e.g., 2018).

    Returns:
        str: Net purchase expressed in millions as a string, trimmed of any
             insignificant trailing zeros (e.g., "12.5", "13").
    """
    purchased = get_purchased_common_shares(year)
    reissued = get_reissued_common_shares(year)

    net_value = purchased - reissued

    # Format: avoid trailing zeros while keeping at most one decimal place
    if net_value.is_integer():
        return str(int(net_value))
    else:
        return ("%s" % net_value).rstrip("0").rstrip(".")


def main():
    parser = argparse.ArgumentParser(
        description="Derive net purchase of common shares for 2018 using provided tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_net_purchase(2018)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
