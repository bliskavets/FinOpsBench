import argparse, re, json, textwrap, sys, os

def extract_tax_benefit_values(scenario: str):
    """Parse the markdown-like table that sits inside the scenario text and
    return the list of numeric values that correspond to the **Tax Benefit** row.
    The values are expected to be integers (in millions)."""
    # A very small and robust parser: find the table section first.
    lines = scenario.splitlines()
    inside_table = False
    values_line = None
    for line in lines:
        if line.strip().startswith('|') and 'tax benefit' in line.lower():
            # Found the row that contains the tax benefit values
            values_line = line
            break
    if values_line is None:
        raise ValueError("Could not locate the 'tax benefit' row in the scenario text.")

    # Split the markdown row by the pipe char, strip whitespace and dollar signs / commas
    cells = [c.strip() for c in values_line.strip().split('|') if c.strip()]
    # The first cell should be the row label ("tax benefit"), the others are numeric values
    numeric_cells = cells[1:]  # skip the label
    numbers = []
    for cell in numeric_cells:
        # remove $ and commas and possible parentheses, then convert to float
        cleaned = re.sub(r'[\$,()]', '', cell)
        if cleaned:
            try:
                numbers.append(float(cleaned))
            except ValueError:
                # If conversion fails, raise an error so we notice
                raise ValueError(f"Failed to convert cell '{cell}' to a number.")
    if not numbers:
        raise ValueError("No numeric values extracted from 'tax benefit' row.")
    return numbers


def compute_average(values):
    return sum(values) / len(values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer string to.')
    args = parser.parse_args()

    # The provided scenario including the markdown table. We embed it verbatim so the logic
    # replicates how the information would exist in the document.
    scenario_text = textwrap.dedent("""
    14 .
    stock compensation plans the following table summarizes stock-based compensation expense recognized in continuing operations in the consolidated statements of income in compensation and benefits ( in millions ) : .

    ----
    Table:

    |years ended december 31|2009|2008|2007|
    |-|-|-|-|
    |rsus|$ 124|$ 132|$ 109|
    |performance plans|60|67|54|
    |stock options|21|24|22|
    |employee stock purchase plans|4|3|3|
    |total stock-based compensation expense|209|226|188|
    |tax benefit|68|82|64|
    |stock-based compensation expense net of tax|$ 141|$ 144|$ 124|
    ----

    during 2009 , the company converted its stock administration system to a new service provider .
    in connection with this conversion , a reconciliation of the methodologies and estimates utilized was performed , which resulted in a $ 12 million reduction of expense for the year ended december 31 , 2009 .
    stock awards stock awards , in the form of rsus , are granted to certain employees and consist of both performance-based and service-based rsus .
    service-based awards generally vest between three and ten years from the date of grant .
    the fair value of service-based awards is based upon the market price of the underlying common stock at the date of grant .
    with certain limited exceptions , any break in continuous employment will cause the forfeiture of all unvested awards .
    compensation expense associated with stock awards is recognized over the service period using the straight-line method .
    dividend equivalents are paid on certain service-based rsus , based on the initial grant amount .
    at december 31 , 2009 , 2008 and 2007 , the number of shares available for stock awards is included with options available for grant .
    performance-based rsus have been granted to certain employees .
    vesting of these awards is contingent upon meeting various individual , divisional or company-wide performance conditions , including revenue generation or growth in revenue , pretax income or earnings per share over a one- to five-year period .
    the performance conditions are not considered in the determination of the grant date fair value for these awards .
    the fair value of performance-based awards is based upon the market price of the underlying common stock at the date of grant .
    compensation expense is recognized over the performance period , and in certain cases an additional vesting period , based on management 2019s estimate of the number of units expected to vest .
    compensation expense is adjusted to reflect the actual number of shares paid out at the end of the programs .
    the payout of shares under these performance-based plans may range from 0-200% ( 0-200 % ) of the number of units granted , based on the plan .
    dividend equivalents are generally not paid on the performance-based rsus .
    during 2009 , the company granted approximately 2 million shares in connection with the completion of the 2006 leadership performance plan ( 2018 2018lpp 2019 2019 ) cycle .
    during 2009 , 2008 and 2007 , the company granted approximately 3.7 million , 4.2 million and 4.3 million restricted shares , respectively , in connection with the company 2019s incentive compensation plans. .
    """)

    # Extract the numeric tax benefit values
    values = extract_tax_benefit_values(scenario_text)

    # Compute the average (two decimal precision as in the expected answer)
    average_value = round(compute_average(values), 2)

    # Write result to the requested output file
    with open(args.output, 'w') as f:
        f.write(str(average_value))


if __name__ == '__main__':
    main()
