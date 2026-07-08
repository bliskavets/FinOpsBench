import re
import argparse

SCENARIO_TEXT = """
During 2015 , continued management actions , primarily the sale or transfer to held-for-sale of approximately $ 1.5 billion of delinquent residential first mortgages , including $ 0.9 billion in the fourth quarter largely associated with the transfer of citifinancial loans to held-for-sale referenced above , were the primary driver of the overall improvement in delinquencies within citi holdings 2019 residential first mortgage portfolio .
Credit performance from quarter to quarter could continue to be impacted by the amount of delinquent loan sales or transfers to held-for-sale , as well as overall trends in hpi and interest rates .
North america residential first mortgages 2014state delinquency trends the following tables set forth the six u.s .
states and/or regions with the highest concentration of citi 2019s residential first mortgages. .

----
Table (omitted in this initial solution, not required for the calculation)  
----

As of december 31 , 2015 , citi 2019s home equity loan portfolio of $ 22.8 billion consisted of $ 6.3 billion of fixed-rate home equity loans and $ 16.5 billion of loans extended under home equity lines of credit ( revolving helocs ) . .
"""


def extract_numbers(text: str):
    """Extract total portfolio amount and heloc amount from the scenario text."""
    # Regex for total portfolio size
    total_match = re.search(r"portfolio of \$\s*([0-9]+(?:\.[0-9]+)?)\s*billion", text, flags=re.IGNORECASE)
    heloc_match = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion of loans extended under home equity lines of credit", text, flags=re.IGNORECASE)

    if not total_match or not heloc_match:
        raise ValueError("Required numerical information not found in the scenario text.")

    total = float(total_match.group(1))
    heloc = float(heloc_match.group(1))
    return total, heloc


def calculate_percentage(total: float, part: float):
    """Return percentage rounded to one decimal place as string with % sign."""
    percentage = round(part / total * 100, 1)
    if percentage.is_integer():
        # format as no decimal if .0
        percentage_str = f"{int(percentage)}%"
    else:
        percentage_str = f"{percentage}%"
    return percentage_str


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    total, heloc = extract_numbers(SCENARIO_TEXT)
    answer = calculate_percentage(total, heloc)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()