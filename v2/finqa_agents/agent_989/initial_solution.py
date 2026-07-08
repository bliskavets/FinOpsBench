import argparse
import re

TABLE = """|( $ in millions )|foreign currency translation|pension and other postretirement items net of tax|effective financial derivatives net of tax|accumulated other comprehensive earnings ( loss )|
|-|-|-|-|-|
|december 31 2004|$ 148.9|$ -126.3 ( 126.3 )|$ 10.6|$ 33.2|
|2005 change|-74.3 ( 74.3 )|-43.6 ( 43.6 )|-16.0 ( 16.0 )|-133.9 ( 133.9 )|
|december 31 2005|74.6|-169.9 ( 169.9 )|-5.4 ( 5.4 )|-100.7 ( 100.7 )|
|2006 change|57.2|55.9|6.0|119.1|
|effect of sfas no . 158 adoption ( a )|2013|-47.9 ( 47.9 )|2013|-47.9 ( 47.9 )|
|december 31 2006|131.8|-161.9 ( 161.9 )|0.6|-29.5 ( 29.5 )|
|2007 change|90.0|57.9|-11.5 ( 11.5 )|136.4|
|december 31 2007|$ 221.8|$ -104.0 ( 104.0 )|$ -10.9 ( 10.9 )|$ 106.9|"""


def _numeric_from_string(text: str) -> float:
    """Return the first signed floating number found in *text*."""
    m = re.search(r"-?\d+\.\d+", text.replace(",", ""))
    if not m:
        raise ValueError(f"No numeric value found in: {text}")
    return float(m.group(0))


def extract_aoce_value(table: str, row_prefix: str) -> float:
    """Extract Accumulated Other Comprehensive Earnings (Loss) value for the row that
    starts with *row_prefix* (case–insensitive).
    """
    # Split table into individual markdown rows
    for raw_line in table.split("\n"):
        line = raw_line.strip()
        if not line.startswith("|"):
            continue  # skip the markdown header separator
        # Remove leading and trailing pipe, then split columns
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells:
            continue
        if cells[0].lower() == row_prefix.lower():
            # AOCE value is **last** column
            return _numeric_from_string(cells[-1])
    raise ValueError(f"Row starting with '{row_prefix}' not found.")


def percentage_change(old: float, new: float) -> int:
    """Return rounded percentage change from *old* to *new*."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    pct = (new - old) / abs(old) * 100.0
    return round(pct)


def main(output_path: str):
    value_2006 = extract_aoce_value(TABLE, "december 31 2006")  # -29.5
    value_2007 = extract_aoce_value(TABLE, "december 31 2007")  # 106.9

    pct_change = percentage_change(value_2006, value_2007)  # expected ≈ 462
    answer = f"{pct_change}%"

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    main(args.output)