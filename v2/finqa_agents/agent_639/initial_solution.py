import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Data extracted from the scenario's table (in millions of dollars)
    table = {
        "bank":        {"2011": 35066, "2012": 38280, "2013": 8013, "2014": 7620, "2015": 6380, "thereafter": 17875},
        "non-bank":    {"2011": 15213, "2012": 25950, "2013": 7858, "2014": 5187, "2015": 3416, "thereafter": 18381},
        "parent company": {"2011": 21194, "2012": 30004, "2013": 21348, "2014": 19096, "2015": 12131, "thereafter": 88171},
        "total":       {"2011": 71473, "2012": 94234, "2013": 37219, "2014": 31903, "2015": 21927, "thereafter": 124427}
    }

    # Fetch 2011 amounts
    bank_2011 = table["bank"]["2011"]
    total_2011 = table["total"]["2011"]

    # Compute percentage of total represented by bank subsidiary obligations
    percentage = (bank_2011 / total_2011) * 100

    # Round to nearest whole number, as the reported answer is 49%
    rounded_percentage = round(percentage)

    answer = f"{rounded_percentage}%"

    # Write the answer to the required output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()