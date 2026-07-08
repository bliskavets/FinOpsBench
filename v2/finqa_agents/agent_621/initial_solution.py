import argparse
import re
from pathlib import Path

# Raw scenario text (including the table) that was supplied in the task description
SCENARIO = """
on december 19 , 2011 , we redeemed the remaining $ 175 million of our 6.5% ( 6.5 % ) notes due april 15 , 2012 , and all $ 300 million of our outstanding 6.125% ( 6.125 % ) notes due january 15 , 2012 .
the redemptions resulted in an early extinguishment charge of $ 5 million in the fourth quarter of 2011 .
receivables securitization facility 2013 as of december 31 , 2013 and 2012 , we recorded $ 0 and $ 100 million , respectively , as secured debt under our receivables securitization facility .
( see further discussion of our receivables securitization facility in note 10 ) .
15 .
variable interest entities we have entered into various lease transactions in which the structure of the leases contain variable interest entities ( vies ) .
these vies were created solely for the purpose of doing lease transactions ( principally involving railroad equipment and facilities , including our headquarters building ) and have no other activities , assets or liabilities outside of the lease transactions .
within these lease arrangements , we have the right to purchase some or all of the assets at fixed prices .
depending on market conditions , fixed-price purchase options available in the leases could potentially provide benefits to us ; however , these benefits are not expected to be significant .
we maintain and operate the assets based on contractual obligations within the lease arrangements , which set specific guidelines consistent within the railroad industry .
as such , we have no control over activities that could materially impact the fair value of the leased assets .
we do not hold the power to direct the activities of the vies and , therefore , do not control the ongoing activities that have a significant impact on the economic performance of the vies .
additionally , we do not have the obligation to absorb losses of the vies or the right to receive benefits of the vies that could potentially be significant to the we are not considered to be the primary beneficiary and do not consolidate these vies because our actions and decisions do not have the most significant effect on the vie 2019s performance and our fixed-price purchase price options are not considered to be potentially significant to the vies .
the future minimum lease payments associated with the vie leases totaled $ 3.3 billion as of december 31 , 2013 .
16 .
leases we lease certain locomotives , freight cars , and other property .
the consolidated statements of financial position as of december 31 , 2013 and 2012 included $ 2486 million , net of $ 1092 million of accumulated depreciation , and $ 2467 million , net of $ 966 million of accumulated depreciation , respectively , for properties held under capital leases .
a charge to income resulting from the depreciation for assets held under capital leases is included within depreciation expense in our consolidated statements of income .
future minimum lease payments for operating and capital leases with initial or remaining non-cancelable lease terms in excess of one year as of december 31 , 2013 , were as follows : millions operating leases capital leases .

----
Table:

|millions|operatingleases|capitalleases|
|-|-|-|
|2014|$ 512|$ 272|
|2015|477|260|
|2016|438|239|
|2017|400|247|
|2018|332|225|
|later years|1907|957|
|total minimum leasepayments|$ 4066|$ 2200|
|amount representing interest|n/a|-498 ( 498 )|
|present value of minimum leasepayments|n/a|$ 1702|
----

approximately 94% ( 94 % ) of capital lease payments relate to locomotives .
rent expense for operating leases with terms exceeding one month was $ 618 million in 2013 , $ 631 million in 2012 , and $ 637 million in 2011 .
when cash rental payments are not made on a straight-line basis , we recognize variable rental expense on a straight-line basis over the lease term .
contingent rentals and sub-rentals are not significant. .
"""

def extract_percentage(text: str) -> float:
    """Extracts the first occurrence of a percentage value (e.g., 94%) from the text and returns it as float."""
    match = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
    if not match:
        raise ValueError("Percentage value not found in scenario text.")
    return float(match.group(1))

def extract_total_capital_leases(text: str) -> float:
    """Extracts the total minimum lease payments for capital leases (in millions) from the markdown table."""
    # Locate the line that contains the table row for total minimum lease payments
    for line in text.splitlines():
        if "total minimum leasepayments" in line.lower():
            # Extract all numeric tokens (ignore the dollar sign, commas, etc.)
            numbers = re.findall(r"[\d,]+", line)
            if len(numbers) < 2:
                raise ValueError("Could not extract both operating and capital lease totals from the table row.")
            # The second numeric value corresponds to capital lease total (2200)
            capital_total_str = numbers[1].replace(",", "")
            return float(capital_total_str)
    raise ValueError("Total minimum lease payments row not found in the scenario text.")

def compute_answer(scenario_text: str) -> int:
    percent = extract_percentage(scenario_text)  # e.g., 94
    total_capital = extract_total_capital_leases(scenario_text)  # e.g., 2200
    amount_related_to_locomotives = round(total_capital * percent / 100)
    return int(amount_related_to_locomotives)

def main():
    parser = argparse.ArgumentParser(description="Compute the amount of capital lease payments related to locomotives.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written.")
    args = parser.parse_args()

    answer = compute_answer(SCENARIO)

    # Write the answer as a string to the output file
    Path(args.output).write_text(str(answer))

if __name__ == "__main__":
    main()