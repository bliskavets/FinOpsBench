import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Data extracted from the provided financial table (values are in thousands)
    north_america_operating_income_2016 = 408_424  # $ 408,424
    total_operating_income_2016 = 417_471          # $ 417,471

    # Compute the portion (percentage) contributed by the North America segment
    portion = (north_america_operating_income_2016 / total_operating_income_2016) * 100

    # Format the answer with one decimal place followed by a percent sign
    answer = f"{portion:.1f}%"

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()