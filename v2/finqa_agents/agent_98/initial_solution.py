import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Values extracted from the contractual obligations table (in millions)
    operating_leases = 143.2
    total_obligations = 4386.1

    # Calculate percentage
    percentage = (operating_leases / total_obligations) * 100

    # Round to one decimal place as presented in the correct answer
    answer = f"{percentage:.1f}%"

    # Write the result to the requested output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
