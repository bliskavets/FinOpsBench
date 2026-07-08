import argparse, re, json, sys

def extract_helium_amount(text: str) -> float:
    """Extracts the first numeric amount that corresponds to helium purchases."""
    # Regex targets phrases like "approximately $ 4000 of our unconditional purchase obligations relate to helium purchases"
    pattern = re.compile(r"approximately\s*\$?\s*([\d,]+(?:\.\d+)?)\s*[^\n]*?helium purchases", re.IGNORECASE)
    m = pattern.search(text)
    if not m:
        raise ValueError("Helium amount not found in text")
    num_str = m.group(1).replace(",", "")
    return float(num_str)


def extract_total_obligations(table: str) -> float:
    """Extracts the total amount from the markdown-like table."""
    # Split rows by newline, find row that starts with 'total'
    for line in table.splitlines():
        cells = [c.strip() for c in line.split('|') if c.strip()]
        if not cells:
            continue
        if cells[0].lower() == 'total':
            # Expect something like ['$ 5331'] or '5331'
            amount_cell = cells[1]
            # Remove any leading $ and commas and spaces
            num_str = amount_cell.replace('$', '').replace(',', '').strip()
            return float(num_str)
    raise ValueError("Total obligations not found in table")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Embed the relevant scenario snippet and table exactly as provided
    scenario_text = (
        "we , in the normal course of business operations , have issued product warranties related to equipment sales .\n"
        "also , contracts often contain standard terms and conditions which typically include a warranty and indemnification to the buyer that the goods and services purchased do not infringe on third-party intellectual property rights .\n"
        "the provision for estimated future costs relating to warranties is not material to the consolidated financial statements .\n"
        "we do not expect that any sum we may have to pay in connection with guarantees and warranties will have a material adverse effect on our consolidated financial condition , liquidity , or results of operations .\n"
        "unconditional purchase obligations we are obligated to make future payments under unconditional purchase obligations as summarized below: .\n\n"
        "approximately $ 4000 of our unconditional purchase obligations relate to helium purchases , which include crude feedstock supply to multiple helium refining plants in north america as well as refined helium purchases from sources around the world .\n"
    )

    table_text = (
        "|2017|$ 942|\n"
        "|-|-|\n"
        "|2018|525|\n"
        "|2019|307|\n"
        "|2020|298|\n"
        "|2021|276|\n"
        "|thereafter|2983|\n"
        "|total|$ 5331|"
    )

    helium_amt = extract_helium_amount(scenario_text)
    total_amt = extract_total_obligations(table_text)

    percentage = helium_amt / total_amt * 100
    # Round to 2 decimals like "75.03%"
    answer = f"{percentage:.2f}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()