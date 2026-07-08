import argparse
from tools import get_risk_free_rate, compute_percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Fetch the needed data via the approved tools
    rate_2004 = get_risk_free_rate(2004)  # 3.02
    rate_2005 = get_risk_free_rate(2005)  # 4.19

    # 2. Compute the growth rate using the dedicated helper tool
    growth_percent = compute_percentage_change(rate_2004, rate_2005)  # ≈ 38.74

    # 3. Format the answer exactly as expected (single-decimal percentage)
    answer = f"{growth_percent:.1f}%"

    # 4. Persist the answer so the evaluation script can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()