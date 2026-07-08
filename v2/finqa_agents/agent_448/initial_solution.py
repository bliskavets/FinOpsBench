import argparse, re

SCENARIO_TEXT = """
net income attributable to noncontrolling interests , net of tax noncontrolling interest , net of tax increased $ 28.9 million from $ 8.1 million fiscal 2008 .
"""

def extract_values(text: str):
    """Return new_value, old_value (both floats, in millions) for non-controlling interests."""
    # Regex to capture: increased $ <new> million from $ <old> million
    pattern = r"increased\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million\s*from\s*\$\s*([0-9]+(?:\.[0-9]+)?)\s*million"
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Could not locate the required numbers in the scenario text.")
    new_val = float(match.group(1))
    old_val = float(match.group(2))
    return new_val, old_val

def compute_percentage_increase(new_val: float, old_val: float) -> float:
    """Compute percentage increase from old_val to new_val."""
    return (new_val - old_val) / old_val * 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    new_val, old_val = extract_values(SCENARIO_TEXT)
    percent_increase = compute_percentage_increase(new_val, old_val)
    # Round to one decimal as in expected answer 256.8%
    answer = f"{percent_increase:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
