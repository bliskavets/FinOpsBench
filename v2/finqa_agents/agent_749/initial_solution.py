import argparse
import re
import textwrap


def extract_dso_change(scenario_text: str) -> int:
    """Extract DSO figures for 2006 and 2005 and return their difference.

    The function looks for the pattern "<number> days at October 31 , <year>"
    for both 2006 and 2005 (order-agnostic) and then computes 2006 − 2005.
    """

    # Regexes for each individual year – keep them simple & independent
    patt_2006 = re.compile(r"(\d+)\s+days\s+at\s+october\s+31\s*,\s*2006", re.I)
    patt_2005 = re.compile(r"(\d+)\s+days\s+at\s+october\s+31\s*,\s*2005", re.I)

    m06 = patt_2006.search(scenario_text)
    m05 = patt_2005.search(scenario_text)
    if not (m06 and m05):
        raise ValueError("Could not locate both DSO values in the provided scenario text.")

    dso_2006 = int(m06.group(1))
    dso_2005 = int(m05.group(1))
    return dso_2006 - dso_2005


SCENARIO_TEXT = textwrap.dedent(
    """
    the increase in accounts receivable was primarily due to the increased billings during the fiscal year ended october 31 , 2006 .
    days sales outstanding ( dso ) was 39 days at october 31 , 2006 and 36 days at october 31 , 2005 .
    our accounts receivable and dso are primarily driven by our billing and collections activities .
    net working capital working capital is comprised of current assets less current liabilities , as shown on our balance sheet .
    as of october 31 , 2006 , our working capital was $ 23.4 million , compared to $ 130.6 million as of october 31 , 2005 .
    the decrease in net working capital of $ 107.2 million was primarily due to ( 1 ) a decrease of $ 73.7 million in cash and cash equivalents ; ( 2 ) a decrease of current deferred tax assets of $ 83.2 million , primarily due to a tax accounting method change ; ( 3 ) a decrease in income taxes receivable of $ 5.8 million ; ( 4 ) an increase in income taxes payable of $ 21.5 million ; ( 5 ) an increase in deferred revenue of $ 29.9 million ; and ( 6 ) a net increase of $ 2.8 million in accounts payable and other liabilities which included a reclassification of debt of $ 7.5 million from long term to short term debt .
    this decrease was partially offset by ( 1 ) an increase in short-term investments of $ 59.9 million ; ( 2 ) an increase in prepaid and other assets of $ 27.4 million , which includes land of $ 23.4 million reclassified from property plant and equipment to asset held for sale within prepaid expense and other assets on our consolidated balance sheet ; and ( 3 ) an increase in accounts receivable of $ 22.4 million .
    """
)


def main():
    parser = argparse.ArgumentParser(description="Compute the change in Days Sales Outstanding between 2005 and 2006.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    change = extract_dso_change(SCENARIO_TEXT)

    with open(args.output, "w") as fh:
        fh.write(str(change))


if __name__ == "__main__":
    main()