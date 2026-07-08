# %%
import subprocess
import json
from pathlib import Path
from pydantic import BaseModel
import matplotlib.pyplot as plt
import collections
# %%
AGENTS_ROOT_DIR = Path(__file__).parent / "finqa_agents"
EXP_ROOT_DIR = Path(__file__).parent / "exp"
# %%
class Agent(BaseModel):
    agent_id: str
    sqlite_db_path: Path
    initial_solution: str
    system_prompt: str
    tool_names: list[str]

# def get_tool_names(directory: Path) -> list[str]:
#     """Extract tool names by running in isolated subprocess"""
#     script = f"""
# import sys
# sys.path.insert(0, "{str(directory)}")
# from tool_proxy import TOOLS
# import json

# # Extract just the names (assuming tools have a 'name' attribute or are callables)
# tool_names = []
# for tool in TOOLS:
#     if hasattr(tool, 'name'):
#         tool_names.append(tool.name)
#     elif hasattr(tool, '__name__'):
#         tool_names.append(tool.__name__)
#     else:
#         tool_names.append(str(tool))

# print(json.dumps(tool_names))
# """

#     try:
#         result = subprocess.run(
#             ["python", "-c", script],
#             capture_output=True,
#             text=True,
#             timeout=5,
#             check=True
#         )
#         return json.loads(result.stdout.strip())
#     except (subprocess.SubprocessError, json.JSONDecodeError) as e:
#         print(f"Error extracting tools from {directory}: {e}")
#         return []

# agents = []
# for agent_dir in AGENTS_ROOT_DIR.iterdir():
#     if agent_dir.is_dir() and agent_dir.name.startswith("agent_"):
#         agent_id = agent_dir.name
#         sqlite_db_path = agent_dir / "synthetic_finance.db"
#         initial_solution_path = agent_dir / "initial_solution.txt"
#         system_prompt_path = agent_dir / "agent_system_prompt.txt"

#         system_prompt = system_prompt_path.read_text() if system_prompt_path.exists() else None
#         initial_solution = initial_solution_path.read_text() if initial_solution_path.exists() else None

#         if not initial_solution or not system_prompt:
#             continue

#         try:
#             agent = Agent(
#                 agent_id=agent_id,
#                 sqlite_db_path=sqlite_db_path,
#                 initial_solution=initial_solution,
#                 system_prompt=system_prompt,
#                 tool_names=get_tool_names(agent_dir),
#             )
#             agents.append(agent)
#         except Exception as e:
#             print(f"Error processing agent {agent_id}: {e}")
#             continue
# # %%
# print(len(agents))

# # %%
# with Path("grounding_dataset_creation/agents_data.jsonl").open("w") as f:
#     for agent in agents:
#         f.write(agent.model_dump_json() + "\n")
# %%
agents = []
with Path("grounding_dataset_creation/agents_data.jsonl").open("r") as f:
    for line in f:
        agent = Agent.model_validate_json(line)
        agents.append(agent)


# %%
fig, ax = plt.subplots(figsize=(10, 5))
ax.hist([len(agent.initial_solution) for agent in agents], bins=range(max([len(agent.initial_solution) for agent in agents]) + 1))
ax.set_xlabel("Initial solution length")
ax.set_ylabel("Number of agents")
ax.set_title("Initial solution length distribution")
plt.show()

# %%
[agent.initial_solution for agent in agents if len(agent.initial_solution) >15]
# %%
fig, ax = plt.subplots(figsize=(10, 5))
ax.hist([len(agent.system_prompt) for agent in agents], bins=10)
ax.set_xlabel("System prompt length")
ax.set_ylabel("Number of agents")
ax.set_title("System prompt length distribution")
plt.show()
# %%
from llama_index.embeddings.ollama import OllamaEmbedding
import numpy as np
embedder = OllamaEmbedding(model_name="nomic-embed-text")

# %%
embeddings = []
for agent in agents:
    embeddings.append(embedder.get_text_embedding(agent.system_prompt))
embeddings = np.array(embeddings)

# %%
import umap.umap_ as umap
# %%
reducer = umap.UMAP(n_neighbors=15, min_dist=0.1, n_components=2, metric='cosine', random_state=42)
reduced_embeddings = reducer.fit_transform(embeddings)
plt.scatter(reduced_embeddings[:, 0], reduced_embeddings[:, 1])

# %%
left = [i for i in range(len(agents)) if reduced_embeddings[i, 0] < 2]
right = [i for i in range(len(agents)) if reduced_embeddings[i, 0] > 1]
# %%
len(right)
# %%
print(agents[left[0]].system_prompt)
# %%
print(agents[right[0]].system_prompt)

# %%
counter = collections.Counter([tool_name for agent in agents for tool_name in agent.tool_names])
# %%
counter.most_common(10)
# %%
tools_names = list(counter.keys())
# %%
embeddings = []
for tool_name in tools_names:
    embeddings.append(embedder.get_text_embedding(tool_name))
embeddings = np.array(embeddings)
# %%
reducer = umap.UMAP(n_neighbors=15, min_dist=0.1, n_components=2, metric='cosine', random_state=42)
reduced_embeddings = reducer.fit_transform(embeddings)
plt.scatter(reduced_embeddings[:, 0], reduced_embeddings[:, 1])
# %%
fig, ax = plt.subplots(figsize=(10, 5))
ax.hist([len(agent.tool_names) for agent in agents if len(agent.tool_names) > 0], bins=range(min([len(agent.tool_names) for agent in agents if len(agent.tool_names) > 0]), max([len(agent.tool_names) for agent in agents if len(agent.tool_names) > 0]) + 1))
ax.set_xlabel("Number of tools")
ax.set_ylabel("Number of agents")
ax.set_title("Number of tools distribution")
plt.show()

# %%
[i for i in range(len(agents)) if len(agents[i].tool_names) <3]
# %%
agents[511].agent_id
# %%
