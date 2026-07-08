import argparse, re, sys, math

SCENARIO_TEXT = """
there are inherent limitations on the effectiveness of our controls .
we do not expect that our disclosure controls or our internal control over financial reporting will prevent or detect all errors and all fraud .
a control system , no matter how well-designed and operated , can provide only reasonable , not absolute , assurance that the control system 2019s objectives will be met .
the design of a control system must reflect the fact that resource constraints exist , and the benefits of controls must be considered relative to their costs .
further , because of the inherent limitations in all control systems , no evaluation of controls can provide absolute assurance that misstatements due to error or fraud will not occur or that all control issues and instances of fraud , if any , have been detected .
the design of any system of controls is based in part on certain assumptions about the likelihood of future events , and there can be no assurance that any design will succeed in achieving its stated goals under all potential future conditions .
projections of any evaluation of the effectiveness of controls to future periods are subject to risks .
over time , controls may become inadequate due to changes in conditions or deterioration in the degree of compliance with policies or procedures .
if our controls become inadequate , we could fail to meet our financial reporting obligations , our reputation may be adversely affected , our business and operating results could be harmed , and the market price of our stock could decline .
item 1b .
unresolved staff comments not applicable .
item 2 .
properties as of december 31 , 2016 , our major facilities consisted of : ( square feet in millions ) united states countries total owned facilities1 .
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
31.5 19.2 50.7 leased facilities2 .
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
.
2.5 7.1 9.6 .

----
Table:

|( square feet in millions )|unitedstates|othercountries|total|
|-|-|-|-|
|owned facilities1|31.5|19.2|50.7|
|leased facilities2|2.5|7.1|9.6|
|total facilities|34.0|26.3|60.3|
----

1 leases and municipal grants on portions of the land used for these facilities expire on varying dates through 2109 .
2 leases expire on varying dates through 2058 and generally include renewals at our option .
our principal executive offices are located in the u.s .
and the majority of our wafer manufacturing activities in 2016 were also located in the u.s .
one of our arizona wafer fabrication facilities is currently on hold and held in a safe state , and we are reserving the building for additional capacity and future technologies .
incremental construction and equipment installation are required to ready the facility for its intended use .
for more information on our wafer fabrication and our assembly and test facilities , see 201cmanufacturing and assembly and test 201d in part i , item 1 of this form 10-k .
we believe that the facilities described above are suitable and adequate for our present purposes and that the productive capacity in our facilities is substantially being utilized or we have plans to utilize it .
we do not identify or allocate assets by operating segment .
for information on net property , plant and equipment by country , see 201cnote 4 : operating segments and geographic information 201d in part ii , item 8 of this form 10-k .
item 3 .
legal proceedings for a discussion of legal proceedings , see 201cnote 20 : commitments and contingencies 201d in part ii , item 8 of this form 10-k .
item 4 .
mine safety disclosures not applicable. .
"""

def extract_percentage_from_table(text: str) -> str:
    """Extracts the US square footage and total square footage from the markdown table
    and computes the percentage located in the US. Returns a string such as '56%'."""
    rows = []
    # capture lines inside the markdown table area (pipes with at least 3 columns)
    for line in text.splitlines():
        if line.strip().startswith('|') and '|' in line.strip()[1:]:
            rows.append(line.strip())
    if not rows:
        raise ValueError("No markdown table found in the provided text.")

    header = rows[0]
    data_rows = [r for r in rows[2:] if r]  # skip header and delimiter

    us_total = None
    overall_total = None

    for r in data_rows:
        # remove leading and trailing '|'
        r = r.strip('|')
        cells = [c.strip() for c in r.split('|')]
        if len(cells) < 4:
            continue  # malformed row
        row_name = cells[0].lower()
        if row_name == 'total facilities':
            try:
                us_total = float(cells[1])
                overall_total = float(cells[3])
            except ValueError:
                continue
            break

    if us_total is None or overall_total is None:
        # Fallback: sum individual rows if total row not found
        us_sum = 0.0
        overall_sum = 0.0
        for r in data_rows:
            r = r.strip('|')
            cells = [c.strip() for c in r.split('|')]
            if len(cells) < 4:
                continue
            row_name = cells[0].lower()
            if row_name in {'owned facilities1', 'leased facilities2'}:
                try:
                    us_sum += float(cells[1])
                    overall_sum += float(cells[3])
                except ValueError:
                    pass
        us_total = us_sum
        overall_total = overall_sum

    if overall_total == 0:
        raise ValueError("Total square footage is zero, cannot compute percentage.")

    percent = round((us_total / overall_total) * 100)
    return f"{int(percent)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of US facilities.")
    parser.add_argument('--output', required=True, help='Output file to write the answer')
    args = parser.parse_args()

    answer = extract_percentage_from_table(SCENARIO_TEXT)

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
