import argparse

from tools import (
    get_equity_revenue_billion,
    get_private_equity_net_gain_billion,
)


def compute_answer() -> str:
    """Follow the reasoning steps an agent should do via the public tools.

    1. Ask for 2017 equity-securities net revenues (in billions).
    2. Ask for 2017 net gains from private-equity investments (in billions).
    3. Add the two numbers because the question explicitly says
       "when **including** net gains from private equities".
    """
    equity_revenue_2017 = get_equity_revenue_billion(2017)
    private_equity_gain_2017 = get_private_equity_net_gain_billion(2017)

    total = equity_revenue_2017 + private_equity_gain_2017

    # One decimal place is enough (expected answer "8.4")
    return f"{total:.1f}"


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan: solve Goldman-Sachs equity revenue question via tools"
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
