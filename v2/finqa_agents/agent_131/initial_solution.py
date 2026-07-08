import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # --- Hard-coded excerpt of the table needed for the computation ---
    # We only keep the row that is required: "net cash used in financing activities"
    # Values are stored as the signed numbers in millions of dollars.
    financing_activities = {
        2007: -2547,
        2006: -2061,
    }

    # Extract the two values
    value_2007 = financing_activities[2007]
    value_2006 = financing_activities[2006]

    # The usual percentage change formula: (new - old) / old * 100.
    # Even though the numbers are negative (cash *used*), we care about the
    # change in magnitude, so we will take the absolute value of the result.
    raw_pct_change = (value_2007 - value_2006) / value_2006 * 100.0
    pct_change = abs(raw_pct_change)

    # Round to one decimal place as presented in the source document
    answer = f"{pct_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
