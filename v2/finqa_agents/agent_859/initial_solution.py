import argparse
import re
import sys

# ---------------------------------------------------------------------------
# Scenario description (excerpt sufficient to compute the answer)
# ---------------------------------------------------------------------------
SCENARIO_DESCRIPTION = (
    """
other expense , net , decreased $ 6.2 million , or 50.0% ( 50.0 % ) , for the year ended december 31 , 2004 compared to the year ended december 31 , 2003 .
containerboard sales volume to external domestic and export customers decreased 6.7% ( 6.7 % ) to 445000 tons for the year ended december 31 , 2003 from 477000 tons in the comparable period of 2002 .
    """
)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def extract_tons_difference(text: str) -> int:
    """Locate the two *tonnage* figures in the *containerboard* sentence and
    return their absolute difference.

    The sentence we care about has the structure (whitespace / punctuation may
    vary):

        "... decreased … to 445000 tons … from 477000 tons …"

    Strategy:
      1. Find the *first* occurrence of the substring
         "containerboard sales volume" (case-insensitive).
      2. Extract the sentence that starts there and ends at the next period.
      3. Inside that sentence, use a robust regular expression to capture the
         numbers that appear right after the word **to** and right after the
         word **from** (both followed by "tons").  The pattern tolerates any
         mix of commas and whitespace as well as possible line-breaks because
         we compile the regex with ``re.DOTALL``.
    """

    # 1️⃣  Narrow text down to the relevant *sentence* ---------------------------------
    lowered = text.lower()
    start_idx = lowered.find("containerboard sales volume")
    if start_idx == -1:
        raise ValueError("Could not find the containerboard sentence in the text.")

    # Sentence ends at the *first* period that comes after the starting index
    end_idx = lowered.find(".", start_idx)
    if end_idx == -1:
        raise ValueError("Could not find the end of the containerboard sentence.")

    sentence = text[start_idx:end_idx]  # keep original casing for readability

    # 2️⃣  Regex to capture the two tonnage figures -------------------------------------
    tonnage_pat = re.compile(
        r"to\s+([0-9,]+)\s+tons.*?from\s+([0-9,]+)\s+tons",
        flags=re.IGNORECASE | re.DOTALL,
    )

    m = tonnage_pat.search(sentence)
    if not m:
        raise ValueError("Unable to locate the tonnage figures inside the sentence.")

    to_tons_str, from_tons_str = m.groups()

    # Remove any thousands separators and convert to integers
    to_tons = int(to_tons_str.replace(",", ""))
    from_tons = int(from_tons_str.replace(",", ""))

    return abs(from_tons - to_tons)


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute the tonnage drop for containerboard sales volume.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    try:
        difference = extract_tons_difference(SCENARIO_DESCRIPTION)
        answer = str(difference)
    except Exception as exc:
        print(f"Error computing answer: {exc}", file=sys.stderr)
        sys.exit(1)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
