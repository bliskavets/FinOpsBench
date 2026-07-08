import argparse

TABLE_STR = """||12/13|12/14|12/15|12/16|12/17|12/18|
|-|-|-|-|-|-|-|
|royal caribbean cruises ltd .|100.00|176.94|220.72|182.99|271.25|227.46|
|s&p 500|100.00|113.69|115.26|129.05|157.22|150.33|
|dow jones u.s . travel & leisure|100.00|116.37|123.23|132.56|164.13|154.95|"""


def parse_table(table_str: str):
    """Parse the markdown‐like table and return a dict: {row_name: [values]}"""
    lines = [line.strip() for line in table_str.strip().splitlines() if line.strip()]
    # header is first line, but we only need positions for 12/14 (index 2) and 12/15 (index 3)
    header = lines[0].split("|")
    # remove empty strings caused by leading/ending pipes
    header = [h for h in header if h]
    data = {}
    for line in lines[2:]:  # skip header and separator
        parts = [p for p in line.split("|") if p]
        name = parts[0].strip().lower()
        # convert numeric strings to float where possible
        values = []
        for p in parts[1:]:
            p = p.strip()
            try:
                values.append(float(p))
            except ValueError:
                values.append(p)
        data[name] = values
    return header, data


def calculate_percentage_change(values, year1_index, year2_index):
    start = values[year1_index]
    end = values[year2_index]
    change = (end - start) / start * 100.0
    return change


def main(output_path: str):
    header, data = parse_table(TABLE_STR)
    # Locate required indices for 12/14 and 12/15.
    # header example: ['12/13', '12/14', '12/15', '12/16', '12/17', '12/18']
    idx_2014 = header.index('12/14') - 1  # because values list starts after the row name which we removed
    idx_2015 = header.index('12/15') - 1

    rcl_key = 'royal caribbean cruises ltd .'
    rcl_values = data[rcl_key]
    percent_change = calculate_percentage_change(rcl_values, idx_2014, idx_2015)
    # Format to one decimal place as in the provided answer
    answer = f"{percent_change:.1f}%"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage change for Royal Caribbean Cruises Ltd. from 2014 to 2015.")
    parser.add_argument("--output", required=True, help="Output file path")
    args = parser.parse_args()
    main(args.output)