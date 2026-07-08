import argparse


def compute_percentage(value_segment, total_value):
    """Compute percentage of value_segment over total_value rounded to whole percentage"""
    return round((value_segment / total_value) * 100)


def clean_number(num_str):
    """Convert number strings like '$ 6504' or '11482' to int."""
    return int(num_str.replace('$', '').replace(',', '').strip())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Data extracted from the provided table in the scenario description
    table = [
        {"reporting_segment": "consumer foods", "fiscal_2006_net_sales": "$ 6504"},
        {"reporting_segment": "food and ingredients", "fiscal_2006_net_sales": "3189"},
        {"reporting_segment": "trading and merchandising", "fiscal_2006_net_sales": "1186"},
        {"reporting_segment": "international foods", "fiscal_2006_net_sales": "603"},
        {"reporting_segment": "total", "fiscal_2006_net_sales": "$ 11482"}
    ]

    # Extract the needed numbers
    food_and_ing_sales = None
    total_sales = None

    for row in table:
        seg = row["reporting_segment"].lower().strip()
        val = clean_number(row["fiscal_2006_net_sales"])
        if seg == "food and ingredients":
            food_and_ing_sales = val
        if seg == "total":
            total_sales = val

    if food_and_ing_sales is None or total_sales is None:
        raise ValueError("Required data not found in the table.")

    percentage = compute_percentage(food_and_ing_sales, total_sales)

    # write to output file
    with open(args.output, 'w') as f:
        f.write(f"{percentage}%")


if __name__ == "__main__":
    main()