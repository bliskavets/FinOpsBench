import argparse
import re
import textwrap

table_text = textwrap.dedent("""
|years ended december 31|2018|2017|2016|
|-|-|-|-|
|statutory tax rate|19.0% ( 19.0 % )|19.3% ( 19.3 % )|20.0% ( 20.0 % )|
|u.s . state income taxes net of u.s . federal benefit|-0.4 ( 0.4 )|-1.5 ( 1.5 )|0.4|
|taxes on international operations ( 1 )|-7.3 ( 7.3 )|-30.3 ( 30.3 )|-12.2 ( 12.2 )|
|nondeductible expenses|2.7|3.4|1.4|
|adjustments to prior year tax requirements|0.9|2.0|-1.2 ( 1.2 )|
|adjustments to valuation allowances|3.8|-1.8 ( 1.8 )|-2.2 ( 2.2 )|
|change in uncertain tax positions|0.9|1.6|3.2|
|excess tax benefits related to shared based compensation ( 2 )|-3.6 ( 3.6 )|-8.0 ( 8.0 )|2014|
|u.s . tax reform impact ( 3 )|7.1|51.2|2014|
|loss on disposition|-10.2 ( 10.2 )|2014|2014|
|other 2014 net|-1.2 ( 1.2 )|0.6|1.2|
|effective tax rate|11.7% ( 11.7 % )|36.5% ( 36.5 % )|10.6% ( 10.6 % )|
""")

def extract_numeric(value: str) -> float:
    """Extract the first floating point number (with possible sign) from a string."""
    match = re.search(r"-?\d+\.\d+", value)
    if not match:
        raise ValueError(f"No numeric value found in '{value}'")
    return float(match.group(0))

def parse_table(table: str):
    rows = []
    for line in table.strip().split("\n"):
        if not line.startswith("|"):
            continue
        # Split by '|' and strip spaces
        parts = [p.strip() for p in line.split("|")[1:-1]]  # drop first and last empty parts
        rows.append(parts)
    header = rows[0]  # [ 'years ended december 31', '2018', '2017', '2016']
    data = {}
    for row in rows[2:]:  # skip header and delimiter row
        label = row[0].lower()
        data[label] = {
            '2018': row[1],
            '2017': row[2],
            '2016': row[3]
        }
    return data

def compute_difference_2017(data):
    statutory_2017_raw = data['statutory tax rate']['2017']
    effective_2017_raw = data['effective tax rate']['2017']
    statutory = extract_numeric(statutory_2017_raw)
    effective = extract_numeric(effective_2017_raw)
    diff = round(effective - statutory, 1)  # keep one decimal place
    return diff

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    data = parse_table(table_text)
    diff = compute_difference_2017(data)
    answer = f"{diff}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()