import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple, Dict

# ---------------------------------------------------------------------------
# smolagents – lightweight library for tool-calling LLMs
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_brands,
    list_networks_by_brand,
    get_subscribers_for_year,
    get_total_subscribers_by_brand_for_year,
    list_platforms,
    get_network_platforms,
    get_subscribers_series,
)

# =============================================================================
# Wrap tool functions with smolagents' @tool decorator.
# NOTE:   smolagents parses Google-style docstrings to generate JSON-schemas.  
#         Every argument MUST be documented under an "Args:" section.
# =============================================================================


@_tool
def list_brands_tool() -> List[str]:
    """Return every brand name stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of brand names (e.g. ["Discovery", "Eurosport", ...]).
    """
    return list_brands()


@_tool
def list_networks_by_brand_tool(brand_name: str) -> List[str]:
    """Return all network names that belong to a specific brand.

    Args:
        brand_name (str): Exact brand name for which to fetch networks (case-insensitive; e.g. "Eurosport").

    Returns:
        List[str]: Alphabetically sorted list of network names linked to *brand_name*.
    """
    return list_networks_by_brand(brand_name)


@_tool
def get_subscribers_for_year_tool(network_name: str, year: int) -> Optional[int]:
    """Return the subscriber count (in millions) for a given network and year.

    Args:
        network_name (str): Exact network name (e.g. "Eurosport 2").
        year (int): Calendar year of interest (e.g. 2016).

    Returns:
        Optional[int]: Subscriber count in millions. *None* if the data is absent.
    """
    return get_subscribers_for_year(network_name, year)


@_tool
def get_total_subscribers_by_brand_for_year_tool(brand_name: str, year: int) -> Optional[int]:
    """Aggregate subscriber counts across all networks of a brand for a year.

    Args:
        brand_name (str): Brand whose networks should be aggregated.
        year (int): Calendar year of interest.

    Returns:
        Optional[int]: Total subscribers (millions) for *brand_name* in *year*, or *None* if unavailable.
    """
    return get_total_subscribers_by_brand_for_year(brand_name, year)


# ---------------------------- Noise / auxiliary tools -------------------- #


@_tool
def list_platforms_tool() -> List[str]:
    """List all distribution platforms recorded in the database.

    Returns:
        List[str]: Platform names such as "Cable", "IPTV", etc.
    """
    return list_platforms()


@_tool
def get_network_platforms_tool(network_name: str) -> List[str]:
    """Return distribution platforms on which a network is available.

    Args:
        network_name (str): Exact network name.

    Returns:
        List[str]: Platform names associated with *network_name*.
    """
    return get_network_platforms(network_name)


@_tool
def get_subscribers_series_tool(network_name: str) -> List[Tuple[int, int]]:
    """Return multi-year subscriber history for a network.

    Args:
        network_name (str): Exact network name.

    Returns:
        List[Tuple[int, int]]: List of ``(year, subscribers_million)`` tuples sorted by year.
    """
    return get_subscribers_series(network_name)


# All tool objects that will be exposed to the LLM
TOOLS = [
    list_brands_tool,
    list_networks_by_brand_tool,
    get_subscribers_for_year_tool,
    get_total_subscribers_by_brand_for_year_tool,
    list_platforms_tool,          # noise
    get_network_platforms_tool,   # noise
    get_subscribers_series_tool,  # noise
]

# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent wired to our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a smolagents.ToolCallingAgent.

    Args:
        model_name (str): Identifier of the chat model to use (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the model provider, if needed.
        api_base (Optional[str]): Alternate API base URL for non-OpenAI endpoints.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance with our toolset.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,   # generous reasoning budget
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Eurosport QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="Path to save the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="Path to save full reasoning JSON.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name.")
    parser.add_argument("--api_key", default=None, help="API key (if needed).")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL.")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build + run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, object] = {
        "final_answer": final_answer,
        "messages": [
            msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()