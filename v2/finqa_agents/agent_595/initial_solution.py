import argparse
import re

def parse_amount(value: str) -> float:
    """Convert a string like '$ 1,800' or '600' into a float 1800 or 600"""
    # Remove dollar signs, commas, and spaces
    cleaned = value.replace("$", "").replace(",", "").strip()
    if cleaned in ("-", ""):
        return 0.0
    try:
        return float(cleaned)
    except ValueError:
        # Fallback – if there are unexpected characters, keep numeric part only
        nums = re.findall(r"[-]?\d*\.?\d+", cleaned)
        return float(nums[0]) if nums else 0.0


def build_table():
    """Hard-codes the table into a list of dictionaries for ease of use."""
    # Each row corresponds to one commitment category.
    # Numbers are taken directly from the scenario table (already cleaned).
    return [
        {
            "commitment": "credit facilities",
            "total": 1800,
            "2013": 0,
            "2014": 0,
            "2015": 1800,
            "2016": 0,
            "2017": 0,
            "after_2017": 0,
        },
        {
            "commitment": "receivables securitization facility",
            "total": 600,
            "2013": 600,
            "2014": 0,
            "2015": 0,
            "2016": 0,
            "2017": 0,
            "after_2017": 0,
        },
        {
            "commitment": "guarantees",
            "total": 307,
            "2013": 8,
            "2014": 214,
            "2015": 12,
            "2016": 30,
            "2017": 10,
            "after_2017": 33,
        },
        {
            "commitment": "standby letters of credit",
            "total": 25,
            "2013": 24,
            "2014": 1,
            "2015": 0,
            "2016": 0,
            "2017": 0,
            "after_2017": 0,
        },
        {
            "commitment": "total commercial commitments",
            "total": 2732,
            "2013": 632,
            "2014": 215,
            "2015": 1812,
            "2016": 30,
            "2017": 10,
            "after_2017": 33,
        },
    ]


def compute_current_portion(row):
    """Given a row dict, compute the percentage of the total that is considered current (year 2013)."""
    total = row["total"]
    current = row["2013"]
    if total == 0:
        return 0
    return round((current / total) * 100)


def main():
    parser = argparse.ArgumentParser(description="Initial solution for computing the portion of current standby letters of credit.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    table = build_table()
    # Find the row corresponding to standby letters of credit
    standby_row = next(row for row in table if row["commitment"] == "standby letters of credit")
    portion_percent = compute_current_portion(standby_row)

    answer = f"{portion_percent}%"  # Format as percentage string

    # Write the answer to the output file
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
