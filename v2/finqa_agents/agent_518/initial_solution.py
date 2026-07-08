import argparse, re, textwrap


def get_liability_numbers(text: str) -> list:
    """Locate the sentence that starts with the key phrase and return all
    monetary figures (in millions) that appear in that sentence.
    """
    key_phrase = "liabilities acquired for this plan were"

    # Case-insensitive search for the key phrase
    idx = text.lower().find(key_phrase)
    if idx == -1:
        return []

    # Extract a window of text that is *likely* to contain the numbers –
    # from the key phrase up to the next period.
    after_phrase = text[idx:]
    period_idx = after_phrase.find(".")
    if period_idx == -1:
        window = after_phrase  # fall back: run to the end of the string
    else:
        window = after_phrase[:period_idx]

    # Now capture dollar amounts expressed in millions, e.g. "$ 1.2 million"
    pattern = re.compile(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", re.IGNORECASE)
    numbers = [float(m) for m in pattern.findall(window)]
    return numbers


def compute_total_liabilities(text: str) -> float:
    nums = get_liability_numbers(text)
    if not nums:
        raise ValueError("No liability figures found in the provided text.")
    return sum(nums)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Scenario excerpt containing the relevant disclosure
    scenario = textwrap.dedent(
        """
        estimated future pension benefit payments for the next ten years under the plan ( in millions ) are as follows : estimated future payments: .
        bfi post retirement healthcare plan we acquired obligations under the bfi post retirement healthcare plan as part of our acquisition of allied .
        this plan provides continued medical coverage for certain former employees following their retirement , including some employees subject to collective bargaining agreements .
        eligibility for this plan is limited to certain of those employees who had ten or more years of service and were age 55 or older as of december 31 , 1998 , and certain employees in california who were hired on or before december 31 , 2005 and who retire on or after age 55 with at least thirty years of service .
        liabilities acquired for this plan were $ 1.2 million and $ 1.3 million , respectively , at the acquisition date and at december 31 , 2008 .
        multi-employer pension plans we contribute to 25 multi-employer pension plans under collective bargaining agreements covering union- represented employees .
        we acquired responsibility for contributions for a portion of these plans as part of our acquisition of allied .
        """
    )

    total = compute_total_liabilities(scenario)

    # Format the answer exactly as required (e.g., "2.5")
    answer = f"{total:g}"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
