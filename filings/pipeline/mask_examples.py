"""Mask format examples that show the answer in the Filings prompts and tool descriptions.

Only text is touched: the system prompt, and the docstrings and comments of the
tool files. Numbers in code, in the database and in background text stay.
"""
from __future__ import annotations

import ast
import io
import re
import tokenize

NUM = re.compile(r"\d[\d,]*\.?\d*|\.\d+")
CUE = re.compile(
    r"(e\.g\.|i\.e\.|example|for instance|such as|like|format|string|return|respond|output|answer|"
    r"means|display|final|value|→|->|⟶|=>|>>>)", re.I)
CALL = re.compile(r">>>|→|->|⟶|=>|\w+\([^)\n]*\d[^)\n]*\)")
SCALE = re.compile(r"\s*(million|billion|thousand|years?\b|shares|per share)", re.I)


def core(answer: str) -> str | None:
    found = NUM.findall(str(answer))
    return found[-1].rstrip(".,") if found else None


def forms(answers) -> list[str]:
    """Spellings of the answer worth masking: the number itself and percent -> fraction."""
    out = set()
    for answer in answers:
        number = core(answer)
        if not number or len(re.sub(r"\D", "", number)) < 2:
            continue
        out |= {number, number.replace(",", "")}
        if "%" in str(answer):
            value = float(number.replace(",", "")) / 100
            decimals = len(number.split(".")[1]) if "." in number else 0
            fraction = f"{value:.{decimals + 2}f}"
            if len(fraction.replace("0", "").replace(".", "")) >= 2:
                out.add(fraction)
    return sorted(out, key=len, reverse=True)


HINT = re.compile(r"(e\.g\.?|i\.e\.|example|for instance|such as|\blike|becomes?|yields|given|→|->|⟶|=>|⇒|>>>)[^.;\n]*(?:\d\.\d[^.;\n]*)*$", re.I)


def near_forms(text: str, answers) -> set[str]:
    """Numbers in the text that round to the answer, or to the answer as a fraction."""
    out = set()
    for answer in answers:
        number = core(answer)
        if not number:
            continue
        decimals = len(number.split(".")[1]) if "." in number else 0
        value = float(number.replace(",", ""))
        targets = [(value, decimals)] + ([(value / 100, decimals + 2)] if "%" in str(answer) else [])
        for match in NUM.finditer(text):
            found = match.group().rstrip(".,")
            places = len(found.split(".")[1]) if "." in found else 0
            if not found or not value:
                continue
            for target, digits in targets:
                same = abs(float(found.replace(",", "")) - target) < 1e-9
                if same or (places > digits and abs(float(found.replace(",", "")) - target) <= 0.5001 * 10 ** -digits):
                    out.add(found)
    return out


NEARBY = re.compile(r"(e\.g\.?|i\.e\.|example|for instance|such as|→|->|⟶|=>|⇒|>>>)[^;\n]{0,60}$", re.I)


def _is_hint(text: str, start: int, end: int, number: str, docstring: bool) -> bool:
    if docstring and re.search(r">>>[^\n]*\n\s*[-+\"']*$", text[:start][-160:]):
        return True
    before, after = text[max(0, start - 90):start], text[end:end + 12]
    if re.search(r"(=|\[|\{:|:\.|round\w*\(.*,)\s*$", before) or re.search(r"\n\s*$", before) and re.match(r"[.)]\s", after):
        return False
    quoted = bool(re.search(r"[\"'“‘`][-+−–$ ]*$", before)) and bool(re.match(r"\s*(%|…|\.\.\.)?\s*[\"'”’`]", after))
    if len(re.sub(r"\D", "", number).strip("0")) < 2 and not (re.match(r"\s*%", after) or quoted or re.search(r"(→|->|=>|⇒)\s*[-+]?$", before) or number[0] in ".0" or "." in number):
        return False
    return quoted and re.match(r"\s*%", after) is not None or bool(HINT.search(before)) or docstring and bool(NEARBY.search(before))


def neutral(number: str, answers=()) -> str:
    """A placeholder with as many decimals that does not round to the answer."""
    if number.startswith("."):
        return neutral("0" + number, answers)[1:]
    decimals = len(number.split(".")[1]) if "." in number else 0
    if number.startswith("0."):
        options = ["0." + digits[:decimals] for digits in ("123456789", "456789123", "789123456")] if decimals else ["0"]
    else:
        options = [whole + ("." + digits[:decimals] if decimals else "") for whole, digits in (("12", "3456789"), ("45", "6789123"), ("78", "9123456"))]
    for value in options:
        if value != number and not near_forms(value, answers):
            return value
    return options[-1]


def _pattern(number: str) -> re.Pattern:
    return re.compile(r"(?<![\d.,])" + re.escape(number) + (r"(?:\.0+)?" if "." not in number else "") + r"(?!\d|[.,]\d)")


def _is_date(text: str, start: int, end: int) -> bool:
    return bool(re.search(r"\d{2,4}[-/]$", text[max(0, start - 5):start]) or re.match(r"[-/]\d{1,2}", text[end:end + 3])
                or re.search(r"(january|february|march|april|may|june|july|august|september|october|november|december)\s*$",
                             text[max(0, start - 12):start], re.I))


def mask_text(text: str, answers, docstring: bool) -> tuple[str, int]:
    count = 0
    exact = forms(answers)
    near = sorted(near_forms(text, answers) - set(exact), key=len, reverse=True)
    for number in exact + near:
        for match in reversed(list(_pattern(number).finditer(text))):
            start, end = match.span()
            if _is_date(text, start, end):
                continue
            if number in near and not _is_hint(text, start, end, number, docstring):
                continue
            before, after = text[max(0, start - 70):start], text[end:end + 20]
            quoted = bool(re.search(r"[\"'“‘`][-+−–$ ]*$", before)) and bool(re.match(r"\s*(%|million|billion|thousand)?\s*[\"'”’`]", after))
            if not docstring and number not in near:
                if SCALE.match(after) and not quoted:
                    continue
                if not (quoted or CUE.search(before[-45:])):
                    continue
            line_start = text.rfind("\n", 0, start) + 1
            line_end = text.find("\n", end)
            line_end = len(text) if line_end < 0 else line_end
            line = text[line_start:line_end]
            previous_start = text.rfind("\n", 0, max(0, line_start - 1)) + 1
            previous = text[previous_start:line_start]
            if docstring and ">>>" in previous:
                line_start, line = previous_start, text[previous_start:line_end]
            if docstring and (CALL.search(line) or re.search(r"=\s*[-+$ ]*$", before)):
                # A worked example: its inputs lead to the answer too, so drop every number in it.
                call = re.sub(r"(?<![\w.])[-+−]?(?:\d+(?:[,_]\d{3})*(?:\.\d+)?|\.\d+)(?!\w)", "N", line)
                text = text[:line_start] + call + text[line_end:]
            else:
                text = text[:start] + neutral(number, answers) + text[end:]
            count += 1
    return text, count


def mask_source(source: str, answers) -> tuple[str, int]:
    """Mask inside docstrings and comments only; the code itself is returned unchanged."""
    lines = source.splitlines(keepends=True)
    offsets, total = [0], 0
    raw = [line.encode() for line in lines]
    for line in raw:
        offsets.append(offsets[-1] + len(line))
    data, spans = source.encode(), []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                value = first.value
                spans.append((offsets[value.lineno - 1] + value.col_offset, offsets[value.end_lineno - 1] + value.end_col_offset))
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            value = node.value
            spans.append((offsets[value.lineno - 1] + value.col_offset, offsets[value.end_lineno - 1] + value.end_col_offset))
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            row, column = token.start
            begin = offsets[row - 1] + len(lines[row - 1][:column].encode())
            spans.append((begin, begin + len(token.string.encode())))
    for start, end in sorted(set(spans), reverse=True):
        masked, count = mask_text(data[start:end].decode(), answers, docstring=True)
        total += count
        data = data[:start] + masked.encode() + data[end:]
    return data.decode(), total
