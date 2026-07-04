# DESIGN.md (template — rename to DESIGN.md and fill in, max ~1 page)

## Architecture
The LLM decides whether to call tools
If it calls tools:
Your code logs the call
Executes it via TOOL_MAP
Sends results back into the LLM
Loop repeats until:
The LLM stops calling tools → final answer is returned
## Agent topology and why
_Why this number of agents? What would collapse to one? Why isn't there a redundant agent
that could do the same job as another?_:
Answer:there’s only one actual agent, but it feels like multiple agents because the LLM + tool loop creates the illusion of separate roles.

## How I handled each hard problem
- **Orchestration / ordering:** 
- **Tool ambiguity (current_budget vs planner_budget; list vs details):** 
- **Token optimisation (the 19MB list, referencePoint, response curves):** 
- **Latency / fewer LLM hops:** 
- **Zero hallucination (g07, g08, g10):** 
- **Grounding (no glossary tool; how you map terms→fields + spot ambiguity; g09):** 
- **Param correctness / recovery (camelCase):** 
- **Harness improvements:** 
answer: in above all questions we i have used only single agent to act as multiple persona so it understand where to continue and where stop example I have created one function called solve_1 from candidate agent
## Trade-offs and what I cut
_What did you deliberately not do, and why? What would you do with another day?_
answer: we needed to go more conditional instead of going with multiple agents and relly on llm models 
## Results
_Paste your harness output (structural pass count, total hops, total tokens)._
