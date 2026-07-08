import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()

    # Data extracted from the contractual-obligations table in the scenario description.
    # Values are expressed in millions of dollars.
    contractual_obligations_table = {
        "in millions": ["2008", "2009", "2010", "2011", "2012", "thereafter"],
        "maturities of long-term debt (a)": [267, 1300, 1069, 396, 532, 3056],
        "debt obligations with right of offset (b)": [2013, 2013, 2013, 2013, 2013, 5000],
        "lease obligations": [136, 116, 101, 84, 67, 92],
        "purchase obligations (c)": [1953, 294, 261, 235, 212, 1480],
        "total (d)": [2356, 1710, 1431, 715, 811, 9628]
    }

    # Identify the column index for the year 2009
    year_index = contractual_obligations_table["in millions"].index("2009")

    # Retrieve required figures for 2009
    long_term_debt_2009 = contractual_obligations_table["maturities of long-term debt (a)"][year_index]
    total_2009 = contractual_obligations_table["total (d)"][year_index]

    # Calculate the percentage (rounded to the nearest whole percent as in the disclosure).
    percentage = round((long_term_debt_2009 / total_2009) * 100)

    answer = f"{percentage}%"

    # Write the answer to the requested output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()