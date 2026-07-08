import re
import argparse

def extract_amount(pattern: str, text: str) -> float:
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern '{pattern}' not found in text")
    # remove commas, spaces
    raw = match.group(1).replace(",", "").strip()
    return float(raw)


def calculate_percentage(scenario_text: str) -> str:
    # Extract 2016 payment amount
    pattern_2016 = r"\|\s*2016\s*\|\$?\s*([\d,]+)"
    amount_2016 = extract_amount(pattern_2016, scenario_text)

    # Extract total minimum future lease payments amount
    pattern_total = r"\|\s*total minimum future lease payments\s*\|\$?\s*([\d,]+)"
    total_amount = extract_amount(pattern_total, scenario_text)

    percent = (amount_2016 / total_amount) * 100
    # Round to one decimal place as shown in the correct answer (12.1%)
    percent_rounded = round(percent, 1)
    return f"{percent_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Full scenario text including the table
    scenario_text = """
notes receivable in 2014 , we entered into a $ 3.0 million promissory note with a privately held company which was recorded at cost .
[... scenario description omitted for brevity in code comment ...]
----
Table:

|2016|$ 6306|
|-|-|
|2017|6678|
|2018|6260|
|2019|5809|
|2020|5580|
|thereafter|21450|
|total minimum future lease payments|$ 52083|
----

rent expense for all operating leases amounted to $ 6.7 million , $ 3.3 million and $ 3.6 million for the years ended december 31 , 2015 , 2014 and 2013 , respectively .
"""

    answer = calculate_percentage(scenario_text)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
