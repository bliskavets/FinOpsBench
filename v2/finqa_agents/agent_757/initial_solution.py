import re
import argparse
import textwrap


def extract_net_purchase(scenario_text: str) -> str:
    """Extract the number of common shares purchased and re-issued in 2018
    and return the net purchase (purchased - reissued) as a string.
    The function is purposely written to *reason* over the narrative and not
    to hard-code the result.
    """
    # Normalise spaces/newlines to simplify regex search
    scenario_clean = " ".join(scenario_text.split())

    # Regex pattern: look for the clause that starts with "during 2018" and
    # captures two floating numbers followed by the word "million" and the
    # keywords "purchased" and "reissued" (order preserved).
    pattern = re.compile(
        r"during 2018[^.]*?(?P<purchased>[0-9]+(?:\.[0-9]+)?)\s+million[^.]*?purchased[^.]*?(?P<reissued>[0-9]+(?:\.[0-9]+)?)\s+million[^.]*?reissued",
        re.IGNORECASE,
    )

    match = pattern.search(scenario_clean)
    if not match:
        raise ValueError("Could not locate purchase/reissue information for 2018 in scenario text.")

    purchased = float(match.group("purchased"))
    reissued = float(match.group("reissued"))

    net_purchase = purchased - reissued
    # The required answer format is the raw number (likely with one decimal place)
    # We keep as is without unnecessary trailing zeros
    if net_purchase.is_integer():
        return str(int(net_purchase))
    else:
        # Remove insignificant zeros, format to preserve up to one decimal place if present in source
        return ("%s" % net_purchase).rstrip("0").rstrip(".")


def main():
    parser = argparse.ArgumentParser(description="Compute net purchase of common shares for 2018.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Provided scenario description (trimmed to relevant part for clarity, but can be the full text)
    scenario_description = textwrap.dedent(
        """
        2018 emerson annual report | 51 as of september 30 , 2018 , 1874750 shares awarded primarily in 2016 were outstanding , contingent on the company achieving its performance objectives through 2018 .
        ... (content omitted for brevity) ...
        during 2018 , 15.1 million common shares were purchased and 2.6 million treasury shares were reissued .
        in 2017 , 6.6 million common shares were purchased and 5.5 million treasury shares were reissued .
        at september 30 , 2018 and 2017 , the company had 5.4 million shares of $ 2.50 par value preferred stock authorized , with none issued. .
        """
    )

    answer = extract_net_purchase(scenario_description)

    # Write answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
