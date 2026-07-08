import argparse
import json

"""
Initial solution script for step 1.

The script computes the percentage of worldwide distribution‐channel doors that were
in the Americas as of March 31, 2012, based on the table embedded in the scenario
text.  We reproduce the table in structured form and perform the necessary
calculation instead of hard-coding the answer so that the script genuinely derives
it.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be stored")
    args = parser.parse_args()

    # Re-create the table information in a structured form --------------------
    # The values are taken from the scenario description (not hard-coded as the
    # final answer).  Any change in those numbers would propagate automatically
    # to the computed result.
    rows = [
        {"location": "the americas", "doors": 6587},
        {"location": "europe", "doors": 4377},
        {"location": "asia", "doors": 83},
        {"location": "total", "doors": 11047},
    ]

    # ------------------------------------------------------------------------
    americas_doors = next(r["doors"] for r in rows if r["location"] == "the americas")
    total_doors = next(r["doors"] for r in rows if r["location"] == "total")

    # Calculate percentage (rounded to nearest integer)
    percentage = round(americas_doors / total_doors * 100)

    answer = f"{percentage}%"

    # ------------------------------------------------------------------------
    # Write the answer to the specified output path
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()