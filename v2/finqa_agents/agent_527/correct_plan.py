import argparse
from tools import fetch_client_deposits_year, percentage_change

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Retrieve the two data points needed
    value_2018 = fetch_client_deposits_year(2018)
    value_2017 = fetch_client_deposits_year(2017)

    # 2. Compute the percentage change using the provided helper tool
    pct = percentage_change(value_2018, value_2017)

    # 3. Format as a percentage string with one decimal place
    answer = f"{pct}%"

    # 4. Persist the answer for the evaluation harness
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()