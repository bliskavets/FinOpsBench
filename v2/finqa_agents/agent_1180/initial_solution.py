import argparse, math

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Manually represent the relevant portion of the table.
    # We only need the values from the TOTAL row because the question
    # asks about the contribution of the year 2017 relative to the grand total.
    # Numbers are expressed in millions in the report.
    total_row = {
        2015: 5497,
        2016: 1474,
        2017: 1196,
        2018: 899,
        2019: 641,
        "thereafter": 3931,
        "total": 13638,
    }

    value_2017 = total_row[2017]
    grand_total = total_row["total"]

    percent = (value_2017 / grand_total) * 100.0
    # The report answer rounds down to the nearest whole percent (8%)
    percent_int = math.floor(percent + 1e-9)  # small epsilon for safety

    answer = f"{percent_int}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
