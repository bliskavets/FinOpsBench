import argparse, re, json, math, sys

def extract_number(pattern, text):
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    # remove commas inside number
    num_str = match.group(1).replace(',', '')
    return int(num_str)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    scenario_text = """
there were no options granted in excess of market value in 2011 , 2010 or 2009 .
shares of common stock available during the next year for the granting of options and other awards under the incentive plans were 33775543 at december 31 , 2011 .
total shares of pnc common stock authorized for future issuance under equity compensation plans totaled 35304422 shares at december 31 , 2011 , which includes shares available for issuance under the incentive plans and the employee stock purchase plan ( espp ) as described below .
during 2011 , we issued 731336 shares from treasury stock in connection with stock option exercise activity .
as with past exercise activity , we currently intend to utilize primarily treasury stock for any future stock option exercises .
    """

    # Extract issued shares from treasury stock related to stock option exercise activity
    issued_pattern = r"issued\s+([0-9,]+)\s+shares\s+from\s+treasury\s+stock\s+in\s+connection\s+with\s+stock\s+option"
    issued_shares = extract_number(issued_pattern, scenario_text)

    # Extract total shares authorized for future issuance under equity compensation plans
    total_pattern = r"total shares of pnc common stock authorized for future issuance under equity compensation plans totaled\s+([0-9,]+)\s+shares"
    total_shares = extract_number(total_pattern, scenario_text)

    percentage = issued_shares / total_shares * 100

    # Round to one decimal place as in expected answer 2.1%
    percentage_rounded = round(percentage, 1)
    answer = f"{percentage_rounded}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
