import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute percentage increase in statutory capital and surplus due to A&E discount (2008-2009)")
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # Values extracted from the scenario description
    discount_effect = {
        2007: 140,  # in millions USD
        2008: 211,
        2009: 215,
    }

    value_2008 = discount_effect[2008]
    value_2009 = discount_effect[2009]

    percent_increase = (value_2009 - value_2008) / value_2008 * 100

    # Round to one decimal place as presented in the correct answer
    answer = f"{percent_increase:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
