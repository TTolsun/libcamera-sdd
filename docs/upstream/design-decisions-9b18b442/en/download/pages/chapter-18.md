# Why hasn't request 10's control been applied to frame 9 yet?

Review copy

## Why wait after sending a control?

Once preceding entries have been processed and request 10's immediate control is reached, it waits if the delay threshold is 9 and is merged if the threshold is 10 or higher.

```mermaid
flowchart TB
  v1["Immediate control queue"]
  v2["Front entry sequence check"]
  v3["Merge and remove eligible <br/>entry"]
  v4["Retain entry above threshold"]
  v5["Stop checking later entries"]
  v1 -->|"Check the front entry first"| v2
  v2 -->|"Process if its sequence is <br/>at or below the threshold"| v3
  v3 -->|"Check again if entries <br/>remain"| v2
  v2 -->|"Retain it if its sequence <br/>exceeds the threshold"| v4
  v4 -->|"Do not check later entries"| v5
```

Delayed controls are copied to a separate processing list, while immediate controls remain in the queue. If the front entry's sequence is at or below the threshold, it is merged into the list and removed from the queue. If the same control already exists, the later merged value overwrites it. An entry above the threshold stops the scan, so it may not reach request 10. The original request list remains unchanged, and when the conditions for preparation are met, VC4 passes the processing list as an argument to IPA preparation.

## Do controls cause algorithm processing to be skipped?

Algorithm processing is not skipped if the current processing list contains controls or delayed metadata indicates request controls.

```mermaid
flowchart TB
  v1["IPA preparation"]
  v2["Current and delayed control <br/>check"]
  v3["Continue processing"]
  v4["Remaining skip conditions"]
  v5["Merge previous metadata"]
  v1 -->|"Check control state"| v2
  v2 -->|"Continue processing if <br/>either contains controls"| v3
  v2 -->|"Check remaining conditions <br/>if neither contains controls"| v4
  v4 -->|"Merge if all conditions are <br/>met"| v5
  v4 -->|"Continue processing if any <br/>condition is not met"| v3
```

Even if neither contains controls, processing is skipped only if there is a previous execution time, the initial period with an invalid frame count has passed, the elapsed time is less than 90 percent of the minimum frame duration, and HDR has not changed. In that case, previous metadata is copied and merged, and statistics algorithm processing is deferred, but AGC preparation is still called.

## Does preparation stop if the statistics buffer is missing?

If inline statistics cannot find a buffer to process, only the internal statistics call returns early; the preparation caller continues.

```mermaid
flowchart TB
  v1["Inline IPA preparation"]
  v2["Statistics processing check"]
  v3["Statistics buffer lookup"]
  v4["Return on lookup failure"]
  v5["Process buffer on lookup <br/>success"]
  v6["Current AGC state check"]
  v7["AGC processing and delayed <br/>control signal"]
  v8["Statistics complete signal"]
  v9["Resume preparation"]
  v10["Inline metadata report"]
  v11["Preparation complete signal"]
  v1 -->|"Check in the statistics call"| v2
  v2 -->|"Look up the buffer if <br/>processing is needed"| v3
  v3 -->|"Return if no buffer is found"| v4
  v3 -->|"Process the buffer if found"| v5
  v5 -->|"Check after processing"| v6
  v2 -->|"Check AGC state if <br/>processing is not needed"| v6
  v6 -->|"Run if state is present"| v7
  v7 -->|"Then emit the signal"| v8
  v6 -->|"Emit the signal even if <br/>state is absent"| v8
  v4 -->|"Return to the caller"| v9
  v8 -->|"Return to the caller"| v9
  v9 -->|"Report after conditional <br/>preparation"| v10
  v10 -->|"Then emit the signal"| v11
```

If processing is needed but the lookup fails, subsequent AGC processing and the statistics complete signal are skipped. On the non-inline path, metadata reporting in that function is also skipped. If the lookup succeeds or processing is unnecessary, AGC processing and the delayed control signal run only when the current metadata contains agc.status; the statistics complete signal is emitted even without it. After an early return, the inline caller continues conditional preparation and separate metadata reporting. The report signal's callback merges metadata into the front request in progress, while a separate statistics complete callback sets the IPA completion state. The supplied excerpts do not establish that inline statistics and VC4 are used together.

## Does the request finish when a buffer returns?

The request buffer is completed only if it matches the corresponding stream buffer of the front request. Request completion is checked and invoked separately.

```mermaid
flowchart TB
  v1["Returned stream buffer"]
  v2["Front request buffer <br/>comparison"]
  v3["Request buffer completion"]
  v4["Return to stream for reuse"]
  v5["Enter IPA complete state"]
  v6["Pending buffer check"]
  v7["IPA state check"]
  v8["Explicit request completion"]
  v9["Pipeline retry"]
  v10["Idle state check"]
  v1 -->|"Compare buffers"| v2
  v2 -->|"Complete if they match"| v3
  v2 -->|"Return for reuse if they <br/>differ or no request exists"| v4
  v5 -->|"Invoke the completion check"| v6
  v6 -->|"Check IPA state if no <br/>buffers are pending"| v7
  v7 -->|"Complete the request if IPA <br/>is complete"| v8
  v6 -->|"Retry after the check"| v9
  v8 -->|"Switch to Idle, then retry"| v9
  v9 -->|"Check before starting"| v10
  v3 -->|"Update the pending buffer <br/>state"| v6
```

Buffer completion notifies the application and updates internal tracking, but does not automatically complete the request merely because it is the last buffer. The normal check looks for pending buffers first, then checks IPA completion. Even when waiting for a buffer in the IPA complete state, the retry function is called, but the pipeline does not start because the state is not yet Idle. Without the complete internal tracking implementation, exactly-once completion cannot be established for every path.

## What is returned on timeout?

A timeout cleans up remaining requests and still-attached buffers instead of waiting for the normal completion conditions.

```mermaid
flowchart TB
  v1["Timeout"]
  v2["Enter error state and stop <br/>streams"]
  v3["Remaining request check"]
  v4["Buffer attachment check"]
  v5["Cancel and complete <br/>attached buffer"]
  v6["Skip detached buffer"]
  v7["Buffer checks complete"]
  v8["Explicit request completion"]
  v1 -->|"Enter error state and stop <br/>streams"| v2
  v2 -->|"Start cleanup"| v3
  v3 -->|"Check if the request has <br/>buffers to inspect"| v4
  v3 -->|"Proceed if no buffers <br/>remain to inspect"| v7
  v4 -->|"Process if attached"| v5
  v4 -->|"Skip if detached"| v6
  v5 -->|"Check the next buffer if <br/>any remain"| v4
  v6 -->|"Check the next buffer if <br/>any remain"| v4
  v5 -->|"Proceed after checking all <br/>buffers"| v7
  v6 -->|"Proceed after checking all <br/>buffers"| v7
  v7 -->|"Complete the request"| v8
  v8 -->|"Check the next request if <br/>one remains"| v3
```

After entering the error state and stopping the platform and streams, the code examines each request's buffers. It cancels and completes only buffers that still have a request pointer, so already detached buffers are not completed again during cleanup. After checking all buffers, it explicitly completes the request without waiting for IPA completion.

## What has been verified?

The supplied capture test compares the counts of successful buffers and requests, but does not verify this RPi exception path.

The test reuses one buffer per request on a single vimc stream and checks that the number of successful buffers equals the number of completed requests. No execution results were provided. Next, check control sequence boundaries, missing statistics buffers, and signals emitted on timeout on the actual target platform.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
