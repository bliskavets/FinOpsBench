import argparse
import re

SCENARIO_TEXT = """
ace usa 2019s reduction in net premiums earned in 2008 was primarily driven by the decrease in financial solutions business , as the prior year included approximately $ 170 million related to a one-time assumed loss portfolio transfer program .
in addition , net premiums earned were lower in 2008 due to decreases in middle-market workers 2019 compensation business , large risk accounts and property , reflecting competitive market conditions and declining business that did not meet our selective under- writing standards .
these reductions were partially offset by growth in ace usa 2019s professional liability , specialty casualty , a&h , inland marine and foreign casualty units .
ace usa 2019s increase in net premiums earned in 2007 , compared with 2006 , was primarily driven by assumed loss portfolio business , as well as new business in the energy unit and growth in specialty casu- alty lines .
ace usa 2019s curtailment of middle market worker 2019s compensation business partially offset these increases .
ace westchester 2019s reduction in net premiums earned over the last two years was primarily due to declines in casualty and inland marine business , which resulted from competitive market conditions .
this trend was partially offset by crop business growth , which benefited from generally higher commodity prices for most of 2008 and in 2007 .
ace bermuda 2019s reduction in net premiums earned in 2008 , compared with 2007 , was a result of lower production , and the decrease in 2007 , compared with 2006 , was primarily due to the curtailment of financial solutions business .
insurance 2013 north american 2019s loss and loss expense ratio increased in 2008 and 2007 .
(the following table description is omitted for brevity)
insurance 2013 north american 2019s catastrophe losses were $ 298 million in 2008 , compared with $ 16 million in 2007 , and $ nil in 2006 .
catastrophe losses in 2008 were primarily related to hurricanes gustav and ike .
insurance 2013 north american incurred net favorable prior period development of $ 351 million in 2008 .
this compares with net adverse prior period development of $ 9 million and $ 65 million in 2007 and 2006 , respectively .
"""

def extract_value(pattern: str, text: str) -> float:
    """Utility helper to extract a monetary value (in millions) from text."""
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    # capture group 1 should contain the number
    num_str = match.group(1)
    # remove commas, spaces
    num_str = num_str.replace(",", "").replace(" ", "")
    return float(num_str)

def main(output_path: str):
    # regex patterns to capture the dollar amount preceding 'million in 2008'
    catastrophe_pattern = r"catastrophe losses were \$\s*([\d,]+)\s*million\s*in\s*2008"
    prior_period_pattern = r"net favorable prior period development of \$\s*([\d,]+)\s*million\s*in\s*2008"

    catastrophe_2008 = extract_value(catastrophe_pattern, SCENARIO_TEXT)
    prior_period_2008 = extract_value(prior_period_pattern, SCENARIO_TEXT)

    ratio = prior_period_2008 / catastrophe_2008
    # Round to two decimals using typical financial rounding (half away from zero).
    ratio_rounded = round(ratio + 1e-8, 2)  # small epsilon to avoid issues like 1.179999 -> 1.18

    with open(output_path, "w") as f:
        f.write(f"{ratio_rounded}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the ratio of prior period development to catastrophe losses for 2008.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()
    main(args.output)