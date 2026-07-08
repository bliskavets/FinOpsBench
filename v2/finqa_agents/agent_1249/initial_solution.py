import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute ratio of reinsurance receivables and premium receivables 2014/2013.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Values extracted from the provided financial table (in US$ thousands)
    receivables_2014 = 29497  # year ended December 31, 2014
    receivables_2013 = 29905  # year ended December 31, 2013

    # Calculate the ratio and round to two decimal places as presented in the answer key
    ratio = round(receivables_2014 / receivables_2013, 2)

    with open(args.output, "w") as f:
        f.write(str(ratio))

if __name__ == "__main__":
    main()
