# Why isn't a completed capture request immediately requeued?

Review copy

## Why wait for buffers after completion?

A completed capture request is not immediately requeued if the sink is still using its buffers.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["Check results"]
  v3["Sink holds request"]
  v4["Awaiting reuse"]
  v1 -->|"Check results if the limit <br/>has not yet been reached"| v2
  v2 -->|"Sink may hold the request"| v3
  v3 -->|"Defer while held"| v4
```

Once the buffers are filled and the request completes, you might expect to capture again immediately. But the sink may hold the request even after the session reads the results, so capture completion and buffer availability must be considered separately. If the capture limit has already been reached when processing begins, the session returns before reading the results.

## Why defer the completion callback to the event loop?

Lengthy processing in the completion callback can block the CameraManager thread, affecting internal camera pipeline processing and real-time performance. The design document recommends avoiding prolonged blocking of this thread.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["CameraManager thread"]
  v3["Event loop"]
  v4["Completed request processing"]
  v1 -->|"Runs on this thread"| v2
  v1 -->|"Defers uncancelled requests"| v3
  v3 -->|"Processes later"| v4
```

The current cam session ignores cancelled requests and defers processing of other completed requests to the event loop. Even with deferred processing, buffers cannot be reused while the sink holds the request; when it releases the request depends on the sink implementation.

## What happens when the sink releases a request?

If the sink indicates that it holds the request, the session waits for a release signal and then attempts to reuse it.

```mermaid
flowchart TB
  v1["Completion processing"]
  v2["Sink returns false"]
  v3["Release signal"]
  v4["Reuse attempt"]
  v5["No sink or sink returns true"]
  v6["Normal-path reuse attempt"]
  v1 -->|"Proceeds if the sink holds <br/>the request"| v2
  v2 -->|"Waits for a later signal"| v3
  v3 -->|"Triggers release handling"| v4
  v1 -->|"Proceeds if the sink does <br/>not hold the request"| v5
  v5 -->|"Proceeds if the capture <br/>limit has not been reached"| v6
```

The session ignores cancelled completed requests and defers processing of the rest to the event loop. During processing, it calculates FPS from the first buffer's timestamp, reads each buffer's sequence and bytes used per plane, and prints request metadata if the option is enabled. If the sink's processRequest returns false, normal completion processing does not immediately requeue the request. Instead, sinkRelease attempts reuse when the requestProcessed signal connected at startup arrives. If there is no sink or it returns true, and the capture limit has not been reached, the normal path attempts reuse immediately. Check the sink implementation to see when it actually emits the signal.

## Capture and submission counts have separate limits

When the capture limit is reached, normal completion processing signals completion and returns. A separate queue limit also applies to submission attempts on the release path.

```mermaid
flowchart TB
  v1["Increment completion count <br/>after sink processing"]
  v2["Capture limit reached"]
  v3["Emit captureDone and return"]
  v4["Reuse after sink release"]
  v5["Queue limit check"]
  v6["Camera submission attempt"]
  v1 -->|"Proceeds when a nonzero <br/>limit is reached"| v2
  v2 -->|"Signals completion"| v3
  v4 -->|"Checks before submission"| v5
  v5 -->|"Allows submission if the <br/>limit is zero or not yet <br/>reached"| v6
```

Even if the sink holds the request, the session increments the completion count after sink processing and result output. When a nonzero capture limit is reached, it emits captureDone and returns from normal completion processing. If the sink later sends a release signal, sinkRelease attempts to reuse and queue the request without checking the completed capture count, but does not submit it to the camera if the queue count has reached or exceeded the limit. If the limit is zero, neither limit check applies. The queue count is incremented before the camera submission call, so it cannot be assumed to count successful submissions.

## Request results and controls are cleared even when buffers are retained

ReuseBuffers resets the request state needed for the next submission while retaining the existing stream-to-buffer associations.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["ReuseBuffers"]
  v3["Retain buffer associations"]
  v4["Clear controls and result <br/>metadata"]
  v5["Fence usage path"]
  v6["Default and buffer <br/>reattachment"]
  v1 -->|"Resets for reuse"| v2
  v2 -->|"Retains associations"| v3
  v2 -->|"Clears previous values"| v4
  v5 -->|"Consider reattaching with <br/>required fences"| v6
```

Treating the request and buffers as having the same state cannot explain how existing buffers are reused while previous controls and result metadata are cleared. An empty buffer map does not acquire new buffers, and this does not establish whether the buffer's own frame metadata is cleared. The specification says not to use this flag with fences, so consider resetting with Default and reattaching the buffers with the necessary fences. If a buffer still has an earlier fence, retrieve it first. Controls needed for the next submission must be prepared again. If the session has a script and the queue limit has not been exceeded, it merges the values corresponding to the current queue count. See the next chapter on IPA exchanges for how each frame's settings and results are produced.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`Documentation/guides/application-developer.rst`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/Documentation/guides/application-developer.rst)

Automated checks only. Human review pending.
