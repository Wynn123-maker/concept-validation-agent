 # Concept Validation Agent

An AI investment-gate agent for early product concept screening in consumer electronics.

This project is designed to stop weak concepts before teams spend real time on industrial design, prototype loops, supplier coordination, and launch planning.

The system reads a product brief, retrieves relevant market evidence, builds an evidence-constrained synthetic panel, pressure-tests the optimistic story, and outputs an investment memo:

- `go / revise / no-go`
- `investment_score`
- `roi_summary`
- `avoidable_waste`
- `downstream_cost_exposure`
- `target_segments`
- `evidence_trace`
- `recommended_next_gate`

It can also screen a portfolio of briefs in one pass and sort them into:

- `build list`
- `revise list`
- `kill list`

## Why this agent matters

The expensive mistake in consumer hardware is usually not "writing code too slowly."

It is letting the wrong concept survive long enough to trigger:

- industrial design exploration
- EVT or accessory prototype work
- supplier and sourcing conversations
- pricing and channel planning around a weak concept

This agent is designed to intercept that mistake at the concept gate.

## Core flow

```mermaid
flowchart LR
    A["Product Brief"] --> B["Planner Agent"]
    B --> C["Evidence Agent"]
    C --> D["Persona Agent"]
    D --> E["Interviewer Agent"]
    E --> F["Analyst Agent"]
    F --> G["Critic Agent"]
    G --> H["Reporter Agent"]
    H --> I["Investment Memo<br/>go / revise / no-go"]
    I --> J["Portfolio Sort<br/>build / revise / kill"]
```

## Demo cases

- `Adaptive Open Earbuds` -> expected `go`
- `MemoClip Earbuds Case` -> expected `revise`
- `MoodMist AI Phone Case` -> expected `no-go`

## Quickstart

Run the default positive case:

```bash
python main.py
```

Run a specific concept:

```bash
python main.py --brief data/product_briefs/memo_clip_case.json
python main.py --brief data/product_briefs/ai_scent_phone_case.json
```

Run portfolio screening across every brief in the directory:

```bash
python main.py --brief-dir data/product_briefs
```

Run through the local China-consumer bridge contract instead of local fixture evidence:

```bash
python main.py --brief data/product_briefs/memo_clip_case.json --evidence-mode mcp --mcp-source-profile china-consumer --market-locale zh-CN --source-mix xiaohongshu,bilibili,jd,biggo --mcp-bridge-cmd python scripts/multi_source_bridge.py
```

The included bridge uses a local Xiaohongshu corpus plus demo Bilibili, JD, and BigGo-style documents. The value of the bridge path is the connector contract: a real retrieval service can replace the command without changing the decision pipeline.

Import the local Xiaohongshu corpus snapshot:

```bash
python scripts/import_xiaohongshu_corpus.py
```

Enable Kimi as an optional analysis layer:

```powershell
$env:MOONSHOT_API_KEY="your-kimi-api-key"
python main.py --brief data/product_briefs/memo_clip_case.json --evidence-mode mcp --mcp-source-profile china-consumer --market-locale zh-CN --source-mix xiaohongshu,bilibili,jd,biggo --mcp-bridge-cmd python scripts/multi_source_bridge.py --llm-provider kimi --llm-model kimi-k2-turbo-preview
```

Render JSON:

```bash
python main.py --brief-dir data/product_briefs --format json
```

Save a generated report:

```bash
python main.py --brief data/product_briefs/adaptive_open_earbuds.json --save outputs/reports/open_earbuds_report.md
```

Run tests:

```bash
python -m unittest discover -s tests -v
```

## Repo structure

```text
.
|- data/
|  |- evidence/
|  |- processed/
|  |- raw/
|  `- product_briefs/
|- docs/
|- outputs/               # generated reports, ignored by git
|- scripts/
|- src/concept_validation_agent/
|- tests/
`- main.py
```

## Design choices

- The demo still uses deterministic local evidence fixtures so the business logic can be tested without model or network noise.
- The evidence connector is decoupled behind a connector interface, so local fixtures, bridge-backed retrieval, and future live sources can share the same pipeline.
- The bridge path supports a China-consumer source mix in demo form, so concept evidence can blend Xiaohongshu, Bilibili, ecommerce feedback, and price intelligence without changing the pipeline contract.
- The Xiaohongshu path is corpus-backed: local raw notes can be imported into a processed evidence set, then searched by the bridge without depending on a public note-search API.
- The LLM layer is optional and evidence-constrained: Kimi can refine analysis, critique, and memo wording without replacing the deterministic scoring and gating logic.
- The system keeps red-team critique and evidence traceability inside the same pipeline, rather than treating them as optional extras.
- Batch screening is built into the pipeline, not bolted on at the presentation layer.
- The MCP path is bridge-ready: the CLI can call an external command that reads JSON on stdin and returns JSON on stdout.

## What to emphasize in an interview

- This is a decision system, not a chat shell.
- The differentiator is not persona simulation alone; it is evidence-constrained screening plus upstream cost control.
- The strongest ROI story is portfolio-level: the team can reallocate scarce prototype bandwidth across many ideas, not just analyze one idea more beautifully.
- The current repo is intentionally "LLM-ready but not LLM-dependent" so the business frame is stable while live data sources and model variability are introduced selectively.
