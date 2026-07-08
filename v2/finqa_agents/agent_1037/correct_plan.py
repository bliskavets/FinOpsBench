import argparse
from tools import get_eps_value, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in adjusted EPS from 2009 to 2010")
    parser.add_argument("--output", required=True, help="Path to write the computed answer")
    args = parser.parse_args()

    # Step 1: Fetch adjusted EPS values for the two years
    eps_2010 = get_eps_value(2010, "adjusted")
    eps_2009 = get_eps_value(2009, "adjusted")

    # Step 2: Calculate the percentage change
    pct_change = calculate_percentage_change(eps_2009, eps_2010)

    # Step 3: Round to the nearest whole percent as expected in the answer
    rounded_pct = round(pct_change)
    answer = f"{rounded_pct}%"

    # Step 4: Persist the answer to the designated file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()