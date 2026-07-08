import re
import argparse

def extract_earnings(text: str):
    """Return the fiscal 2014 and fiscal 2013 after-tax earnings from joint ventures figures found in the narrative."""
    # Regex that captures two monetary amounts that fit the sentence structure
    pattern = re.compile(
        r"after-tax earnings from joint ventures for fiscal 2014 decreased to\s*\$\s*([\d\.]+)\s*million[^$]+\$\s*([\d\.]+)\s*million\s*in\s*fiscal\s*2013",
        re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not locate the after-tax earnings numbers in the provided scenario text.")
    fiscal_2014_val = float(match.group(1))
    fiscal_2013_val = float(match.group(2))
    return fiscal_2014_val, fiscal_2013_val


def compute_percent_change(current: float, previous: float) -> float:
    """Compute percentage change from previous to current value."""
    return (current - previous) / previous * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to save the answer")
    args = parser.parse_args()

    # Scenario narrative (normally supplied externally, hard-coded here for the initial solution)
    scenario_text = (
        "22 general mills 2014 annual report 23 gross margin declined 1 percent in fiscal 2014 versus fiscal 2013 .\n"
        "gross margin as a percent of net sales of 36 percent was relatively flat compared to fiscal 2013 .\n"
        "selling , general and administrative ( sg&a ) expenses decreased $ 78 million in fiscal 2014 versus fiscal 2013 .\n"
        "the decrease in sg&a expenses was primarily driven by a 3 percent decrease in advertising and media expense , a smaller contribution to the general mills foundation , a decrease in incentive compensation expense and lower pension expense compared to fiscal 2013 .\n"
        "in fiscal 2014 , we recorded a $ 39 million charge related to venezuela currency devaluation compared to a $ 9 million charge in fiscal 2013 .\n"
        "in addition , we recorded $ 12 million of inte- gration costs in fiscal 2013 related to our acquisition of yoki .\n"
        "sg&a expenses as a percent of net sales decreased 1 percent compared to fiscal 2013 .\n"
        "restructuring , impairment , and other exit costs totaled $ 4 million in fiscal 2014 .\n"
        "the restructuring charge related to a productivity and cost savings plan approved in the fourth quarter of fiscal 2012 .\n"
        "these restructuring actions were completed in fiscal 2014 .\n"
        "in fiscal 2014 , we paid $ 22 million in cash related to restructuring actions .\n"
        "during fiscal 2014 , we recorded a divestiture gain of $ 66 million related to the sale of certain grain elevators in our u.s .\n"
        "retail segment .\n"
        "there were no divestitures in fiscal 2013 .\n"
        "interest , net for fiscal 2014 totaled $ 302 million , $ 15 million lower than fiscal 2013 .\n"
        "the average interest rate decreased 41 basis points , including the effect of the mix of debt , generating a $ 31 million decrease in net interest .\n"
        "average interest bearing instruments increased $ 367 million , generating a $ 16 million increase in net interest .\n"
        "our consolidated effective tax rate for fiscal 2014 was 33.3 percent compared to 29.2 percent in fiscal 2013 .\n"
        "the 4.1 percentage point increase was primarily related to the restructuring of our general mills cereals , llc ( gmc ) subsidiary during the first quarter of 2013 which resulted in a $ 63 million decrease to deferred income tax liabilities related to the tax basis of the investment in gmc and certain distributed assets , with a correspond- ing non-cash reduction to income taxes .\n"
        "during fiscal 2013 , we also recorded a $ 34 million discrete decrease in income tax expense and an increase in our deferred tax assets related to certain actions taken to restore part of the tax benefits associated with medicare part d subsidies which had previously been reduced in fiscal 2010 with the enactment of the patient protection and affordable care act , as amended by the health care and education reconciliation act of 2010 .\n"
        "our fiscal 2013 tax expense also includes a $ 12 million charge associated with the liquidation of a corporate investment .\n"
        "after-tax earnings from joint ventures for fiscal 2014 decreased to $ 90 million compared to $ 99 million in fiscal 2013 primarily driven by increased consumer spending at cereal partners worldwide ( cpw ) and unfavorable foreign currency exchange from h e4agen- dazs japan , inc . ( hdj ) .\n"
        "the change in net sales for each joint venture is set forth in the following table : joint venture change in net sales as reported constant currency basis fiscal 2014 fiscal 2014 vs . 2013 vs . 2013 cpw ( 1 ) % (  % ) flat .\n"
    )

    fiscal_2014_val, fiscal_2013_val = extract_earnings(scenario_text)
    percent_change = compute_percent_change(fiscal_2014_val, fiscal_2013_val)

    # We are asked about the percent of the reduction, so we round to one decimal place.
    answer = f"{percent_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
