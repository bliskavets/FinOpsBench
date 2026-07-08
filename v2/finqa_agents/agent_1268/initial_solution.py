import argparse, re, json, sys

def extract_investment_values(text: str):
    """Extract the two dollar amounts that correspond to the equity investments
    in non-publicly traded securities for 2009 and 2008 from the scenario text.

    We assume the sentence has the form:
    "the company holds ... aggregating $ 7585 and $ 9278 at september 26 , 2009 and september 27 , 2008, respectively"
    The first number therefore belongs to 2009 and the second to 2008.
    """
    # Locate the sentence that mentions "aggregating" and "non-publicly traded securities"
    pattern_sentence = re.compile(r"[^.]*non-publicly traded securities[^.]*\."
                                  , re.IGNORECASE | re.DOTALL)
    match_sentence = pattern_sentence.search(text)
    if not match_sentence:
        raise ValueError("Could not locate the relevant sentence in the scenario description.")

    sentence = match_sentence.group(0)
    # find all dollar amounts in that sentence
    amounts = re.findall(r"\$\s*([0-9,]+)", sentence)
    if len(amounts) < 2:
        raise ValueError("Expected at least two dollar amounts for 2009 and 2008, found %d" % len(amounts))

    # remove commas and convert to int
    amounts_int = [int(a.replace(',', '')) for a in amounts[:2]]  # first two amounts
    value_2009, value_2008 = amounts_int  # per sentence wording (2009 first, then 2008)

    return value_2009, value_2008


def compute_net_change(value_2009: int, value_2008: int) -> int:
    """Net change from 2008 to 2009 (2009 value minus 2008 value)."""
    return value_2009 - value_2008


def main():
    parser = argparse.ArgumentParser(description="Initial solution for computing net change in equity investments.")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written.")
    args = parser.parse_args()

    # The scenario description (in a real pipeline this could be read from a file or passed differently).
    scenario_description = (
        "table of contents hologic , inc .\n"
        "notes to consolidated financial statements ( continued ) ( in thousands , except per share data ) as of september 26 , 2009 , the company 2019s financial assets that are re-measured at fair value on a recurring basis consisted of $ 313 in money market mutual funds that are classified as cash and cash equivalents in the consolidated balance sheets .\n"
        "as there are no withdrawal restrictions , they are classified within level 1 of the fair value hierarchy and are valued using quoted market prices for identical assets .\n"
        "the company holds certain minority cost-method equity investments in non-publicly traded securities aggregating $ 7585 and $ 9278 at september 26 , 2009 and september 27 , 2008 , respectively , which are included in other long-term assets on the company 2019s consolidated balance sheets .\n"
        "these investments are generally carried at cost .\n"
        "as the inputs utilized for the company 2019s periodic impairment assessment are not based on observable market data , these cost method investments are classified within level 3 of the fair value hierarchy on a non-recurring basis .\n"
        "to determine the fair value of these investments , the company uses all available financial information related to the entities , including information based on recent or pending third-party equity investments in these entities .\n"
        "in certain instances , a cost method investment 2019s fair value is not estimated as there are no identified events or changes in circumstances that may have a significant adverse effect on the fair value of the investment and to do so would be impractical .\n"
        "during fiscal 2009 , the company recorded other-than-temporary impairment charges totaling $ 2243 related to two of its cost method investments to adjust their carrying amounts to fair value .\n"
    )

    value_2009, value_2008 = extract_investment_values(scenario_description)
    net_change = compute_net_change(value_2009, value_2008)

    # Write the result as a string (e.g., "-1693")
    with open(args.output, 'w') as f:
        f.write(str(net_change))

if __name__ == "__main__":
    main()
