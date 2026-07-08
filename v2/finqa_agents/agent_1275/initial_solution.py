import argparse, re, json, sys, math

def extract_number(pattern, text):
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    # remove commas in number if any, cast to float
    num_str = match.group(1).replace(",", "")
    return float(num_str)


def compute_percentage(scenario_text):
    # extract total debt repurchase cost for fiscal 2005
    total_pattern = r"debt repurchase costs were \$\s*([0-9,]+)\s*million"
    total_cost = extract_number(total_pattern, scenario_text)

    # extract noncash interest rate swap losses amount
    swap_pattern = r"noncash interest rate swap losses[^$]*\$\s*([0-9,]+)\s*million"
    swap_losses = extract_number(swap_pattern, scenario_text)

    if total_cost == 0:
        raise ValueError("Total cost extracted as 0, cannot compute percentage")

    percentage = (swap_losses / total_cost) * 100
    # round to one decimal like '53.3%'
    percentage_rounded = round(percentage, 1)
    return f"{percentage_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write answer')
    args = parser.parse_args()

    # Scenario text (extracted verbatim for parsing; the table itself is irrelevant here)
    scenario_text = (
        "during fiscal 2006 , we repurchased 19 million shares of common stock for an aggregate purchase price of $ 892 million , of which $ 7 million settled after the end of our fiscal year .\n"
        "in fiscal 2005 , we repurchased 17 million shares of common stock for an aggregate purchase price of $ 771 million .\n"
        "a total of 146 million shares were held in treasury at may 28 , 2006 .\n"
        "we also used cash from operations to repay $ 189 million in outstanding debt in fiscal 2006 .\n"
        "in fiscal 2005 , we repaid nearly $ 2.2 billion of debt , including the purchase of $ 760 million principal amount of our 6 percent notes due in 2012 .\n"
        "fiscal 2005 debt repurchase costs were $ 137 million , consisting of $ 73 million of noncash interest rate swap losses reclassified from accumulated other comprehen- sive income , $ 59 million of purchase premium and $ 5 million of noncash unamortized cost of issuance expense .\n"
        "capital structure in millions may 28 , may 29 .\n"
        "..."  # rest of scenario omitted as not necessary for this extraction
    )

    answer = compute_percentage(scenario_text)

    with open(args.output, 'w') as f_out:
        f_out.write(answer)


if __name__ == '__main__':
    main()