import argparse
import re

SCENARIO_AND_TABLE = r"""
|trucks and equipment|$ 350|
|-|-|
|landfill|330|
|containers|160|
|facilities and other|150|
|property and equipment received during 2017|990|
|proceeds from sales of property and equipment|-15 ( 15 )|
|property and equipment received net of proceeds during 2017|$ 975|
"""


def _parse_table(raw: str):
    """Parse the markdown-like table and return dict {label: numeric_value}."""
    rows = []
    # Keep only lines that look like table rows (start and end with |)
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("|") and line.endswith("|"):
            # remove first and last pipe, then split by |
            content = line[1:-1]
            parts = [p.strip() for p in content.split("|")]
            if len(parts) >= 2:  # label, value at least
                label, value = parts[0], parts[1]
                rows.append((label.lower(), value))
    result = {}
    for label, value in rows:
        # Extract the first number (may include minus sign) in the value string
        m = re.search(r"-?\d+[\d,]*\.?\d*", value.replace(",", ""))
        if not m:
            continue
        num = float(m.group())
        result[label] = num
    return result


def compute_percentage(data: dict) -> float:
    trucks = data.get("trucks and equipment")
    net = data.get("property and equipment received net of proceeds during 2017")
    if trucks is None or net in (None, 0):
        raise ValueError("Required data missing or zero.")
    return round(trucks / net * 100, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    data = _parse_table(SCENARIO_AND_TABLE)
    percent = compute_percentage(data)
    answer = f"{percent}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
