import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Raw data extracted from the narrative/table (all values in millions)
    cash_provided_by_ops_adjusted_2010 = 4505  # "cash provided by operating activities adjusted for the receivables securitization facility" for 2010
    receivables_securitization_facility_2010 = 400  # receivables securitization facility impact for 2010

    # Percentage calculation (what portion of the adjusted cash provided by operations came from receivables securitization)
    percentage = (receivables_securitization_facility_2010 / cash_provided_by_ops_adjusted_2010) * 100

    # We round to one decimal place because the expected answer is expressed that way
    answer = f"{round(percentage, 1)}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()