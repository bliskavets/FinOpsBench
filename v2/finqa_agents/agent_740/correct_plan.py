import argparse
from tools import (
    get_operating_income_by_segment,
    get_total_operating_income,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step-1: fetch required data through the provided tools
    asia_income_2016 = get_operating_income_by_segment("asia-pacific", 2016)
    total_income_2016 = get_total_operating_income(2016)

    # Step-2: compute percentage that Asia-Pacific represents of total
    answer = calculate_percentage(asia_income_2016, total_income_2016, as_string=True)

    # Persist the answer so that the evaluation script can read it
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
