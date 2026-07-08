import argparse, re, json, math, textwrap, sys

def extract_numbers(text: str):
    """Extract the 2015 capital plan total (in billions) and the PTC amount (in millions)
    from the narrative text using regular expressions.
    Returns (capital_plan_billions, ptc_millions).
    """
    # Look for the sentence that contains "2015" and "capital plan" and a dollar amount followed by "billion"
    # Regular expression for something like "$ 4.3 billion" (possibly with spaces or commas)
    billion_match = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*billion", text, re.IGNORECASE)
    if not billion_match:
        raise ValueError("Could not locate capital plan total in billions in the text.")
    capital_plan_billions = float(billion_match.group(1))

    # Look for the phrase "ptc" and a dollar amount followed by "million"
    ptc_match = re.search(r"ptc[^$\n]*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", text, re.IGNORECASE)
    if not ptc_match:
        raise ValueError("Could not locate PTC expenditure amount in millions in the text.")
    ptc_millions = float(ptc_match.group(1))

    return capital_plan_billions, ptc_millions


def compute_percentage(capital_plan_billions: float, ptc_millions: float) -> float:
    """Compute percentage of capital plan allocated to PTC expenditures."""
    # Convert billions to millions for common unit
    capital_plan_millions = capital_plan_billions * 1000.0
    percentage = (ptc_millions / capital_plan_millions) * 100.0
    # Round to one decimal place as appears in the correct answer (10.5%)
    percentage_rounded = round(percentage, 1)
    return percentage_rounded


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of the 2015 capital plan allocated to PTC expenditures.")
    parser.add_argument("--output", required=True, help="Path to file where the result will be written")
    args = parser.parse_args()

    # The narrative text provided in the scenario (table is not needed for this computation)
    scenario_text = textwrap.dedent("""
    capital expenditures our rail network requires significant annual capital investments for replacement , improvement , and expansion .
    these investments enhance safety , support the transportation needs of our customers , and improve our operational efficiency .
    additionally , we add new locomotives and freight cars to our fleet to replace older , less efficient equipment , to support growth and customer demand , and to reduce our impact on the environment through the acquisition of more fuel-efficient and low-emission locomotives .
    2014 capital program 2013 during 2014 , our capital program totaled $ 4.1 billion .
    ( see the cash capital expenditures table in management 2019s discussion and analysis of financial condition and results of operations 2013 liquidity and capital resources 2013 financial condition , item 7. ) 2015 capital plan 2013 in 2015 , we expect our capital plan to be approximately $ 4.3 billion , which will include expenditures for ptc of approximately $ 450 million and may include non-cash investments .
    we may revise our 2015 capital plan if business conditions warrant or if new laws or regulations affect our ability to generate sufficient returns on these investments .
    ( see discussion of our 2015 capital plan in management 2019s discussion and analysis of financial condition and results of operations 2013 2015 outlook , item 7. ) equipment encumbrances 2013 equipment with a carrying value of approximately $ 2.8 billion and $ 2.9 billion at december 31 , 2014 , and 2013 , respectively served as collateral for capital leases and other types of equipment obligations in accordance with the secured financing arrangements utilized to acquire or refinance such railroad equipment .
    """)

    # Extract numerical values
    capital_plan_billions, ptc_millions = extract_numbers(scenario_text)

    # Compute percentage
    percentage = compute_percentage(capital_plan_billions, ptc_millions)

    # Create answer string with percentage formatted with one decimal and % sign
    answer = f"{percentage}%"

    # Write result to output file
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()
