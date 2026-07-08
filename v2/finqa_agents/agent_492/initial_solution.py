import argparse, re, json, math, sys, os

def extract_declared_paid_2004(text):
    # Use regex to find the portion that contains declared and paid for 2004
    # Example fragment: "the hartford declared $ 331 and paid $ 325 in dividends to shareholders in 2004"
    pattern = r"declared\s*\$\s*(?P<declared>[0-9,.]+)\s*and\s*paid\s*\$\s*(?P<paid>[0-9,.]+)\s*in\s+dividends\s+to\s+shareholders\s+in\s+2004"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not locate declared/paid numbers for 2004 in the scenario text")
    declared = float(match.group("declared").replace(',', ''))
    paid = float(match.group("paid").replace(',', ''))
    return declared, paid

def compute_percentage(declared, paid):
    if declared == 0:
        return None
    return paid / declared * 100

def format_percentage(pct):
    # Round to one decimal place as in the expected answer "98.2%"
    return f"{pct:.1f}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Scenario description hard-coded as provided (only the part up to the table is strictly needed)
    scenario_text = (
        "on october 21 , 2004 , the hartford declared a dividend on its common stock of $ 0.29 per share payable on january 3 , 2005 to shareholders of record as of december 1 , 2004 . "
        "the hartford declared $ 331 and paid $ 325 in dividends to shareholders in 2004 , declared $ 300 and paid $ 291 in dividends to shareholders in 2003 , declared $ 262 and paid $ 257 in 2002 . "
        "aoci - aoci increased by $ 179 as of december 31 , 2004 compared with december 31 , 2003 . "
        "the increase in aoci is primarily the result of life 2019s adoption of sop 03-1 , which resulted in a $ 292 cumulative effect for unrealized gains on securities in the first quarter of 2004 related to the reclassification of investments from separate account assets to general account assets , partially offset by net unrealized losses on cash-flow hedging instruments . "
        "the funded status of the company 2019s pension and postretirement plans is dependent upon many factors , including returns on invested assets and the level of market interest rates . "
        "declines in the value of securities traded in equity markets coupled with declines in long- term interest rates have had a negative impact on the funded status of the plans . "
        "as a result , the company recorded a minimum pension liability as of december 31 , 2004 , and 2003 , which resulted in an after-tax reduction of stockholders 2019 equity of $ 480 and $ 375 respectively . "
        "this minimum pension liability did not affect the company 2019s results of operations . "
        "for additional information on stockholders 2019 equity and aoci see notes 15 and 16 , respectively , of notes to consolidated financial statements . "
    )

    declared, paid = extract_declared_paid_2004(scenario_text)
    pct = compute_percentage(declared, paid)
    result = format_percentage(pct)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)

if __name__ == "__main__":
    main()
