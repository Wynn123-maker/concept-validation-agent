# 3-5 Minute Demo Script

## Opening

"This is not a generic chat agent. It is an upstream investment-gate agent for consumer hardware concepts."

"The expensive mistake in hardware is not usually slow coding. It is letting the wrong concept survive long enough to consume design, prototype, and supplier bandwidth."

## Step 1: Show the input

Explain that each brief contains:

- the concept
- the target market
- the price range
- competitor references
- assumptions and constraints
- business context such as prototype cost and supply-chain complexity

Say:

"The agent is not reacting to one vague prompt. It starts from a structured brief that already looks like a real concept review input."

## Step 2: Show the pipeline

Walk through the stages:

1. `Planner Agent`
2. `Evidence Agent`
3. `Persona Agent`
4. `Interviewer Agent`
5. `Analyst Agent`
6. `Critic Agent`
7. `Reporter Agent`

Say:

"The interesting part is not that it can generate a memo. The interesting part is that it pressure-tests the concept through evidence, synthetic panel reasoning, and red-team critique before releasing an investment recommendation."

## Step 3: Show a single memo

Run:

```bash
python main.py --brief data/product_briefs/adaptive_open_earbuds.json
```

Call out the new business-facing fields:

- `investment_score`
- `roi_summary`
- `avoidable_waste`
- `downstream_cost_exposure`
- `recommended_next_gate`

Say:

"The output is no longer just go or no-go. It explains why this is or is not worth scarce prototype bandwidth."

## Step 4: Show that the system can reject or narrow concepts

Run:

```bash
python main.py --brief data/product_briefs/memo_clip_case.json
python main.py --brief data/product_briefs/ai_scent_phone_case.json
```

Say:

- "`MemoClip` is interesting, but it should stay at the concept gate until the workflow and trust risks are reduced."
- "`MoodMist` is the kind of idea that can look fun in a brainstorm but should be killed before it burns another prototype cycle."

## Step 5: Show the portfolio screen

Run:

```bash
python main.py --brief-dir data/product_briefs
```

Then say:

"This is the real ROI story. Unlimited analysis is not just about writing a better memo for one idea. It is about rebuilding the top of the product funnel so the team can screen more concepts in one pass."

Highlight:

- the ranked scorecards
- the `build list`
- the `revise list`
- the `kill list`

## Closing

"The core value of this project is not that it sounds intelligent. The value is that it helps block weak product decisions upstream, before they expand into expensive downstream work."

"That makes it a much better fit for enterprise product teams than a generic AI research demo."
