import argparse, re, json, sys, math

SCENARIO = r"""
17 .
leases we lease certain locomotives , freight cars , and other property .
the consolidated statements of financial position as of december 31 , 2016 , and 2015 included $ 1997 million , net of $ 1121 million of accumulated depreciation , and $ 2273 million , net of $ 1189 million of accumulated depreciation , respectively , for properties held under capital leases .
a charge to income resulting from the depreciation for assets held under capital leases is included within depreciation expense in our consolidated statements of income .
future minimum lease payments for operating and capital leases with initial or remaining non-cancelable lease terms in excess of one year as of december 31 , 2016 , were as follows : millions operating leases capital leases .

----
Table:

|millions|operatingleases|capitalleases|
|-|-|-|
|2017|$ 461|$ 221|
|2018|390|193|
|2019|348|179|
|2020|285|187|
|2021|245|158|
|later years|1314|417|
|total minimum lease payments|$ 3043|$ 1355|
|amount representing interest|n/a|-250 ( 250 )|
|present value of minimum lease payments|n/a|$ 1105|
----

approximately 96% ( 96 % ) of capital lease payments relate to locomotives .
rent expense for operating leases with terms exceeding one month was $ 535 million in 2016 , $ 590 million in 2015 , and $ 593 million in 2014 .
when cash rental payments are not made on a straight-line basis , we recognize variable rental expense on a straight-line basis over the lease term .
contingent rentals and sub-rentals are not significant .
18 .
commitments and contingencies asserted and unasserted claims 2013 various claims and lawsuits are pending against us and certain of our subsidiaries .
we cannot fully determine the effect of all asserted and unasserted claims on our consolidated results of operations , financial condition , or liquidity .
to the extent possible , we have recorded a liability where asserted and unasserted claims are considered probable and where such claims can be reasonably estimated .
we do not expect that any known lawsuits , claims , environmental costs , commitments , contingent liabilities , or guarantees will have a material adverse effect on our consolidated results of operations , financial condition , or liquidity after taking into account liabilities and insurance recoveries previously recorded for these matters .
personal injury 2013 the cost of personal injuries to employees and others related to our activities is charged to expense based on estimates of the ultimate cost and number of incidents each year .
we use an actuarial analysis to measure the expense and liability , including unasserted claims .
the federal employers 2019 liability act ( fela ) governs compensation for work-related accidents .
under fela , damages are assessed based on a finding of fault through litigation or out-of-court settlements .
we offer a comprehensive variety of services and rehabilitation programs for employees who are injured at work .
our personal injury liability is not discounted to present value due to the uncertainty surrounding the timing of future payments .
approximately 94% ( 94 % ) of the recorded liability is related to asserted claims and approximately 6% ( 6 % ) is related to unasserted claims at december 31 , 2016 .
because of the uncertainty surrounding the ultimate outcome of personal injury claims , it is reasonably possible that future costs to settle these claims may range from approximately $ 290 million to $ 317 million .
we record an accrual at the low end of the range as no amount of loss within the range is more probable than any other .
estimates can vary over time due to evolving trends in litigation. .
"""

def _extract_table(section:str):
    """Extract rows inside markdown table with pipes."""
    lines=[ln.strip() for ln in section.splitlines()]
    table_lines=[ln for ln in lines if ln.startswith('|') and ln.endswith('|')]
    # skip header and separator lines (2nd line with dashes)
    rows=[]
    for ln in table_lines:
        # split by '|' and strip
        parts=[p.strip() for p in ln.split('|')[1:-1]]
        rows.append(parts)
    # remove header row and separator (assumes first two rows header and '-')
    if len(rows)>=2 and all(set(r)=='-' for r in rows[1]):
        rows=rows[2:]
    elif len(rows)>=2 and rows[1][0].startswith('-'):
        rows=rows[2:]
    return rows

def _clean_value(val:str):
    val=val.lower().strip()
    if val in {'n/a','na',''}:
        return None
    # remove $, commas, parentheses (for negatives), whitespace
    neg=False
    if '(' in val and ')' in val:
        neg=True
    val=re.sub(r'[\$,()]','',val)
    val=val.replace(' ','')
    if val=='':
        return None
    try:
        num=float(val)
        if neg:
            num=-num
        return num
    except ValueError:
        return None


def compute_answer():
    # extract table rows
    rows=_extract_table(SCENARIO)
    op_2017=None
    op_total=None
    for r in rows:
        if len(r)<3:
            continue
        label=r[0].lower()
        op_val=_clean_value(r[1])
        if label=='2017':
            op_2017=op_val
        elif label.startswith('total'):
            op_total=op_val
    if op_2017 is None or op_total is None or op_total==0:
        raise ValueError('Could not locate needed values')
    percent=op_2017/op_total*100.0
    # round to nearest integer as appears in answer 15%
    percent_int=round(percent)
    return f"{percent_int}%"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='path to write answer')
    args=parser.parse_args()
    answer=compute_answer()
    with open(args.output,'w') as f:
        f.write(answer)

if __name__=='__main__':
    main()