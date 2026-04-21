# Case Study: From Concept Validation to Investment Gate

## 1. The problem this project now solves

Most early product teams do not fail because they lacked ideas.

They fail because the wrong idea survives long enough to consume expensive downstream work:

- industrial design time
- prototype loops
- supplier conversations
- roadmap attention

This project reframes the agent around that exact problem.

The goal is not "simulate users for fun."
The goal is:

`use AI to stop weak concepts before they trigger expensive downstream work`

## 2. Why the old framing was not enough

The earlier version already answered:

- should we build it
- should we revise it
- should we kill it

That was useful, but still too close to a research demo.

Enterprise teams usually want stronger language:

- How does this reduce wasted prototype work?
- How does this help a team screen more concepts with the same bandwidth?
- How does this keep bad decisions from reaching design or supply chain?

So the project now speaks in investment-gate language:

- `investment_score`
- `roi_summary`
- `avoidable_waste`
- `downstream_cost_exposure`
- `recommended_next_gate`

## 3. What changed in the system

### 3.1 Single-concept output became an investment memo

Each run still returns `go / revise / no-go`, but now that decision is wrapped in business context:

- what downstream work is at risk
- what spend can be avoided
- what gate should unlock next

This turns the agent from a concept judge into a resource-allocation tool.

### 3.2 The pipeline can now screen a portfolio

The pipeline supports directory-level batch runs and sorts concepts into:

- `build list`
- `revise list`
- `kill list`

That matters because the ROI is no longer about one prettier memo.
It is about reworking the entire concept funnel in one pass.

### 3.3 The value chain position is explicit

The project now says, very clearly:

`the expensive error is not slow execution; it is letting the wrong concept progress too far upstream`

That line is the right business anchor for consumer hardware teams.

## 4. Why this sequencing matters

This repo still uses deterministic local fixtures on purpose.

That is a feature, not a limitation, for this stage.

Before live MCP sources and LLM variability are added, the team needs to know:

- what decision object the system should return
- what "ROI" means in the output
- how batch prioritization should work
- what tests should stay stable

Once that business frame is solid, external MCP and LLM upgrades will make the system richer without changing what it is for.

## 5. The best way to demo it

Use both a single-case view and a portfolio view.

### Recommended flow

1. Show `Adaptive Open Earbuds` as a `go`
2. Show `MemoClip Earbuds Case` as a `revise`
3. Show `MoodMist AI Phone Case` as a `no-go`
4. Run the entire directory and show the `build / revise / kill` portfolio output

### What to say

- "This is not a chat agent. It is an investment-gate agent."
- "The point is not deeper analysis of one idea. The point is screening the whole funnel faster."
- "The best ROI comes from blocking weak concepts before design, prototype, and supplier work expands."

## 6. What comes next

The right next steps are still:

1. Keep refining the business skeleton and portfolio logic
2. Replace local evidence with live MCP-backed evidence
3. Add LLM selectively to planner, persona, interviewer, analyst, and reporter layers without giving up traceability

That keeps the system grounded in a stable decision architecture while making it smarter and more realistic over time.
