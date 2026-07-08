import argparse
import re


def extract_gross_operating_revenue_decreases(text: str) -> float:
    """Extract the numeric amounts (in millions) that are explicitly stated as
    "a decrease of $ xx.x million" in the paragraph that describes the gross
    operating revenues decrease. Sum them and return the total.
    """
    # Narrow the scope to the paragraph that starts with "gross operating revenues" and
    # ends before it mentions the offsetting increase.
    pattern_paragraph = re.compile(r"gross operating revenues[\s\S]*?the decrease was partially offset", re.IGNORECASE)
    match = pattern_paragraph.search(text)
    if not match:
        raise ValueError("Could not locate the gross operating revenues paragraph in the scenario text.")

    paragraph = match.group(0)

    # Find every phrase that looks like "a decrease of $ 16.2 million" in that paragraph.
    amounts = re.findall(r"a decrease of \$\s*([0-9]+(?:\.[0-9]+)?)\s*million", paragraph, flags=re.IGNORECASE)
    # Convert to float and sum
    total = sum(float(a) for a in amounts)
    return total


def compute_answer() -> str:
    scenario_text = (
        "entergy new orleans , inc .\n"
        "management 2019s financial discussion and analysis the volume/weather variance is primarily due to an increase in electricity usage in the residential and commercial sectors due in part to a 4% ( 4 % ) increase in the average number of residential customers and a 3% ( 3 % ) increase in the average number of commercial customers , partially offset by the effect of less favorable weather on residential sales .\n"
        "gross operating revenues gross operating revenues decreased primarily due to : a decrease of $ 16.2 million in electric fuel cost recovery revenues due to lower fuel rates ; a decrease of $ 15.4 million in gross gas revenues primarily due to lower fuel cost recovery revenues as a result of lower fuel rates and the effect of milder weather ; and formula rate plan decreases effective october 2010 and october 2011 , as discussed above .\n"
        "the decrease was partially offset by an increase in gross wholesale revenue due to increased sales to affiliated customers and more favorable volume/weather , as discussed above .\n"
        "2010 compared to 2009 net revenue consists of operating revenues net of : 1 ) fuel , fuel-related expenses , and gas purchased for resale , 2 ) purchased power expenses , and 3 ) other regulatory charges ( credits ) .\n"
        "following is an analysis of the change in net revenue comparing 2010 to 2009 .\n"
        "amount ( in millions ) .\n"
        "other income statement variances 2011 compared to 2010 other operation and maintenance expenses decreased primarily due to the deferral in 2011 of $ 13.4 million of 2010 michoud plant maintenance costs pursuant to the settlement of entergy new orleans 2019s 2010 test year formula rate plan filing approved by the city council in september 2011 and a decrease of $ 8.0 million in fossil- fueled generation expenses due to higher plant outage costs in 2010 due to a greater scope of work at the michoud plant .\n"
    )

    total_decrease = extract_gross_operating_revenue_decreases(scenario_text)
    # Format with one decimal as shown in the correct answer
    return f"{total_decrease:.1f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    answer = compute_answer()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
