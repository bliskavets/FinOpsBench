import argparse
import re

# Full scenario text (including the markdown-like table).  
# In a real setting this could be read from a file.  
SCENARIO_TEXT = r"""
r&d expense increased 36% ( 36 % ) during 2011 compared to 2010 , it declined slightly as a percentage of net sales , due to the 66% ( 66 % ) year-over-year growth in the company 2019s net sales during 2011 .
r&d expense increased 34% ( 34 % ) or $ 449 million to $ 1.8 billion in 2010 compared to 2009 .
this increase was due primarily to an increase in headcount and related expenses in the current year to support expanded r&d activities .
also contributing to this increase in r&d expense in 2010 was the capitalization in 2009 of software development costs of $ 71 million related to mac os x snow leopard .
although total r&d expense increased 34% ( 34 % ) during 2010 , it declined as a percentage of net sales given the 52% ( 52 % ) year-over-year increase in net sales in the company continues to believe that focused investments in r&d are critical to its future growth and competitive position in the marketplace and are directly related to timely development of new and enhanced products that are central to the company 2019s core business strategy .
as such , the company expects to make further investments in r&d to remain competitive .
selling , general and administrative expense ( 201csg&a 201d ) sg&a expense increased $ 2.1 billion or 38% ( 38 % ) to $ 7.6 billion during 2011 compared to 2010 .
this increase was due primarily to the company 2019s continued expansion of its retail segment , increased headcount and related costs , higher spending on professional services and marketing and advertising programs , and increased variable costs associated with the overall growth of the company 2019s net sales .
sg&a expense increased $ 1.4 billion or 33% ( 33 % ) to $ 5.5 billion in 2010 compared to 2009 .
this increase was due primarily to the company 2019s continued expansion of its retail segment , higher spending on marketing and advertising programs , increased share-based compensation expenses and variable costs associated with the overall growth of the company 2019s net sales .
other income and expense other income and expense for the three years ended september 24 , 2011 , are as follows ( in millions ) : .

----
Table:

||2011|2010|2009|
|-|-|-|-|
|interest and dividend income|$ 519|$ 311|$ 407|
|other expense net|-104 ( 104 )|-156 ( 156 )|-81 ( 81 )|
|total other income and expense|$ 415|$ 155|$ 326|
----

(total other income and expense continues)
"""

def extract_table_segment(text: str) -> str:
    """Return the raw lines that correspond to the markdown table."""
    inside = False
    lines = []
    for line in text.splitlines():
        if line.strip().startswith("||2011"):
            inside = True
            lines.append(line)
            continue
        if inside:
            # The table ends at a line beginning with '----' or a blank line
            if line.strip().startswith("----") or not line.strip():
                break
            lines.append(line)
    return "\n".join(lines)


def parse_markdown_table(md_table: str):
    """Parse the tiny markdown table and return a dict: {row_header: {year: value_float}}"""
    rows = [l.strip() for l in md_table.splitlines() if l.strip() and not l.startswith("|-")]
    header_line = rows[0]
    headers = [h.strip() for h in header_line.split("|") if h.strip()]
    year_headers = headers[1:]  # ['2011', '2010', '2009']

    data = {}
    for row in rows[1:]:
        cells = [c.strip() for c in row.split("|") if c.strip()]
        row_header = cells[0].lower()
        values = {}
        for year, cell in zip(year_headers, cells[1:]):
            # Remove dollar signs, commas, parenthetical notes and percent signs, keep leading minus if present
            cleaned = re.sub(r"[^0-9\-]", "", cell)
            if cleaned == "":
                continue
            values[year] = float(cleaned)
        data[row_header] = values
    return data


def compute_percentage(data):
    """Compute the required percentage for 2010."""
    interest_2010 = data["interest and dividend income"]["2010"]
    total_other_income_2010 = data["total other income and expense"]["2010"]
    if total_other_income_2010 == 0:
        raise ValueError("Total other income for 2010 is zero; cannot compute percentage.")
    percent = round(interest_2010 / total_other_income_2010 * 100)
    return int(percent)


def main(output_path: str):
    table_segment = extract_table_segment(SCENARIO_TEXT)
    parsed_data = parse_markdown_table(table_segment)
    answer = compute_percentage(parsed_data)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for interest percentage question.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
