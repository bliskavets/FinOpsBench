import argparse
from tools import get_transportation_storage_cost, combine_costs

# Years we are interested in, as stated in the question (most-recent first)
YEARS = [2017, 2016, 2015]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Retrieve the individual yearly figures using the dedicated tool.
    yearly_costs = [get_transportation_storage_cost(yr) for yr in YEARS]

    # 2. Combine them with the arithmetic helper tool.
    total_cost = combine_costs(yearly_costs)

    # 3. Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_cost))

if __name__ == "__main__":
    main()