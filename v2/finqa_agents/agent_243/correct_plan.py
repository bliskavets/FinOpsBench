import argparse
from tools import get_diluted_eps, get_weighted_avg_diluted_shares

def compute_net_income(year: int) -> float:
    """Compute net income (in millions) for *year* using the two provided tools.

    Net income = |diluted EPS| × weighted-average diluted shares (both already in
    consistent units so the result is reported in millions of dollars).
    """
    eps = get_diluted_eps(year)                       # could be negative in a loss year
    shares_mil = get_weighted_avg_diluted_shares(year)
    net_income_mil = abs(eps) * shares_mil            # magnitude only, as required
    return round(net_income_mil, 1)                   # match precision in task


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    answer_value = compute_net_income(2008)           # task specifically asks for 2008

    # Write plain string so the evaluation harness can read & compare
    with open(args.output, "w") as f:
        f.write(str(answer_value))


if __name__ == "__main__":
    main()