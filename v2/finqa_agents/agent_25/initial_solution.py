import argparse, re, textwrap

def extract_numbers(row):
    # split by '|' and clean
    parts = [p.strip() for p in row.split('|')]
    # remove empty leading/trailing due to table formatting
    parts = [p for p in parts if p]
    # Now remove $ , commas and convert to float
    cleaned = []
    for p in parts:
        num = re.sub(r'[$,]', '', p)
        # Some parts are text (segment names)
        try:
            cleaned.append(float(num))
        except ValueError:
            cleaned.append(p.lower())
    return cleaned


def main():
    scenario = textwrap.dedent("""
    |( $ in millions )|december 31 2018 funded|december 31 2018 unfunded|december 31 2018 total backlog|december 31 2018 funded|december 31 2018 unfunded|total backlog|
    |-|-|-|-|-|-|-|
    |ingalls|$ 9943|$ 1422|$ 11365|$ 5920|$ 2071|$ 7991|
    |newport news|6767|4144|10911|6976|5608|12584|
    |technical solutions|339|380|719|478|314|792|
    |total backlog|$ 17049|$ 5946|$ 22995|$ 13374|$ 7993|$ 21367|
    """)

    lines = [l for l in scenario.split('\n') if l.strip().startswith('|') and not l.strip().startswith('|-')]

    ingalls_row = None
    total_row = None
    for line in lines:
        lower = line.lower()
        if lower.startswith('|ingalls'):
            ingalls_row = line
        elif lower.startswith('|total backlog'):
            total_row = line

    if ingalls_row is None or total_row is None:
        raise ValueError("Required rows not found in the scenario text")

    ingalls_data = extract_numbers(ingalls_row)
    total_data = extract_numbers(total_row)

    # According to table layout described, the 2017 total backlog is the 6th numeric column in cleaned list (index depends on text columns)
    # After extraction, structure is [segment_name(str), num1, num2, num3, num4, num5, num6]
    ingalls_total_2017 = ingalls_data[-1]  # $ 7991
    overall_total_2017 = total_data[-1]    # $ 21367

    portion = ingalls_total_2017 / overall_total_2017 * 100
    answer = f"{portion:.1f}%"
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
