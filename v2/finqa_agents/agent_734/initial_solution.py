import re
import argparse

SCENARIO_TEXT = """
international networks international networks generated revenues of $ 3.0 billion and adjusted oibda of $ 848 million during 2016 , which represented 47% ( 47 % ) and 35% ( 35 % ) of our total consolidated revenues and adjusted oibda , respectively .
our international networks segment principally consists of national and pan-regional television networks and brands that are delivered across multiple distribution platforms .
this segment generates revenue from operations in virtually every pay-tv market in the world through an infrastructure that includes operational centers in london , warsaw , milan , singapore and miami .
global brands include discovery channel , animal planet , tlc , id , science channel and turbo ( known as velocity in the u.s. ) , along with brands exclusive to international networks , including eurosport , real time , dmax and discovery kids .
as of december 31 , 2016 , international networks operated over 400 unique distribution feeds in over 40 languages with channel feeds customized according to language needs and advertising sales opportunities .
...
2022 viewing subscribers reached by each brand as of december 31 , 2016 were as follows : eurosport : 133 million ; eurosport 2 : 65 million ; and eurosportnews : 9 million .
..."""

def extract_viewing_numbers(text: str):
    """Return a dict with viewing subscriber numbers (in millions) for eurosport brands."""
    patterns = {
        "eurosport": r"eurosport\s*:\s*(\d+)\s*million",
        "eurosport 2": r"eurosport 2\s*:\s*(\d+)\s*million",
        "eurosportnews": r"eurosportnews\s*:\s*(\d+)\s*million",
    }
    numbers = {}
    for key, pat in patterns.items():
        match = re.search(pat, text, flags=re.IGNORECASE)
        if match:
            numbers[key] = int(match.group(1))
        else:
            raise ValueError(f"Could not find number for {key} in text")
    return numbers

def calculate_percentage(numbers: dict, target_key: str) -> str:
    total = sum(numbers.values())
    target = numbers[target_key]
    percentage = (target / total) * 100
    # Round to nearest whole number as in the expected answer
    return f"{round(percentage)}%"

def main(output_path: str):
    numbers = extract_viewing_numbers(SCENARIO_TEXT)
    answer = calculate_percentage(numbers, "eurosport 2")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)