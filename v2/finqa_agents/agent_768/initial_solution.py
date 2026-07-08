import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Values extracted from the disclosure table in the scenario description
    # All share figures are given in millions of shares and EPS figures are in dollars per share.
    eps_basic_2007 = 9.32  # basic earnings per share for 2007 (dollars)
    weighted_avg_shares_2007 = 316.3  # weighted-average common shares outstanding (millions)

    # Net income (in millions) = EPS * Shares
    net_income_2007 = eps_basic_2007 * weighted_avg_shares_2007  # resulting unit: million dollars

    # The answer is expected to be rounded to one decimal place, as in the reference answer (2947.9)
    answer = f"{net_income_2007:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()