import argparse
import re

def extract_total_permitted(text):
    pattern = r"permits[^.]*?up to \$\s*([\d,]+)\s+million in letters? of credit"
    m = re.search(pattern, text, re.IGNORECASE)
    if not m:
        raise ValueError("Total permitted letters of credit not found")
    return int(m.group(1).replace(',', ''))

def extract_outstanding_2007(text):
    # Capture the sentence that contains the 2007 outstanding info
    pattern = r"at\s+december\s+31\s*,\s*2007[^.]*?had\s+\$\s*([\d,]+)\s+million\s+in\s+letters?\s+of\s+credit\s+outstanding"
    m = re.search(pattern, text, re.IGNORECASE)
    if not m:
        raise ValueError("Outstanding letters of credit for 2007 not found")
    return int(m.group(1).replace(',', ''))

SCENARIO_TEXT = """
notes to consolidated financial statements certain of aon 2019s european subsidiaries have a a650 million ( u.s .
$ 942 million ) multi-currency revolving loan credit facility .
this facility will mature in october 2010 , unless aon opts to extend the facility .
commitment fees of 8.75 basis points are payable on the unused portion of the facility .
at december 31 , 2007 , aon has borrowed a376 million and $ 250 million ( $ 795 million ) under this facility .
at december 31 , 2006 , a307 million was borrowed .
at december 31 , 2007 , $ 250 million of the euro facility is classified as short-term debt in the consolidated statements of financial position .
aon has guaranteed the obligations of its subsidiaries with respect to this facility .
aon maintains a $ 600 million , 5-year u.s .
committed bank credit facility to support commercial paper and other short-term borrowings , which expires in february 2010 .
this facility permits the issuance of up to $ 150 million in letters of credit .
at december 31 , 2007 and 2006 , aon had $ 20 million in letters of credit outstanding .
based on aon 2019s current credit ratings , commitment fees of 10 basis points are payable on the unused portion of the facility .
for both the u.s .
and euro facilities , aon is required to maintain consolidated net worth , as defined , of at least $ 2.5 billion , a ratio of consolidated ebitda ( earnings before interest , taxes , depreciation and amortization ) to consolidated interest expense of 4 to 1 and a ratio of consolidated debt to ebitda of not greater than 3 to 1 .
aon also has other foreign facilities available , which include a a337.5 million ( $ 74 million ) facility , a a25 million ( $ 36 million ) facility , and a a20 million ( $ 29 million ) facility .
outstanding debt securities , including aon capital a 2019s , are not redeemable by aon prior to maturity .
there are no sinking fund provisions .
interest is payable semi-annually on most debt securities .
repayments of long-term debt are $ 548 million , $ 382 million and $ 225 million in 2010 , 2011 and 2012 , respectively .
other information related to aon 2019s debt is as follows: .
"""

def main():
    total_permitted = extract_total_permitted(SCENARIO_TEXT)
    outstanding_2007 = extract_outstanding_2007(SCENARIO_TEXT)
    available = total_permitted - outstanding_2007
    percentage_available = available / total_permitted * 100
    # round to one decimal place as in the correct answer
    answer = f"{percentage_available:.1f}%"
    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
