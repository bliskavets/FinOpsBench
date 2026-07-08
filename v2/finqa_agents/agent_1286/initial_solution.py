import argparse, re, textwrap, sys, json

scenario_description = textwrap.dedent("""
wood products sales in the united states in 2005 of $ 1.6 billion were up 3% ( 3 % ) from $ 1.5 billion in 2004 and 18% ( 18 % ) from $ 1.3 billion in 2003 .
average price realiza- tions for lumber were up 6% ( 6 % ) and 21% ( 21 % ) in 2005 compared with 2004 and 2003 , respectively .
lumber sales volumes in 2005 were up 5% ( 5 % ) versus 2004 and 10% ( 10 % ) versus 2003 .
average sales prices for plywood were down 4% ( 4 % ) from 2004 , but were 15% ( 15 % ) higher than in 2003 .
plywood sales volumes in 2005 were slightly higher than 2004 and 2003 .
operating profits in 2005 were 18% ( 18 % ) lower than 2004 , but nearly three times higher than 2003 .
lower average plywood prices and higher raw material costs more than offset the effects of higher average lumber prices , volume increases and a positive sales mix .
in 2005 , log costs were up 9% ( 9 % ) versus 2004 , negatively im- pacting both plywood and lumber profits .
lumber and plywood operating costs also reflected substantially higher glue and natural gas costs versus both 2004 and looking forward to the first quarter of 2006 , a con- tinued strong housing market , combined with low prod- uct inventory in the distribution chain , should translate into continued strong lumber and plywood demand .
however , a possible softening of housing starts and higher interest rates later in the year could put down- ward pressure on pricing in the second half of 2006 .
specialty businesses and other the specialty businesses and other segment in- cludes the operating results of arizona chemical , euro- pean distribution and , prior to its closure in 2003 , our natchez , mississippi chemical cellulose pulp mill .
also included are certain divested businesses whose results are included in this segment for periods prior to their sale or closure .
this segment 2019s 2005 net sales declined 18% ( 18 % ) and 26% ( 26 % ) from 2004 and 2003 , respectively .
operating profits in 2005 were down substantially from both 2004 and 2003 .
the decline in sales principally reflects declining contributions from businesses sold or closed .
operating profits were also affected by higher energy and raw material costs in our chemical business .
specialty businesses and other in millions 2005 2004 2003 .

----
Table:

|in millions|2005|2004|2003|
|-|-|-|-|
|sales|$ 915|$ 1120|$ 1235|
|operating profit|$ 4|$ 38|$ 23|
----

chemicals sales were $ 692 million in 2005 , com- pared with $ 672 million in 2004 and $ 625 million in 2003 .
although demand was strong for most arizona chemical product lines , operating profits in 2005 were 84% ( 84 % ) and 83% ( 83 % ) lower than in 2004 and 2003 , re- spectively , due to higher energy costs in the u.s. , and higher prices and reduced availability for crude tall oil ( cto ) .
in the united states , energy costs increased 41% ( 41 % ) compared to 2004 due to higher natural gas prices and supply interruption costs .
cto prices increased 26% ( 26 % ) compared to 2004 , as certain energy users turned to cto as a substitute fuel for high-cost alternative energy sources such as natural gas and fuel oil .
european cto receipts decreased 30% ( 30 % ) compared to 2004 due to lower yields following the finnish paper industry strike and a swedish storm that limited cto throughput and corre- sponding sales volumes .
other businesses in this operating segment include operations that have been sold , closed , or are held for sale , principally the european distribution business , the oil and gas and mineral royalty business , decorative products , retail packaging , and the natchez chemical cellulose pulp mill .
sales for these businesses were ap- proximately $ 223 million in 2005 ( mainly european distribution and decorative products ) compared with $ 448 million in 2004 ( mainly european distribution and decorative products ) , and $ 610 million in 2003 .
""")


def extract_chemicals_sales_2004(text: str) -> float:
    """Extract chemicals sales figure for 2004 from the narrative."""
    # look for pattern like "$ 672 million in 2004"
    pattern = re.compile(r"\$\s*([\d,]+)\s+million\s+in\s+2004", re.IGNORECASE)
    matches = pattern.findall(text)
    # There will be multiple dollar amounts that end with 'in 2004'; we need the one
    # that is in the sentence about chemicals sales. We'll find the sentence containing the word 'chemicals'.
    for m in pattern.finditer(text):
        # check context window around match for the word 'chemicals'
        start = max(0, m.start() - 60)
        end = m.end() + 60
        context = text[start:end].lower()
        if 'chemicals sales' in context or 'chemical sales' in context or 'chemicals sales' in context:
            value = float(m.group(1).replace(',', ''))
            return value
    # fallback: first match
    if matches:
        return float(matches[0].replace(',', ''))
    raise ValueError("Could not find chemicals sales for 2004")


def extract_specialty_sales_2004(table_text: str) -> float:
    """Parse the markdown table to get 2004 sales for specialty businesses."""
    # Find the row starting with |sales|
    for line in table_text.splitlines():
        if line.strip().lower().startswith('|sales'):
            # split by '|' and remove empty parts
            parts = [p.strip() for p in line.split('|') if p.strip()]
            # parts: ['sales', '$ 915', '$ 1120', '$ 1235']
            if len(parts) >= 3:
                value_str = parts[2]  # index 0 sales, 1 2005, 2 2004
                # remove $ and commas and spaces
                value_str = value_str.replace('$', '').replace(',', '').strip()
                return float(value_str)
    raise ValueError("Could not find sales row in table")


def compute_percentage(part: float, total: float) -> str:
    percentage = round(part / total * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Extract chemicals sales 2004
    chemicals_sales_2004 = extract_chemicals_sales_2004(scenario_description)

    # Extract specialty businesses sales 2004 using the markdown table between the lines 'Table:' and '----' following it
    # isolate table block
    table_pattern = re.compile(r"Table:\n\n(.*?)\n----", re.DOTALL)
    table_match = table_pattern.search(scenario_description)
    if not table_match:
        raise ValueError("Markdown table not found in scenario description")
    table_text = table_match.group(1)
    specialty_sales_2004 = extract_specialty_sales_2004(table_text)

    answer = compute_percentage(chemicals_sales_2004, specialty_sales_2004)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()