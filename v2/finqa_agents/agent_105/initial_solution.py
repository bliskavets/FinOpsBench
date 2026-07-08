import argparse, re, json, sys, textwrap

def extract_value(pattern: str, text: str) -> int:
    """Helper to find first numeric value (int) that follows the given pattern inside markdown style table rows."""
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError(f"Unable to locate pattern: {pattern}")
    # remove commas that might appear in bigger numbers
    num_str = match.group(1).replace(",", "").strip()
    return int(num_str)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Complete scenario text (including the markdown-like table). The agent won't see it later
    scenario_text = textwrap.dedent(
        """
        table of contents extinguishment costs incurred as a result of the repayment of certain aircraft secured indebtedness , including cash interest charges and non-cash write offs of unamortized debt issuance costs .
        as a result of the 2013 refinancing activities and the early extinguishment of american 2019s 7.50% ( 7.50 % ) senior secured notes in 2014 , we recognized $ 100 million less interest expense in 2014 as compared to the 2013 period .
        other nonoperating expense , net in 2014 consisted principally of net foreign currency losses of $ 114 million and early debt extinguishment charges of $ 56 million .
        other nonoperating expense , net in 2013 consisted principally of net foreign currency losses of $ 56 million and early debt extinguishment charges of $ 29 million .
        other nonoperating expense , net increased $ 64 million , or 73.1% ( 73.1 % ) , during 2014 primarily due to special charges recognized as a result of early debt extinguishment and an increase in foreign currency losses driven by the strengthening of the u.s .
        dollar in foreign currency transactions , principally in latin american markets .
        we recorded a $ 43 million special charge for venezuelan foreign currency losses in 2014 .
        see part ii , item 7a .
        quantitative and qualitative disclosures about market risk for further discussion of our cash held in venezuelan bolivars .
        in addition , our 2014 nonoperating special items included $ 56 million primarily related to the early extinguishment of american 2019s 7.50% ( 7.50 % ) senior secured notes and other indebtedness .
        reorganization items , net reorganization items refer to revenues , expenses ( including professional fees ) , realized gains and losses and provisions for losses that are realized or incurred as a direct result of the chapter 11 cases .
        the following table summarizes the components included in reorganization items , net on aag 2019s consolidated statement of operations for the year ended december 31 , 2013 ( in millions ) : .

        ----
        Table:

        ||2013|
        |-|-|
        |labor-related deemed claim ( 1 )|$ 1733|
        |aircraft and facility financing renegotiations and rejections ( 2 ) ( 3 )|325|
        |fair value of conversion discount ( 4 )|218|
        |professional fees|199|
        |other|180|
        |total reorganization items net|$ 2655|
        ----
        """
    )

    # Extract the required numeric values from the table
    labor_pattern = r"\|\s*labor-related deemed claim[^|]*\|\s*\$?\s*([\d,]+)\s*\|"
    total_pattern = r"\|\s*total reorganization items net[^|]*\|\s*\$?\s*([\d,]+)\s*\|"

    labor_value = extract_value(labor_pattern, scenario_text)
    total_value = extract_value(total_pattern, scenario_text)

    if total_value == 0:
        raise ZeroDivisionError("Total reorganization items net is zero, cannot compute percentage.")

    percentage = labor_value / total_value * 100

    # Round to one decimal place as in the provided correct answer (65.3%)
    answer = f"{percentage:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
