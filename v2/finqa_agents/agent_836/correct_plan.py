import argparse

from tools import get_risk_free_rate, compute_difference


def main(output_path: str):
    """Compute the variation in the risk-free interest rate between 2016 and 2015
    using only the abstracted tools exposed to the agent environment.
    The result is written to the file designated by ``output_path``.
    """

    # --- First hop: fetch individual yearly rates --------------------------------
    rate_2016 = get_risk_free_rate(2016)  # returns 1.15 meaning 1.15%
    rate_2015 = get_risk_free_rate(2015)  # returns 1.07 meaning 1.07%

    # --- Second hop: compute absolute difference ---------------------------------
    variation = compute_difference(rate_2016, rate_2015)  # 0.08

    # Format to the required string representation (two decimals plus "%")
    answer = f"{variation:.2f}%"  # "0.08%"

    # Persist the answer
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Derive variation in risk-free rate between 2016 and 2015.")
    parser.add_argument("--output", required=True, help="Path to save the final answer.")
    args = parser.parse_args()
    main(args.output)
