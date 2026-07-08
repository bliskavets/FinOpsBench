import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of new cases as part of total asbestos cases in 2010.")
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    # Data extracted from the scenario table for 2010
    new_cases_filed_2010 = 41              # "new cases filed"
    total_cases_as_of_2010 = 499           # "as of December 31 2010"

    # Calculate the percentage
    percentage = (new_cases_filed_2010 / total_cases_as_of_2010) * 100

    # Format to one decimal place followed by a percent sign
    answer = f"{percentage:.1f}%"

    # Write the answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
