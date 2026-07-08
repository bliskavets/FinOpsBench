import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple, Any

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool  # decorator to register functions as tools
except ImportError as exc:  # pragma: no cover – evaluation harness will install it
    raise ImportError(
        "The `smolagents` package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented tool layer               
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_revenue_categories_by_segment,
    fetch_variance_amount_by_category_id,
    round_to_nearest_five,
    # supplementary / decoy helpers
    list_all_segments,
    get_top_variance_categories,
    fetch_total_variance_for_segment,
)

###############################################################################
#                                 TOOL WRAPPERS                               #
###############################################################################
# Each wrapper is decorated with @_tool so that smolagents recognises it as a #
# callable tool.  The docstring MUST list parameters and returns so that the  #
# JSON schema can be generated correctly.                                     #
###############################################################################


@_tool
def list_revenue_categories_by_segment_tool(segment: str) -> List[Tuple[int, str]]:
    """Retrieve revenue-variance categories for a given business segment.

    Args:
        segment: The business-segment name (e.g., "Retail", "Transmission").

    Returns:
        A list of `(category_id, name)` tuples sorted alphabetically.
    """
    return list_revenue_categories_by_segment(segment)


@_tool
def fetch_variance_amount_by_category_id_tool(category_id: int, fiscal_year: int) -> float:
    """Fetch a variance amount (in millions USD) for a category / year.

    Args:
        category_id: Numeric identifier of a revenue-variance category.
        fiscal_year: Fiscal year for which to retrieve the variance (e.g., 2007).

    Returns:
        The variance amount (may be negative) in millions of dollars.
    """
    return fetch_variance_amount_by_category_id(category_id, fiscal_year)


@_tool
def round_to_nearest_five_tool(percent_value: float) -> int:
    """Round a percentage to the nearest multiple of five.

    Args:
        percent_value: The raw percentage value (e.g., 36.3).

    Returns:
        The value rounded to the nearest 5-percent increment (e.g., 35).
    """
    return round_to_nearest_five(percent_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools                                           
# ---------------------------------------------------------------------------


@_tool
def list_all_segments_tool() -> List[str]:
    """List all business segments present in the database.

    Returns:
        A list of distinct segment names found in the dataset.
    """
    return list_all_segments()


@_tool
def get_top_variance_categories_tool(fiscal_year: int, n: int = 5) -> List[Tuple[str, float]]:
    """Return the *n* largest (absolute) variance categories for a year.

    Args:
        fiscal_year: Year of interest (e.g., 2007).
        n: Number of rows to return. Defaults to 5.

    Returns:
        A list of `(category_name, amount_millions)` tuples ordered by absolute magnitude.
    """
    return get_top_variance_categories(fiscal_year, n)


@_tool
def fetch_total_variance_for_segment_tool(segment: str, fiscal_year: int) -> float:
    """Sum variances for all categories inside *segment* in a given year.

    Args:
        segment: Business-segment name (case-insensitive).
        fiscal_year: Fiscal year of interest.

    Returns:
        Total variance (in millions USD) for the segment in that year.
    """
    return fetch_total_variance_for_segment(segment, fiscal_year)


###############################################################################
#                          AGENT CONSTRUCTION                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our domain-specific tools.

    Args:
        model_name: Name of the chat-model (defaults to an OpenAI model id).
        api_key:    API key for the model provider.
        api_base:   Optional non-default base URL for the provider.

    Returns:
        A configured `ToolCallingAgent` instance ready to `.run()`.
    """

    tool_objects = [
        list_revenue_categories_by_segment_tool,
        fetch_variance_amount_by_category_id_tool,
        round_to_nearest_five_tool,
        # decoys
        list_all_segments_tool,
        get_top_variance_categories_tool,
        fetch_total_variance_for_segment_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                        SERIALISATION HELPERS                                #
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Convert a list of ChatMessage / arbitrary objects into JSON-serialisable form."""
    serialised: List[Any] = []
    for m in messages:
        # smolagents ChatMessage exposes `.role` and `.content`
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        if role is not None and content is not None:
            serialised.append({"role": role, "content": content})
        else:
            # Fallback – best-effort string representation
            serialised.append(str(m))
    return serialised


###############################################################################
#                               CLI ENTRY-POINT                               #
###############################################################################

def main() -> None:  # noqa: D401 – CLI entry-point
    """Run the agent on the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file in which the agent's reasoning / tool-call history will be stored.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use.")
    parser.add_argument("--api_key", default=None, help="Model provider API key (if needed).")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist results -------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": _serialise_messages(getattr(agent_result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
