import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file to write the result")
    args = parser.parse_args()

    # Values extracted from the 2013 reorganization items table (in millions)
    labor_related_deemed_claim = 1733
    total_reorg_items_net = 2655

    # Calculate percentage
    percentage = (labor_related_deemed_claim / total_reorg_items_net) * 100

    # Round to one decimal place to match the expected format
    answer = f"{percentage:.1f}%"

    # Write the answer
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()