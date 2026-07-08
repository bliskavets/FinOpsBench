import argparse
import re

TABLE = """|period|rent obligations|sublease rental income|net rent|
|-|-|-|-|
|2008|$ 323.9|$ -40.9 ( 40.9 )|$ 283.0|
|2009|300.9|-37.5 ( 37.5 )|263.4|
|2010|267.7|-31.0 ( 31.0 )|236.7|
|2011|233.7|-25.7 ( 25.7 )|208.0|
|2012|197.9|-20.2 ( 20.2 )|177.7|
|2013 and thereafter|871.0|-33.1 ( 33.1 )|837.9|
|total|$ 2195.1|$ -188.4 ( 188.4 )|$ 2006.7|"""


def extract_number(cell: str) -> float:
    """Clean a table cell value and convert it to float."""
    # Remove dollar signs, commas, parenthesis content, and extra characters
    # Keep minus sign if it exists (though we will take absolute value later)
    cleaned = re.sub(r"[$,]|\(.+?\)", "", cell)  # remove $ , and parentheses contents
    cleaned = cleaned.strip()
    if cleaned == "":
        return 0.0
    try:
        return float(cleaned)
    except ValueError:
        # If something unexpected happens, return 0.0
        return 0.0


def compute_portion(table_text: str) -> str:
    lines = [line for line in table_text.split('\n') if line.startswith('|') and not line.startswith('|-|')]
    total_line = None
    for line in lines:
        # Split by '|' and strip
        cells = [c.strip() for c in line.split('|')[1:-1]]  # first and last are empty due to leading/trailing |
        if len(cells) >= 4 and cells[0].lower() == 'total':
            total_line = cells
            break
    if not total_line:
        raise ValueError("Total row not found in table.")

    rent_obligations_cell = total_line[1]
    sublease_income_cell = total_line[2]

    rent_obligations = extract_number(rent_obligations_cell)
    sublease_income = abs(extract_number(sublease_income_cell))  # take absolute value because it's shown negative

    if rent_obligations == 0:
        raise ValueError("Rent obligations total is zero, cannot compute portion.")

    portion = (sublease_income / rent_obligations) * 100
    # Round to one decimal as per sample answer format
    portion_rounded = round(portion, 1)
    return f"{portion_rounded}%"


def main():
    parser = argparse.ArgumentParser(description="Compute portion of rent obligations paid off through sublease income.")
    parser.add_argument('--output', required=True, help='Path to output file to write the answer')
    args = parser.parse_args()

    answer = compute_portion(TABLE)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()