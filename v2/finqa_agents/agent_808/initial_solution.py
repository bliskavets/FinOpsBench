import re, argparse, json, sys

def extract_number(pattern: str, text: str) -> float:
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError(f"Pattern not found: {pattern}")
    # remove commas within numbers if any
    num_str = match.group(1).replace(',', '')
    return float(num_str)


def compute_percentage_gain(scenario: str) -> str:
    # Extract sale price (proceeds) and gain amount
    # 1. Extract sale price
    sale_pattern = r"sale of the starter brand business[\s\S]*?\$\s*([0-9]+\.?[0-9]*)"
    sale_price = extract_number(sale_pattern, scenario)

    # 2. Extract gain amount
    gain_pattern = r"gain of \$\s*([0-9]+\.?[0-9]*)"
    gain_amount = extract_number(gain_pattern, scenario)

    # Compute original cost basis and percentage gain
    cost_basis = sale_price - gain_amount
    if cost_basis == 0:
        raise ZeroDivisionError("Cost basis computed as zero, cannot compute percentage gain.")
    pct_gain = (gain_amount / cost_basis) * 100

    # Round to nearest whole percent as per expected answer format
    pct_rounded = round(pct_gain)
    return f"{pct_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # Scenario text provided (without the data table) – included here to allow deterministic computation.
    scenario_text = (
        "nike , inc . notes to consolidated financial statements 2014 ( continued ) such agreements in place .\n"
        "however , based on the company 2019s historical experience and the estimated probability of future loss , the company has determined that the fair value of such indemnifications is not material to the company 2019s financial position or results of operations .\n"
        "in the ordinary course of its business , the company is involved in various legal proceedings involving contractual and employment relationships , product liability claims , trademark rights , and a variety of other matters .\n"
        "the company does not believe there are any pending legal proceedings that will have a material impact on the company 2019s financial position or results of operations .\n"
        "note 16 2014 restructuring charges during the fourth quarter of fiscal 2009 , the company took necessary steps to streamline its management structure , enhance consumer focus , drive innovation more quickly to market and establish a more scalable , long-term cost structure .\n"
        "as a result , the company reduced its global workforce by approximately 5% ( 5 % ) and incurred pre-tax restructuring charges of $ 195 million , primarily consisting of severance costs related to the workforce reduction .\n"
        "as nearly all of the restructuring activities were completed in the fourth quarter of fiscal 2009 , the company does not expect to recognize additional costs in future periods relating to these actions .\n"
        "the restructuring charge is reflected in the corporate expense line in the segment presentation of pre-tax income in note 19 2014 operating segments and related information .\n"
        "the activity in the restructuring accrual for the year ended may 31 , 2009 is as follows ( in millions ) : .\n"
        "the accrual balance as of may 31 , 2009 will be relieved throughout fiscal year 2010 and early 2011 , as severance payments are completed .\n"
        "the restructuring accrual is included in accrued liabilities in the consolidated balance sheet .\n"
        "as part of its restructuring activities , the company reorganized its nike brand operations geographic structure .\n"
        "in fiscal 2009 , 2008 and 2007 , nike brand operations were organized into the following four geographic regions : u.s. , europe , middle east and africa ( collectively , 201cemea 201d ) , asia pacific , and americas .\n"
        "in the fourth quarter of 2009 , the company initiated a reorganization of the nike brand business into a new operating model .\n"
        "as a result of this reorganization , beginning in the first quarter of fiscal 2010 , the nike brand operations will consist of the following six geographies : north america , western europe , central/eastern europe , greater china , japan , and emerging markets .\n"
        "note 17 2014 divestitures on december 17 , 2007 , the company completed the sale of the starter brand business to iconix brand group , inc . for $ 60.0 million in cash . this transaction resulted in a gain of $ 28.6 million during the year ended may 31 , 2008. ."
    )

    answer = compute_percentage_gain(scenario_text)

    # Write answer to output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()