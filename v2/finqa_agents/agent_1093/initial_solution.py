import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()

    # Data extracted from the scenario's purchase-commitment table (in millions)
    purchase_commitments = {
        2016: 95.3,
        2017: 60.3,
        2018: 28.0,
        2019: 28.0,
        2020: 23.4,
        "thereafter": 77.0,
    }

    total_commitments = 312.0  # Stated explicitly in the scenario table

    # Commitments due after 2020 correspond to the "thereafter" bucket
    after_2020 = purchase_commitments["thereafter"]

    percentage_after_2020 = (after_2020 / total_commitments) * 100

    # Round to one decimal place to match the reported precision
    answer = f"{percentage_after_2020:.1f}%"

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()