import argparse

# Data extracted from the scenario table (values are in thousands)
TABLE = {
    "2011": 257_971,
    "2012": 254_575,
    "2013": 251_268,
    "2014": 246_392,
    "2015": 238_035,
    "thereafter": 2_584_332,
    "total": 3_832_573,
}


def compute_portion_next_24_months(table):
    """Compute the percentage of total payments due in the next 24 months (2011 & 2012)."""
    next_24_months_payment = table["2011"] + table["2012"]
    total_payment = table["total"]
    percentage = (next_24_months_payment / total_payment) * 100
    # Round to one decimal place as in the correct answer (13.4%)
    return round(percentage, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    result = f"{compute_portion_next_24_months(TABLE)}%"

    with open(args.output, "w") as f:
        f.write(result)


if __name__ == "__main__":
    main()
