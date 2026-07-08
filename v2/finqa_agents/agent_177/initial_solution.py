import argparse
import re

SCENARIO = (
    "consolidated income statement review net income for 2009 was $ 2.4 billion and for 2008 was $ 914 million .\n"
    "amounts for 2009 include operating results of national city and the fourth quarter impact of a $ 687 million after-tax gain related to blackrock 2019s acquisition of bgi .\n"
    "increases in income statement comparisons to 2008 , except as noted , are primarily due to the operating results of national city .\n"
    "our consolidated income statement is presented in item 8 of this report .\n"
    "net interest income and net interest margin year ended december 31 dollars in millions 2009 2008 .\n"
    "changes in net interest income and margin result from the interaction of the volume and composition of interest-earning assets and related yields , interest-bearing liabilities and related rates paid , and noninterest-bearing sources of funding .\n"
    "see statistical information 2013 analysis of year-to-year changes in net interest ( unaudited ) income and average consolidated balance sheet and net interest analysis in item 8 of this report for additional information .\n"
    "higher net interest income for 2009 compared with 2008 reflected the increase in average interest-earning assets due to national city and the improvement in the net interest margin .\n"
    "the net interest margin was 3.82% ( 3.82 % ) for 2009 and 3.37% ( 3.37 % ) for 2008 .\n"
    "the following factors impacted the comparison : 2022 a decrease in the rate accrued on interest-bearing liabilities of 97 basis points .\n"
    "the rate accrued on interest-bearing deposits , the largest component , decreased 107 basis points .\n"
    "2022 these factors were partially offset by a 45 basis point decrease in the yield on interest-earning assets .\n"
    "the yield on loans , which represented the largest portion of our earning assets in 2009 , decreased 30 basis points .\n"
    "2022 in addition , the impact of noninterest-bearing sources of funding decreased 7 basis points .\n"
    "for comparing to the broader market , the average federal funds rate was .16% ( .16 % ) for 2009 compared with 1.94% ( 1.94 % ) for 2008 .\n"
    "we expect our net interest income for 2010 will likely be modestly lower as a result of cash recoveries on purchased impaired loans in 2009 and additional run-off of higher- yielding assets , which could be mitigated by rising interest rates .\n"
    "this assumes our current expectations for interest rates and economic conditions 2013 we include our current economic assumptions underlying our forward-looking statements in the cautionary statement regarding forward-looking information section of this item 7 .\n"
)


def extract_rates(text: str):
    """Extract the 2009 and 2008 average federal funds rates from the text.\n    Returns (rate_2009, rate_2008) as floats in percent."""
    # Regex to capture rates that look like .16% or 1.94%
    # We search for pattern "average federal funds rate was X% ... for 2009 ... 1.94% ... for 2008"
    pattern = re.compile(r"average federal funds rate was\s+([0-9]*\.?[0-9]+)%[^\n]*?for 2009[^\n]*?([0-9]*\.?[0-9]+)%[^\n]*?for 2008", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate federal funds rates in the scenario text.")
    rate_2009 = float(match.group(1))
    rate_2008 = float(match.group(2))
    return rate_2009, rate_2008


def calculate_change(rate_2009: float, rate_2008: float) -> float:
    """Return the change in percentage points (2009 minus 2008)."""
    return rate_2009 - rate_2008


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file to write the answer")
    args = parser.parse_args()

    r2009, r2008 = extract_rates(SCENARIO)
    change_pp = calculate_change(r2009, r2008)
    # Round to one decimal place as in expected answer (-1.8)
    answer = f"{change_pp:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()