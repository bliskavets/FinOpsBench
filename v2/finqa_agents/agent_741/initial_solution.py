import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be stored")
    args = parser.parse_args()

    # Data from the table contained in the scenario description.
    # Values are expressed in millions of USD.
    # Even though we could hard-code the final answer, we instead reconstruct it
    # from the raw numbers so the logic is transparent and verifiable.
    commitments_2015 = {
        "operating leases": 427,
        "capital leases": 36,
        "long-term debt": 46,
        "endorsement contracts": 991,
        "product purchase obligations": 3688,
        "other": 309,
    }

    # The table also directly provides the 2015 total; we store it for cross-check
    stated_total_2015 = 5497  # in millions

    # Calculate the total from the individual components to make sure
    # everything adds up (serves as an integrity check)
    calculated_total_2015 = sum(commitments_2015.values())

    # In case the manual transcription made an error, fall back to the stated total
    # from the report so that the percentage calculation matches the original data.
    if calculated_total_2015 != stated_total_2015:
        total_2015 = stated_total_2015
    else:
        total_2015 = calculated_total_2015

    operating_leases_2015 = commitments_2015["operating leases"]

    percentage = (operating_leases_2015 / total_2015) * 100

    # The report rounds percentages to the nearest whole number.
    rounded_percentage = round(percentage)

    answer = f"{rounded_percentage}%"

    # Write the answer to the required output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()