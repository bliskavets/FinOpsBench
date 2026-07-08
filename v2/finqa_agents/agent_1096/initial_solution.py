import argparse, re, textwrap

scenario_description = textwrap.dedent("""
    entergy new orleans , inc .
    and subsidiaries management 2019s financial discussion and analysis results of operations net income 2016 compared to 2015 net income increased $ 3.9 million primarily due to higher net revenue , partially offset by higher depreciation and amortization expenses , higher interest expense , and lower other income .
    2015 compared to 2014 net income increased $ 13.9 million primarily due to lower other operation and maintenance expenses and higher net revenue , partially offset by a higher effective income tax rate .
    net revenue 2016 compared to 2015 net revenue consists of operating revenues net of : 1 ) fuel , fuel-related expenses , and gas purchased for resale , 2 ) purchased power expenses , and 3 ) other regulatory charges .
    following is an analysis of the change in net revenue comparing 2016 to 2015 .
    amount ( in millions ) .
""")

def extract_net_income_increases(text: str):
    """Return a list of (year_pair, increase_value) sorted as they appear in the text"""
    pattern = re.compile(r"(\d{4}\s+compared\s+to\s+\d{4}).*?net income increased \$\s*([0-9]+(?:\.[0-9]+)?)", re.IGNORECASE)
    results = []
    for match in pattern.finditer(text):
        year_pair = match.group(1).strip()
        value = float(match.group(2))
        results.append((year_pair, value))
    return results

def main(output_path: str):
    # Extract the two increases
    increases = extract_net_income_increases(scenario_description)
    if len(increases) < 2:
        raise ValueError("Could not find both net income increases in the scenario description.")

    # Identify the specific years of interest
    inc_2016_vs_2015 = None
    inc_2015_vs_2014 = None
    for year_pair, value in increases:
        if "2016" in year_pair and "2015" in year_pair:
            inc_2016_vs_2015 = value
        elif "2015" in year_pair and "2014" in year_pair:
            inc_2015_vs_2014 = value
    if inc_2015_vs_2014 is None or inc_2016_vs_2015 is None:
        # Fallback: assume the first smaller value is 2016 vs 2015, the larger is 2015 vs 2014
        sorted_vals = sorted([v for _, v in increases])
        inc_2016_vs_2015 = sorted_vals[0]
        inc_2015_vs_2014 = sorted_vals[-1]

    percent = round((inc_2015_vs_2014 / inc_2016_vs_2015) * 100)
    answer = f"{percent}%"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file to write the answer.")
    args = parser.parse_args()
    main(args.output)