# Why isn't the same request queued again after capture completes?

Review copy

## When do completion and reuse diverge?

After capture completes, results may be consumed and the request resubmitted at different times.

```mermaid
flowchart TB
  v1["Allocator"]
  v2["Request and stream map"]
  v3["Buffer completion"]
  v4["Completion callback"]
  v5["Event loop"]
  v6["Cancelled request"]
  v1 -->|"Provides buffers"| v2
  v2 -->|"Tracks pending buffers"| v3
  v3 -->|"Allows request completion <br/>after all buffers complete"| v4
  v4 -->|"Defers processing unless <br/>cancelled"| v5
  v4 -->|"Returns if cancelled"| v6
```

The session allocator owns the buffers, and the request points to a buffer for each stream. As each buffer completes, it leaves the pending set and its link to the request is cleared, but the request's map remains. Treating request completion and result consumption as one step cannot account for cancelled requests or requests whose processing is deferred to the event loop.

## What happens when the sink holds a request?

If the sink chooses asynchronous processing, the session counts the completion but does not immediately reuse the request.

```mermaid
flowchart TB
  v1["Event loop entry"]
  v2["Capture limit check"]
  v3["Early return"]
  v4["Result and sink processing"]
  v5["Completion count increment"]
  v6["Completion signal"]
  v7["Normal reuse"]
  v8["Processing completion and <br/>release callback"]
  v9["Queue limit check"]
  v10["stop during processing"]
  v11["Synchronous request release"]
  v1 -->|"Enters"| v2
  v2 -->|"Returns if a nonzero limit <br/>is already reached"| v3
  v2 -->|"Consumes results if there <br/>is no limit or it has not <br/>been reached"| v4
  v4 -->|"Increments after output"| v5
  v5 -->|"Signals and returns if this <br/>completion reaches a <br/>nonzero limit"| v6
  v5 -->|"Reuses if there is no limit <br/>or it has not been reached, <br/>and the sink is absent or <br/>returns true"| v7
  v4 -->|"Signals and calls the <br/>callback when processing of <br/>a request held after <br/>returning false finishes"| v8
  v8 -->|"Resets and checks the <br/>request"| v9
  v7 -->|"Resets and checks the <br/>request"| v9
  v4 -->|"stop may be called while <br/>the request is held after <br/>returning false, before <br/>processing completes"| v10
  v10 -->|"Requires the sink to <br/>release the request <br/>synchronously"| v11
```

The sink receives the entire request. For synchronous processing, it must return true and not access the request afterward. For asynchronous processing, it returns false, temporarily holds the request, and emits requestProcessed when processing finishes. If stop is called first, it must release the request synchronously. After calling the sink, the session prints information and optional metadata and increments the count. If this completion reaches the limit, it emits the completion signal and returns before normal reuse, regardless of whether the sink holds the request. A later release callback does not recheck the completion count, but it does pass through a separate queue limit check.

## Why isn't a reused request submitted?

Even after the request is reset, the camera queue call is skipped if the queue count limit has been reached.

```mermaid
flowchart TB
  v1["Normal reuse or reuse after <br/>release"]
  v2["Reset retaining buffers"]
  v3["Queue limit check"]
  v4["Skipped submission"]
  v5["Script control merge"]
  v6["Queue count increment"]
  v7["Camera queue call"]
  v1 -->|"Resets the request"| v2
  v2 -->|"Calls the queue function"| v3
  v3 -->|"Returns 0 if a nonzero <br/>limit is reached"| v4
  v3 -->|"Optionally merges controls <br/>if there is no limit or it <br/>has not been reached"| v5
  v5 -->|"Increments after merging"| v6
  v6 -->|"Submits and returns the <br/>result"| v7
```

A reset that retains buffers reconnects the buffers to the request through its map and adds the buffers to the pending set, and clears input controls and request result metadata. If the limit is 0 or has not been reached, it merges controls for the current queue count with overwrite if a script exists, then increments the count and submits the request. The count remains incremented even if submission fails, neither reuse path checks the return value, and the 0 returned when the limit is reached does not mean a submission occurred.

## What must change when using fences?

For buffers that use fences, perform a default reset instead of a reset that retains buffers, then register the buffers and any required fences again.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["Saved streams and buffers"]
  v3["Default reset"]
  v4["Existing fence check"]
  v5["Fence retrieval"]
  v6["Buffer registration"]
  v7["Next submission"]
  v1 -->|"Saves streams and buffers"| v2
  v2 -->|"Clears the map"| v3
  v3 -->|"Checks before registration"| v4
  v4 -->|"Retrieves a fence left <br/>after fence processing <br/>failed"| v5
  v5 -->|"Registers the buffer with <br/>any required fence"| v6
  v4 -->|"Registers the buffer if no <br/>fence remains"| v6
  v6 -->|"Submits the request"| v7
```

A fence prevents hardware from using a buffer until it signals successfully, and a reset that retains buffers does not reuse fences. A default reset clears the request map, so the application must first save the streams and buffers. If a fence remains on a buffer because fence processing failed, the application must retrieve it before registering the buffer again. The test checks cancellation and retrieval of an expired fence and does not requeue that request. In other completion cases, it checks that the fence has already been released before requeuing.

## What should you check next?

Passing a single-stream capture test does not guarantee the entire reuse path.

The capture test checks that the number of successful buffers equals the number of completed requests and that the completion count is at least twice the number of allocated buffers, but it does not verify successful requeuing. Actual sink write failures and release timing, as well as fence timeouts and binding constraints, are outside the provided implementation, so check the relevant implementations and tests next.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
