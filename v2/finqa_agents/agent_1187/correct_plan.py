import argparse
from tools import (
    get_pro_forma_assets,
    get_pro_forma_liabilities,
    calculate_equity,
)


def main():
    """Obtain the pro-forma shareholders’ equity by orchestrating the tools.

    The logic purposefully proceeds in multiple hops:
      1. Fetch the pro-forma total assets via the dedicated tool.
      2. Fetch the pro-forma total liabilities via its own tool.
      3. Feed both numbers into the arithmetic helper-tool to compute equity.
      4. Round to the nearest whole number and emit as the required string.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Hop 1 – pull assets
    assets_pf = get_pro_forma_assets()

    # Hop 2 – pull liabilities
    liabilities_pf = get_pro_forma_liabilities()

    # Hop 3 – compute equity
    equity_pf = calculate_equity(assets_pf, liabilities_pf)

    # Problem statement expects an integer in billions (e.g., "123")
    answer = str(int(round(equity_pf)))

    # Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()