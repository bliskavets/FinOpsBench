import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute growth rate in other assets from 2008 to 2009")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Values extracted from the disclosure table (in thousands)
    other_assets_2009 = 191_265  # value for 2009
    other_assets_2008 = 216_529  # value for 2008

    # Compute growth rate: (2009 - 2008) / 2008 * 100
    growth_rate = (other_assets_2009 - other_assets_2008) / other_assets_2008 * 100

    # Round to one decimal place as shown in the expected answer
    growth_rate_rounded = round(growth_rate, 1)

    # Format as percentage string
    answer = f"{growth_rate_rounded}%"

    # Write answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()