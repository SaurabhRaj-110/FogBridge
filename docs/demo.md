# FogBridge demo • target 2 minutes 40 seconds

The included [captioned recording](../demo/FogBridge.mp4) runs for 2:24 with AWS SAM CLI and SQLite. To narrate that version, use the local proof statement below instead of claiming any cloud execution. The timing below is for a separate narrated take.

**Local proof statement** — “We ran the actual Lambda handler with the open-source AWS SAM CLI. Here are the request IDs from this replay. Our local database is SQLite. Our cloud template switches to conditional writes on DynamoDB. When eight test clients requested the last seat, one succeeded and seven received conflicts.”

For a live cloud take, record the deployed version. Reset the room. Keep a private window open with the shared rider link, Rider 17 selected. Enlarge UI text for a laptop screen. Hide credentials, unrelated tabs and personal data. Use this narration only for features shown working.

### 0:00–0:16 • Dispatch

“It’s ten at night at Kanpur Central. Twelve students are waiting on the last campus shuttle. Twelve more are still on trains. The driver has twenty minutes. What if a train getting later means the shuttle should leave earlier?”

### 0:16–0:37 • Timeline and analysis

“This is FogBridge. We’ve simulated a winter evening so we can replay the exact same disruption. We include walking time in the gate estimate. Four riders should be ready at ten oh nine, and eight more at ten fifteen.”

Show Gate 2 and move the Analysis slider to the cutoff.

### 0:37–0:58 • Compare waiting and boarding

“At ten twenty, all twenty-four make this simulated pickup, but the group spends over three hundred rider-minutes waiting. FogBridge suggests ten seventeen. It tests every departure minute against sixteen arrival scenarios, charging forty equivalent minutes for each missed ride. That penalty is an assumption the campus should review.”

### 0:58–1:21 • Return to Dispatch and add 15 minutes of fog

“Watch the departure time. The Delhi train slips by fifteen minutes. Now the shuttle should leave six minutes earlier. Even in our most optimistic case, those eight students reach the gate after the hard cutoff. We can still give the Lucknow group a ninety percent chance of getting there.”

### 1:21–1:43 • Approve and switch to the private rider window

“The coordinator approves ten eleven. Rider seventeen sees a clear instruction to request help at the campus desk. We don’t promise a ride that hasn’t been booked. Rider one is already at the gate and checks in. Dispatch now shows one claimed seat.”

### 1:43–2:08 • Show the real AWS receipt and corresponding CloudWatch log

“API Gateway invokes our Python Lambda. Here’s the request ID and the DynamoDB write. Each change checks the previous room version. If two riders claim the last seat together, only one can update it. We tested this locally with eight simultaneous attempts. One succeeded and seven received conflicts.”

Show the receipt before refreshing. In the log group, filter by the captured request ID. Leave out the log claim if unavailable.

### 2:08–2:30 • Show docs/results.md

“Across a thousand synthetic trips, our policy averaged eighty-five rider-minutes of waiting, compared with one hundred ninety-four for a fixed fifteen-minute hold. Average boardings were similar. The fixed rule still scored better in a hundred and ten trips. Real deployment needs local arrival data.”

### 2:30–2:40 • Return to Dispatch

“FogBridge gives the driver a departure time, the coordinator a reason, and the students who need another ride an earlier warning.”

## Optional automatic captioned cut

In GitHub Actions, choose Record deployed demo, Run workflow, and paste the AWS API URL. Download the recording artifact after success. Or run locally with Python 3.10+, FFmpeg with libx264, and the dependencies below.

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 infra/record.py https://YOUR_API_ID.execute-api.ap-south-1.amazonaws.com
```

The recorder creates a silent sequence of captioned screen captures of real app states, approximately two and a half minutes. It requires a live AWS deployment. Check every frame, add your own voice if desired and keep the final cut strictly below three minutes. Do not mix the timestamps above with the shorter automatic cut. Upload to YouTube public or unlisted and test the link in a signed-out browser.
