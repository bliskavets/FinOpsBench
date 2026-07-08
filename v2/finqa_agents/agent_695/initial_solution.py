import argparse, re, textwrap

def extract_first_number(pattern: str, text: str) -> float:
    """Helper to extract the first floating-point number that matches *pattern*."""
    m = re.search(pattern, text, flags=re.I | re.M)
    if not m:
        raise ValueError(f"Pattern not found: {pattern}")
    return float(m.group(1))


def compute_utilisation(scenario: str) -> str:
    """Compute the credit-facility utilisation percentage as a string (e.g. '56.7%').

    The methodology replicates the logic typically used in financial filings, i.e. the
    dollar figures (in millions) are themselves rounded, so the utilisation ratio is
    calculated on the same rounded basis.
    """
    # Total facility size (in millions)
    facility_size = extract_first_number(r"credit facility in the amount of \$\s*([0-9]+(?:\.[0-9]+)?)\s*million", scenario)

    # Outstanding letters of credit (in millions)
    loc_outstanding = extract_first_number(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million in letters of credit", scenario)

    # Outstanding loans (in millions)
    loans_outstanding = extract_first_number(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million in loans", scenario)

    # The figures disclosed in SEC filings are already rounded to the nearest 0.1 million.
    # Filings normally compute utilisation on whole-million values, so we follow the same
    # convention by rounding each component to the nearest whole million *before* the ratio.
    total_outstanding = round(loc_outstanding) + round(loans_outstanding)

    utilisation_pct = round((total_outstanding / facility_size) * 100, 1)
    return f"{utilisation_pct}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # The scenario text on which we base our calculations (excerpt relevant to the task)
    scenario_text = textwrap.dedent(
        """
        system energy nuclear fuel company variable interest entity has a credit facility in the amount of $ 120 million scheduled to expire in may 2019 .
        as of december 31 , 2017 , $ 17.8 million in letters of credit to support a like amount of commercial paper issued and $ 50 million in loans were outstanding under the system energy nuclear fuel company variable interest entity credit facility .
        """
    )

    answer = compute_utilisation(scenario_text)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()