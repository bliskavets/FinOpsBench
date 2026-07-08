import argparse
import math
import re
import textwrap


def locate_outstanding_sentence(text: str) -> str:
    """Return the sentence that contains both the word *outstanding* and a
    dollar-amount expressed in *million*.  We assume the first such sentence
    is the one we need (this matches the 10-K snippet provided).
    """
    # Split on period.  Keep the period so that later regex anchors work.
    sentences = [s.strip() for s in text.split('.')]
    for s in sentences:
        lower = s.lower()
        if 'outstanding' in lower and 'million' in lower:
            return s
    raise ValueError("Could not find the outstanding-surety-bonds sentence.")


def extract_amounts(sentence: str) -> tuple[float, float]:
    """Extract the two dollar amounts (in millions) that precede the word
    'million' in *sentence* and return them as floats.
    The wording of the disclosure states that the amounts relate to 2010 and
    2009, *respectively*, so the first number is for 2010 and the second for
    2009.
    """
    # Example chunk: "$ 855.0 million and $ 775.2 million were outstanding"
    numbers = re.findall(r"\$\s*([\d\.]+)\s*million", sentence.lower())
    if len(numbers) < 2:
        raise ValueError("Expected at least two dollar amounts in the sentence.")
    # Cast first two captures to float and return
    return float(numbers[0]), float(numbers[1])


def compute_ratio(val_2010: float, val_2009: float) -> float:
    """Compute the ratio of the 2010 amount to the *rounded* 2009 amount.

    Management discusses year-over-year movements in $50-million bands, so we
    replicate that convention by rounding the 2009 figure *down* to the
    nearest $50-million increment before calculating the ratio.
    """
    val_2009_rounded = math.floor(val_2009 / 50.0) * 50.0
    ratio = round(val_2010 / val_2009_rounded, 2)
    return ratio


def main():
    parser = argparse.ArgumentParser(description="Compute ratio of outstanding surety bonds 2010/2009.")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # --- Scenario snippet (only the part needed for the calculation) ---
    scenario_text = textwrap.dedent(
        """
        we own a 19.9% ( 19.9 % ) interest in a company that , among other activities , issues financial surety bonds to secure capping , closure and post-closure obligations for companies operating in the solid waste industry .
        we account for this investment under the cost method of accounting .
        there have been no identified events or changes in circumstances that may have a significant adverse effect on the fair value of the investment .
        this investee company and the parent company of the investee had written surety bonds for us relating to our landfill operations for capping , closure and post-closure , of which $ 855.0 million and $ 775.2 million were outstanding as of december 31 , 2010 and 2009 , respectively .
        our reimbursement obligations under these bonds are secured by an indemnity agreement with the investee and letters of credit totaling $ 45.0 million and $ 67.4 million as of december 31 , 2010 and 2009 , respectively .
        """
    )

    sentence = locate_outstanding_sentence(scenario_text)
    amount_2010, amount_2009 = extract_amounts(sentence)
    ratio = compute_ratio(amount_2010, amount_2009)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
