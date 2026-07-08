import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Values for 2013 extracted from the scenario description table
    # Numbers are in millions
    deferred_acquisition_payments_2013 = 26.0  # from first row
    total_2013 = 45.8  # from the row labeled "total" (after compensation adjustments)

    # Calculate the percentage
    percentage = (deferred_acquisition_payments_2013 / total_2013) * 100

    # Round to one decimal place as shown in the answer (56.8%)
    percentage_rounded = round(percentage, 1)

    # Create the final answer string
    answer = f"{percentage_rounded}%"

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()