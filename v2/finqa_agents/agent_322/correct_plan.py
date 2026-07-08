import argparse

# Import the abstractions (tools) that were defined for the synthetic environment
from tools import get_operating_lease_amount, compute_average


TARGET_YEARS = ["2014", "2015", "2016"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    args = parser.parse_args()

    # 1. Collect the operating lease figures for each of the required years via the provided tool.
    amounts = [get_operating_lease_amount(year) for year in TARGET_YEARS]

    # 2. Compute the arithmetic mean using the dedicated helper tool (forces one extra reasoning hop).
    avg_amount = compute_average(amounts)

    # 3. Format the average to two decimal places, matching the expected answer style.
    final_answer = f"{avg_amount:.2f}"

    # 4. Persist the answer.
    with open(args.output, "w") as f:
        f.write(final_answer)


if __name__ == "__main__":
    main()