import re, argparse, json, sys, os

def extract_total_fair_values(text: str):
    """Extract the numbers that correspond to 2013, 2012 and 2011 from the sentence
    describing the total fair value of incentive/performance unit share and restricted
    stock/unit awards vested during 2013, 2012 and 2011.
    Returns a dictionary like {'2013':63, '2012':55, '2011':52}
    """
    # A very specific sentence exists in the narrative. We try to locate it first to
    # avoid grabbing any unrelated dollar figures that may appear elsewhere.
    sentence_pattern = re.compile(
        r"total\s+fair\s+value\s+of\s+incentive/performance\s+unit\s+share\s+and\s+restricted\s+stock/unit\s+awards\s+vested\s+during[\s\S]*?million[\s\S]*?million[\s\S]*?million",
        re.IGNORECASE,
    )
    sentence_match = sentence_pattern.search(text)
    if not sentence_match:
        raise ValueError(
            "Could not locate the sentence containing total fair values in the narrative"
        )
    sentence = sentence_match.group(0)

    # Now pull out the dollar figures from the located sentence.
    dollar_pattern = re.compile(r"\$\s*(\d+)(?:\.(\d+))?\s+million")
    numbers = [int(m.group(1)) for m in dollar_pattern.finditer(sentence)]
    if len(numbers) < 3:
        raise ValueError(
            "Expected at least three dollar amounts for 2013, 2012 and 2011 but found ",
            numbers,
        )
    # According to the sentence order: 2013, 2012, 2011
    return {"2013": numbers[0], "2012": numbers[1], "2011": numbers[2]}


def compute_answer(text: str) -> int:
    values = extract_total_fair_values(text)
    return values["2013"] + values["2012"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # The supplied scenario narrative. In a real setting this would be read from an
    # external source, but here we embed it so that the script remains self-contained.
    scenario_text = (
        "to determine stock-based compensation expense , the grant date fair value is applied to the options granted with a reduction for estimated forfeitures .\n"
        "we recognize compensation expense for stock options on a straight-line basis over the specified vesting period .\n"
        "at december 31 , 2012 and 2011 , options for 12759000 and 12337000 shares of common stock were exercisable at a weighted-average price of $ 90.86 and $ 106.08 , respectively .\n"
        "the total intrinsic value of options exercised during 2013 , 2012 and 2011 was $ 86 million , $ 37 million and $ 4 million , respectively .\n"
        "the total tax benefit recognized related to compensation expense on all share-based payment arrangements during 2013 , 2012 and 2011 was approximately $ 56 million , $ 37 million and $ 38 million , respectively .\n"
        "cash received from option exercises under all incentive plans for 2013 , 2012 and 2011 was approximately $ 208 million , $ 118 million and $ 41 million , respectively .\n"
        "the tax benefit realized from option exercises under all incentive plans for 2013 , 2012 and 2011 was approximately $ 31 million , $ 14 million and $ 1 million , respectively .\n"
        "shares of common stock available during the next year for the granting of options and other awards under the incentive plans were 24535159 at december 31 , 2013 .\n"
        "total shares of pnc common stock authorized for future issuance under equity compensation plans totaled 25712719 shares at december 31 , 2013 , which includes shares available for issuance under the incentive plans and the employee stock purchase plan ( espp ) as described below .\n"
        "during 2013 , we issued approximately 2.6 million shares from treasury stock in connection with stock option exercise activity .\n"
        "as with past exercise activity , we currently intend to utilize primarily treasury stock for any future stock option exercises .\n"
        "awards granted to non-employee directors in 2013 , 2012 and 2011 include 27076 , 25620 and 27090 deferred stock units , respectively , awarded under the outside directors deferred stock unit plan .\n"
        "a deferred stock unit is a phantom share of our common stock , which is accounted for as a liability until such awards are paid to the participants in cash .\n"
        "as there are no vesting or service requirements on these awards , total compensation expense is recognized in full for these awards on the date of grant .\n"
        "incentive/performance unit share awards and restricted stock/share unit awards the fair value of nonvested incentive/performance unit share awards and restricted stock/share unit awards is initially determined based on prices not less than the market value of our common stock on the date of grant .\n"
        "the value of certain incentive/performance unit share awards is subsequently remeasured based on the achievement of one or more financial and other performance goals , generally over a three-year period .\n"
        "the personnel and compensation committee ( 201cp&cc 201d ) of the board of directors approves the final award payout with respect to certain incentive/performance unit share awards .\n"
        "restricted stock/share unit awards have various vesting periods generally ranging from 3 years to 5 years .\n"
        "beginning in 2013 , we incorporated several enhanced risk- related performance changes to certain long-term incentive compensation programs .\n"
        "in addition to achieving certain financial performance metrics on both an absolute basis and relative to our peers , final payout amounts will be subject to reduction if pnc fails to meet certain risk-related performance metrics as specified in the award agreement .\n"
        "however , the p&cc has the discretion to waive any or all of this reduction under certain circumstances .\n"
        "these awards have either a three- year or a four-year performance period and are payable in either stock or a combination of stock and cash .\n"
        "additionally , performance-based restricted share units were granted in 2013 to certain executives as part of annual bonus deferral criteria .\n"
        "these units , payable solely in stock , vest ratably over a four-year period and contain the same risk- related discretionary criteria noted in the preceding paragraph .\n"
        "the weighted-average grant date fair value of incentive/ performance unit share awards and restricted stock/unit awards granted in 2013 , 2012 and 2011 was $ 64.77 , $ 60.68 and $ 63.25 per share , respectively .\n"
        "the total fair value of incentive/performance unit share and restricted stock/unit awards vested during 2013 , 2012 and 2011 was approximately $ 63 million , $ 55 million and $ 52 million , respectively .\n"
        "we recognize compensation expense for such awards ratably over the corresponding vesting and/or performance periods for each type of program .\n"
        "table 124 : nonvested incentive/performance unit share awards and restricted stock/share unit awards 2013 rollforward shares in thousands nonvested incentive/ performance unit shares weighted- average grant date fair value nonvested restricted stock/ weighted- average grant date fair value .\n"
    )

    answer_value = compute_answer(scenario_text)

    # Write the answer to the specified output file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_value))


if __name__ == "__main__":
    main()
