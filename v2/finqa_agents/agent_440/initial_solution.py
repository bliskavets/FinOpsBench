import argparse
import re

# Full scenario description including the paragraph that contains the information we need.
# (In a real setting this would be passed in or read from a file, but for the purposes of the
# initial deterministic solution we embed the text so we can parse it.)
SCENARIO_TEXT = """
american tower corporation and subsidiaries notes to consolidated financial statements 2014 ( continued ) of certain of its assets and liabilities under its interest rate swap agreements held as of december 31 , 2006 and entered into during the first half of 2007 .
in addition , the company paid $ 8.0 million related to a treasury rate lock agreement entered into and settled during the year ended december 31 , 2008 .
the cost of the treasury rate lock is being recognized as additional interest expense over the 10-year term of the 7.00% ( 7.00 % ) notes .
during the year ended december 31 , 2007 , the company also received $ 3.1 million in cash upon settlement of the assets and liabilities under ten forward starting interest rate swap agreements with an aggregate notional amount of $ 1.4 billion , which were designated as cash flow hedges to manage exposure to variability in cash flows relating to forecasted interest payments in connection with the certificates issued in the securitization in may 2007 .
the settlement is being recognized as a reduction in interest expense over the five-year period for which the interest rate swaps were designated as hedges .
the company also received $ 17.0 million in cash upon settlement of the assets and liabilities under thirteen additional interest rate swap agreements with an aggregate notional amount of $ 850.0 million that managed exposure to variability of interest rates under the credit facilities but were not considered cash flow hedges for accounting purposes .
this gain is included in other income in the accompanying consolidated statement of operations for the year ended december 31 , 2007 .
as of december 31 , 2008 and 2007 , other comprehensive ( loss ) income included the following items related to derivative financial instruments ( in thousands ) : .

----
Table:

||2008|2007|
|-|-|-|
|deferred loss on the settlement of the treasury rate lock net of tax|$ -4332 ( 4332 )|$ -4901 ( 4901 )|
|deferred gain on the settlement of interest rate swap agreements entered into in connection with the securitization net oftax|1238|1636|
|unrealized losses related to interest rate swap agreements net of tax|-16349 ( 16349 )|-486 ( 486 )|
----

during the years ended december 31 , 2008 and 2007 , the company recorded an aggregate net unrealized loss of approximately $ 15.8 million and $ 3.2 million , respectively ( net of a tax provision of approximately $ 10.2 million and $ 2.0 million , respectively ) in other comprehensive loss for the change in fair value of interest rate swaps designated as cash flow hedges and reclassified an aggregate of $ 0.1 million and $ 6.2 million , respectively ( net of an income tax provision of $ 2.0 million and an income tax benefit of $ 3.3 million , respectively ) into results of operations .
"""


def extract_pre_tax_loss_2007(text: str) -> float:
    """Extract the 2007 pre-tax aggregate net unrealized loss from the narrative.

    The paragraph provides the value net of tax as well as the related tax provision.
    Pre-tax loss  =  net loss (after tax)  +  tax provision.
    """
    # Make the text uniform for easier pattern matching.
    normalised = text.lower().replace(",", "")

    # 1. Capture the two net (after-tax) losses that are listed with the word order “…$ 15.8 million and $ 3.2 million, respectively …”
    loss_pattern = re.compile(
        r"aggregate net unrealized loss[^$]*\$\s*([0-9]+\.?[0-9]*)\s*million[^$]*\$\s*([0-9]+\.?[0-9]*)\s*million",
        re.IGNORECASE,
    )

    # 2. Capture the two tax provisions “…tax provision of approximately $ 10.2 million and $ 2.0 million, respectively …”
    tax_pattern = re.compile(
        r"tax provision[^$]*\$\s*([0-9]+\.?[0-9]*)\s*million[^$]*\$\s*([0-9]+\.?[0-9]*)\s*million",
        re.IGNORECASE,
    )

    loss_match = loss_pattern.search(normalised)
    tax_match = tax_pattern.search(normalised)

    if not (loss_match and tax_match):
        raise ValueError("Could not locate the required figures in the scenario text.")

    # According to the narrative, the first figure corresponds to 2008 and the second to 2007.
    loss_2007_after_tax = float(loss_match.group(2))
    tax_2007_provision = float(tax_match.group(2))

    pre_tax_loss_2007 = loss_2007_after_tax + tax_2007_provision
    # Round to one decimal (the original numbers have one decimal place)
    return round(pre_tax_loss_2007, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer_value = extract_pre_tax_loss_2007(SCENARIO_TEXT)

    with open(args.output, "w") as f:
        # The evaluation harness expects the answer as a string.
        f.write(str(answer_value))


if __name__ == "__main__":
    main()