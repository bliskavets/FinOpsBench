import argparse
import re

SCENARIO = """
fidelity national information services , inc .
and subsidiaries notes to consolidated financial statements - ( continued ) ( a ) intrinsic value is based on a closing stock price as of december 31 , 2016 of $ 75.64 .
the weighted average fair value of options granted during the years ended december 31 , 2016 , 2015 and 2014 was estimated to be $ 9.35 , $ 10.67 and $ 9.15 , respectively , using the black-scholes option pricing model with the assumptions below: .

----
Table:

||2016|2015|2014|
|-|-|-|-|
|risk free interest rate|1.2% ( 1.2 % )|1.4% ( 1.4 % )|1.4% ( 1.4 % )|
|volatility|20.4% ( 20.4 % )|21.7% ( 21.7 % )|21.2% ( 21.2 % )|
|dividend yield|1.6% ( 1.6 % )|1.6% ( 1.6 % )|1.6% ( 1.6 % )|
|weighted average expected life ( years )|4.2|4.2|4.2|
----

... (rest of the scenario omitted for brevity) ...
"""

def extract_fair_values(text: str):
    """Extract the weighted average fair values for 2016 and 2015 from the scenario text."""
    # Regex targets the sentence containing the fair values.
    pattern = re.compile(
        r"weighted average fair value of options granted.*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*,\s*\$?\s*([0-9]+(?:\.[0-9]+)?)",
        flags=re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate fair value information in the scenario text.")
    value_2016 = float(match.group(1))
    value_2015 = float(match.group(2))
    return value_2016, value_2015

def compute_percentage_change(new: float, old: float) -> float:
    """Compute percentage change from old to new."""
    return (new - old) / old * 100.0

def main():
    parser = argparse.ArgumentParser(description="Compute the percentage increase of fair value of options from 2015 to 2016.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    value_2016, value_2015 = extract_fair_values(SCENARIO)
    change = compute_percentage_change(value_2016, value_2015)

    # Round to one decimal place as in the expected answer
    answer = f"{change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
