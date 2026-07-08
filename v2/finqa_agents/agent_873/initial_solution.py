import argparse
import re
import json

# Scenario description provided (without the table) – this is the only textual source we are allowed to rely on
SCENARIO = (
    "other off-balance sheet commitments lease commitments the company leases various equipment and facilities , including retail space , under noncancelable operating lease arrangements .\n"
    "the company does not currently utilize any other off-balance sheet financing arrangements .\n"
    "the major facility leases are typically for terms not exceeding 10 years and generally provide renewal options for terms not exceeding five additional years .\n"
    "leases for retail space are for terms ranging from five to 20 years , the majority of which are for 10 years , and often contain multi-year renewal options .\n"
    "as of september 29 , 2012 , the company 2019s total future minimum lease payments under noncancelable operating leases were $ 4.4 billion , of which $ 3.1 billion related to leases for retail space .\n"
    "rent expense under all operating leases , including both cancelable and noncancelable leases , was $ 488 million , $ 338 million and $ 271 million in 2012 , 2011 and 2010 , respectively .\n"
    "future minimum lease payments under noncancelable operating leases having remaining terms in excess of one year as of september 29 , 2012 , are as follows ( in millions ) : .\n"
    "other commitments as of september 29 , 2012 , the company had outstanding off-balance sheet third-party manufacturing commitments and component purchase commitments of $ 21.1 billion .\n"
    "in addition to the off-balance sheet commitments mentioned above , the company had outstanding obligations of $ 988 million as of september 29 , 2012 , which were comprised mainly of commitments to acquire capital assets , including product tooling and manufacturing process equipment , and commitments related to advertising , research and development , internet and telecommunications services and other obligations .\n"
    "contingencies the company is subject to various legal proceedings and claims that have arisen in the ordinary course of business and have not been fully adjudicated , certain of which are discussed in part i , item 3 of this form 10-k under the heading 201clegal proceedings 201d and in part i , item 1a of this form 10-k under the heading 201crisk factors . 201d in the opinion of management , there was not at least a reasonable possibility the company may have incurred a material loss , or a material loss in excess of a recorded accrual , with respect to loss contingencies .\n"
    "however , the outcome of litigation is inherently uncertain .\n"
    "therefore , although management considers the likelihood of such an outcome to be remote , if one or more of these legal matters were resolved against the company in a reporting period for amounts in excess of management 2019s expectations , the company 2019s consolidated financial statements for that reporting period could be materially adversely affected .\n"
    "apple inc .\n"
    "vs samsung electronics co. , ltd , et al .\n"
    "on august 24 , 2012 , a jury returned a verdict awarding the company $ 1.05 billion in its lawsuit against samsung electronics and affiliated parties in the united states district court , northern district of california , san jose division .\n"
    "because the award is subject to entry of final judgment and may be subject to appeal , the company has not recognized the award in its consolidated financial statements for the year ended september 29 , 2012. ."
)

def extract_rent_expenses(text: str):
    """Extract rent expense figures for 2012 and 2011 from the scenario description.\n
    We look for the sentence that contains the phrase 'rent expense under all operating leases' \n    and then capture the first two dollar amounts which correspond to 2012 and 2011, \n    respectively, according to the wording in the 10-K excerpt.\n    """
    # Regex explanation: we non-greedily find the target sentence, then capture two monetary numbers
    pattern = re.compile(
        r"rent expense under all operating leases[^$]*\$\s*([\d,.]+)\s*million[^$]*\$\s*([\d,.]+)\s*million",
        re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find rent expense values for 2012 and 2011 in the provided text.")

    # Convert captured strings to integers (millions of dollars)
    val_2012 = int(match.group(1).replace(",", ""))
    val_2011 = int(match.group(2).replace(",", ""))
    return val_2012, val_2011


def calculate_percentage_change(current, previous):
    """Return percentage change rounded to the nearest whole percent as an integer."""
    change = (current - previous) / previous * 100
    return round(change)


def main(output_path: str):
    rent_2012, rent_2011 = extract_rent_expenses(SCENARIO)
    pct_change = calculate_percentage_change(rent_2012, rent_2011)
    answer = f"{pct_change}%"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage change in rent expense from 2011 to 2012.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()
    main(args.output)