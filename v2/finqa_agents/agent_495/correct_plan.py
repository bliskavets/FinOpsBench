import argparse
from tools import (
    get_dividend_per_share,
    get_dividend_aggregate_amount_million,
    calculate_number_of_stockholders,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step-1: identify the record date we are interested in (as stated in the question)
    record_date = "2017-01-12"  # ISO-8601 format expected by the helper tools

    # Step-2: fetch the two fundamental inputs from the database through the tools layer
    per_share = get_dividend_per_share(record_date)
    aggregate_million = get_dividend_aggregate_amount_million(record_date)

    if per_share is None or aggregate_million is None:
        raise ValueError(
            f"Missing dividend information for record date {record_date}. Did you run the DB generator?"
        )

    # Step-3: compute the number of stockholders (i.e., shares, rounded to millions)
    stockholders_million = calculate_number_of_stockholders(per_share, aggregate_million)

    # The narrative answer expects the raw integer (e.g., "148")
    answer = str(stockholders_million)

    # Step-4: persist the answer so that the evaluation harness can pick it up
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
