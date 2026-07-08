import argparse, re, textwrap, sys, math

def extract_values(table_text):
    """Return 2013 and 2012 numeric values for the aircraft & facility row."""
    # find the target row (case-insensitive, ignore spaces)
    pattern_row = re.compile(r"\|\s*aircraft\s+and\s+facility\s+financing\s+renegotiations[\s\S]*?\|([\s\S]*?)\|([\s\S]*?)\|", re.IGNORECASE)
    m = pattern_row.search(table_text)
    if not m:
        raise ValueError("Target row not found in the provided table text")
    raw_2013, raw_2012 = m.group(1), m.group(2)

    def clean_number(s):
        # remove $ , commas, parentheses, spaces
        s = s.replace("$", "").replace(",", "").strip()
        # values might have parentheses around negatives or annotations within parentheses
        # split by space to remove any annotation like (2)
        s = s.split()[0]
        # remove surrounding parentheses indicating negative if present
        negative = False
        if s.startswith('(') and s.endswith(')'):
            negative = True
            s = s[1:-1]
        value = float(s)
        if negative:
            value = -value
        return value

    val_2013 = clean_number(raw_2013)
    val_2012 = clean_number(raw_2012)
    return val_2013, val_2012

def compute_percentage_change(val_new, val_old):
    change = (val_new - val_old) / val_old * 100.0
    # Round to one decimal like the expected answer
    return round(change, 1)

SCENARIO_TEXT = textwrap.dedent("""
----
Table:

||2013|2012|
|-|-|-|
|pension and postretirement benefits|$ 2014|$ -66 ( 66 )|
|labor-related deemed claim ( 1 )|1733|2014|
|aircraft and facility financing renegotiations and rejections ( 2 ) ( 3 )|320|1951|
|fair value of conversion discount ( 4 )|218|2014|
|professional fees|199|227|
|other|170|67|
|total reorganization items net|$ 2640|$ 2179|
----
""")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    val_2013, val_2012 = extract_values(SCENARIO_TEXT)
    percent_change = compute_percentage_change(val_2013, val_2012)
    # Format with sign and percentage symbol following example "-83.6%"
    answer = f"{percent_change:+.1f}%"  # include explicit sign
    # In sample expected answer they omit plus sign for negative; they show -83.6%
    if answer.startswith('+'):
        answer = answer[1:]
    # Ensure no leading plus on negative either (it will be '-')
    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
