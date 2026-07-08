import argparse
import json

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Data extracted from the table in the scenario description
    cumulative_returns = {
        "jpmorgan chase": {
            2010: 100.00,
            2011: 80.03,
            2012: 108.98,
            2013: 148.98,
            2014: 163.71,
            2015: 177.40,
        },
        "kbw bank index": {
            2010: 100.00,
            2011: 76.82,
            2012: 102.19,
            2013: 140.77,
            2014: 153.96,
            2015: 154.71,
        },
    }

    # Compare the 2015 cumulative return for JPMorgan Chase & KBW Bank Index
    jpm_2015 = cumulative_returns["jpmorgan chase"][2015]
    kbw_2015 = cumulative_returns["kbw bank index"][2015]

    answer = "yes" if jpm_2015 > kbw_2015 else "no"

    # Write the answer as plain text to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
