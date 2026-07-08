import argparse
from tools import get_exposure_for_rating_bucket, get_total_exposure_for_year


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of exposure for a given rating bucket (correct plan – step 4).")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Step 1 – retrieve the two required numeric values via the provided tools
    year = 2014
    bucket_name = "a+/a1 to a-/a3"

    bucket_exposure = get_exposure_for_rating_bucket(year, bucket_name)
    total_exposure = get_total_exposure_for_year(year)

    # Step 2 – compute percentage share
    percentage = bucket_exposure / total_exposure * 100.0

    # Step 3 – format with one decimal place as in the report (23.5%)
    answer_str = f"{percentage:.1f}%"

    # Persist the answer
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
