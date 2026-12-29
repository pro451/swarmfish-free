# Reading a SwarmFish report

Start with the question the run can answer: **under these assumptions,
where do the simulated personas get stuck?** A run does not measure customer
demand.

## Read the denominator

Suppose a row in **By segment** looks like this (illustrative numbers):

| Segment | Agents | Tried | Paying | Paying % |
|---|---:|---:|---:|---:|
| Example | 40 | 10 | 2 | 5.0% |

Two of 40 simulated agents ended the run in `paying`: **5%**, not 2/10.
`Tried` counts agents whose **final** state is `trial` or `paying`.
It includes those two, so don't add the columns. It isn't a count of
everyone who ever started a trial.

For the whole run, divide `main.final.paying` by `main.agents` and multiply
by 100 in `swarm-results.json`. Don't average segment percentages: the
groups can be different sizes. The overall percentage is rounded to two
decimal places; the segment table shows one.

## Turn a result into a test

Compare rows in **Price sensitivity** within one run. The same seed and
personas help isolate the price assumption. A higher simulated paying
percentage at a lower price is a reason to investigate price objections,
not a measured conversion rate. Simulated MRR per 1,000 reached just scales
the model's result; no one has paid.

Pick two of the **Top objections**. For each, choose a real observation,
a threshold and a date before collecting evidence. For example, if
“No budget for this” ranks high, ask five prospective users how they last
paid for a similar tool. Decide in advance to revisit the budget assumption
if fewer than two can describe a purchase by Friday.

Keep the simulated objection in your notes as a hypothesis, never as a
testimonial. Record only dated observations in `real_evidence`. Revise
`assumptions` when the evidence warrants it. Agreement across seeds still
isn't evidence from customers.
