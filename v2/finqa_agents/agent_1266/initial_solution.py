import argparse


def compute_percentage():
    """Compute the requested percentage based on the provided table."""
    # Re-create the relevant part of the table in Python structures.
    # Values are expressed in millions.
    lease_obligations = {
        2015: 142,
        2016: 106,
        2017: 84,
        2018: 63,
        2019: 45,
        'thereafter': 91,
    }

    total_commitments = {
        2015: 3408,
        2016: 867,
        2017: 667,
        2018: 526,
        2019: 467,
        'thereafter': 1781,
    }

    year = 2016

    lease_2016 = lease_obligations[year]
    total_2016 = total_commitments[year]

    percentage = lease_2016 / total_2016 * 100

    # The narrative answer in the filing rounds to the nearest whole percent.
    rounded_percentage = round(percentage)

    return f"{rounded_percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of lease obligations for 2016.")
    parser.add_argument("--output", required=True, help="Path to a file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_percentage()

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()