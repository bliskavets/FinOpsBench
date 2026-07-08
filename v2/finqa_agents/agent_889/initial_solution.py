import argparse
import re
import statistics
import textwrap


def extract_operating_margins(table_str: str):
    """Return list of floats for operating margins [2014, 2013, 2012]."""
    # Locate the line that contains the operating-margin row
    target_line = None
    for line in table_str.splitlines():
        line_stripped = line.strip()
        if line_stripped.lower().startswith('|operating margin'):
            target_line = line_stripped
            break
    if target_line is None:
        raise ValueError("Operating margin row not found in table.")

    # Remove the leading / trailing pipe so that split keeps only real cells
    trimmed = target_line.strip('|')
    cells = [c.strip() for c in trimmed.split('|') if c.strip()]
    # cells[0]  -> header  ("operating margin")
    # cells[1:] -> yearly values (2014, 2013, 2012)
    year_values_raw = cells[1:]
    if len(year_values_raw) < 3:
        raise ValueError("Expected three yearly operating-margin values.")

    margins = []
    for raw in year_values_raw[:3]:  # we only need the first three values
        match = re.search(r'([0-9]+\.?[0-9]*)\s*%', raw)
        if not match:
            raise ValueError(f"Unable to parse percentage from cell: {raw}")
        margins.append(float(match.group(1)))
    return margins  # [2014, 2013, 2012]


def compute_difference(margins):
    avg = statistics.mean(margins)
    diff = abs(margins[0] - avg)
    return round(diff, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Table extracted from the scenario description (kept verbatim)
    table = textwrap.dedent("""
        |years ended december 31 ( millions except percentage data )|2014|2013|2012|
        |-|-|-|-|
        |revenue|$ 7834|$ 7789|$ 7632|
        |operating income|1648|1540|1493|
        |operating margin|21.0% ( 21.0 % )|19.8% ( 19.8 % )|19.6% ( 19.6 % )|
    """)

    margins = extract_operating_margins(table)
    diff = compute_difference(margins)
    answer = f"{diff}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()
