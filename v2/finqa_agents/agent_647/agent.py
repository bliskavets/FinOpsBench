import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tools (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_code,
    get_obligation_amount_by_code,
    get_total_contractual_obligations,
    list_available_category_codes,
    list_regions_for_category,
)

# ---------------------------------------------------------------------------
# Wrap every domain function inside a smolagents.Tool  -----------------------
# ---------------------------------------------------------------------------

@_make_tool
def get_category_code_tool(description: str) -> Optional[str]:
    """Return the internal *category code* that corresponds to an obligation.

    Args:
        description: Human-readable obligation description.  Use either spaces
            or underscores – lookup is case-insensitive (e.g. "purchase_obligations").

    Returns:
        The category code such as "PUR", or ``None`` if the description cannot
        be resolved.
    """
    return get_category_code(description)


@_make_tool
def get_obligation_amount_by_code_tool(code: str, year: int) -> Optional[float]:
    """Retrieve the dollar amount (in millions) for the given obligation code.

    Args:
        code: The internal category code (e.g. "PUR", "TOT").
        year: Calendar year for which the payment is scheduled (e.g. 2015).

    Returns:
        Amount expressed in millions of USD, or ``None`` if no entry exists.
    """
    return get_obligation_amount_by_code(code, year)


@_make_tool
def get_total_contractual_obligations_tool(year: int) -> Optional[float]:
    """Convenience helper that returns the *total* contractual obligations.

    Args:
        year: Calendar year of interest (e.g. 2015).

    Returns:
        Total contractual obligations (in millions USD) for the specified year,
        or ``None`` when the data are missing.
    """
    return get_total_contractual_obligations(year)


@_make_tool
def list_available_category_codes_tool() -> list[str]:
    """List every obligation category code present in the database.

    Returns:
        A list of strings such as ``["LEA", "LTM", "OFF", "PUR", "TOT"]``.
    """
    return list_available_category_codes()


@_make_tool
def list_regions_for_category_tool(code: str, year: int) -> list[str]:
    """Return the geographic regions linked to an obligation entry.

    This is intentionally a distraction – the information is not needed to
    solve the main task, but it is available to the agent nevertheless.

    Args:
        code: Internal obligation category code (e.g. "PUR").
        year: Calendar year of the obligation (e.g. 2015).

    Returns:
        A list of region names such as ``["EMEA", "North America"]``. An empty
        list indicates that no mapping exists.
    """
    return list_regions_for_category(code, year)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent wired to our five tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a smolagents *ToolCallingAgent* ready for action."""

    tool_objects = [
        get_category_code_tool,
        get_obligation_amount_by_code_tool,
        get_total_contractual_obligations_tool,
        list_available_category_codes_tool,
        list_regions_for_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,        # optimal plan needs ~3 steps
        verbosity_level=20,  # include tool calls in verbose output JSON
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – orchestrates a single run
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the contractual-obligation QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt txt file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI-compatible chat-model ID")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent --------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the results ----------------------------------------------------
    # Final answer (plain text)
    Path(args.output).write_text(result.output.strip())

    # Verbose JSON – we serialise whatever fields are safely serialisable, falling
    # back to ``str()`` for anything that is not.
    verbose_payload = {
        "output": getattr(result, "output", None),
        "messages": getattr(result, "messages", None),
        "raw_repr": str(result),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()