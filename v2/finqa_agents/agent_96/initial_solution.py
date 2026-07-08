import argparse


def build_table():
    """Return the contractual-obligations table as a list of rows.
    Each row is a dict with the keys that are necessary for the computation.
    We reproduce the numeric information that is present in the scenario
    (values are in millions).  By keeping the data in code and then computing
    from it we avoid hard-coding the final percentage and we stay fully
    deterministic.
    """
    return [
        {
            "category": "operating lease obligations",
            "total": 835,
            "lt_1y": 229,
        },
        {
            "category": "capital purchase obligations",
            "total": 9029,
            "lt_1y": 7888,
        },
        {
            "category": "other purchase obligations and commitments",
            "total": 3249,
            "lt_1y": 1272,
        },
        {
            "category": "tax obligations",
            "total": 4732,
            "lt_1y": 143,
        },
        {
            "category": "long-term debt obligations",
            "total": 40187,
            "lt_1y": 1518,
        },
        {
            "category": "other long-term liabilities",
            "total": 1626,
            "lt_1y": 722,
        },
    ]


def compute_percentage():
    table = build_table()
    payments_lt_1y = sum(row["lt_1y"] for row in table)
    total_payments = sum(row["total"] for row in table)

    percentage = payments_lt_1y / total_payments * 100.0

    # The question asks for the percent; from the example 19.7% they
    # clearly expect one decimal place.
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()