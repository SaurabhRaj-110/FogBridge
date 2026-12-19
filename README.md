# FogBridge

**When the train gets later, should the last shuttle leave earlier?**

At 22:00, twelve riders are waiting at Gate 2. Four are arriving from Lucknow and eight from Delhi. Dispatch has twenty minutes to decide. FogBridge recommends 22:17. A fifteen-minute delay hits the Delhi train and the answer changes to **22:11**. Even the earliest arrival for that group now misses the cutoff. Dispatch can focus on getting those eight riders a backup instead of waiting in vain.

Winter Hacks 2026 · Bharat Builds Tour · SaurabhRaj-110 and Saloni-0908

This is a synthetic trip simulator. It does not access live railway information, book transport or send a vehicle.

## Watch and inspect

[Watch the 2:24 captioned replay](https://github.com/SaurabhRaj-110/FogBridge/raw/refs/heads/main/demo/FogBridge.mp4) · [Download the offline preview](https://github.com/SaurabhRaj-110/FogBridge/raw/refs/heads/main/demo/FogBridge-preview.html) · [AWS SAM run](https://github.com/SaurabhRaj-110/FogBridge/actions/runs/50516828709) · [Single-file AWS template](demo/FogBridge.yaml)

The replay runs the actual Lambda handler using AWS SAM CLI in Docker on a GitHub runner. It uses SQLite for local persistence. The cloud stack targets DynamoDB and is packaged separately. The offline HTML is a single-tab preview with no network access. Download it and open it in a browser.

To reproduce the local video, choose **Actions → Record AWS SAM replay → Run workflow**. The job starts SAM with a warm container, tests the API and records the two views with Playwright. It includes a log excerpt from that run. No AWS keys are required. The separate Record deployed demo workflow requires a working AWS endpoint.

## Try it in one minute

Run from the repository root with Python 3.10+.

```sh
python3 app/server.py
```

Open http://127.0.0.1:8080. No account, package install or keys needed locally.

1. In Dispatch, check the baseline of 22:17. Open Analysis and move the slider to 22:20. Compare expected boardings and wait time.
2. Copy the rider link and open it in a private window. On localhost both windows must be on the same computer. On AWS a second device works.
3. Click **Add 15 min of fog**. The recommendation changes to 22:11. The Delhi group has zero modelled probability of reaching the gate by that time.
4. Approve the plan. Rider 17 sees a backup instruction. Switch to Rider 1 and check in. Return to Dispatch and look for one claimed seat within four seconds.
5. Reset. Try stale data, a smaller bus or a different cutoff. To demonstrate contention, set capacity to one, approve, then try two riders in separate windows.

## Run on AWS

The AWS SAM template provisions API Gateway HTTP API, one Python Lambda, a DynamoDB table and seven-day function logs. The Lambda role can read and conditionally write the room table. The service uses one origin, including for the UI. No API keys belong in the browser.

**One-file option.** Run `python3 infra/pack.py` or use the supplied FogBridge.yaml. In CloudFormation in Mumbai, create a standard stack by uploading that template, name it `fogbridge-winter-2026`, review the resources and IAM role, acknowledge IAM creation and create the stack. Open the Url output after CREATE_COMPLETE. The template embeds all sources directly. No artifact bucket is needed.

**CloudShell option.** Upload and unzip the source archive. From the directory containing deploy.sh, run the command below with AWS permissions for CloudFormation, SAM transformation, IAM role creation and passing, API Gateway, CloudWatch Logs, Lambda and DynamoDB.

```sh
bash deploy.sh
```

The script validates the template with AWS, deploys to ap-south-1 and runs an HTTP smoke test against a fresh room. It prints the demo URL and the command for viewing recent logs. Run it again to update this project's stack. Check the stack name is available before the first run. A stack on ROLLBACK_COMPLETE needs investigation before retrying.

The endpoint is public and incurs usage-based costs. Rate targets of 8 requests per second with burst 16 are for a small demo and do not cap billing. Every visible client polls once per four seconds. Close idle tabs. When judging is complete, delete this stack only if its demo rooms and logs can be discarded.

```sh
aws cloudformation delete-stack --stack-name fogbridge-winter-2026 --region ap-south-1
```

## Architecture

```mermaid
flowchart TD
  C[Dispatch] --> G[API Gateway]
  R[Rider] --> G
  G --> L[Python Lambda]
  L --> P[Enumerate arrival cases]
  P --> D[Lowest cost minute]
  D --> L
  L --> T[DynamoDB conditional writes]
  L --> W[CloudWatch request logs]
```

The web client sends JSON to POST /api. The supported actions are new, read, edit, approve, claim and reset. New returns a random room capability and a separate coordinator token. Only its hash is stored server-side. A rider link contains the room identifier in a URL fragment. Viewing and claiming a simulated rider are intentionally available to anyone holding that link. Only the coordinator can edit, approve or reset. Rooms logically expire after 24 hours. DynamoDB TTL removes expired records asynchronously. Local SQLite retains expired data until the local file is removed.

On each mutation the backend verifies the last revision. One DynamoDB PutItem with a condition on the old revision commits the complete new room. An outdated request gets HTTP 409 and the browser refreshes. This prevents two successful claims for the final seat. A change to trip inputs revokes approval. The first seat claim locks the trip inputs until reset. Check-in is an assertion of actual presence, which can supersede the model estimate. There is no passenger identity verification or geofence.

## Decision model

All times are integer minute offsets from 22:00. The input is estimated readiness at the gate, including the walk. Each arriving group has four possible offsets from the entered time.

| Feed | Offsets in minutes | Probabilities |
|---|---|---|
| Fresh | −2, 0, 2, 5 | 15%, 50%, 25%, 10% |
| Stale | 0, 5, 12, 22 | 15%, 25%, 35%, 25% |

The model clamps negative readiness to zero. It enumerates the 16 independent combinations at every minute through the cutoff. In each case, board ready riders in order up to capacity. Score the total waiting minutes of those boarding plus 40 minutes per missed rider. Minimize the probability-weighted score, breaking ties in favour of earlier departures. The synthetic penalty represents a policy choice. The result is exact for these discrete scenarios up to rounding at 0.001 cost units. The uncertainty assumptions have no field calibration. A common fog bank could correlate both groups.

## Evidence and limitations

Run `python3 benchmark.py` for the [full benchmark](docs/results.md). Across 1,000 seeded synthetic journeys, expected-cost dispatch averaged 15.40 riders and 85.37 rider-minutes of waiting, compared with 15.28 and 193.88 for a capped 15-minute wait. The fixed wait beat our cost in 110 journeys. Waiting to the cutoff carried more riders on average at the expense of longer waits. A different penalty can change the preferred policy.

The generator draws outcomes from the same distribution the solver assumes. This validates behavior under those assumptions. It cannot establish real-world accuracy, a safety improvement or passenger savings. The campus desk is a suggested next step. A staffed fallback and actual confirmation would be essential before use.

## Verify

```sh
# Python 3.10+, Node 18+, Bash, diff. Stop any server on port 8080 first.
bash verify.sh
# Test a deployed instance
python3 infra/smoke.py https://YOUR_API_ID.execute-api.ap-south-1.amazonaws.com
```

The suite covers the policy, expiry, role checks, invalid requests, version conflicts, a concurrent final-seat race, API Gateway events and a DynamoDB test double. The Node harness exercises UI event handlers with a minimal DOM and the real local server. It does not test layout. The deployed smoke test exercises the cloud persistence path.

## Source map

- app/engine.py contains the state transitions and optimizer.
- app/server.py provides the HTTP handler, Lambda adapter and persistence.
- app/index.html, app/style.css, app/app.js and app/night.svg form the UI.
- template.yaml and infra/pack.py build the AWS stack. The deployment script and tests use the same Python logic.
- infra/preview.py generates a standalone single-tab preview using a separate JavaScript version of the model. It does not provide persistence, AWS receipts or sharing.
- infra/record.py captures the deployed application with captions. See [demo instructions](docs/demo.md).

## Credits and tools

The starting inspiration was the Fog Mode prompt in the [Winter Hacks brief](https://www.wemakedevs.org/aws/winter). The project focuses on a shared shuttle decision. All arrival data, routes and rider identities are fictional. ChatGPT with OpenAI Codex was used extensively for concept development, implementation, original SVG artwork, tests, AWS infrastructure and documentation. The application uses Python standard library modules and the Lambda runtime’s Boto3 SDK (Apache-2.0). AWS SAM is the deployment framework (Apache-2.0). Optional recording uses Playwright (Apache-2.0), Chromium and FFmpeg under their respective licenses. No external assets or pretrained models are included.
