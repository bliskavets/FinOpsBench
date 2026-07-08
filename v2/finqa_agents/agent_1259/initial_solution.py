import argparse, re, textwrap

def parse_table(table_str):
    """Parses the markdown table and returns a dict[row_name][year] = value (float)"""
    lines = [ln.strip() for ln in table_str.strip().split('\n') if ln.strip()]
    # discard separator row (second row with dashes)
    header = lines[0].split('|')[1:-1]  # drop the empty splits due to leading/trailing '|'
    year_headers = header[1:]  # after the very first column which is description
    year_headers_clean = []
    for h in year_headers:
        # Extract the 4-digit year appearing in the header
        m = re.search(r'(\d{4})', h)
        if m:
            year_headers_clean.append(int(m.group(1)))
        else:
            year_headers_clean.append(h.strip())

    data = {}
    for ln in lines[2:]:  # data rows start after header and separator
        parts = ln.split('|')[1:-1]
        if not parts or len(parts) < 2:
            continue
        row_name = parts[0].strip().lower()
        data[row_name] = {}
        for idx, val in enumerate(parts[1:]):
            year = year_headers_clean[idx]
            # clean numeric string
            val_clean = val.replace('$', '').replace(',', '').strip()
            if val_clean == '':
                continue
            try:
                data[row_name][year] = float(val_clean)
            except ValueError:
                # If something like "$ 130377" with extra spaces
                try:
                    data[row_name][year] = float(val_clean.replace(' ', ''))
                except Exception:
                    pass
    return data


def main():
    scenario_table = textwrap.dedent("""
    |in millions of dollars at year end|contractual obligations by year 2009|contractual obligations by year 2010|contractual obligations by year 2011|contractual obligations by year 2012|contractual obligations by year 2013|contractual obligations by year thereafter|
    |-|-|-|-|-|-|-|
    |long-term debt obligations ( 1 )|$ 88472|$ 41431|$ 42112|$ 27999|$ 25955|$ 133624|
    |operating lease obligations|1470|1328|1134|1010|922|3415|
    |purchase obligations|2214|750|700|444|395|1316|
    |other liabilities reflected on the company 2019s consolidated balance sheet ( 2 )|38221|792|35|36|38|3193|
    |total|$ 130377|$ 44301|$ 43981|$ 29489|$ 27310|$ 141548|
    """)

    parsed = parse_table(scenario_table)

    year = 2009
    # Row keys in parsed dict are lowercase, we'll match partial strings for robustness
    long_term_key = next(k for k in parsed if 'long-term debt obligations' in k)
    total_key = next(k for k in parsed if k.strip() == 'total')

    long_term_value = parsed[long_term_key][year]
    total_value = parsed[total_key][year]

    percent = round(long_term_value / total_value * 100, 1)
    answer = f"{percent}%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where answer will be written")
    args = parser.parse_args()
    res = main()
    with open(args.output, "w") as f:
        f.write(res)
