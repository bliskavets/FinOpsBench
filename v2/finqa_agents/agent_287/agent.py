import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – the smolagents package is expected to be available in
# the execution environment provided by the evaluation harness.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation env will have it
    raise ImportError(
        "The 'smolagents' Python package is required but could not be imported. "
        "Install it with `pip install smolagents` before running agent.py."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level helper functions come from our augmented toolset.
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – postpone until after smolagents import
    list_acquisitions,
    list_category_names,
    get_amount_for_category,
    get_balance_type,
    get_total_consideration,
    get_industry,
)

###############################################################################
#                                 Tools                                       #
###############################################################################
# smolagents requires that *every* argument appearing in the Python signature
# is also documented in the docstring so that the JSON schema can be generated
# unambiguously.  We therefore add explicit "Args:" sections where needed.
###############################################################################


@make_tool
def list_acquisitions_tool() -> List[str]:
    """Return all acquisition names stored in the synthetic finance DB."""

    return list_acquisitions()


@make_tool
def list_category_names_tool() -> List[str]:
    """Return every recognised asset or liability *category* name."""

    return list_category_names()


@make_tool
def get_amount_for_category_tool(acquisition_name: str, category_name: str) -> float:
    """Return the signed amount (thousands of USD) for a category at an acquisition.

    Args:
        acquisition_name: The exact target name of the acquisition (e.g.   
            "SICOM Systems, Inc.").
        category_name: Asset / liability category label (e.g.   
            "total_identifiable_net_assets").  Case-insensitive.

    Returns:
        Signed amount in **thousands** of US dollars.  Positive values denote
        assets whereas negative amounts denote liabilities.
    """

    return get_amount_for_category(acquisition_name, category_name)


@make_tool
def get_balance_type_tool(category_name: str) -> str:
    """Tell whether *category_name* is classified as an asset or a liability.

    Args:
        category_name: Category label whose balance-type should be returned.

    Returns:
        The string "asset" or "liability".
    """

    return get_balance_type(category_name)


@make_tool
def get_total_consideration_tool(acquisition_name: str) -> float:
    """Return the total purchase consideration (USD thousands) for an acquisition.

    Args:
        acquisition_name: Target name of the acquisition.

    Returns:
        Total consideration expressed in thousands of USD.
    """

    return get_total_consideration(acquisition_name)


@make_tool
def get_industry_tool(acquisition_name: str) -> str:
    """Return the industry descriptor for an acquisition (mostly distraction).

    Args:
        acquisition_name: Target name of the acquisition.

    Returns:
        Industry label such as "Software", "Industrial", etc.
    """

    return get_industry(acquisition_name)


TOOLS = [
    list_acquisitions_tool,
    list_category_names_tool,
    get_amount_for_category_tool,
    get_balance_type_tool,
    get_total_consideration_tool,
    get_industry_tool,
]

###############################################################################
#                       Helper to construct the agent                         #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 12,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the finance-domain tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=max_steps,
        verbosity_level=20,  # richer reasoning trace
        return_full_result=True,
    )
    return agent


###############################################################################
#                               CLI driver                                    #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent's *final answer* will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's full output & trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (passed to OpenAIModel)")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="API key for the model provider")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="API base URL (if custom)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Fire up the agent ------------------------------------------------------
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    agent_result = agent.run(system_prompt)

    # 3️⃣  Extract & persist the outputs -----------------------------------------
    final_answer: str = str(agent_result.output).strip()

    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Persist full reasoning trace (convert non-serialisable objects to str)
    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
