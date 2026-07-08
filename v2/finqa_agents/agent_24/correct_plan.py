import argparse
from tools import get_number_of_communities, calculate_percentage

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of consolidated communities among total communities using tools")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Step 1: fetch the two required scalar values via the provided tools
    consolidated_count = get_number_of_communities("consolidated")
    total_count = get_number_of_communities("total")

    # Step 2: compute percentage via the helper tool
    answer = calculate_percentage(consolidated_count, total_count, precision=2)

    # Step 3: write result
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()