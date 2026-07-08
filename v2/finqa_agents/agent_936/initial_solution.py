import re, argparse, textwrap, sys

def extract_total_revenue(text: str) -> int:
    # Locate the table row that starts with "total treasury" and extract the first numeric value (the 2003 column)
    pattern = re.compile(r"total treasury[^\n]*?\$?\s*([\d,]+)")
    match = pattern.search(text.lower())
    if not match:
        raise ValueError("Total revenue for 2003 not found in the provided text.")
    # Remove commas and convert to int
    total_2003_str = match.group(1).replace(",", "")
    return int(total_2003_str)


def extract_special_gain(text: str) -> int:
    # The narrative mentions: "$ 41 million gain on sale of a nonstrategic business in 2003"
    # Extract that 41. We will look for "million gain" preceded by a number.
    pattern = re.compile(r"(\d{1,3})(?:\.\d+)?\s*million gain", re.IGNORECASE)
    # There might be several gains mentioned, but the one we care about is explicitly tied to 2003 and nons-trategic business
    # We iterate and pick the first occurrence that appears in the footnote describing 2003
    for m in pattern.finditer(text):
        # We can perform a small sanity check that the vicinity mentions 2003
        snippet_start = max(0, m.start() - 60)
        snippet_end = min(len(text), m.end() + 60)
        snippet = text[snippet_start:snippet_end].lower()
        if "2003" in snippet:
            return int(float(m.group(1)))
    raise ValueError("Special gain amount not found.")


def compute_answer(text: str) -> int:
    total_2003 = extract_total_revenue(text)
    special_gain = extract_special_gain(text)
    return total_2003 - special_gain


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Scenario text (description + table) provided in the prompt
    scenario_text = textwrap.dedent("""
    j.p .
    morgan chase & co .
    / 2003 annual report 33 corporate credit allocation in 2003 , tss was assigned a corporate credit allocation of pre- tax earnings and the associated capital related to certain credit exposures managed within ib 2019s credit portfolio on behalf of clients shared with tss .
    prior periods have been revised to reflect this allocation .
    for 2003 , the impact to tss of this change increased pre-tax operating results by $ 36 million and average allocated capital by $ 712 million , and it decreased sva by $ 65 million .
    pre-tax operating results were $ 46 million lower than in 2002 , reflecting lower loan volumes and higher related expenses , slightly offset by a decrease in credit costs .
    business outlook tss revenue in 2004 is expected to benefit from improved global equity markets and from two recent acquisitions : the november 2003 acquisition of the bank one corporate trust portfolio , and the january 2004 acquisition of citigroup 2019s electronic funds services business .
    tss also expects higher costs as it integrates these acquisitions and continues strategic investments to sup- port business expansion .
    by client segment tss dimensions of 2003 revenue diversification by business revenue by geographic region investor services 36% ( 36 % ) other 1% ( 1 % ) institutional trust services 23% ( 23 % ) treasury services 40% ( 40 % ) large corporations 21% ( 21 % ) middle market 18% ( 18 % ) banks 11% ( 11 % ) nonbank financial institutions 44% ( 44 % ) public sector/governments 6% ( 6 % ) europe , middle east & africa 27% ( 27 % ) asia/pacific 9% ( 9 % ) the americas 64% ( 64 % ) ( a ) includes the elimination of revenue related to shared activities with chase middle market in the amount of $ 347 million .
    year ended december 31 , operating revenue .

    ----
    Table:

    |year ended december 31 , ( in millions )|year ended december 31 , 2003|year ended december 31 , 2002|change|
    |-|-|-|-|
    |treasury services|$ 1927|$ 1818|6% ( 6 % )|
    |investor services|1449|1513|-4 ( 4 )|
    |institutional trust services ( a )|928|864|7|
    |other ( a ) ( b )|-312 ( 312 )|-303 ( 303 )|-3 ( 3 )|
    |total treasury & securities services|$ 3992|$ 3892|3% ( 3 % )|
    ----

    ( a ) includes a portion of the $ 41 million gain on sale of a nonstrategic business in 2003 : $ 1 million in institutional trust services and $ 40 million in other .
    ( b ) includes the elimination of revenues related to shared activities with chase middle market , and a $ 50 million gain on sale of a non-u.s .
    securities clearing firm in 2002. .
    """)

    answer_value = compute_answer(scenario_text)

    with open(args.output, "w") as f:
        f.write(str(answer_value))

if __name__ == "__main__":
    main()
