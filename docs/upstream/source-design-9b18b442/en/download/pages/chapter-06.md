# Why isn't the request queued again as soon as capture finishes?

Review copy

## When are completed results processed?

A request might seem ready for immediate reuse after capture, but even a result that was not canceled must be processed in the event loop before the session decides whether to reuse it.

```mermaid
flowchart TB
  v1["Completion notification"]
  v2["Cancellation check"]
  v3["Return on cancellation"]
  v4["Event loop processing"]
  v5["Existing processing limit <br/>check"]
  v6["Return at limit"]
  v7["Per-stream results and sink"]
  v1 -->|"Checks cancellation"| v2
  v2 -->|"Returns if canceled"| v3
  v2 -->|"Schedules processing if not <br/>canceled"| v4
  v4 -->|"Starts processing and <br/>checks the limit"| v5
  v5 -->|"Returns if a nonzero limit <br/>has already been reached"| v6
  v5 -->|"Processes if the limit is 0 <br/>or has not been reached"| v7
```

When saving multiple streams to files, the session reads information from each buffer and passes the request to the file sink. The file sink attempts to write each stream but returns true even after logging a failure, so its return value alone does not establish that saving succeeded.

## What happens if the sink retains the request?

If the sink indicates that it retains the request, the session does not reuse it immediately. When the sink signals its release, a separate callback attempts to reuse it.

```mermaid
flowchart TB
  v1["Result processing"]
  v2["Sink return value"]
  v3["Processing count increment <br/>and limit check"]
  v4["Completion signal and return"]
  v5["Return if retained"]
  v6["Immediate reuse"]
  v7["Sink release signal"]
  v8["Release callback reuse with <br/>buffers retained"]
  v1 -->|"Checks the sink if present"| v2
  v2 -->|"Records the return value <br/>and checks the limit"| v3
  v1 -->|"Checks the limit if there <br/>is no sink"| v3
  v3 -->|"Signals completion if a <br/>nonzero limit is reached"| v4
  v3 -->|"Returns if the limit is not <br/>reached and the sink <br/>retains the request"| v5
  v3 -->|"Reuses the request if the <br/>limit is not reached and <br/>the sink does not retain it"| v6
  v2 -->|"May signal release <br/>separately, depending on <br/>the sink implementation"| v7
  v7 -->|"Calls the callback"| v8
```

The file sink returns true even when it logs a write failure, so the session attempts immediate reuse if this result does not reach the processing limit. If another sink returns false, reset may be deferred while it retains the existing result, but whether and when it sends a release signal depends on its implementation. A processing limit of 0 imposes no count limit. If this result reaches a nonzero limit, the session signals completion and returns regardless of the sink's return value. Even after that, if the sink sends a release signal, the separate callback always calls reuse with buffers retained without checking the processing count; the queue function's separate limit check still applies.

## Does reuse always trigger another capture?

A reset request is not passed to the camera if the nonzero queue count limit has been reached.

```mermaid
flowchart TB
  v1["Immediate reuse path"]
  v2["Release callback path"]
  v3["Reset with buffers retained"]
  v4["Queue count check"]
  v5["Return success at limit"]
  v6["Control merge and count <br/>increment"]
  v7["Camera queue call"]
  v1 -->|"Resets the request"| v3
  v2 -->|"Resets the request"| v3
  v3 -->|"Attempts to queue"| v4
  v4 -->|"Returns if a nonzero limit <br/>is reached"| v5
  v4 -->|"Continues if the limit is 0 <br/>or has not been reached"| v6
  v6 -->|"Passes the request to the <br/>camera"| v7
```

Reset clears the previous input controls and request result metadata even when buffers are retained, so consume any needed results first. A limit of 0 imposes no queue count limit, but when a nonzero limit is reached, the function returns 0 without calling the camera. Otherwise, it merges controls if a script is present, increments the count, and calls the camera. The count is not rolled back if the camera call fails, and neither reuse path checks the return value.

## What changes when using fences or Python?

When using fences, avoid reuse with buffers retained, and separately check the path for preparing the request again and its synchronization conditions.

```mermaid
flowchart TB
  v1["C++ reuse choice"]
  v2["Default reuse"]
  v3["Clear buffer map"]
  v4["Retain buffers choice"]
  v5["Fence usage restriction"]
  v6["Separate request preparation"]
  v7["Fence check"]
  v8["Immediate preparation <br/>complete"]
  v9["Fence signal wait"]
  v10["Preparation complete after <br/>signals"]
  v11["Timeout cancellation"]
  v12["Preparation complete after <br/>cancellation"]
  v1 -->|"Selects the default"| v2
  v2 -->|"Clears associations"| v3
  v1 -->|"Selects buffer retention"| v4
  v4 -->|"Restricts use with fences"| v5
  v5 -->|"Distinguishes this from <br/>separate preparation"| v6
  v6 -->|"Checks for fences"| v7
  v7 -->|"Signals completion if there <br/>are no fences"| v8
  v7 -->|"Waits if fences are present"| v9
  v9 -->|"Signals completion when all <br/>fences signal"| v10
  v9 -->|"Cancels when a nonzero <br/>timeout expires"| v11
  v11 -->|"Signals completion after <br/>cancellation"| v12
```

The documentation says not to use ReuseBuffers with fences because fences are not reused. The session's release callback always uses this flag, so using fences requires considering a separate path that adds buffers and fences again instead of using this path as is. During preparation, completion is signaled immediately if there are no fences; otherwise, it waits for them to signal. A timeout of 0 creates no timer. When a nonzero timeout expires, it cancels and then signals preparation complete. The Python binding does not expose a fence argument and only calls reuse with buffers retained, so check how your API handles fences and returns after cancellation.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
