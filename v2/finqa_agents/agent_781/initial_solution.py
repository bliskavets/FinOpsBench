import re
import argparse
import textwrap


def extract_average_capacity(text: str) -> int:
    """Extract the aggregate capacity for Mein Schiff 1 & 2 and return average."""
    # Find the sentence that contains both ship names
    pattern_sentence = re.compile(r"[^.]*mein\s+schiff\s+1[^.]*mein\s+schiff\s+2[^.]*\.", re.IGNORECASE)
    m_sentence = pattern_sentence.search(text)
    if not m_sentence:
        raise ValueError("Could not locate the sentence with Mein Schiff ships.")

    sentence = m_sentence.group(0)

    # Extract the aggregate capacity number
    m_cap = re.search(r"aggregate\s+capacity\s+of\s+approximately\s+(\d+)", sentence, re.IGNORECASE)
    if not m_cap:
        # Fallback: any number followed by the word berths
        m_cap = re.search(r"(\d+)\s+berths", sentence)
    if not m_cap:
        raise ValueError("Could not extract capacity number.")

    aggregate_capacity = int(m_cap.group(1))

    # Two ships, so divide by 2
    return aggregate_capacity // 2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Scenario description (trimmed to relevant part for robustness)
    scenario_text = textwrap.dedent(
        """
        tui cruises tui cruises is designed to serve the contemporary and premium segments of the german cruise market by offering a product tailored for german guests .
        all onboard activities , services , shore excursions and menu offerings are designed to suit the preferences of this target market .
        tui cruises operates two ships , mein schiff 1 and mein schiff 2 , with an aggregate capacity of approximately 3800 berths .
        in addition , tui cruises has two ships on order , each with a capacity of 2500 berths , scheduled for delivery in the second quarter of 2014 and second quarter of 2015 .
        """
    )

    average_capacity = extract_average_capacity(scenario_text)

    with open(args.output, "w") as f:
        f.write(str(average_capacity))


if __name__ == "__main__":
    main()