import argparse, re, math, textwrap, sys

def extract_numbers(s: str):
    """Extract needed numbers for 2008 from the scenario text"""
    # normalize whitespace and lowercase for robust matching
    lowered = s.lower()

    # pattern for total barrels per day for 2008 (thousands)
    total_pattern = re.compile(r"\|\s*total[^|]*\|\s*([0-9]+)\s*\|")
    total_match = total_pattern.search(lowered)
    if not total_match:
        raise ValueError("Could not locate total volume for 2008 in the table text.")
    total_2008 = int(total_match.group(1))

    # pattern for average sales price row – capture something like $ 109.49 under 2008 column
    price_pattern = re.compile(r"\|\s*average sales price[^|]*\|\s*\$\s*([0-9]+\.[0-9]+)")
    price_match = price_pattern.search(lowered)
    if not price_match:
        raise ValueError("Could not locate average sales price for 2008.")
    price_2008 = float(price_match.group(1))

    return total_2008, price_2008


def compute_revenue(total_thousand_barrels_per_day: int, price_per_barrel: float) -> int:
    """Compute revenue as in the source answer: just multiply the figures and round to nearest integer"""
    revenue = total_thousand_barrels_per_day * price_per_barrel
    # As in the reference answer, round to nearest integer (0 decimals)
    return int(round(revenue))


def main():
    parser = argparse.ArgumentParser(description="Compute refined product sales revenue for 2008.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # Embedded scenario text (the agent will receive something similar but for this solution we embed it)
    scenario_text = textwrap.dedent("""
    the following table sets forth our refined products sales by product group and our average sales price for each of the last three years .
    refined product sales ( thousands of barrels per day ) 2008 2007 2006 .

    ----
    Table:

    |( thousands of barrels per day )|2008|2007|2006|
    |-|-|-|-|
    |gasoline|756|791|804|
    |distillates|375|377|375|
    |propane|22|23|23|
    |feedstocks and special products|100|103|106|
    |heavy fuel oil|23|29|26|
    |asphalt|76|87|91|
    |total ( a )|1352|1410|1425|
    |average sales price ( dollars per barrel )|$ 109.49|$ 86.53|$ 77.76|
    ----
    """)

    total_2008, price_2008 = extract_numbers(scenario_text)
    revenue_2008 = compute_revenue(total_2008, price_2008)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(revenue_2008))


if __name__ == "__main__":
    main()