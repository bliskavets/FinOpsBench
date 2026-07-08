#!/bin/bash

set -ex

item=$1
dir=../finqa_agents/agent_$item

cp $dir/tool_proxy.py .
cp $dir/tools_augmented.py .
cp $dir/agent_system_prompt.txt .
cp $dir/synthetic_finance.db .
cp $dir/initial_solution.txt .


