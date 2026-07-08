import argparse, re, json, sys, os

def compute_percentage_change(value_2015: float, value_2016: float) -> float:
    """Return percentage change from 2015 to 2016 ((2016-2015)/2015*100)."""
    return (value_2016 - value_2015) / value_2015 * 100


def extract_rd_values(text: str):
    """Extract the R&D expenses for 2017, 2016, 2015 from the text.
    Returns a dict {2017: val, 2016: val, 2015: val} if found, else raises ValueError."""
    # Look for a pattern like: research and development expense was $ 72 million , $ 78 million and $ 119 million
    # The numbers may have commas or spaces around them; we'll use a tolerant regex
    pattern = re.compile(
        r"research and development expense was\s*\$\s*([\d,]+)\s*million\s*,\s*\$\s*([\d,]+)\s*million\s*and\s*\$\s*([\d,]+)\s*million",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate R&D expense numbers in the provided text.")
    # The order in the text is 2017, 2016, 2015 respectively according to the sentence.
    rd_2017, rd_2016, rd_2015 = [float(num.replace(",", "")) for num in match.groups()]
    return {2017: rd_2017, 2016: rd_2016, 2015: rd_2015}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    # Scenario description as given (trimmed to the relevant part for clarity)
    scenario_text = (
        "research and development our business models leverage innovation and conduct research and development "
        "activities to develop new , and optimize existing , production technologies , as well as to develop commercially "
        "viable new products and applications . research and development expense was $ 72 million , $ 78 million and $ 119 million "
        "for the years ended december 31 , 2017 , 2016 and 2015 , respectively . we consider the amounts spent during each of "
        "the last three fiscal years on research and development activities to be sufficient to execute our current strategic initiatives ."
    )

    rd_values = extract_rd_values(scenario_text)
    pct_change = compute_percentage_change(rd_values[2015], rd_values[2016])
    # Round to one decimal as in the expected answer
    answer = f"{pct_change:.1f}%"

    # Write answer to output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()