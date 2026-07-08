import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to save answer")
    args = parser.parse_args()

    # Data extracted from the provided table in the scenario description.
    # The table summarises Welltower's consolidated portfolio for the year ended Dec 31, 2016.
    # We only need the number of properties for the "outpatient medical" segment and the total number of properties.
    outpatient_medical_properties = 262
    total_properties = 1313

    # Calculate the portion (percentage) of total properties that are outpatient medical.
    portion = outpatient_medical_properties / total_properties * 100  # as a percentage

    # We are asked for the portion, which should match the format shown in the table (one decimal place with a % sign).
    answer = f"{portion:.1f}%"

    # Write the answer to the specified output file.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
