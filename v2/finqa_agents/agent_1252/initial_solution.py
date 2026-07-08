import argparse
import re

scenario="""
during 2005 , we amended our $ 1.0 billion unsecured revolving credit facility to extend its maturity date from march 27 , 2008 to march 27 , 2010 , and reduce the effective interest rate to libor plus 1.0% ( 1.0 % ) and the commitment fee to 0.2% ( 0.2 % ) of the undrawn portion of the facility at december 31 , 2005 .
in addition , in 2005 , we entered into two $ 100.0 million unsecured term loans , due 2010 , at an effective interest rate of libor plus 0.8% ( 0.8 % ) at december 31 , 2005 .
during 2004 , we entered into an eight-year , $ 225.0 million unse- cured term loan , at libor plus 1.75% ( 1.75 % ) , which was amended in 2005 to reduce the effective interest rate to libor plus 1.0% ( 1.0 % ) at december 31 , 2005 .
... (omitted for brevity) ...
Following is a schedule of annual maturities on long-term debt as of december 31 , 2005 for each of the next five years ( in thousands ) : .

|2006|$ 600883|
|-|-|
|2007|329493|
|2008|245257|
|2009 ( 1 )|361449|
|2010|687376|
"""

def extract_table(s):
    """Extract year and amount from the markdown like table in the scenario."""
    lines=s.splitlines()
    table_started=False
    data={}
    for line in lines:
        line=line.strip()
        if line.startswith('|') and line.endswith('|'):
            # detect separator row like |-|-|
            parts=[p.strip() for p in line.strip('|').split('|')]
            if len(parts)==2 and all(p.replace('-','')=='' for p in parts):
                continue  # separator row
            if len(parts)==2:
                year_raw, amount_raw = parts
                # only interested in numeric years
                year_match=re.match(r'^(\d{4})', year_raw)
                if not year_match:
                    continue
                year=int(year_match.group(1))
                amount_raw=amount_raw.replace('$','').replace(',','').strip()
                try:
                    amount=int(amount_raw)
                except ValueError:
                    continue
                data[year]=amount
    return data

def compute_percentage(data, year_target, year_base):
    if year_target not in data or year_base not in data:
        raise ValueError("Years not in data table")
    ratio=data[year_target]/data[year_base]
    percentage=round(ratio*100)
    return f"{percentage}%"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args=parser.parse_args()

    table_data=extract_table(scenario)
    answer=compute_percentage(table_data, 2010, 2006)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__=='__main__':
    main()