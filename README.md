# FinOpsBench: A Benchmark for Agentic LLMs on Financial Analysis Tasks

[![Paper](https://img.shields.io/badge/paper-A42C25?style=for-the-badge&logo=arxiv&logoColor=white)](https://arxiv.org/abs/ARXIV_ID) [![HuggingFace](https://img.shields.io/badge/dataset-fcd022?style=for-the-badge&logo=huggingface&logoColor=000)](https://huggingface.co/datasets/bliskavets/FinOpsBench) [![Website](https://img.shields.io/badge/leaderboard-2a78d6?style=for-the-badge&logo=githubpages&logoColor=white)](https://bliskavets.github.io/FinOpsBench/) [![Github](https://img.shields.io/badge/FinOpsBench-000000?style=for-the-badge&logo=github&logoColor=white)](https://github.com/bliskavets/FinOpsBench)

This repository contains the official code for the paper [FinOpsBench: A Benchmark for Evaluating Agentic LLMs on Financial Analysis Tasks with Tool Use](https://arxiv.org/abs/ARXIV_ID).


## 🔔 News
- **[12/2026]** Our paper has been accepted to AAMAS 2027! 🎉


## 👀 About FinOpsBench

FinOpsBench tests LLM agents on financial analysis tasks. The data needed for the answer is never in the prompt: the agent has to plan, call tools, and reason over what the tools return.

<p align="center"> <img src="images/overview.png" width="100%" alt="One Ledger task and one Filings task, from the question to the score"> <br></p>

| | **Ledger** | **Filings** |
|---|---|---|
| Tasks | 5,979 (729 in the test set) | 1,108 |
| Source | Synthetic business records | Questions from [FinQA](https://github.com/czyssrs/FinQA), based on real company filings |
| Tools | One SQL tool | About seven Python tools per task, some of them distractors |
| Quality control | Three LLM judges, five criteria | The reference plan is executed and must give the FinQA answer |
| Scoring | LLM judge | Numeric match |


## 📈 Performance

The [website](https://bliskavets.github.io/FinOpsBench/) has the interactive leaderboard. Its source is in `docs/`. To add a model, edit `docs/data/results.json` and run `python scripts/build_site.py`.

**Main results.** Accuracy, %.

| Model | Ledger | Filings |
|---|---|---|
| GPT-5 | **68.9** | **69.6** |
| o4-mini | 67.1 | 67.3 |
| GPT-5-mini | 65.8 | 67.5 |
| GPT-4.1 | 62.4 | 60.6 |
| GPT-4.1-mini | 61.5 | 56.9 |
| Qwen3-30B-A3B | 50.5 | 53.0 |
| Qwen3-8B | 47.6 | 44.1 |
| Llama-3.1-8B-Instruct | 21.9 | 16.3 |

**More models on Filings.** All 1,108 tasks, same scorer.

| Model | Weights | Filings |
|---|---|---|
| Claude Opus 4.5 | closed | **73.1** |
| Claude Sonnet 4.5 | closed | 72.5 |
| Qwen3-235B-A22B | open | 71.1 |
| Claude Haiku 4.5 | closed | 70.7 |
| gpt-oss-120b | open | 69.7 |

> **Note on the Filings scores.** These runs used the experimental prompts and reference answers. Some of those prompts and tool descriptions showed the correct answer as a format example. The release masks these examples (463 of 1,108 environments) and takes every reference answer from FinQA, so new runs can give different scores. In the second table the examples were already masked in the system prompts, but not in the tool descriptions; compare models within one table only.


## ⚙️ Environment Setup
Follow the steps below to set up your environment:

1. **Create a Virtual Environment:**

   ```bash
   conda create -n finopsbench python=3.12
   conda activate finopsbench
   ```

2. **Download and Install Dependencies:**
   ```bash
   git clone https://github.com/bliskavets/FinOpsBench.git
   cd FinOpsBench
   pip install -r requirements.txt
   ```

3. **Set the API Key:**
   ```bash
   export OPENAI_API_KEY=...
   ```


## 💬 Evaluation

The data is downloaded from [Hugging Face](https://huggingface.co/datasets/bliskavets/FinOpsBench) on the first run. See `data/sample.json` for one task of each part.

1. **Ledger**

   ```bash
   python run.py \
      --part ledger \
      --model gpt-4.1 \
      --judge_model o4-mini \
      --num_workers 8
   ```

2. **Filings**

   ```bash
   python run.py \
      --part filings \
      --model gpt-4.1 \
      --num_workers 8
   ```

3. **Open models.** Start any OpenAI-compatible server, for example vLLM, and pass its address:

   ```bash
   vllm serve Qwen/Qwen3-8B --port 8000 --enable-auto-tool-choice --tool-call-parser hermes
   python run.py --part filings --model Qwen/Qwen3-8B --api_base http://localhost:8000/v1
   ```

Main parameters:
- `part`: `ledger` or `filings`.
- `model`: Model name. `openrouter/<vendor>/<model>` goes through OpenRouter (`OPENROUTER_API_KEY`). In Ledger, `claude-*` goes to the Anthropic API (`ANTHROPIC_API_KEY`).
- `protocol`: `native` tool calling (default) or `react`.
- `judge_model`: Model that compares the answer with the reference in Ledger (default: `o4-mini`).
- `api_base`: Any OpenAI-compatible endpoint.
- `limit`: Run only the first N tasks. Use it for a quick check.
- `num_workers`: Number of tasks run in parallel (default: 8).

Answers, traces, and verdicts are written to `logs/`. An interrupted run continues from there. A task without an answer counts as incorrect.


## 🔧 Building the Benchmark

| Part | Command | Needs |
|---|---|---|
| Ledger | `cd ledger && ./run_pipeline.sh` | OpenAI and Anthropic keys |
| Filings | `cd filings/pipeline && python create_dataset.py` | OpenAI key and a [FinQA](https://github.com/czyssrs/FinQA) checkout |

[PROMPTS.md](PROMPTS.md) lists every prompt by stage. The offline tests run with `pytest tests`.


## 📝 Citation

```
@inproceedings{liskavets2027finopsbench,
      title={FinOpsBench: A Benchmark for Evaluating Agentic LLMs on Financial Analysis Tasks with Tool Use},
      author={Barys Liskavets and Maxim Ushakov and Shuvendu Roy and Alireza Sepas-Moghaddam and Mark Klibanov and Shane K. Luke and Ali Etemad},
      booktitle={Proceedings of the 26th International Conference on Autonomous Agents and Multiagent Systems (AAMAS)},
      year={2027},
      url={https://arxiv.org/abs/ARXIV_ID},
}
```

## 🌹 Acknowledgements

This project builds on several existing works:

1. [FinQA](https://github.com/czyssrs/FinQA): Source of the Filings questions and answers (MIT License).

2. [LlamaIndex](https://github.com/run-llama/llama_index): Agent loop for Ledger and the ReAct runs.

3. [smolagents](https://github.com/huggingface/smolagents): Agent loop for Filings.
