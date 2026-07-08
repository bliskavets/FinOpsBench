import argparse, re, json, os, sys, textwrap

description = textwrap.dedent("""
 table 20 : pro forma transitional basel iii tier 1 common capital ratio dollars in millions december 31 .

 ----
 Table:

 |dollars in millions|december 31 2013|
 |-|-|
 |basel i tier 1 common capital|$ 28484|
 |less phased-in regulatory capital adjustments:||
 |basel iii quantitative limits|-228 ( 228 )|
 |accumulated other comprehensive income ( a )|39|
 |other intangibles|381|
 |all other adjustments|210|
 |estimated basel iii transitional tier 1 common capital ( with 2014 phase-ins )|$ 28886|
 |basel i risk-weighted assets calculated as applicable for 2014|272321|
 |pro forma basel iii transitional tier 1 common capital ratio ( with 2014phase-ins )|10.6% ( 10.6 % )|
 ----
""")

def extract_number(pattern: str, text: str) -> int:
    """Find the first occurrence of pattern and extract the first integer after the pattern."""
    # search line by line
    for line in text.splitlines():
        if re.search(pattern, line, re.IGNORECASE):
            # find all numbers in the line (handles commas, optional $ and parentheses)
            nums = re.findall(r"[-+]?[\d,]+", line)
            if nums:
                # remove commas and convert to int
                num = int(nums[0].replace(',', ''))
                return num
    raise ValueError(f"Could not find a number for pattern '{pattern}'.")

def compute_answer(text: str) -> str:
    basel_i_value = extract_number(r"basel i tier 1 common capital", text)
    basel_iii_value = extract_number(r"estimated basel iii transitional tier 1 common capital", text)
    # Question: Was Basel I value greater than Basel III value?
    answer = "yes" if basel_i_value > basel_iii_value else "no"
    return answer

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    answer = compute_answer(description)

    # write answer as plain text
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()