import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – expected to be present in the evaluation runtime
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided by eval infra
    raise ImportError(
        "The 'smolagents' package is required to run agent.py.\n"
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_entities,
    get_entity_id,
    get_obligation_components,
    get_total_obligation,
    get_obligations_for_year,
    get_fx_rate,
    convert_amount,
)

###############################################################################
#  1.  Wrap the low-level Python helpers into *smolagents* Tool objects
#      ────────────────────────────────────────────────────────────────────
#  The smolagents @tool decorator inspects a function signature **and its
#  docstring** to build an OpenAI-function-calling compatible schema.  For the
#  schema generation to succeed, every parameter must be documented under an
#  "Args:" (or "Parameters") section.  Lack of such documentation caused the
#  previous crash – this version fixes the docstrings accordingly.
###############################################################################

@_make_tool
def list_entities_tool() -> List[str]:
    """Return every entity name that exists in the database.

    This is a zero-argument helper that exposes ``tools_augmented.list_entities``.

    Returns:
        List[str]: Alphabetically sorted entity names (case preserved).
    """
    return list_entities()


@_make_tool
def get_entity_id_tool(name: str) -> int:
    """Return the internal identifier for a given entity.

    Args:
        name (str): Entity label as stored in the database.  The lookup is
            case-insensitive, so both "Bank" and "bank" work.

    Returns:
        int: Primary-key ID of the entity.
    """
    return get_entity_id(name)


@_make_tool
def get_obligation_components_tool(entity_name: str, year: int) -> List[tuple]:
    """Return component-level obligation data for an entity in a year.

    Args:
        entity_name (str): Name of the entity whose obligations we want.
        year (int): 4-digit fiscal year (e.g. 2011).  Use ``9999`` for the
            "thereafter" bucket.

    Returns:
        List[Tuple[str, float]]: Each tuple is ``(component, amount_millions)``.
    """
    return get_obligation_components(entity_name, year)


@_make_tool
def get_total_obligation_tool(entity_name: str, year: int) -> float:
    """Return the *total* obligation amount for an entity in a given year.

    Args:
        entity_name (str): Entity label (case-insensitive).
        year (int): Fiscal year.

    Returns:
        float: Obligations expressed in **millions of USD**.
    """
    return get_total_obligation(entity_name, year)


@_make_tool
def get_obligations_for_year_tool(year: int) -> List[tuple]:
    """Return total obligations for *all* entities in the specified year.

    Args:
        year (int): Fiscal year.

    Returns:
        List[Tuple[str, float]]: Tuples of ``(entity_name, amount_millions)``.
    """
    return get_obligations_for_year(year)


# ---------------------------------------------------------------------------
# FX helpers – mostly distractions but duly documented
# ---------------------------------------------------------------------------

@_make_tool
def get_fx_rate_tool(date: str, currency: str) -> float:
    """Return the USD-per-unit FX rate for *currency* on *date*.

    Args:
        date (str): Calendar date in the ISO format ``YYYY-MM-DD``.
        currency (str): ISO 4217 currency code, e.g. ``"EUR"``.

    Returns:
        float: USD per one unit of *currency*.
    """
    return get_fx_rate(date, currency)


@_make_tool
def convert_amount_tool(amount: float, from_currency: str, to_currency: str, date: str) -> float:
    """Convert an amount from *from_currency* into *to_currency* on *date*.

    Args:
        amount (float): Numerical amount in *from_currency*.
        from_currency (str): ISO 4217 source currency code.
        to_currency (str): ISO 4217 target currency code.  Currently must be
            ``"USD"`` – other targets raise ``NotImplementedError``.
        date (str): Conversion date (``YYYY-MM-DD``).

    Returns:
        float: Amount expressed in *to_currency*.
    """
    return convert_amount(amount, from_currency, to_currency, date)


# The full list of Tool objects exposed to the agent engine
ALL_TOOLS = [
    list_entities_tool,
    get_entity_id_tool,
    get_obligation_components_tool,
    get_total_obligation_tool,
    get_obligations_for_year_tool,
    get_fx_rate_tool,
    convert_amount_tool,
]

# ---------------------------------------------------------------------------
#  2.  Agent factory
# ---------------------------------------------------------------------------

def build_agent(model_name: str, *, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct a ``ToolCallingAgent`` wired to our financial-analysis tools.

    Args:
        model_name (str): Underlying chat model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the model provider (if required).
        api_base (Optional[str]): Alternate base URL for OpenAI-compatible APIs.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,  # capture detailed reasoning in verbose log
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
#  3.  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 (simple imperative description)
    """Run the agent on the supplied system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (tool-calling).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required).")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI-compatible base URL.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent --------------------------------------------
    agent: ToolCallingAgent = build_agent(
        args.model_name, api_key=args.api_key, api_base=args.api_base
    )
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()