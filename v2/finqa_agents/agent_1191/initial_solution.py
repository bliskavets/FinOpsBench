import argparse
import json

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()

    # Data extracted from the table in the scenario description
    # Format: impairment category -> impairment amount in millions
    impairments_2010 = {
        "Southland (Huntington Beach)": 200,
        "Tisza II": 85,
        "Deepwater": 79,
        "Other": 25
    }

    deepwater_write_down = impairments_2010["Deepwater"]
    total_impairments = sum(impairments_2010.values())

    # Calculate percentage
    percent = (deepwater_write_down / total_impairments) * 100

    # Round to one decimal place as shown in the example answer (19.5%)
    percent_rounded = round(percent, 1)

    answer = f"{percent_rounded}%"

    # Write answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()