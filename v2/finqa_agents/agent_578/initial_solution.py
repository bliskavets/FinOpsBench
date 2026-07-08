import argparse, re, json, sys, os

def extract_payments(scenario_text):
    # Use regex to capture rows like |2006|$ 551539|
    pattern = re.compile(r"\|(\d{4})\|\$?\s*([\d, ]+)")
    payments = {}
    for year, amount_str in pattern.findall(scenario_text):
        # remove commas and spaces from amount
        clean_amount = int(amount_str.replace(',', '').replace(' ', ''))
        payments[int(year)] = clean_amount
    return payments

def compute_change(payments, year1, year2):
    if year1 not in payments or year2 not in payments:
        raise ValueError("Required years not found in the table")
    return payments[year1] - payments[year2]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # The full scenario text including the markdown table
    scenario_text = """
    vornado realty trust72 ( 6 ) on june 21 , 2002 , one of the lenders purchased the other participant 2019s interest in the loan .
    at the same time , the loan was extended for one year , with certain modifications , including ( i ) making the risk of a loss due to terrorism ( as defined ) not covered by insurance recourse to the company and ( ii ) the granting of two 1-year renewal options to the company .
    ( 7 ) on november 25 , 2003 , the company completed an offering of $ 200000 , aggregate principal amount of 4.75% ( 4.75 % ) senior unsecured notes due december 1 , 2010 .
    interest on the notes is payable semi-annually on june 1st and december 1st , commencing in 2004 .
    the notes were priced at 99.869% ( 99.869 % ) of their face amount to yield 4.772% ( 4.772 % ) .
    the notes contain the same financial covenants that are in the company 2019s notes issued in june 2002 , except the maximum ratio of secured debt to total assets is now 50% ( 50 % ) ( previously 55% ( 55 % ) ) .
    the net proceeds of approximately $ 198500 were used primarily to repay existing mortgage debt .
    ( 8 ) on july 3 , 2003 , the company entered into a new $ 600000 unsecured revolving credit facility which has replaced its $ 1 billion unsecured revolving credit facility which was to mature in july 2003 .
    the new facility has a three-year term , a one-year extension option and bears interest at libor plus .65% ( .65 % ) .
    the company also has the ability under the new facility to seek up to $ 800000 of commitments during the facility 2019s term .
    the new facility contains financial covenants similar to the prior facility .
    the net carrying amount of properties collateralizing the notes and mortgages amounted to $ 4557065000 at december 31 , 2003 .
    as at december 31 , 2003 , the principal repayments required for the next five years and thereafter are as follows : ( amounts in thousands ) .

    ----
    Table:

    |year ending december 31,|amount|
    |-|-|
    |2004|$ 296184|
    |2005|357171|
    |2006|551539|
    |2007|807784|
    |2008|378841|
    |thereafter|1672866|
    ----
    """

    payments = extract_payments(scenario_text)
    change_2006_vs_2007 = compute_change(payments, 2006, 2007)

    # Write answer
    with open(args.output, 'w') as f:
        f.write(str(change_2006_vs_2007))

if __name__ == '__main__':
    main()
