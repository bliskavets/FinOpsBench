import argparse, re, textwrap

def extract_first_amount(pattern: str, text: str) -> float:
    """Return the first numeric value (in millions) captured by the given pattern."""
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Pattern '{pattern}' not found in text")
    # Remove commas in numbers like "1,234"
    number_str = match.group(1).replace(",", "")
    return float(number_str)


def compute_percentage(interest_mln: float, total_unrec_mln: float) -> str:
    """Compute percentage and return it formatted as e.g. '18%'."""
    percentage = (interest_mln / total_unrec_mln) * 100
    # Round to the nearest whole number to match the expected presentation
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser(description="Calculate percentage of interest & penalties in unrecognized tax benefits.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # The full scenario text (without the table) – used here as the data source we are allowed to rely on.
    scenario_text = textwrap.dedent(
        """
        determined that it will primarily be subject to the ietu in future periods , and as such it has recorded tax expense of approximately $ 20 million in 2007 for the deferred tax effects of the new ietu system .
        as of december 31 , 2007 , the company had us federal net operating loss carryforwards of approximately $ 206 million which will begin to expire in 2023 .
        of this amount , $ 47 million relates to the pre-acquisition period and is subject to limitation .
        the remaining $ 159 million is subject to limitation as a result of the change in stock ownership in may 2006 .
        this limitation is not expected to have a material impact on utilization of the net operating loss carryforwards .
        the company also had foreign net operating loss carryforwards as of december 31 , 2007 of approximately $ 564 million for canada , germany , mexico and other foreign jurisdictions with various expiration dates .
        net operating losses in canada have various carryforward periods and began expiring in 2007 .
        net operating losses in germany have no expiration date .
        net operating losses in mexico have a ten year carryforward period and begin to expire in 2009 .
        however , these losses are not available for use under the new ietu tax regulations in mexico .
        as the ietu is the primary system upon which the company will be subject to tax in future periods , no deferred tax asset has been reflected in the balance sheet as of december 31 , 2007 for these income tax loss carryforwards .
        the company adopted the provisions of fin 48 effective january 1 , 2007 .
        fin 48 clarifies the accounting for income taxes by prescribing a minimum recognition threshold a tax benefit is required to meet before being recognized in the financial statements .
        fin 48 also provides guidance on derecognition , measurement , classification , interest and penalties , accounting in interim periods , disclosure and transition .
        as a result of the implementation of fin 48 , the company increased retained earnings by $ 14 million and decreased goodwill by $ 2 million .
        in addition , certain tax liabilities for unrecognized tax benefits , as well as related potential penalties and interest , were reclassified from current liabilities to long-term liabilities .
        liabilities for unrecognized tax benefits as of december 31 , 2007 relate to various us and foreign jurisdictions .
        included in the unrecognized tax benefits of $ 200 million as of december 31 , 2007 is $ 56 million of tax benefits that , if recognized , would reduce the company 2019s effective tax rate .
        the company recognizes interest and penalties related to unrecognized tax benefits in the provision for income taxes .
        as of december 31 , 2007 , the company has recorded a liability of approximately $ 36 million for interest and penalties .
        this amount includes an increase of approximately $ 13 million for the year ended december 31 , 2007 .
        the company operates in the united states ( including multiple state jurisdictions ) , germany and approximately 40 other foreign jurisdictions including canada , china , france , mexico and singapore .
        examinations are ongoing in a number of those jurisdictions including , most significantly , in germany for the years 2001 to 2004 .
        during the quarter ended march 31 , 2007 , the company received final assessments in germany for the prior examination period , 1997 to 2000 .
        the effective settlement of those examinations resulted in a reduction to goodwill of approximately $ 42 million with a net expected cash outlay of $ 29 million .
        """
    )

    # Extract required monetary values expressed "in $ XYZ million".
    # Pattern returns the number portion (captures group 1)
    unrecognized_pattern = r"unrecognized tax benefits of \$\s*([\d,]+)\s*million"
    interest_pattern = r"liability of approximately \$\s*([\d,]+)\s*million for interest and penalties"

    total_unrec_mln = extract_first_amount(unrecognized_pattern, scenario_text)
    interest_mln = extract_first_amount(interest_pattern, scenario_text)

    answer = compute_percentage(interest_mln, total_unrec_mln)

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()
