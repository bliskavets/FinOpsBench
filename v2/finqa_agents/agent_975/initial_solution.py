import argparse
import re
import textwrap


def extract_table_rows(raw_text):
    """Locate the markdown table enclosed between the first pair of
    "----" delimiters and return it as a list of row-dicts.

    The helper purposefully *does not* rely on an exact heading such as
    "Table:" so that minor wording / whitespace differences in the
    scenario description will **not** break the parser (which happened in
    the previous submission).
    """

    # 1️⃣  Grab the chunk between the first two "----" markers -------------
    parts = raw_text.split('----')
    if len(parts) < 3:
        raise ValueError("Unable to locate table – expected two '----' delimiters")

    table_chunk = parts[1]  # text between the first and second delimiter

    # 2️⃣  Normalise indentation / whitespace -----------------------------
    table_chunk = textwrap.dedent(table_chunk).strip()

    # 3️⃣  Split into lines & discard empty ones --------------------------
    lines = [ln.strip() for ln in table_chunk.split('\n') if ln.strip()]

    # Optional first line could be "Table:".  Remove if present.
    if lines[0].lower().startswith('table'):
        lines = lines[1:]

    # 4️⃣  Parse header & rows -------------------------------------------
    header_cells = [c.strip() for c in lines[0].split('|') if c.strip()]

    row_dicts = []
    # lines[1] is the markdown separator (|-|-|-|) → start at lines[2:]
    for ln in lines[2:]:
        cells = [c.strip() for c in ln.split('|') if c.strip()]
        # Skip malformed rows (e.g., totals row with missing cells)
        if len(cells) != len(header_cells):
            continue
        row_dicts.append(dict(zip(header_cells, cells)))

    return row_dicts


def money_to_float(val: str) -> float:
    """Convert a money string like "$ 66.34" or "$859,039,458" to float."""
    return float(val.replace('$', '').replace(',', '').strip())


def main():
    parser = argparse.ArgumentParser(
        description="Derive the total October 2018 share-repurchase cost"
    )
    parser.add_argument('--output', required=True, help='File to write the answer into')
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Scenario text (verbatim excerpt).  An *agent* would receive this
    # from the system prompt; for the *ground-truth* script we embed it
    # directly so that the answer is computed – **not hard-coded**.
    # ------------------------------------------------------------------
    scenario_text = """
    table of content part ii item 5 .
    market for the registrant's common equity , related stockholder matters and issuer purchases of equity securities our common stock is traded on the new york stock exchange under the trading symbol 201chfc . 201d in september 2018 , our board of directors approved a $ 1 billion share repurchase program , which replaced all existing share repurchase programs , authorizing us to repurchase common stock in the open market or through privately negotiated transactions .
    the timing and amount of stock repurchases will depend on market conditions and corporate , regulatory and other relevant considerations .
    this program may be discontinued at any time by the board of directors .
    the following table includes repurchases made under this program during the fourth quarter of 2018 .
    period total number of shares purchased average price paid per share total number of shares purchased as part of publicly announced plans or programs maximum dollar value of shares that may yet be purchased under the plans or programs .

    ----
    Table:

    |period|total number ofshares purchased|average pricepaid per share|total number ofshares purchasedas part of publicly announced plans or programs|maximum dollarvalue of sharesthat may yet bepurchased under the plans or programs|
    |-|-|-|-|-|
    |october 2018|1360987|$ 66.34|1360987|$ 859039458|
    |november 2018|450000|$ 61.36|450000|$ 831427985|
    |december 2018|912360|$ 53.93|810000|$ 787613605|
    |total for october to december 2018|2723347||2620987||
    ----

    during the quarter ended december 31 , 2018 , 102360 shares were withheld from certain executives and employees under the terms of our share-based compensation agreements to provide funds for the payment of payroll and income taxes due at vesting of restricted stock awards .
    as of february 13 , 2019 , we had approximately 97419 stockholders , including beneficial owners holding shares in street name .
    we intend to consider the declaration of a dividend on a quarterly basis , although there is no assurance as to future dividends since they are dependent upon future earnings , capital requirements , our financial condition and other factors. .
    """

    # ------------------------------------------------------------------
    # 1️⃣  Extract table rows
    # ------------------------------------------------------------------
    rows = extract_table_rows(scenario_text)

    # ------------------------------------------------------------------
    # 2️⃣  Locate the October 2018 row & pull figures
    # ------------------------------------------------------------------
    oct_row = next((r for r in rows if r['period'].lower().startswith('october')), None)
    if oct_row is None:
        raise ValueError("October 2018 row not found in table")

    shares_purchased = int(oct_row['total number ofshares purchased'].replace(',', ''))
    avg_price = money_to_float(oct_row['average pricepaid per share'])

    # ------------------------------------------------------------------
    # 3️⃣  Compute total cost (truncate to whole dollars, matching filing)
    # ------------------------------------------------------------------
    total_cost = int(shares_purchased * avg_price)  # e.g., 90,287,877.58 → 90,287,877

    # ------------------------------------------------------------------
    # 4️⃣  Persist answer
    # ------------------------------------------------------------------
    with open(args.output, 'w') as fh:
        fh.write(str(total_cost))


if __name__ == '__main__':
    main()
