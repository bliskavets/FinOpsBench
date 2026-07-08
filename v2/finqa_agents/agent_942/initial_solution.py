import argparse, re, sys, json

def extract_rd_numbers(text: str):
    """Extract R&D expense numbers for 2017, 2016, 2015 from the scenario text.
    Returns a dict {year: value}
    """
    # The sentence pattern explicitly lists the numbers for 2017, 2016 and 2015 in this order
    # Example:
    # "research and development expense was $ 72 million , $ 78 million and $ 119 million for the years ended december 31 , 2017 , 2016 and 2015 , respectively ."
    pattern = (
        r"research and development expense was\s*\$\s*([\d,]+)\s*million\s*,\s*\$\s*([\d,]+)\s*million\s*and\s*\$\s*([\d,]+)\s*million"
    )
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Unable to locate R&D expense numbers in the provided text.")

    # The order in the sentence is 2017, 2016, 2015
    num_2017, num_2016, num_2015 = [int(x.replace(',', '')) for x in match.groups()]
    return {2017: num_2017, 2016: num_2016, 2015: num_2015}


def compute_percentage_change(old: float, new: float) -> float:
    """Compute percentage change from old to new value."""
    return (new - old) / old * 100.0


def main():
    parser = argparse.ArgumentParser(description="Initial solution for R&D percentage change question.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # The scenario description (excluding the table which isn't needed for this particular computation)
    scenario_text = (
        "table of contents other equity method investments infraservs .\n"
        "we hold indirect ownership interests in several german infraserv groups that own and develop industrial parks and provide on-site general and administrative support to tenants .\n"
        "our ownership interest in the equity investments in infraserv affiliates are as follows : as of december 31 , 2017 ( in percentages ) infraserv gmbh & co .\n"
        "gendorf kg ( 1 ) ................................................................................................... .\n"
        "39 .\n"
        "infraserv gmbh & co .\n"
        "knapsack kg ( 1 ) ................................................................................................ .\n"
        "27 ______________________________ ( 1 ) see note 29 - subsequent events in the accompanying consolidated financial statements for further information .\n"
        "research and development our business models leverage innovation and conduct research and development activities to develop new , and optimize existing , production technologies , as well as to develop commercially viable new products and applications .\n"
        "research and development expense was $ 72 million , $ 78 million and $ 119 million for the years ended december 31 , 2017 , 2016 and 2015 , respectively .\n"
        "we consider the amounts spent during each of the last three fiscal years on research and development activities to be sufficient to execute our current strategic initiatives .\n"
        "intellectual property we attach importance to protecting our intellectual property , including safeguarding our confidential information and through our patents , trademarks and copyrights , in order to preserve our investment in research and development , manufacturing and marketing .\n"
    )

    rd_values = extract_rd_numbers(scenario_text)
    value_2015 = rd_values[2015]
    value_2016 = rd_values[2016]

    pct_change = compute_percentage_change(value_2015, value_2016)

    # Format to one decimal place as in the expected answer
    answer = f"{pct_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
