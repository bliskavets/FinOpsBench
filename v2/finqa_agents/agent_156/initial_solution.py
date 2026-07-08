import re, argparse, json, sys, textwrap

def extract_interest_expenses(text):
    # Regex to capture phrases like "interest expense of $ 298 million in 2011"
    pattern = r"interest expense of \$\s*([0-9]+)\s+million\s+in\s+(2010|2011)"
    matches = re.findall(pattern, text, flags=re.IGNORECASE)

    expenses = {}
    for amount, year in matches:
        expenses[int(year)] = int(amount)
    return expenses


def compute_growth_rate(expenses, start_year, end_year):
    start = expenses[start_year]
    end = expenses[end_year]
    growth_rate = (end - start) / start
    # convert to percentage rounded to nearest whole number like financial reports (e.g., 44%)
    percentage = round(growth_rate * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    scenario_text = textwrap.dedent(
        """
        equity in net earnings of affiliated companies equity income from the m-i swaco joint venture in 2010 represents eight months of equity income through the closing of the smith transaction .
        interest expense interest expense of $ 298 million in 2011 increased by $ 91 million compared to 2010 primarily due to the $ 4.6 billion of long-term debt that schlumberger issued during 2011 .
        interest expense of $ 207 million in 2010 decreased by $ 14 million compared to 2009 primarily due to a decline in the weighted average borrowing rates , from 3.9% ( 3.9 % ) to 3.2% ( 3.2 % ) .
        research & engineering and general & administrative expenses , as a percentage of revenue , were as follows: .
        """
    )

    expenses = extract_interest_expenses(scenario_text)

    if 2010 not in expenses or 2011 not in expenses:
        raise ValueError("Could not find both 2010 and 2011 interest expenses in the text.")

    answer = compute_growth_rate(expenses, 2010, 2011)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
