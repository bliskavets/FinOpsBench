import re
import argparse
import sys

# The scenario description is embedded here exactly as provided
SCENARIO_TEXT = (
    "liquidity and capital resources as of december 31 , 2011 , our principal sources of liquidity included cash , cash equivalents , our receivables securitization facility , and our revolving credit facility , as well as the availability of commercial paper and other sources of financing through the capital markets .\n"
    "we had $ 1.8 billion of committed credit available under our credit facility , with no borrowings outstanding as of december 31 , 2011 .\n"
    "we did not make any borrowings under this facility during 2011 .\n"
    "the value of the outstanding undivided interest held by investors under the receivables securitization facility was $ 100 million as of december 31 , 2011 , and is included in our consolidated statements of financial position as debt due after one year .\n"
    "the receivables securitization facility obligates us to maintain an investment grade bond rating .\n"
    "if our bond rating were to deteriorate , it could have an adverse impact on our liquidity .\n"
    "access to commercial paper as well as other capital market financings is dependent on market conditions .\n"
    "deterioration of our operating results or financial condition due to internal or external factors could negatively impact our ability to access capital markets as a source of liquidity .\n"
    "access to liquidity through the capital markets is also dependent on our financial stability .\n"
    "we expect that we will continue to have access to liquidity by issuing bonds to public or private investors based on our assessment of the current condition of the credit markets .\n"
    "at december 31 , 2011 and 2010 , we had a working capital surplus .\n"
    "this reflects a strong cash position , which provides enhanced liquidity in an uncertain economic environment .\n"
    "in addition , we believe we have adequate access to capital markets to meet cash requirements , and we have sufficient financial capacity to satisfy our current liabilities .\n"
    "cash flows millions 2011 2010 2009 .\n"
    "operating activities higher net income and lower cash income tax payments in 2011 increased cash provided by operating activities compared to 2010 .\n"
    "the tax relief , unemployment insurance reauthorization , and job creation act of 2010 , enacted in december 2010 , provided for 100% ( 100 % ) bonus depreciation for qualified investments made during 2011 , and 50% ( 50 % ) bonus depreciation for qualified investments made during 2012 .\n"
    "as a result of the act , the company deferred a substantial portion of its 2011 income tax expense .\n"
    "this deferral decreased 2011 income tax payments , thereby contributing to the positive operating cash flow .\n"
    "in future years , however , additional cash will be used to pay income taxes that were previously deferred .\n"
    "in addition , the adoption of a new accounting standard in january of 2010 changed the accounting treatment for our receivables securitization facility from a sale of undivided interests ( recorded as an operating activity ) to a secured borrowing ( recorded as a financing activity ) , which decreased cash provided by operating activities by $ 400 million in 2010 .\n"
    "higher net income in 2010 increased cash provided by operating activities compared to 2009 .\n"
    "investing activities higher capital investments partially offset by higher proceeds from asset sales in 2011 drove the increase in cash used in investing activities compared to 2010 .\n"
    "higher capital investments and lower proceeds from asset sales in 2010 drove the increase in cash used in investing activities compared to 2009. ."
)


def extract_bonus_depreciation_increase(text: str, year: str = "2012") -> str:
    """Extract the bonus-depreciation percentage that applies to the given year.

    The logic is:
      1. Locate any numeric percentage (e.g. 50, 100) that is closely followed (within the same sentence)
         by the target year.
      2. Return that number with a trailing '%'.
    """
    # A simple regex to capture a percentage number that appears before the target year inside
    # the same sentence (i.e. between a period/full stop or start of string and the year).
    # Example segment: "50% ( 50 % ) bonus depreciation for qualified investments made during 2012"

    pattern = rf"([0-9]+)\s*%[^.]*?{year}"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if match:
        return f"{match.group(1)}%"
    else:
        raise ValueError("Unable to locate bonus depreciation percentage for the specified year.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    try:
        answer = extract_bonus_depreciation_increase(SCENARIO_TEXT, year="2012")
    except ValueError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()