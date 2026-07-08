import argparse, re, pathlib, sys

def parse_table(text: str):
    """Parse the markdown-like table and return list of (cost, fair_value)."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith('|')]
    # Remove header (first two lines)
    data_lines = []
    header_passed = False
    for ln in lines:
        # skip first header row and separator row
        if not header_passed:
            header_passed = True
            continue  # skip header
        # skip separator row (has only - in second column or so)
        if ln.replace('|', '').strip().startswith('-'):
            continue
        data_lines.append(ln)
    cost_vals = []
    fair_vals = []
    for ln in data_lines:
        # Split by '|', ignoring first and last empty
        parts = [p.strip() for p in ln.split('|')[1:-1]]
        if len(parts) < 3:
            continue  # malformed
        cost_raw = parts[1]
        fv_raw = parts[2]
        # Remove $ , commas and spaces
        cost_clean = re.sub(r'[^0-9.+-]', '', cost_raw)
        fv_clean = re.sub(r'[^0-9.+-]', '', fv_raw)
        # Some rows might be empty totals; ignore if cannot convert
        try:
            cost_vals.append(float(cost_clean))
            fair_vals.append(float(fv_clean))
        except ValueError:
            continue
    return cost_vals, fair_vals


def compute_gain_loss():
    scenario_text = """
    scheduled maturities of our marketable securities are as follows: .

    ----
    Table:

    |in millions|available for sale cost|available for sale fair value|
    |-|-|-|
    |under 1 year ( current )|$ 25.4|$ 25.4|
    |equity securities|0.3|3.5|
    |total|$ 25.7|$ 28.9|
    ----
    """
    cost_vals, fair_vals = parse_table(scenario_text)
    total_cost = sum(cost_vals)
    total_fair = sum(fair_vals)
    gain_loss = round(total_fair - total_cost, 1)  # keeping single decimal as in example
    return gain_loss


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    answer = compute_gain_loss()
    out_path = pathlib.Path(args.output)
    out_path.write_text(str(answer))

if __name__ == '__main__':
    main()