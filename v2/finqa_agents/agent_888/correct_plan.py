import argparse
from tools import find_company_id, get_cumulative_index_value, compute_percentage_increase

COMPANY_QUERY = "fidelity national information services inc ."
TARGET_PERIOD = "12/12"
BASE_VALUE = 100.0  # per SEC cumulative-return graphs the base year is normalised to 100

def main(output_path: str):
    # 1. Identify the company inside the synthetic DB
    company_id = find_company_id(COMPANY_QUERY)

    # 2. Retrieve the reported cumulative index value for the desired period
    final_index_value = get_cumulative_index_value(company_id, TARGET_PERIOD)

    # 3. Convert the index value into the percentage cumulative return
    cumulative_return = compute_percentage_increase(BASE_VALUE, final_index_value)

    # 4. Format and store the answer
    answer = f"{cumulative_return:.2f}%"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()
    main(args.output)
