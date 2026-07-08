import argparse
import json
from pathlib import Path
from typing import List, Optional

# Third-party dependency – smolagents ------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel       # type: ignore
    from smolagents.tools import tool as _make_tool # type: ignore
except ImportError as exc:  # pragma: no cover – expected to be available in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    list_all_company_names,
    get_current_obligation_period,
    list_all_period_labels,
    get_lease_type_id_by_name,
    list_available_lease_types,
    get_lease_obligation,
    get_total_lease_obligation,
    get_average_operating_lease_obligation,
    get_capital_lease_obligation,
)

###############################################################################
#                                Tool wrappers                               #
###############################################################################
# NOTE:  smolagents requires that **every argument** appearing in a function
#        signature is documented in the docstring under the "Args:" section.
#        Otherwise JSON-schema generation will fail.  All wrappers below are
#        therefore written in Google-style docstrings that explicitly list the
#        parameters and the return value.
###############################################################################


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric identifier for a company.

    Args:
        company_name (str): Exact company name (e.g., "Marathon Oil Corporation").

    Returns:
        Optional[int]: Primary-key ID of the company or ``None`` if not present.
    """
    return get_company_id_by_name(company_name)


@_make_tool
def list_all_company_names_tool() -> List[str]:
    """List every company stored in the database.

    Args:
        None

    Returns:
        List[str]: Alphabetically sorted company names.
    """
    return list_all_company_names()


@_make_tool
def get_current_obligation_period_tool(company_id: int) -> Optional[str]:
    """Return the period label representing obligations that are currently due.

    Args:
        company_id (int): Numeric ID obtained from *get_company_id_by_name_tool*.

    Returns:
        Optional[str]: Period label such as "2010" or ``None`` if undefined.
    """
    return get_current_obligation_period(company_id)


@_make_tool
def list_all_period_labels_tool() -> List[str]:
    """Return every period label defined in the system.

    Args:
        None

    Returns:
        List[str]: Period labels (e.g., ["2010", "2011", …, "total"]).
    """
    return list_all_period_labels()


@_make_tool
def get_lease_type_id_by_name_tool(lease_type_name: str) -> Optional[int]:
    """Translate a lease-type name into its internal identifier.

    Args:
        lease_type_name (str): Either "operating" or "capital".

    Returns:
        Optional[int]: Lease-type ID or ``None`` if the name is invalid.
    """
    return get_lease_type_id_by_name(lease_type_name)


@_make_tool
def list_available_lease_types_tool() -> List[str]:
    """List the names of all lease types contained in the database.

    Args:
        None

    Returns:
        List[str]: Lease type names (e.g., ["capital", "operating"]).
    """
    return list_available_lease_types()


@_make_tool
def get_lease_obligation_tool(company_id: int, lease_type: str, period: str) -> Optional[float]:
    """Retrieve a single lease-obligation amount.

    Args:
        company_id (int): Internal company identifier.
        lease_type (str): Lease type name ("operating" or "capital").
        period (str): Period label (e.g., "2010", "total").

    Returns:
        Optional[float]: Lease obligation in millions USD or ``None`` if missing.
    """
    return get_lease_obligation(company_id, lease_type, period)


@_make_tool
def get_total_lease_obligation_tool(company_id: int, lease_type: str) -> Optional[float]:
    """Return the *total* lease obligation for a company and lease type.

    Args:
        company_id (int): Internal company identifier.
        lease_type (str): "operating" or "capital".

    Returns:
        Optional[float]: Total obligation (in millions USD) or ``None``.
    """
    return get_total_lease_obligation(company_id, lease_type)

# --------------------------- Distraction tools ------------------------------


@_make_tool
def get_average_operating_lease_obligation_tool(company_id: int) -> Optional[float]:
    """Return the average operating-lease obligation across non-total periods.

    Args:
        company_id (int): Internal company identifier.

    Returns:
        Optional[float]: Average obligation (in millions USD) or ``None``.
    """
    return get_average_operating_lease_obligation(company_id)


@_make_tool
def get_capital_lease_obligation_tool(company_id: int, period: str) -> Optional[float]:
    """Retrieve the *capital* lease obligation for a specific period.

    Args:
        company_id (int): Internal company identifier.
        period (str): Period label (e.g., "2014").

    Returns:
        Optional[float]: Capital lease obligation (in millions USD) or ``None``.
    """
    return get_capital_lease_obligation(company_id, period)

###############################################################################
#                              Agent factory                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the lease-obligation toolset.

    Args:
        model_name (str): Chat-model identifier compatible with smolagents.
        api_key (Optional[str]): OpenAI-compatible API key.
        api_base (Optional[str]): Alternative endpoint (e.g., for Azure).

    Returns:
        ToolCallingAgent: Configured agent instance.
    """
    tool_objects: List[Tool] = [
        get_company_id_by_name_tool,
        list_all_company_names_tool,
        get_current_obligation_period_tool,
        list_all_period_labels_tool,
        get_lease_type_id_by_name_tool,
        list_available_lease_types_tool,
        get_lease_obligation_tool,
        get_total_lease_obligation_tool,
        get_average_operating_lease_obligation_tool,
        get_capital_lease_obligation_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning trace
        return_full_result=True,
    )
    return agent

###############################################################################
#                               Main entry-point                             #
###############################################################################

def main() -> None:
    """Run the financial-analysis agent on a given system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trail.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key.")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()
    Path(args.output).write_text(final_answer)

    # 3️⃣  Persist verbose diagnostics (ensure JSON-serialisable messages)
    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
