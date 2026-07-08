import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (expected to exist in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for running this agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_groups,
    get_obligation_types_for_group,
    list_all_obligation_types,
    get_obligation_amount_millions,
    get_total_commitments_for_year,
    get_years_available_for_obligation,
    sample_random_obligations,
)

###############################################################################
# Tool wrappers – they **must** have complete docstrings for smolagents 🛠️
###############################################################################


@_make_tool
def list_obligation_groups_tool() -> List[str]:
    """Return every high-level obligation group present in the database.

    Returns:
        A list of obligation-group names in alphabetical order (e.g.,
        `["financial", "operating", "strategic"]`).
    """

    return list_obligation_groups()


@_make_tool
def get_obligation_types_for_group_tool(group_name: str) -> List[str]:
    """List the obligation types that belong to a given high-level group.

    Args:
        group_name: The name of the obligation group whose members you need
            (for example, ``"operating"``).

    Returns:
        A list of obligation-type names that are mapped to the supplied
        group.
    """

    return get_obligation_types_for_group(group_name)


@_make_tool
def list_all_obligation_types_tool() -> List[str]:
    """Return every obligation-type name available in the database.

    Returns:
        A list of obligation-type names (alphabetically sorted).
    """

    return list_all_obligation_types()


@_make_tool
def get_obligation_amount_millions_tool(obligation_type: str, year: int) -> int:
    """Retrieve the disclosed amount (in millions USD) for one obligation.

    Args:
        obligation_type: The specific obligation category, for example
            ``"lease obligations"``.
        year: Calendar year for which the amount is sought (e.g., ``2015``).

    Returns:
        The commitment amount expressed in *millions* of U.S. dollars.
    """

    return get_obligation_amount_millions(obligation_type, year)


@_make_tool
def get_total_commitments_for_year_tool(year: int) -> int:
    """Return the aggregate "total" commitment figure for a given year.

    Args:
        year: Calendar year to query (e.g., ``2015``).

    Returns:
        The total commitments amount for that year, expressed in millions
        of U.S. dollars.
    """

    return get_total_commitments_for_year(year)


@_make_tool
def get_years_available_for_obligation_tool(obligation_type: str) -> List[int]:
    """List all years that have data for a particular obligation type.

    Args:
        obligation_type: The obligation category of interest, such as
            ``"purchase obligations"``.

    Returns:
        A list of calendar years (integers) for which the obligation has a
        recorded amount.
    """

    return get_years_available_for_obligation(obligation_type)


# --- Pure distraction tool (not needed for the optimal reasoning path) -----
@_make_tool
def sample_random_obligations_tool(n: int = 5) -> List[Tuple[str, int, int]]:
    """Return *n* random obligation records (type, year, amount).

    Args:
        n: Number of random rows to sample from the commitments table.

    Returns:
        A list of tuples ``(obligation_type, year, amount_millions)`` chosen
        uniformly at random.  This helper is primarily decorative and **not**
        required for solving the target question.
    """

    return sample_random_obligations(n)

###############################################################################
# Utility: instantiate a fully-wired ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired up with our finance tools.

    Args:
        model_name: The chat-model ID understood by *smolagents*.
        api_key:    API key for the chosen LLM host (e.g., OpenAI key).
        api_base:   Optional custom base URL for the API endpoint.

    Returns:
        A configured :class:`ToolCallingAgent` instance ready for execution.
    """

    tool_objects: List[Tool] = [
        list_obligation_groups_tool,
        get_obligation_types_for_group_tool,
        list_all_obligation_types_tool,
        get_obligation_amount_millions_tool,
        get_total_commitments_for_year_tool,
        get_years_available_for_obligation_tool,
        sample_random_obligations_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,         # more than enough for this multi-hop task
        verbosity_level=20,   # keep a verbose trace for debugging
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point expected by the evaluation harness
###############################################################################


def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Execute the commitment-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final answer* (plain text)")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model host")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Extract answer & verbose payload
    final_answer: str = result.output.strip()
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
