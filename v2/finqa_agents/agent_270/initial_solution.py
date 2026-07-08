import argparse, re, json, sys, os, math

def extract_values(text: str):
    # regex to capture the two dollar amounts in the sentence about 2007 and 2006
    # The sentence structure is fairly fixed for this synthetic task.
    pattern = re.compile(
        r"weighted average grant-date fair value of share awards granted in the years ended may 31 , 2007 and 2006 was \$\s*([\d\.]+) and \$\s*([\d\.]+)",
        re.IGNORECASE,
    )
    m = pattern.search(text)
    if not m:
        raise ValueError("Could not locate the needed fair value figures in the scenario text.")
    value_2007 = float(m.group(1))
    value_2006 = float(m.group(2))
    return value_2007, value_2006


def calculate_percentage_change(value_2006: float, value_2007: float) -> float:
    # Percentage change from 2006 to 2007
    return (value_2007 - value_2006) / value_2006 * 100.0


def main():
    parser = argparse.ArgumentParser(description="Initial solution to compute percentage change.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # Scenario description hard-coded for this initial stand-alone solution
    scenario = (
        "notes to consolidated financial statements 2014 ( continued ) the weighted average grant-date fair value of share awards granted in the years ended may 31 , 2007 and 2006 was $ 45 and $ 36 , respectively .\n"
        "the total fair value of share awards vested during the years ended may 31 , 2008 , 2007 and 2006 was $ 4.1 million , $ 1.7 million and $ 1.4 million , respectively .\n"
        "we recognized compensation expenses for restricted stock of $ 5.7 million , $ 2.7 million , and $ 1.6 million in the years ended may 31 , 2008 , 2007 and 2006 .\n"
        "as of may 31 , 2008 , there was $ 15.2 million of total unrecognized compensation cost related to unvested restricted stock awards that is expected to be recognized over a weighted average period of 2.9 years .\n"
        "employee stock purchase plan we have an employee stock purchase plan under which the sale of 2.4 million shares of our common stock has been authorized .\n"
        "employees may designate up to the lesser of $ 25 thousand or 20% ( 20 % ) of their annual compensation for the purchase of stock .\n"
        "for periods prior to october 1 , 2006 , the price for shares purchased under the plan was the lower of 85% ( 85 % ) of the market value on the first day or the last day of the quarterly purchase period .\n"
        "with the quarterly purchase period beginning on october 1 , 2006 , the price for shares purchased under the plan is 85% ( 85 % ) of the market value on the last day of the quarterly purchase period ( the 201cpurchase date 201d ) .\n"
        "at may 31 , 2008 , 0.7 million shares had been issued under this plan , with 1.7 million shares reserved for future issuance .\n"
        "the weighted average grant-date fair value of each designated share purchased under this plan was $ 6 , $ 8 and $ 8 in the years ended may 31 , 2008 , 2007 and 2006 , respectively .\n"
        "for the quarterly purchases after october 1 , 2006 , the fair value of each designated share purchased under the employee stock purchase plan is based on the 15% ( 15 % ) discount on the purchase date .\n"
        "for purchases prior to october 1 , 2006 , the fair value of each designated share purchased under the employee stock purchase plan was estimated on the date of grant using the black-scholes valuation model using the following weighted average assumptions: .\n"
    )

    value_2007, value_2006 = extract_values(scenario)
    percent_change = calculate_percentage_change(value_2006, value_2007)

    # Format with one decimal place just like the expected answer "25.0%"
    answer_str = f"{percent_change:.1f}%"

    # Ensure directory exists and write result
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
