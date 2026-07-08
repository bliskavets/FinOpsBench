import argparse
import re
import json

SCENARIO_TABLE = """
|project costs ( in millions )|project costs 2009|2008|( decrease )|
|-|-|-|-|
|arcalyst ae|$ 67.7|$ 39.2|$ 28.5|
|vegf trap-eye|109.8|82.7|27.1|
|aflibercept|23.3|32.1|-8.8 ( 8.8 )|
|regn88|36.9|21.4|15.5|
|other antibody candidates in clinical development|74.4|27.4|47.0|
|other research programs & unallocated costs|86.7|72.1|14.6|
|total research and development expenses|$ 398.8|$ 274.9|$ 123.9|
"""

def extract_numeric(value: str) -> float:
    """Take cell content like "$ 67.7" or "109.8" and return float 67.7 etc."""
    # remove dollar sign, commas, parentheses
    cleaned = re.sub(r"[^0-9.\-]", "", value)
    if cleaned == "":
        raise ValueError(f"Cannot parse numeric value from '{value}'")
    return float(cleaned)

def compute_percentage_change():
    # split into lines and find the line starting with |arcalyst ae|
    for line in SCENARIO_TABLE.strip().split("\n"):
        if line.lower().startswith("|arcalyst ae"):
            # split by | ignoring first empty due leading |
            parts = line.strip().split("|")[1:-1]  # remove first empty and last empty due to trailing |
            # parts: [project name, 2009, 2008, decrease]
            value_2009 = extract_numeric(parts[1])
            value_2008 = extract_numeric(parts[2])
            percentage_change = (value_2009 - value_2008) / value_2008 * 100
            # round to nearest integer as in expected answer
            return f"{round(percentage_change)}%"
    raise RuntimeError("Arcalyst AE row not found in table.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer = compute_percentage_change()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
