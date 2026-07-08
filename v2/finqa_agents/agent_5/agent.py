import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Ensure the *augmented* SQLite DB exists BEFORE any tool makes use of it.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database, DB_PATH  # noqa: E402

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – required in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (already implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_all_products,
    list_all_measures,
    get_product_id_by_exact_name,
    find_products_by_keyword,
    get_measure_id_by_exact_name,
    get_measure_value,
    compute_percentage_growth,
    get_measure_value_by_names,
)

###############################################################################
# Wrap helpers with smolagents' @tool decorator so that the agent can call them
###############################################################################


@_make_tool
def list_all_products_tool() -> List[str]:
    """Return every product name present in the database."""

    return list_all_products()


@_make_tool
def list_all_measures_tool() -> List[str]:
    """Return every financial measure name available (e.g., ``"fair_value"``)."""

    return list_all_measures()


@_make_tool
def get_product_id_by_exact_name_tool(product_name: str) -> int:
    """Map a *product name* to its internal identifier.

    Args:
        product_name: Exact product name as stored in the DB (e.g., ``"loans_held_for_sale_locom"``).

    Returns:
        Internal integer identifier for the product.
    """

    return get_product_id_by_exact_name(product_name)


@_make_tool
def find_products_by_keyword_tool(keyword: str) -> List[str]:
    """Return product names that **contain** the supplied keyword.

    Args:
        keyword: Sub-string to look for (case-insensitive).

    Returns:
        List of product names whose lower-cased form contains *keyword*.
    """

    return find_products_by_keyword(keyword)


@_make_tool
def get_measure_id_by_exact_name_tool(measure_name: str) -> int:
    """Resolve a *measure name* (e.g., ``"fair_value"``) to its identifier.

    Args:
        measure_name: Exact measure name stored in the DB.

    Returns:
        Internal integer identifier for the measure.
    """

    return get_measure_id_by_exact_name(measure_name)


@_make_tool
def get_measure_value_tool(product_id: int, year: str, measure_id: int) -> float:
    """Retrieve the value for a given *(product, year, measure)* tuple.

    Args:
        product_id: Internal product identifier.
        year: Fiscal year (four-digit string).
        measure_id: Internal measure identifier.

    Returns:
        Numeric value (in billions of dollars) stored in the DB.
    """

    return get_measure_value(product_id, year, measure_id)


@_make_tool
def compute_percentage_growth_tool(old_value: float, new_value: float) -> float:
    """Compute percentage growth from *old_value* to *new_value*.

    Args:
        old_value: Starting value.
        new_value: Ending value.

    Returns:
        Growth rate expressed as a percentage (not rounded).
    """

    return compute_percentage_growth(old_value, new_value)


@_make_tool
def get_measure_value_by_names_tool(product_name: str, year: str, measure_name: str) -> float:
    """Convenience wrapper that resolves *names* to IDs before lookup.

    Args:
        product_name: Exact product name.
        year: Fiscal year (four-digit string).
        measure_name: Exact measure name (e.g., ``"fair_value"``).

    Returns:
        Numeric value (in billions of dollars) for the specified combination.
    """

    return get_measure_value_by_names(product_name, year, measure_name)

###############################################################################
# Helper: build the ToolCallingAgent wired to the freshly wrapped tools
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tool_objs = [
        list_all_products_tool,
        list_all_measures_tool,
        get_product_id_by_exact_name_tool,
        find_products_by_keyword_tool,
        get_measure_id_by_exact_name_tool,
        get_measure_value_tool,
        compute_percentage_growth_tool,
        get_measure_value_by_names_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep stdout clean; full trace is saved separately
        return_full_result=True,
    )

###############################################################################
# Utility: serialise smolagents' ChatMessages so they can be JSON-encoded
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Convert *ChatMessage*-like objects to plain python structures."""

    serialised: List[Any] = []
    for msg in messages:
        try:
            if hasattr(msg, "model_dump"):
                serialised.append(msg.model_dump())
            elif hasattr(msg, "dict"):
                serialised.append(msg.dict())
            elif hasattr(msg, "as_dict"):
                serialised.append(msg.as_dict())
            else:
                serialised.append(str(msg))
        except Exception:  # pragma: no cover – best-effort fallback
            serialised.append(str(msg))
    return serialised

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood is fine
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Ensure the augmented DB exists (idempotent).
    create_database(DB_PATH)

    # 2️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 3️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
