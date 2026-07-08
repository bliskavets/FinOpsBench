import argparse, re, json, math, textwrap, sys

def extract_numbers(text: str):
    """Extract the dollar amounts for 2016 and 2015 from the narrative.
    The sentence we are interested in looks like:
    "changes in assets and liabilities , net of effects from business acquisitions and divestitures , decreased our cash flow from operations by $ 205.2 million in 2016 , compared to a decrease of $ 316.7 million in 2015"
    The function returns (2016_value, 2015_value).
    """
    # Remove commas inside numbers in case they appear, and normalise spaces
    clean_text = re.sub(r",(?=\d{3})", "", text)  # remove comma as thousand separator
    # Regex to capture the numbers right after the wording pattern
    pattern = re.compile(
        r"changes in assets and liabilities[^\$]*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*million[^0-9$]*?2016[^\$]*?\$\s*([0-9]+(?:\.[0-9]+)?)\s*million[^0-9$]*?2015",
        re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(clean_text)
    if not match:
        raise ValueError("Could not find the required numbers in the text.")
    val_2016 = float(match.group(1))
    val_2015 = float(match.group(2))
    return val_2016, val_2015


def compute_ratio(val_2016: float, val_2015: float, decimals: int = 2) -> float:
    if val_2015 == 0:
        raise ZeroDivisionError("2015 value is zero; cannot compute ratio.")
    ratio = val_2016 / val_2015
    # Round using typical financial rounding (half away from zero)
    return round(ratio + 1e-8, decimals)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # Provided scenario description (truncated to the essential portion for our task)
    scenario_description = textwrap.dedent(
        """
        liquidity and capital resources the major components of changes in cash flows for 2016 , 2015 and 2014 are discussed in the following paragraphs .
        the following table summarizes our cash flow from operating activities , investing activities and financing activities for the years ended december 31 , 2016 , 2015 and 2014 ( in millions of dollars ) : .
        cash flows provided by operating activities the most significant items affecting the comparison of our operating cash flows for 2016 and 2015 are summarized below : changes in assets and liabilities , net of effects from business acquisitions and divestitures , decreased our cash flow from operations by $ 205.2 million in 2016 , compared to a decrease of $ 316.7 million in 2015 , primarily as a result of the following : 2022 our accounts receivable , exclusive of the change in allowance for doubtful accounts and customer credits , increased $ 52.3 million during 2016 due to the timing of billings net of collections , compared to a $ 15.7 million increase in 2015 .
        """
    )

    val_2016, val_2015 = extract_numbers(scenario_description)
    ratio = compute_ratio(val_2016, val_2015)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()