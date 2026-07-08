import argparse
import re
import sys


def extract_collateral_values(text: str):
    """Extract the collateral amounts for 2009 and 2008 from the scenario text.

    The line of interest looks like::
        "... with an aggregate fair value of $ 375.92 billion and $ 333.07 billion as collateral ..."

    Returns
    -------
    tuple(float, float)
        collateral_2009, collateral_2008 in billions
    """
    # Regex to capture two sequential dollar amounts followed by the word "billion"
    pattern = re.compile(r"aggregate fair value of \$\s*([\d,]+(?:\.\d+)?)\s*billion\s*and\s*\$\s*([\d,]+(?:\.\d+)?)\s*billion",
                         re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find collateral figures in the scenario text.")

    # Remove any commas and convert to float
    collateral_2009_str, collateral_2008_str = match.groups()
    collateral_2009 = float(collateral_2009_str.replace(',', ''))
    collateral_2008 = float(collateral_2008_str.replace(',', ''))
    return collateral_2009, collateral_2008


def compute_percent_change(new_value: float, old_value: float) -> float:
    """Compute percentage change from old_value to new_value"""
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when computing percent change.")
    return (new_value - old_value) / old_value * 100


def main():
    parser = argparse.ArgumentParser(description="Compute percent change in collateral amounts between 2008 and 2009.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Scenario description included directly for the initial deterministic solution
    scenario_text = (
        "note 10 .\n"
        "commitments and contingencies credit-related commitments and contingencies : credit-related financial instruments , which are off-balance sheet , include indemnified securities financing , unfunded commitments to extend credit or purchase assets , and standby letters of credit .\n"
        "the potential loss associated with indemnified securities financing , unfunded commitments and standby letters of credit is equal to the total gross contractual amount , which does not consider the value of any collateral .\n"
        "the following table summarizes the total gross contractual amounts of credit-related off-balance sheet financial instruments at december 31 .\n"
        "amounts reported do not reflect participations to independent third parties. .\n"
        "----\n"
        "Table:\n"
        "|( in millions )|2009|2008|\n"
        "|-|-|-|\n"
        "|indemnified securities financing|$ 365251|$ 324590|\n"
        "|asset purchase agreements ( 1 )|8211|31780|\n"
        "|unfunded commitments to extend credit|18078|20981|\n"
        "|standby letters of credit|4784|6061|\n"
        "----\n"
        "( 1 ) amount for 2009 excludes agreements related to the commercial paper conduits , which were consolidated in may 2009 ; see note 11 .\n"
        "approximately 81% ( 81 % ) of the unfunded commitments to extend credit expire within one year from the date of issue .\n"
        "since many of these commitments are expected to expire or renew without being drawn upon , the total commitment amount does not necessarily represent future cash requirements .\n"
        "securities finance : on behalf of our customers , we lend their securities to creditworthy brokers and other institutions .\n"
        "we generally indemnify our customers for the fair market value of those securities against a failure of the borrower to return such securities .\n"
        "collateral funds received in connection with our securities finance services are held by us as agent and are not recorded in our consolidated statement of condition .\n"
        "we require the borrowers to provide collateral in an amount equal to or in excess of 100% ( 100 % ) of the fair market value of the securities borrowed .\n"
        "the borrowed securities are revalued daily to determine if additional collateral is necessary .\n"
        "in this regard , we held , as agent , cash and u.s .\n"
        "government securities with an aggregate fair value of $ 375.92 billion and $ 333.07 billion as collateral for indemnified securities on loan at december 31 , 2009 and 2008 , respectively , presented in the table above .\n"
        "the collateral held by us is invested on behalf of our customers in accordance with their guidelines .\n"
        "in certain cases , the collateral is invested in third-party repurchase agreements , for which we indemnify the customer against loss of the principal invested .\n"
        "we require the repurchase agreement counterparty to provide collateral in an amount equal to or in excess of 100% ( 100 % ) of the amount of the repurchase agreement .\n"
        "the indemnified repurchase agreements and the related collateral are not recorded in our consolidated statement of condition .\n"
        "of the collateral of $ 375.92 billion at december 31 , 2009 and $ 333.07 billion at december 31 , 2008 referenced above , $ 77.73 billion at december 31 , 2009 and $ 68.37 billion at december 31 , 2008 was invested in indemnified repurchase agreements .\n"
        "we held , as agent , cash and securities with an aggregate fair value of $ 82.62 billion and $ 71.87 billion as collateral for indemnified investments in repurchase agreements at december 31 , 2009 and december 31 , 2008 , respectively .\n"
        "legal proceedings : in the ordinary course of business , we and our subsidiaries are involved in disputes , litigation and regulatory inquiries and investigations , both pending and threatened .\n"
        "these matters , if resolved adversely against us , may result in monetary damages , fines and penalties or require changes in our business practices .\n"
        "the resolution of these proceedings is inherently difficult to predict .\n"
        "however , we do not believe that the amount of any judgment , settlement or other action arising from any pending proceeding will have a material adverse effect on our consolidated financial condition , although the outcome of certain of the matters described below may have a material adverse effect on our consolidated results of operations for the period in which such matter is resolved ."
    )

    # Extract the two collateral values
    collateral_2009, collateral_2008 = extract_collateral_values(scenario_text)

    percent_change = compute_percent_change(collateral_2009, collateral_2008)

    # Round to one decimal place as shown in the reference answer
    answer = f"{percent_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()