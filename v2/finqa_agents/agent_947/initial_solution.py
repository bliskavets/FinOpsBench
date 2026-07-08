import argparse, re, sys, json, math

def extract_segment_net_sales_2007(table_text: str) -> float:
    """Parse the markdown table and return the 2007 segment net sales as float (millions)."""
    # Find the line that starts with "|segment net sales"
    for line in table_text.splitlines():
        if line.lower().lstrip().startswith('|segment net sales'):
            parts = [p.strip() for p in line.strip().split('|') if p.strip()]
            # Expected order after the header splitter:
            # ["segment net sales", "$ 7008", "$ 8093", "$ 7729", ...]
            if len(parts) < 4:
                raise ValueError("Unexpected table structure for segment net sales row")
            value_str_2007 = parts[3]  # index 0 is name, 1->2009, 2->2008, 3->2007
            # remove $ and commas and spaces
            value_str_2007 = value_str_2007.replace('$', '').replace(',', '').strip()
            try:
                return float(value_str_2007)
            except ValueError:
                raise ValueError(f"Cannot parse numeric value from '{value_str_2007}'")
    raise ValueError("Segment net sales row not found in table")


def extract_segment_percentage_2007(scenario_text: str) -> float:
    """Extract the percentage of segment sales relative to consolidated sales for 2007."""
    # Regex searches for pattern like "21%" followed by something like "in 2007"
    # Use a reluctant qualifier to capture the first number before 'in 2007'
    # We will pick the last percentage before the words 'in 2007' inside the same sentence.
    pattern = re.compile(r"(\d{1,3})\s*%[^%]*?in\s+2007", re.IGNORECASE)
    matches = pattern.findall(scenario_text)
    if not matches:
        raise ValueError("Percentage for 2007 not found in scenario text")
    # There may be multiple matches; the relevant one for us is the last because earlier may refer to different metrics
    percentage_str = matches[-1]
    return float(percentage_str)


def compute_consolidated_net_sales(segment_sales: float, percentage: float) -> float:
    """Compute consolidated sales from segment sales and share percentage."""
    if percentage == 0:
        raise ValueError("Percentage cannot be zero")
    consolidated = segment_sales / (percentage / 100.0)
    return consolidated


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # ------- Scenario description (excerpt) -------
    scenario_text = (
        "enterprise mobility solutions segment the enterprise mobility solutions segment designs , manufactures , "
        "sells , installs and services analog and digital two-way radios , wireless lan and security products , voice "
        "and data communications products and systems for private networks , wireless broadband systems and end-to-end "
        "enterprise mobility solutions to a wide range of customers , including government and public safety agencies "
        "( which , together with all sales to distributors of two-way communication products , are referred to as the "
        "2018 2018government and public safety market 2019 2019 ) , as well as retail , energy and utilities , "
        "transportation , manufacturing , healthcare and other commercial customers ( which , collectively , are referred "
        "to as the 2018 2018commercial enterprise market 2019 2019 ) . in 2009 , the segment 2019s net sales represented "
        "32% ( 32 % ) of the company 2019s consolidated net sales , compared to 27% ( 27 % ) in 2008 and 21% ( 21 % ) "
        "in 2007 ."
    )

    # ------- Table text (markdown) -------
    table_text = (
        "|( dollars in millions )|years ended december 31 2009|years ended december 31 2008|years ended december 31 2007|years ended december 31 2009 20142008|2008 20142007|\n"
        "|-|-|-|-|-|-|\n"
        "|segment net sales|$ 7008|$ 8093|$ 7729|( 13 ) % (  % )|5% ( 5 % )|\n"
        "|operating earnings|1057|1496|1213|( 29 ) % (  % )|23% ( 23 % )|"
    )

    # Extract needed numbers
    segment_net_sales_2007 = extract_segment_net_sales_2007(table_text)
    percentage_2007 = extract_segment_percentage_2007(scenario_text)

    consolidated_sales_2007 = compute_consolidated_net_sales(segment_net_sales_2007, percentage_2007)

    # Round to 2 decimals to mirror the given answer format
    answer = round(consolidated_sales_2007, 2)

    # Write the answer to output file
    with open(args.output, 'w') as f_out:
        f_out.write(str(answer))


if __name__ == '__main__':
    main()