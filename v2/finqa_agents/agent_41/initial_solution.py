import argparse, re, json, sys, os

def extract_first_number(pattern: str, text: str, flags=0):
    """Helper to extract the first numeric group that matches a pattern"""
    match = re.search(pattern, text, flags)
    if not match:
        raise ValueError(f"Could not find pattern: {pattern}")
    return float(match.group(1))


def compute_interest_payment(text: str) -> float:
    """Compute the semi-annual interest payment for the MBFC industrial revenue bonds.

    The task description says that the bonds accrue interest at a fixed rate of 7.81% per annum
    and the interest is payable semi-annually.  The amount outstanding is $83.7 million.
    We therefore take the principal (in millions) * annual_rate / 2.
    """
    # 1. Pull out principal outstanding (in millions) – the first "$ 83.7 million" that appears
    principal_pattern = r"\$\s*([\d\.]+)\s*million[\s\S]*?industrial revenue bonds"
    principal = extract_first_number(principal_pattern, text, flags=re.IGNORECASE)

    # 2. Pull out interest rate 7.81%
    rate_pattern = r"fixed rate of\s*([\d\.]+)%"
    rate = extract_first_number(rate_pattern, text)

    # 3. Semi-annual interest payment
    payment = principal * (rate / 100) / 2
    return payment


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Scenario description (truncated to the relevant portion for clarity)
    scenario_text = (
        "performance of the company 2019s obligations under the senior notes , including any repurchase obligations "
        "resulting from a change of control , is unconditionally guaranteed , jointly and severally , on an unsecured "
        "basis , by each of hii 2019s existing and future domestic restricted subsidiaries that guarantees debt under "
        "the credit facility ( the 201csubsidiary guarantors 201d ) . the guarantees rank equally with all other unsecured "
        "and unsubordinated indebtedness of the guarantors . the subsidiary guarantors are each directly or indirectly "
        "100% ( 100 % ) owned by hii . there are no significant restrictions on the ability of hii or any subsidiary "
        "guarantor to obtain funds from their respective subsidiaries by dividend or loan . mississippi economic "
        "development revenue bonds 2014as of december 31 , 2011 and 2010 , the company had $ 83.7 million outstanding "
        "from the issuance of industrial revenue bonds issued by the mississippi business finance corporation . these "
        "bonds accrue interest at a fixed rate of 7.81% ( 7.81 % ) per annum ( payable semi-annually ) and mature in 2024 . "
        "while repayment of principal and interest is guaranteed by northrop grumman systems corporation , hii has "
        "agreed to indemnify northrop grumman systems corporation for any losses related to the guaranty . in accordance "
        "with the terms of the bonds , the proceeds have been used to finance the construction , reconstruction , and "
        "renovation of the company 2019s interest in certain ship manufacturing and repair facilities , or portions "
        "thereof , located in the state of mississippi ."
    )

    interest_payment = compute_interest_payment(scenario_text)
    # Round to one decimal place to match the presentation in the expected answer ("3.3")
    answer = round(interest_payment, 1)

    # Write the answer as a simple string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
