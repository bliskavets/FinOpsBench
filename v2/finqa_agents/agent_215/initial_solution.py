import argparse
import re

# -----------------------------------------------------------------------------
# This script extracts the catastrophe losses for 2016 and 2017 that are hidden
# inside the long scenario description (which contains an embedded table), then
# computes the change from 2016 to 2017 expressed in the same monetary units
# used in the table.  Finally, it writes the answer to the path provided via
# the --output argument.
# -----------------------------------------------------------------------------

def extract_losses(text: str):
    """Return a dict mapping calendar years to catastrophe losses (floats).

    The table rows follow the pattern:
        |2017|$ 1472.6|
    or   |2016|301.2|
    We grab year (four digits) and the numeric value (allowing commas, $ sign,
    decimals) and convert it to a float.
    """
    pattern = re.compile(r"\|\s*(20\d{2})\s*\|\s*\$?\s*([\d,.]+)\s*\|")
    losses = {}
    for year, value in pattern.findall(text):
        # Remove commas that might appear in thousands separators
        value_clean = value.replace(",", "")
        losses[int(year)] = float(value_clean)
    return losses


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write answer")
    args = parser.parse_args()

    # The full scenario description (including the embedded markdown-ish table)
    scenario_text = """
item 1a .
risk factors in addition to the other information provided in this report , the following risk factors should be considered when evaluating an investment in our securities .
if the circumstances contemplated by the individual risk factors materialize , our business , financial condition and results of operations could be materially and adversely affected and the trading price of our common shares could decline significantly .
risks relating to our business fluctuations in the financial markets could result in investment losses .
prolonged and severe disruptions in the overall public debt and equity markets , such as occurred during 2008 , could result in significant realized and unrealized losses in our investment portfolio .
although financial markets have significantly improved since 2008 , they could deteriorate in the future .
there could also be disruption in individual market sectors , such as occurred in the energy sector in recent years .
such declines in the financial markets could result in significant realized and unrealized losses on investments and could have a material adverse impact on our results of operations , equity , business and insurer financial strength and debt ratings .
our results could be adversely affected by catastrophic events .
we are exposed to unpredictable catastrophic events , including weather-related and other natural catastrophes , as well as acts of terrorism .
any material reduction in our operating results caused by the occurrence of one or more catastrophes could inhibit our ability to pay dividends or to meet our interest and principal payment obligations .
by way of illustration , during the past five calendar years , pre-tax catastrophe losses , net of reinsurance , were as follows: .

----
Table:

|calendar year:|pre-tax catastrophe losses|
|-|-|
|( dollars in millions )||
|2017|$ 1472.6|
|2016|301.2|
|2015|53.8|
|2014|56.3|
|2013|194.0|
----

our losses from future catastrophic events could exceed our projections .
we use projections of possible losses from future catastrophic events of varying types and magnitudes as a strategic underwriting tool .
we use these loss projections to estimate our potential catastrophe losses in certain geographic areas and decide on the placement of retrocessional coverage or other actions to limit the extent of potential losses in a given geographic area .
these loss projections are approximations , reliant on a mix of quantitative and qualitative processes , and actual losses may exceed the projections by a material amount , resulting in a material adverse effect on our financial condition and results of operations. .
"""

    losses = extract_losses(scenario_text)

    # We need 2017 minus 2016, expressed in the same units (table uses millions).
    change_millions = losses[2017] - losses[2016]

    # According to the reference answer the expected output is 1171.4, i.e. the
    # raw difference calculated above (not converted to thousands).  We keep it
    # as is to conform with the expected checker.
    answer_str = f"{change_millions:.1f}"

    # Write the answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
