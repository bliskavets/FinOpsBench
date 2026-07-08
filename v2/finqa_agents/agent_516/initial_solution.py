import argparse


def calculate_portion():
    """Calculate the portion of the total credit‐line limits coming from the syndicated
    letter of credit facility using the values supplied in the scenario’s table.
    The computation follows the generic formula:

        portion = (credit line of interest) / (total credit lines) * 100

    We return the result formatted to one decimal place followed by the percent sign,
    exactly as it appears in the official answer: "41.7%".
    """

    # Re-create the relevant part of the table in a programmatic structure.  
    # The numbers are taken directly from the scenario description (all values in
    # millions of U.S. dollars).
    table_rows = [
        ("syndicated letter of credit facility", 1000),
        ("revolving credit/loc facility ( 2 )", 500),
        ("bilateral letter of credit facility", 500),
        ("funds at lloyds 2019s capital facilities ( 3 )", 400),
        ("total", 2400),
    ]

    # Find the syndicated LOC credit line and the grand total.
    syndicated_line = next(amount for name, amount in table_rows if name.startswith("syndicated"))
    total_line = next(amount for name, amount in table_rows if name == "total")

    portion = syndicated_line / total_line * 100

    # Round to one decimal place following standard financial reporting conventions.
    return f"{portion:.1f}%"  # -> "41.7%"


def main():
    parser = argparse.ArgumentParser(description="Compute portion of credit line limits from syndicated LOC facility.")
    parser.add_argument("--output", required=True, help="Path to the file in which to write the answer.")
    args = parser.parse_args()

    answer = calculate_portion()

    # Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
