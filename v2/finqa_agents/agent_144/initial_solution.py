import argparse
import re

scenario_description = """
nonoperating income ( expense ) .
blackrock also uses operating margin , as adjusted , to monitor corporate performance and efficiency and as a benchmark to compare its performance with other companies .
management uses both gaap and non-gaap financial measures in evaluating blackrock 2019s financial performance .
the non-gaap measure by itself may pose limitations because it does not include all of blackrock 2019s revenues and expenses .
operating income used for measuring operating margin , as adjusted , is equal to operating income , as adjusted , excluding the impact of closed-end fund launch costs and related commissions .
management believes the exclusion of such costs and related commissions is useful because these costs can fluctuate considerably and revenues associated with the expenditure of these costs will not fully impact blackrock 2019s results until future periods .
revenue used for operating margin , as adjusted , excludes distribution and servicing costs paid to related parties and other third parties .
management believes the exclusion of such costs is useful because it creates consistency in the treatment for certain contracts for similar services , which due to the terms of the contracts , are accounted for under gaap on a net basis within investment advisory , administration fees and securities lending revenue .
amortization of deferred sales commissions is excluded from revenue used for operating margin measurement , as adjusted , because such costs , over time , substantially offset distribution fee revenue the company earns .
for each of these items , blackrock excludes from revenue used for operating margin , as adjusted , the costs related to each of these items as a proxy for such offsetting revenues .
( b ) nonoperating income ( expense ) , less net income ( loss ) attributable to noncontrolling interests , as adjusted , is presented below .
the compensation expense offset is recorded in operating income .
this compensation expense has been included in nonoperating income ( expense ) , less net income ( loss ) attributable to nci , as adjusted , to offset returns on investments set aside for these plans , which are reported in nonoperating income ( expense ) , gaap basis .
management believes nonoperating income ( expense ) , less net income ( loss ) attributable to nci , as adjusted , provides comparability of information among reporting periods and is an effective measure for reviewing blackrock 2019s nonoperating contribution to results .
as compensation expense associated with ( appreciation ) depreciation on investments related to certain deferred compensation plans , which is included in operating income , substantially offsets the gain ( loss ) on the investments set aside for these plans , management believes nonoperating income ( expense ) , less net income ( loss ) attributable to nci , as adjusted , provides a useful measure , for both management and investors , of blackrock 2019s nonoperating results that impact book value .
during 2013 , the noncash , nonoperating pre-tax gain of $ 80 million related to the contributed pennymac investment has been excluded from nonoperating income ( expense ) , less net income ( loss ) attributable to nci , as adjusted due to its nonrecurring nature and because the more than offsetting associated charitable contribution expense of $ 124 million is reported in operating income .
( in millions ) 2013 2012 2011 nonoperating income ( expense ) , gaap basis $ 116 $ ( 54 ) $ ( 114 ) less : net income ( loss ) attributable to nci 19 ( 18 ) 2 .

----
Table:

|( in millions )|2013|2012|2011|
|-|-|-|-|
|nonoperating income ( expense ) gaap basis|$ 116|$ -54 ( 54 )|$ -114 ( 114 )|
|less : net income ( loss ) attributable to nci|19|-18 ( 18 )|2|
|nonoperating income ( expense )|97|-36 ( 36 )|-116 ( 116 )|
|gain related to charitable contribution|-80 ( 80 )|2014|2014|
|compensation expense related to ( appreciation ) depreciation on deferred compensation plans|-10 ( 10 )|-6 ( 6 )|3|
|nonoperating income ( expense ) less net income ( loss ) attributable to nci as adjusted|$ 7|$ -42 ( 42 )|$ -113 ( 113 )|
----

gain related to charitable contribution ( 80 ) 2014 2014 compensation expense related to ( appreciation ) depreciation on deferred compensation plans ( 10 ) ( 6 ) 3 nonoperating income ( expense ) , less net income ( loss ) attributable to nci , as adjusted $ 7 $ ( 42 ) $ ( 113 ) ( c ) net income attributable to blackrock , as adjusted : management believes net income attributable to blackrock , inc. , as adjusted , and diluted earnings per common share , as adjusted , are useful measures of blackrock 2019s profitability and financial performance .
net income attributable to blackrock , inc. , as adjusted , equals net income attributable to blackrock , inc. , gaap basis , adjusted for significant nonrecurring items , charges that ultimately will not impact blackrock 2019s book value or certain tax items that do not impact cash flow .
see note ( a ) operating income , as adjusted , and operating margin , as adjusted , for information on the pnc ltip funding obligation , merrill lynch compensation contribution , charitable contribution , u.k .
lease exit costs , contribution to stifs and restructuring charges .
the 2013 results included a tax benefit of approximately $ 48 million recognized in connection with the charitable contribution .
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def extract_tax_benefit(text: str) -> float:
    """Extract the 2013 tax benefit in *millions* of USD from the narrative."""
    match = re.search(r"tax benefit of approximately \$\s*([0-9]+(?:\.[0-9]+)?)\s+million", text, re.IGNORECASE)
    if not match:
        raise ValueError("Tax benefit value for 2013 not found in the scenario description.")
    return float(match.group(1))


def extract_gaap_nonop_income_2013(text: str) -> float:
    """Extract 2013 non-operating income (expense) – GAAP basis – from either the prose or the table.

    Returns the absolute *numeric* amount (can be negative).
    """
    # 1️⃣  Try to grab it from the sentence-style line that contains "$ 116"
    prose_match = re.search(
        r"nonoperating income\s*\(\s*expense\s*\)\s*,?\s*gaap basis\s*\$\s*([\-()0-9\s]+)",
        text, re.IGNORECASE)
    if prose_match:
        raw = prose_match.group(1)
    else:
        # 2️⃣  Fallback – try to locate it inside the markdown table row
        table_row_match = re.search(
            r"\|\s*nonoperating income \( expense \) gaap basis\s*\|([^|]+)\|",
            text, re.IGNORECASE)
        if not table_row_match:
            raise ValueError("Could not locate GAAP non-operating income value for 2013.")
        raw = table_row_match.group(1)

    # Clean the captured value (remove $ , spaces and parentheses indicating negatives)
    cleaned = raw.replace("$", "").replace(" ", "")
    if cleaned.startswith("(") and cleaned.endswith(")"):
        number = -float(cleaned.strip("()"))
    else:
        # The value might still include an explicit minus sign
        number = float(cleaned)
    return number


def compute_percentage(tax_benefit: float, nonop_income_gaap: float) -> str:
    if nonop_income_gaap == 0:
        raise ZeroDivisionError("GAAP non-operating income is zero; cannot compute percentage.")
    percent = (tax_benefit / nonop_income_gaap) * 100
    return f"{percent:.1f}%"


# ---------------------------------------------------------------------------
# Main routine (executed when used as a script)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2013 tax-benefit percentage of GAAP non-operating income.")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    tax_benet = extract_tax_benefit(scenario_description)
    nonop_gaap = extract_gaap_nonop_income_2013(scenario_description)
    answer = compute_percentage(tax_benet, nonop_gaap)

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
