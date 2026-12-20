# FogBridge

**[Try the live FogBridge demo ↗](https://fogbridge-winter-2026.publicfreesia64.chatgpt.site/)** · No sign-in required

Add 15 minutes to the Delhi train’s arrival and watch the recommended shuttle departure move from **22:17 to 22:11**. The live demo runs on Cloudflare Workers and D1. The video below shows the AWS SAM version.

[![Test FogBridge](https://github.com/SaurabhRaj-110/FogBridge/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/SaurabhRaj-110/FogBridge/actions/workflows/check.yml)
[![Record AWS SAM replay](https://github.com/SaurabhRaj-110/FogBridge/actions/workflows/replay.yml/badge.svg?branch=main)](https://github.com/SaurabhRaj-110/FogBridge/actions/runs/50516828709)

<img align="right" src="app/night.svg" width="260" alt="The last campus shuttle waiting under a streetlight">

**When a train runs later, should the last shuttle leave earlier?**

FogBridge helps a campus dispatcher decide how long to hold the last shuttle during winter fog. It compares departure times, shows which riders could still make the pickup, and shares the approved plan with passengers.

**[Watch the 2:24 demo](https://github.com/SaurabhRaj-110/FogBridge/raw/refs/heads/main/demo/FogBridge.mp4)** · [Download the offline preview](https://github.com/SaurabhRaj-110/FogBridge/raw/refs/heads/main/demo/FogBridge-preview.html) · [Inspect the AWS SAM run](https://github.com/SaurabhRaj-110/FogBridge/actions/runs/50516828709)

Winter Hacks 2026 · Bharat Builds Tour · SaurabhRaj-110 and Saloni-0908

<br clear="right">

## The decision at Gate 2

At 22:00 IST, twelve students are waiting at Kanpur Central. Four more are coming from Lucknow and eight from Delhi. The shuttle has 24 seats and must leave by **22:20**.

| What dispatch knows | Recommended departure | What changes for riders |
|---|---|---|
| The Lucknow group expects to reach the gate at 22:09 and the Delhi group at 22:15. | **22:17** | The model gives the Delhi group a 90% chance of reaching the gate in time. |
| Fog adds 15 minutes to the Delhi estimate. | **22:11** | The eight Delhi riders need a backup. The Lucknow group still has a 90% chance of reaching the gate in time. |

Even the earliest simulated arrival from Delhi is now **22:28**. Holding the shuttle until the cutoff cannot help that group. The coordinator can approve an earlier departure and direct those riders to the campus desk.

The demo uses fictional journeys. It does not read live railway feeds, book a backup ride or dispatch a vehicle.

## AWS implementation and verification

**The [successful GitHub Actions run](https://github.com/SaurabhRaj-110/FogBridge/actions/runs/50516828709) exercised the Python Lambda handler with AWS SAM CLI in Docker.** The [recording](demo/FogBridge.mp4) shows the invocation logs at approximately **1:30**. SQLite stored trip state inside the warm container. The cloud stack is packaged separately and has not been verified in a live AWS account.

| Component | What the successful run demonstrated | Evidence |
|---|---|---|
| AWS Serverless Application Model (SAM) CLI | Started a local HTTP API from the SAM template and kept the Lambda container warm across requests. | [Workflow](.github/workflows/replay.yml) · [Template](template.yaml) |
| AWS Lambda Python 3.12 runtime | Invoked `server.handler` for the web interface and JSON API. SAM logged request IDs and execution durations. | [Handler](app/server.py) · [Run logs](https://github.com/SaurabhRaj-110/FogBridge/actions/runs/50516828709/job/155873102157) |
| API Gateway HTTP API emulation | Served the interface and handled room creation, a delay update, approval, check-in and a separate read of the saved seat. | [HTTP smoke test](infra/smoke.py) |
| Browser replay | Playwright opened independent dispatcher and rider sessions, checked the revised departure and confirmed that both views agreed on the seat count. | [Recorder](infra/record.py) · [Captioned demo](demo/FogBridge.mp4) |

### Reproduce the AWS SAM run

With Docker running and AWS SAM CLI installed, run these commands from the repository root. The local path needs no AWS credentials.

```sh
sam local start-api --warm-containers EAGER --port 3000
```

Open [localhost:3000](http://127.0.0.1:3000). In a second terminal, run the same smoke test used by GitHub Actions.

```sh
python3 infra/smoke.py http://127.0.0.1:3000
```

The test creates a fresh room, checks the change from **22:17 to 22:11**, approves it and verifies one saved check-in. Restarting the container can clear local state. To regenerate the video on GitHub, choose **Actions → Record AWS SAM replay → Run workflow**.

<details>
<summary><strong>Optional cloud deployment · API Gateway, Lambda, DynamoDB and CloudWatch</strong></summary>

The [AWS SAM template](template.yaml) defines the following deployment in Mumbai (`ap-south-1`).

| Resource | Configuration |
|---|---|
| Amazon API Gateway | Public HTTP API serving the frontend and `POST /api` on one origin. Target rate of 8 requests per second with a burst of 16. |
| AWS Lambda | Python 3.12, 256 MB of memory and an eight-second timeout. |
| Amazon DynamoDB | On-demand table with strongly consistent reads, conditional writes and expiry through TTL. |
| AWS Identity and Access Management | The function's table permissions are restricted to `GetItem` and `PutItem` on the room table. |
| Amazon CloudWatch Logs | Function logs with seven-day retention. The cloud handler records the action, revision and decision for mutations. |

**CloudShell.** From a checkout of the project, run the [deployment script](deploy.sh) with permission to deploy CloudFormation resources and create and pass the Lambda role.

```sh
bash deploy.sh
```

The script packages the source, validates the template, creates or updates `fogbridge-winter-2026`, prints the endpoint and runs a smoke test. Check the stack name before deployment.

**CloudFormation console.** Upload [FogBridge.yaml](demo/FogBridge.yaml) as a standard stack in Mumbai. Review the IAM role, acknowledge role creation and open **Outputs → Url** after the stack completes. Regenerate the single-file template after source changes with `python3 infra/pack.py`.

**Costs and cleanup.** The public endpoint can incur usage charges. Throttling does not cap spending. Close unused clients and remove the stack when its rooms and logs can be discarded.

```sh
aws cloudformation delete-stack --stack-name fogbridge-winter-2026 --region ap-south-1
```

</details>

## Try the two-window demo

For the quickest full local setup, use Python 3.10 or later. The standard library is sufficient.

```sh
git clone https://github.com/SaurabhRaj-110/FogBridge.git
cd FogBridge
python3 app/server.py
```

1. Open [localhost:8080](http://127.0.0.1:8080) in **Dispatch**. Choose **Share rider link** and open it in a private window on the same computer.
2. In **Analysis**, move the slider to 22:20. Compare the extra boardings with the additional waiting time.
3. Return to **Dispatch**, select **Add 15 min of fog**, then **Approve departure**.
4. In **Rider view**, Rider 17 sees the fallback instructions. Select Rider 1 and check in. Dispatch should show one claimed seat within four seconds.
5. Reset and try a stale update, a different cutoff or a one-seat shuttle.

For a single-tab walkthrough, [download the standalone HTML](https://github.com/SaurabhRaj-110/FogBridge/raw/refs/heads/main/demo/FogBridge-preview.html) and open it in a browser. It runs the model in JavaScript without a server, shared state or AWS execution.

## How the decision works

The [optimizer](app/engine.py) considers every departure minute from 22:00 through the cutoff. Each incoming group has four possible gate arrival times. With two groups, that gives **16 arrival combinations per minute**, or **336 evaluations** for the default 21 departure options.

| Update quality | Possible offsets from gate estimate | Corresponding probabilities |
|---|---|---|
| Fresh | −2, 0, +2, +5 minutes | 15%, 50%, 25%, 10% |
| Stale | 0, +5, +12, +22 minutes | 15%, 25%, 35%, 25% |

For each combination, ready riders board in arrival order until the shuttle fills. One rider waiting one minute contributes one rider-minute. The model assigns a missed pickup a penalty of 40 equivalent minutes.

**Scenario cost = total waiting minutes of riders who board + 40 × riders left behind**

FogBridge weights each scenario by its probability and recommends the minute with the lowest expected cost. Ties favour the earlier departure. The coordinator makes the final decision. The displayed readiness percentage estimates arrival at the gate, not seat availability.

### What happens when two riders claim the last seat?

Each update includes the room revision the client last saw. The server accepts a change only if that revision still matches. A competing request receives HTTP 409 and refreshes its view. The [local concurrency test](tests/test_app.py) sent eight claims for one seat. **One succeeded and seven returned conflicts.**

The local implementation uses SQLite. The cloud implementation uses a conditional DynamoDB `PutItem`. A test double checks the DynamoDB request logic. The coordinator token is stored as a hash on the server. Anyone with a rider link can check in a simulated rider. Rooms expire after 24 hours, and passenger identity is not verified.

## Benchmark results

Across **1,000 synthetic trips**, FogBridge averaged **85.37 rider-minutes of waiting** versus **193.88** for a capped 15-minute hold. Average boardings were similar, at 15.40 and 15.28 respectively.

| Policy | Mean hold (min) | Mean riders aboard | Mean wait (rider-min) | Mean cost ↓ |
|---|---:|---:|---:|---:|
| Leave immediately | 0.00 | 12.00 | 0.00 | 439.36 |
| Hold 15 minutes, capped at cutoff | 14.76 | 15.28 | 193.88 | 501.88 |
| Hold until cutoff | 23.48 | **17.52** | 343.26 | 561.98 |
| **FogBridge** | 6.30 | 15.40 | 85.37 | **388.81** |

Waiting until the cutoff carried the most riders. The capped 15-minute policy beat FogBridge on cost in **110 of 1,000 trips**. The [benchmark](benchmark.py) varies capacity, cutoff and group size, so these averages cover more than the Gate 2 example.

The simulation draws outcomes from the same delay distributions used by the optimizer. The groups are assumed to be independent, although fog may delay both trains together. Field testing would need measured transfer times, correlated delays and a missed-ride penalty agreed with riders and transport staff.

## Tests and documentation

Run the [verification suite](verify.sh) with Python 3.10+, Node.js 18+, Bash and `diff`. Stop any existing server on port 8080 first.

```sh
bash verify.sh
```

The suite runs nine Python tests, compares the seeded benchmark with the [saved results](docs/results.md), builds the cloud template and checks the HTTP API and [UI event handlers](tests/ui.cjs). The separate SAM recording workflow exercises the browser with Chromium.

[Project write-up](docs/writeup.md) · [Demo script](docs/demo.md) · [Application source](app/) · [Infrastructure tools](infra/)

## Credits and disclosure

The [Winter Hacks](https://www.wemakedevs.org/aws/winter) Fog Mode prompt inspired the shared shuttle scenario. All journeys and rider identities are fictional.

ChatGPT with OpenAI Codex contributed extensively to the concept, implementation, original SVG artwork, tests, AWS infrastructure, recording workflow and documentation. The decision engine uses deterministic scenario enumeration. It requires no pretrained model or external AI service.

The project uses Python, SQLite, AWS SAM CLI and the Lambda runtime’s Boto3 SDK. The recording workflow uses Playwright, Chromium and FFmpeg. AWS SAM CLI, Boto3 and Playwright are licensed under Apache-2.0. Chromium and FFmpeg retain their respective licenses.
