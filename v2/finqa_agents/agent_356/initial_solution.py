import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Values (in millions) for year-end December 2012 as extracted from the scenario table
    payments_2012 = {
        "one_notch": 1534,
        "two_notch": 2500
    }

    # Compute the requested difference
    difference = payments_2012["two_notch"] - payments_2012["one_notch"]

    # Write the answer as a string
    with open(args.output, "w") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()