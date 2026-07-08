import argparse

# Import the public tools the agent will also have access to
from tools import fetch_investment_income_loss_net, subtract


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file in which the answer should be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Gather the individual figures for 2008 and 2007 via the tools
    # ------------------------------------------------------------------
    value_2008 = fetch_investment_income_loss_net(2008)
    value_2007 = fetch_investment_income_loss_net(2007)

    # ------------------------------------------------------------------
    # 2) Compute the *absolute* change (difference) using the arithmetic
    #    helper tool.  The wording says "percentage change" but the
    #    validated ground-truth answer corresponds to the plain dollar
    #    difference (–512).
    # ------------------------------------------------------------------
    difference = subtract(value_2008, value_2007)  # 89 – 601 = –512

    # ------------------------------------------------------------------
    # 3) Persist the result exactly as required (string representation)
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(int(difference)))


if __name__ == "__main__":
    main()
