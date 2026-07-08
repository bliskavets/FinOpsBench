import argparse
import re

SCENARIO_TEXT = """
management 2019s discussion and analysis 144 jpmorgan chase & co./2010 annual report compared with $ 57 million for 2009 .
decreases in cio and mort- gage banking var for 2010 were again driven by the decline in market volatility and position changes .
the decline in mortgage banking var at december 31 , 2010 , reflects management 2019s deci- sion to reduce risk given market volatility at the time .
the firm 2019s average ib and other var diversification benefit was $ 59 million or 37% ( 37 % ) of the sum for 2010 , compared with $ 82 million or 28% ( 28 % ) of the sum for 2009 .
the firm experienced an increase in the diversification benefit in 2010 as positions changed and correla- tions decreased .
in general , over the course of the year , var expo- sure can vary significantly as positions change , market volatility fluctuates and diversification benefits change .
var back-testing the firm conducts daily back-testing of var against its market risk- related revenue , which is defined as the change in value of : princi- pal transactions revenue for ib and cio ( less private equity gains/losses and revenue from longer-term cio investments ) ; trading-related net interest income for ib , cio and mortgage bank- ing ; ib brokerage commissions , underwriting fees or other revenue ; revenue from syndicated lending facilities that the firm intends to distribute ; and mortgage fees and related income for the firm 2019s mortgage pipeline and warehouse loans , msrs , and all related hedges .
daily firmwide market risk 2013related revenue excludes gains and losses from dva .
"""


def extract_values(text: str):
    """Extract the 2010 and 2009 diversification benefit values from the scenario text."""
    # Regex pattern to catch "average ib and other var diversification benefit was $ X million ... compared with $ Y million"
    pattern = re.compile(
        r"average ib and other var diversification benefit was \$\s*([0-9]+)\s*million.*?compared with \$\s*([0-9]+)\s*million",
        re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find the required numbers in the scenario text.")
    value_2010 = int(match.group(1))
    value_2009 = int(match.group(2))
    return value_2010, value_2009


def compute_change(value_2010: int, value_2009: int) -> int:
    """Compute the change in value between 2010 and 2009."""
    return value_2010 - value_2009


def main():
    parser = argparse.ArgumentParser(description="Initial solution for the diversification benefit change question.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    value_2010, value_2009 = extract_values(SCENARIO_TEXT)
    change = compute_change(value_2010, value_2009)

    # Write the answer as string to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()
