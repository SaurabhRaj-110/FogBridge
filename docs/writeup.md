# FogBridge — When a later train means an earlier shuttle

### The decision at Gate 2

A university shuttle leaves Kanpur Central at night. Twelve students are at the gate, four are coming from Lucknow and eight are coming from Delhi. Winter fog keeps shifting their expected arrival times. The driver can wait until 22:20. How long is it worth holding the bus, and which students should be told to request another ride?

FogBridge lets a coordinator change an arrival estimate, see the consequences and approve one plan that passengers can read. Our demo uses fictional trains and a simulated clock so the same disruption can be examined repeatedly.

### Why the answer changes

At 22:00 the best departure under our assumptions is 22:17. The model estimates 23.2 boardings out of 24 across possible arrival outcomes. The decimal is an average. Waiting until 22:20 would get everyone aboard in this particular model, but it increases total waiting from 246 to 315.6 rider-minutes.

Add fifteen minutes of fog to the Delhi train. Its group's earliest modelled gate arrival is now 22:28. Waiting until the cutoff cannot help those eight riders. The recommendation moves earlier to 22:11, giving the smaller Lucknow group a 90% chance of reaching the gate. The Delhi group receives instructions to contact the campus desk. A fallback ride still needs to be arranged.

### How it works

For each feasible minute, the Python engine enumerates sixteen weighted scenarios. Stale updates give more weight to longer delays. Riders board in arrival order up to capacity. The cost is the total time boarding riders spend waiting plus forty equivalent minutes per missed passenger. A visible cost curve lets the coordinator compare alternatives. Approval stays with the person responsible for dispatch.

### Where AWS fits

We ran the Lambda handler inside Docker with the open-source AWS SAM CLI on GitHub Actions. The recorded demo shows the real invocation logs. A warm local container keeps its SQLite room database across calls. We caught a header-casing bug when the first SAM request returned HTTP 400, normalized header names, added a regression test and reran the full two-window flow successfully.

The separate cloud deployment is packaged and has not been verified in a live AWS account. The AWS SAM template defines a public HTTP API, Python Lambda, DynamoDB and CloudWatch logs. The same Lambda serves the frontend and processes the decision. The coordinator and rider load the same versioned room. When two people try to claim a single remaining seat, only a request matching the stored revision can update it. A stale client refreshes after a conflict. The deployed application displays a Lambda request ID and the DynamoDB operation for inspection.

### What we tested

Across 1,000 seeded synthetic journeys, FogBridge averaged 85.37 rider-minutes of waiting per trip. A fixed fifteen-minute hold capped at the departure limit averaged 193.88. Average boardings were 15.40 and 15.28 respectively. The fixed policy achieved a lower cost in 110 trials. Holding until the cutoff boarded the most riders, averaging 17.52, and incurred 343.26 rider-minutes of waiting.

The simulation samples from the assumptions used by the optimizer. These are model comparisons, with no claim of real-world passenger outcomes. The local concurrency test sent eight competing requests for a single seat and recorded one success and seven conflicts.

### What comes next

A campus pilot would need verified rider identities, a confirmed alternative ride, observed transfer times, correlated delays and a missed-ride penalty chosen with students and transport staff. Our current prototype lets them inspect the trade-off before adopting any policy.

### AI disclosure

ChatGPT with OpenAI Codex contributed extensively to ideation, software implementation, testing, infrastructure, original vector artwork and writing. The runtime uses a deterministic optimization algorithm. It requires no language model or external railway feed.
