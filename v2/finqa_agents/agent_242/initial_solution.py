import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Data extracted from the table in the scenario description
    # Values are in the same units (millions of dollars, but the unit cancels in ratio)
    allowance_other = {
        2015: 13,
        2014: 9,
        2013: 13,
    }
    allowance_borrowed = {
        2015: 8,
        2014: 6,
        2013: 6,
    }

    year = 2015
    borrowed = allowance_borrowed[year]
    other = allowance_other[year]

    # Compute percentage
    percentage = borrowed / other * 100

    # Format to one decimal place to match the expected answer format "61.5%"
    answer = f"{percentage:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()