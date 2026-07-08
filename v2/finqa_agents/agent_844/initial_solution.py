import argparse
import re


def extract_hub_percentages(text: str):
    """Extract the yearly percentages for 'trading through telecommunication hubs'.

    The table row looks like::
        |trading through telecommunication hubs|8|7|8|
    or may contain percent signs/whitespaces.
    """
    # Find the line that contains the required row (case-insensitive search)
    row_pattern = re.compile(r"trading\s+through\s+telecommunication\s+hubs", re.IGNORECASE)
    target_line = None
    for line in text.splitlines():
        if row_pattern.search(line):
            target_line = line
            break
    if target_line is None:
        raise ValueError("Could not locate the 'trading through telecommunication hubs' row in the scenario text.")

    # Split the row by the pipe symbol used to delimit cells
    # Example segment: '|trading through telecommunication hubs|8|7|8|'
    cells = [c.strip() for c in target_line.split('|') if c.strip()]
    # The first cell is the label, the rest are the yearly values (strings like '8' or '8%')
    value_cells = cells[1:]  # skip the label

    # Extract numeric part from each value cell
    values = []
    for cell in value_cells:
        m = re.search(r"([0-9]+(?:\.[0-9]+)?)", cell)
        if m:
            values.append(float(m.group(1)))
    if not values:
        raise ValueError("Failed to extract any numeric values from the row.")
    return values


def compute_average(values):
    return round(sum(values) / len(values), 1)


def main():
    parser = argparse.ArgumentParser(description="Compute the average percent of trading through telecommunication hubs for 2008-2010.")
    parser.add_argument('--output', required=True, help='File path to write the answer to.')
    args = parser.parse_args()

    # Scenario description including the table (as provided in the task statement)
    scenario_text = """
kendal vroman , 39 mr .
vroman has served as our managing director , commodity products , otc services & information products since february 2010 .
mr .
vroman previously served as managing director and chief corporate development officer from 2008 to 2010 .
mr .
vroman joined us in 2001 and since then has held positions of increasing responsibility , including most recently as managing director , corporate development and managing director , information and technology services .
scot e .
warren , 47 mr .
warren has served as our managing director , equity index products and index services since february 2010 .
mr .
warren previously served as our managing director , equity products since joining us in 2007 .
prior to that , mr .
warren worked for goldman sachs as its president , manager trading and business analysis team .
prior to goldman sachs , mr .
warren managed equity and option execution and clearing businesses for abn amro in chicago and was a senior consultant for arthur andersen & co .
for financial services firms .
financial information about geographic areas due to the nature of its business , cme group does not track revenues based upon geographic location .
we do , however , track trading volume generated outside of traditional u.s .
trading hours and through our international telecommunication hubs .
our customers can directly access our exchanges throughout the world .
the following table shows the percentage of our total trading volume on our globex electronic trading platform generated during non-u.s .
hours and through our international hubs. .

||2010|2009|2008|
|-|-|-|-|
|trading during non-u.s . hours|13% ( 13 % )|9% ( 9 % )|11% ( 11 % )|
|trading through telecommunication hubs|8|7|8|

available information our web site is www.cmegroup.com .
information made available on our web site does not constitute part of this document .
we make available on our web site our annual reports on form 10-k , quarterly reports on form 10-q , current reports on form 8-k and amendments to those reports as soon as reasonably practicable after we electronically file or furnish such materials to the sec .
our corporate governance materials , including our corporate governance principles , director conflict of interest policy , board of directors code of ethics , categorical independence standards , employee code of conduct and the charters for all the standing committees of our board , may also be found on our web site .
copies of these materials are also available to shareholders free of charge upon written request to shareholder relations and member services , attention ms .
beth hausoul , cme group inc. , 20 south wacker drive , chicago , illinois 60606. .
"""

    values = extract_hub_percentages(scenario_text)
    avg = compute_average(values)
    answer = f"{avg}"

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
