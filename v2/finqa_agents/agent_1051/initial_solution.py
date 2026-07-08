import argparse
import re

# ---------------------------------------------------------------------------
# Embedded scenario table (markdown-like)
# ---------------------------------------------------------------------------
TABLE = """||12/31/04|12/31/05|12/31/06|12/31/07|12/31/08|12/31/09|
|-|-|-|-|-|-|-|
|united parcel service inc .|$ 100.00|$ 89.49|$ 91.06|$ 87.88|$ 70.48|$ 75.95|
|s&p 500 index|$ 100.00|$ 104.91|$ 121.48|$ 128.15|$ 80.74|$ 102.11|
|dow jones transportation average|$ 100.00|$ 111.65|$ 122.61|$ 124.35|$ 97.72|$ 115.88|"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _clean_price(price_str: str) -> float:
    """Convert a price string like "$ 91.06" to float 91.06"""
    match = re.search(r"([\d,.]+)", price_str)
    if not match:
        raise ValueError(f"Cannot parse price from: {price_str}")
    return float(match.group(1).replace(",", ""))


def extract_prices(table_str: str, target_row_name: str) -> dict:
    """Parse the markdown-like table and return {date_str: price_float}."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]

    # First non-separator line contains the column headers (dates)
    header_line = lines[0]
    headers = [h.strip() for h in header_line.split("|") if h.strip()]

    # Iterate over data rows to find the requested company
    for ln in lines:
        cells = [c.strip() for c in ln.split("|") if c.strip()]
        if not cells:
            continue
        row_label = cells[0].lower()
        if row_label.startswith(target_row_name.lower()):
            # cells[1:] align with *all* headers (there is no leading blank col)
            if len(headers) != len(cells[1:]):
                raise ValueError("Header / row length mismatch while parsing table")
            return {
                date: _clean_price(price)
                for date, price in zip(headers, cells[1:])
            }
    raise KeyError(f"Row not found for name: {target_row_name}")


def compute_roi(purchase_price: float, sale_price: float) -> str:
    """Return ROI as a string rounded to one decimal place and suffixed with %."""
    roi_pct = (sale_price - purchase_price) / purchase_price * 100
    return f"{roi_pct:.1f}%"

# ---------------------------------------------------------------------------
# Main CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1️⃣  Extract UPS price history
    prices = extract_prices(TABLE, "united parcel service inc .")

    # 2️⃣  Compute ROI for purchase on 12/31/04 and sale on 12/31/06
    purchase_price = prices["12/31/04"]
    sale_price = prices["12/31/06"]
    answer = compute_roi(purchase_price, sale_price)

    # 3️⃣  Persist answer
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()