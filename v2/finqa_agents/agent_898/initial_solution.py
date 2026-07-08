import argparse, re, json, math

def extract_values(text: str):
    """Extract 2017 gfs and total consolidated revenues from the markdown table embedded in the scenario text."""
    gfs_value = None
    total_value = None
    # Regular expressions to capture table rows
    pattern = re.compile(r"\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|")
    for line in text.splitlines():
        line = line.strip()
        m = pattern.match(line)
        if not m:
            continue
        row_name = m.group(1).strip().lower()
        val_2017 = m.group(2).strip()
        # Clean the numerical value: remove $, commas, spaces
        val_2017_clean = re.sub(r"[^0-9.]", "", val_2017)
        if not val_2017_clean:
            continue
        val_2017_num = float(val_2017_clean)
        if row_name == 'gfs':
            gfs_value = val_2017_num
        elif row_name.startswith('total consolidated revenues'):
            total_value = val_2017_num
    if gfs_value is None or total_value is None:
        raise ValueError("Could not find needed values in the scenario text")
    return gfs_value, total_value


def compute_percentage(part: float, whole: float) -> str:
    percentage = (part / whole) * 100.0
    # Round to nearest integer to match the expected answer format
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Scenario text with embedded table. In a realistic set-up this would come from a file or an API.
    scenario_text = """
2022 expand client relationships - the overall market we serve continues to gravitate beyond single-application purchases to multi-solution partnerships .
as the market dynamics shift , we expect our clients and prospects to rely more on our multidimensional service offerings .
our leveraged solutions and processing expertise can produce meaningful value and cost savings for our clients through more efficient operating processes , improved service quality and convenience for our clients' customers .
2022 build global diversification - we continue to deploy resources in global markets where we expect to achieve meaningful scale .
revenues by segment the table below summarizes our revenues by reporting segment ( in millions ) : .

----
Table:

||2017|2016|2015|
|-|-|-|-|
|ifs|$ 4630|$ 4525|$ 3809|
|gfs|4138|4250|2361|
|corporate and other|355|466|426|
|total consolidated revenues|$ 9123|$ 9241|$ 6596|
----

integrated financial solutions ( "ifs" ) the ifs segment is focused primarily on serving north american regional and community bank and savings institutions for transaction and account processing , payment solutions , channel solutions , digital channels , fraud , risk management and compliance solutions , lending and wealth and retirement solutions , and corporate liquidity , capitalizing on the continuing trend to outsource these solutions .
clients in this segment include regional and community banks , credit unions and commercial lenders , as well as government institutions , merchants and other commercial organizations .
these markets are primarily served through integrated solutions and characterized by multi-year processing contracts that generate highly recurring revenues .
    """

    gfs_2017, total_2017 = extract_values(scenario_text)
    answer = compute_percentage(gfs_2017, total_2017)

    # Write the answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()