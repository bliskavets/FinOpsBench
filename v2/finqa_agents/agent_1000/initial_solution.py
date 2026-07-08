import argparse, re, statistics, json, sys, pathlib, math

SCENARIO_DESCRIPTION = """
federal realty investment trust schedule iii summary of real estate and accumulated depreciation 2014continued three years ended december 31 , 2006 reconciliation of accumulated depreciation and amortization ( in thousands ) .

----
Table:

|balance december 31 2003|$ 514177|
|-|-|
|additions during period 2014depreciation and amortization expense|82551|
|deductions during period 2014disposition and retirements of property|-1390 ( 1390 )|
|balance december 31 2004|595338|
|additions during period 2014depreciation and amortization expense|83656|
|deductions during period 2014disposition and retirements of property|-15244 ( 15244 )|
|balance december 31 2005|663750|
|additions during period 2014depreciation and amortization expense|89564|
|deductions during period 2014disposition and retirements of property|-12807 ( 12807 )|
|balance december 31 2006|$ 740507|
----
."""

QUESTION = "what is the average of the deductions during the period of 2003-2006?"


def extract_deduction_numbers(table_text: str):
    """Extract numeric deduction amounts from the raw table text.

    We look for table rows that contain the phrase 'deductions during period'.
    Those rows look like:
    |deductions during period 2014disposition and retirements of property|-1390 ( 1390 )|

    The amount is given twice – once with a leading minus sign and once in
    parenthesis.  We only need the absolute value once.
    """
    deductions = []
    # Split by table row separator (the pipe at the beginning). We'll just split lines
    for line in table_text.splitlines():
        if 'deductions during period' in line.lower():
            # Extract every number (possibly with commas) from the line
            numbers = re.findall(r"[-]?[\d,]+", line)
            if not numbers:
                continue
            # the first captured number might include a leading minus sign
            number_str = numbers[0]
            # remove commas and minus sign, convert to int
            number_clean = number_str.replace(',', '').lstrip('-')
            try:
                value = int(number_clean)
            except ValueError:
                continue
            deductions.append(value)
    return deductions


def compute_average(values):
    if not values:
        raise ValueError("No deduction values found to compute the average")
    avg = sum(values) / len(values)
    # Round to two decimal places the same way financial reports typically do
    return round(avg, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path of the file to write the answer to')
    args = parser.parse_args()

    # The table portion is after the first 'Table:' occurrence.
    if 'Table:' in SCENARIO_DESCRIPTION:
        table_text = SCENARIO_DESCRIPTION.split('Table:')[1]
    else:
        table_text = SCENARIO_DESCRIPTION  # fallback – treat the whole thing as table text

    deduction_values = extract_deduction_numbers(table_text)
    average_value = compute_average(deduction_values)

    # Convert to the format of the expected answer – 9813.66 (two decimal places)
    answer = f"{average_value:.2f}"

    # Write the answer to the provided output path
    output_path = pathlib.Path(args.output)
    output_path.write_text(answer)


if __name__ == '__main__':
    main()
