import argparse

# Initial solution to compute the correct answer for the question:
# "what is the par value of the redeemed preferred a units , in millions?"
# The information is taken from the data table that appears in the scenario
# description.  The code parses the table, locates the row corresponding to
# "preferred a units" and returns the numeric value that is shown in the
# "par value redeemed ( in millions )" column.
#
# NOTE: This is a *synthetic* environment – the data table is embedded here
# exactly as it appears in the scenario so that the programme is fully
# self-contained and reproducible.

def load_table():
    """Return the table from the scenario as a list of dictionaries."""
    # The table from the scenario
    raw_rows = [
        # header is: |type|units redeemed|par value redeemed ( in millions )|redemption type|
        ("preferred a units",  2_200_000, 4.8,  "cash"),
        ("class a preferred units", 2000, 20.0, "cash"),
        ("class b-1 preferred units", 2438, 24.4, "cash"),
        ("class b-2 preferred units", 5576, 55.8, "cash/charitable contribution"),
        ("class c downreit units", 61804, 1.9, "cash"),
    ]

    keys = [
        "type",
        "units redeemed",
        "par value redeemed ( in millions )",
        "redemption type",
    ]

    return [dict(zip(keys, row)) for row in raw_rows]


def compute_answer():
    """Compute the required answer based on the table."""
    table = load_table()

    for row in table:
        if row["type"].strip().lower() == "preferred a units":
            # The column already stores the par value in millions
            return str(row["par value redeemed ( in millions )"])

    raise ValueError("Row for preferred a units not found in table")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
