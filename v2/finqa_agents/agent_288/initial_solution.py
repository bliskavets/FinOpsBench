import argparse, re, textwrap, sys, json

def extract_values(scenario_text):
    """Parse the markdown-like table embedded inside the scenario description.
    Returns a dict mapping the (lower-cased, stripped) row label to the numeric value (float, in millions).
    """
    in_table = False
    values = {}
    for line in scenario_text.splitlines():
        line = line.rstrip("\n")
        # Detect start of table when we meet the first header separator after header row
        if line.strip().startswith("|-"):
            in_table = True
            continue
        if in_table:
            # A table data row begins with a single |
            if not line.startswith("|"):
                # table ended
                break
            # split on |, ignore the first empty string before first pipe and the last after trailing pipe
            parts = [p.strip() for p in line.split("|")[1:-1]]
            if len(parts) < 2:
                continue
            label, value_raw = parts[0].lower(), parts[1]
            # remove any characters that are not digits or commas or minus or dot
            num_match = re.sub(r"[^0-9.,-]", "", value_raw)
            # remove commas
            num_match = num_match.replace(",", "")
            if num_match == "":
                continue
            try:
                number = float(num_match)
            except ValueError:
                continue
            values[label] = number
    return values


def compute_true_up_portion(values):
    # Identify numerator and denominator keys heuristically
    num_key = None
    for k in values:
        if "shares issued" in k and "true-up" in k:
            num_key = k
            break
    if num_key is None:
        raise ValueError("Numerator (true-up shares issued) not found in table.")
    denom_key = None
    # exact match preferred, else last containing total purchase consideration without other qualifiers
    if "total purchase consideration" in values:
        denom_key = "total purchase consideration"
    else:
        # fallback: pick a key that is exactly that phrase
        for k in values:
            if k.strip() == "total purchase consideration":
                denom_key = k
                break
    if denom_key is None:
        raise ValueError("Denominator (total purchase consideration) not found in table.")

    numerator = values[num_key]
    denominator = values[denom_key]

    portion = numerator / denominator * 100.0
    # Round to one decimal place per typical financial presentation (6.2%)
    portion_rounded = round(portion, 1)
    return f"{portion_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the computed answer")
    args = parser.parse_args()

    scenario_text = textwrap.dedent("""
    visa inc .
    notes to consolidated financial statements 2014 ( continued ) september 30 , 2008 ( in millions , except as noted ) purchase consideration total purchase consideration of approximately $ 17.3 billion was exchanged in october 2007 for the acquired interests .
    the consideration was comprised of the following: .

    ----
    Table:

    ||in millions|
    |-|-|
    |visa inc . common stock|$ 16785|
    |visa europe put option|346|
    |liability under framework agreement|132|
    |total purchase consideration issued at reorganization date|17263|
    |visa inc . shares issued as additional purchase consideration at the time of the true-up ( 1 )|1150|
    |total purchase consideration|$ 18413|
    ----

    ( 1 ) see description of the true-up of purchase consideration below .
    see note 4 2014visa europe for more information related to the visa europe put option and the liability under framework agreement .
    visa inc .
    common stock issued in exchange for the acquired regions the value of the purchase consideration conveyed to each of the member groups of the acquired regions was determined by valuing the underlying businesses contributed by each , after giving effect to negotiated adjustments .
    """)

    values = extract_values(scenario_text)
    answer = compute_true_up_portion(values)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
