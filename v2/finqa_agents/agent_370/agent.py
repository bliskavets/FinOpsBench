import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool  # decorator to expose callables
except ImportError as exc:  # pragma: no cover – the evaluation env must provide it
    raise ImportError(
        "The 'smolagents' package is required. Install it with:\n    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (our augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    add_numbers,
    convert_amount,
    get_currency_multiplier_to_usd,
    get_segment_earnings_million_usd,
    get_segment_id_by_name,
    list_all_segment_names,
)

###############################################################################
# 1️⃣  Wrap python callables with @tool so the LLM can invoke them.
#     Each docstring MUST follow Google / NumPy style and document **every**
#     argument, otherwise smolagents will refuse to build a JSON schema.
###############################################################################


@_tool
def get_segment_id_by_name_tool(segment_name: str) -> int:
    """Return the internal numeric id of a business segment.

    Args:
        segment_name: Human-readable business-segment label (case-insensitive),
            e.g. "BlackRock" or "Treasury Services".

    Returns:
        The surrogate primary-key integer that uniquely identifies the segment
        in the finance database.
    """

    return get_segment_id_by_name(segment_name)


@_tool
def get_segment_earnings_million_usd_tool(segment_id: int, fiscal_year: int) -> int:
    """Retrieve earnings for a segment & fiscal year (in millions USD).

    Args:
        segment_id: Internal numeric identifier obtained via
            ``get_segment_id_by_name``.
        fiscal_year: Four-digit calendar year (e.g. 2011).

    Returns:
        Earnings for the requested segment/year expressed in *millions of US
        dollars* (positive or negative integer).
    """

    return get_segment_earnings_million_usd(segment_id, fiscal_year)


@_tool
def add_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of all integers in *numbers*.

    Args:
        numbers: A list of integers that should be added together. The list
            must contain at least one element.

    Returns:
        The numeric sum of the supplied integers.
    """

    return add_numbers(numbers)


# ------------------------------ Distractor tools -----------------------------


@_tool
def list_all_segment_names_tool() -> List[str]:
    """List every business-segment name stored in the database.

    Returns:
        A lexicographically-sorted list of the official names of all business
        segments contained in the database. This information is *not* required
        for the golden-path solution but may help an agent discover available
        entities.
    """

    return list_all_segment_names()


@_tool
def get_currency_multiplier_to_usd_tool(currency_code: str) -> float:
    """Return the USD multiplier for the given ISO currency code.

    Args:
        currency_code: Three-letter ISO code such as "EUR" or "GBP".

    Returns:
        A floating-point number which, when multiplied by a native-currency
        amount, yields the equivalent amount in US dollars.
    """

    return get_currency_multiplier_to_usd(currency_code)


@_tool
def convert_amount_tool(amount_native: float, currency_code: str) -> float:
    """Convert an amount from a foreign currency into US dollars.

    Args:
        amount_native: The monetary amount expressed in ``currency_code``.
        currency_code: Three-letter ISO code of the native currency (e.g.
            "EUR").

    Returns:
        The equivalent amount in US dollars as a floating-point number.
    """

    return convert_amount(amount_native, currency_code)

###############################################################################
# 2️⃣  Construct a ToolCallingAgent wired to the above tools
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tool_objects = [
        get_segment_id_by_name_tool,
        get_segment_earnings_million_usd_tool,
        add_numbers_tool,
        list_all_segment_names_tool,
        get_currency_multiplier_to_usd_tool,
        convert_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  Offline fallback – deterministic answer without hitting an LLM.
###############################################################################

def _run_mock_agent() -> str:
    blk_id = get_segment_id_by_name("BlackRock")
    total = add_numbers([
        get_segment_earnings_million_usd(blk_id, 2011),
        get_segment_earnings_million_usd(blk_id, 2010),
    ])
    return str(total)

###############################################################################
# 4️⃣  Serialise chat messages into plain JSON so the harness can inspect them.
###############################################################################

def _serialise_chat_messages(raw_msgs: List[Any]) -> List[Dict[str, str]]:
    """Convert *smolagents* chat messages into plain JSON-serialisable dicts."""

    serialised: List[Dict[str, str]] = []
    for msg in raw_msgs:
        role = getattr(msg, "role", None)
        content = getattr(msg, "content", None)
        serialised.append({"role": str(role), "content": str(content)})
    return serialised

###############################################################################
# 5️⃣  Main CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – imperative script style is fine
    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # Offline deterministic mode (no external API calls)
    # ---------------------------------------------------------------------
    if args.model_name.lower() == "mock":
        final_answer = _run_mock_agent()
        verbose_payload = {
            "output": final_answer,
            "messages": [
                {"role": "system", "content": system_prompt.strip()},
                {"role": "assistant", "content": final_answer},
            ],
        }
    else:
        # Real LLM interaction via smolagents
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = str(result.output).strip()
        verbose_payload = {
            "output": final_answer,
            "messages": _serialise_chat_messages(result.messages),
        }

    # Persist artefacts so the benchmark harness can inspect them
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
