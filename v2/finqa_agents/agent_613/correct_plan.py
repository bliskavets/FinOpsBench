import argparse

from tools import fetch_segment_sales, fetch_total_sales, compute_percentage


SERVICES_SEGMENT_NAME = "services_and_software"
TARGET_YEAR = 2017

def generate_answer() -> str:
    """Compute the percentage of net sales from services and software in 2017."""
    # Step 1: obtain numerator – net sales for the services & software segment in 2017
    services_sales_2017 = fetch_segment_sales(TARGET_YEAR, SERVICES_SEGMENT_NAME)

    # Step 2: obtain denominator – total consolidated net sales in 2017
    total_sales_2017 = fetch_total_sales(TARGET_YEAR)

    # Step 3: compute the percentage and format it with one decimal place
    percentage_str = compute_percentage(services_sales_2017, total_sales_2017, decimals=1)
    return percentage_str


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be stored.")
    args = parser.parse_args()

    answer = generate_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()