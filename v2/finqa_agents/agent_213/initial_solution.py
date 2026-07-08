import argparse
import re

# -----------------------------------------------------------------------------
# Initial (non-agentic) solution for the task.
# The goal is to compute the growth rate in the interest income in 2017 relative
# to 2016 using ONLY the information that appears in the scenario description
# given in the task statement.
# -----------------------------------------------------------------------------

SCENARIO_DESCRIPTION = """
item 7a .
quantitative and qualitative disclosures about market risk ( amounts in millions ) in the normal course of business , we are exposed to market risks related to interest rates , foreign currency rates and certain balance sheet items .
from time to time , we use derivative instruments , pursuant to established guidelines and policies , to manage some portion of these risks .
derivative instruments utilized in our hedging activities are viewed as risk management tools and are not used for trading or speculative purposes .
interest rates our exposure to market risk for changes in interest rates relates primarily to the fair market value and cash flows of our debt obligations .
...
we had $ 791.0 of cash , cash equivalents and marketable securities as of december 31 , 2017 that we generally invest in conservative , short-term bank deposits or securities .
the interest income generated from these investments is subject to both domestic and foreign interest rate movements .
During 2017 and 2016 , we had interest income of $ 19.4 and $ 20.1 , respectively .
Based on our 2017 results , a 100 basis-point increase or decrease in interest rates would affect our interest income by approximately $ 7.9 , assuming that all cash , cash equivalents and marketable securities are impacted in the same manner and balances remain constant from year-end 2017 levels .
..."""


def extract_interest_income_values(text: str):
    """Return a tuple (interest_income_2017, interest_income_2016) extracted
    from the scenario description.
    The sentence pattern we are looking for is similar to:
        "During 2017 and 2016 , we had interest income of $ 19.4 and $ 20.1 , respectively ."
    """
    # Regex explanation:
    #   - we purposely ignore any extra whitespace characters
    #   - capture two numeric values that may contain a decimal point
    #   - make the pattern resilient to optional dollar signs and spaces
    pattern = re.compile(
        r"interest\s+income\s+of\s+\$?\s*([0-9]+(?:\.[0-9]+)?)\s+and\s+\$?\s*([0-9]+(?:\.[0-9]+)?)",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate interest income figures in the scenario description.")

    income_2017 = float(match.group(1))
    income_2016 = float(match.group(2))
    return income_2017, income_2016


def compute_growth_rate(value_new: float, value_old: float) -> float:
    """Return the percentage growth rate rounded to one decimal place."""
    growth_rate = (value_new - value_old) / value_old * 100.0
    # Round to one decimal as the expected answer format is e.g. -3.5%
    return round(growth_rate, 1)


def main(output_path: str):
    income_2017, income_2016 = extract_interest_income_values(SCENARIO_DESCRIPTION)
    growth_rate = compute_growth_rate(income_2017, income_2016)

    answer = f"{growth_rate}%"  # convert to the requested string format

    # Persist the answer so that the evaluation harness can pick it up.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written")
    args = parser.parse_args()

    main(args.output)
