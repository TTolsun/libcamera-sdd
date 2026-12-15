# Why isn't a completed capture request requeued immediately?

Review copy

## Why wait for the buffer after completion?

A completed capture request is not requeued immediately if the sink is still using its buffer.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["Check results"]
  v3["Sink holds request"]
  v4["Awaiting reuse"]
  v1 -->|"Check results if the limit <br/>has not yet been reached"| v2
  v2 -->|"Sink may hold the request"| v3
  v3 -->|"Defer while the sink holds <br/>it"| v4
```

Once the buffer is filled and the request completes, it is easy to expect another capture immediately. But the sink may hold the request even after the session reads the results, so capture completion and buffer availability must be assessed separately. If the capture limit has already been reached when processing starts, the session returns before reading the results.

## What happens when the sink releases the request?

If the sink indicates that it holds the request, the session waits for a release signal before attempting reuse.

```mermaid
flowchart TB
  v1["Completion handling"]
  v2["Sink returns false"]
  v3["Release signal"]
  v4["Attempt reuse"]
  v5["No sink or sink returns true"]
  v6["Attempt reuse on normal path"]
  v1 -->|"Continue if the sink holds <br/>the request"| v2
  v2 -->|"Wait for the subsequent <br/>signal"| v3
  v3 -->|"Trigger release handling"| v4
  v1 -->|"Continue if the sink does <br/>not hold the request"| v5
  v5 -->|"Continue if the capture <br/>limit has not been reached"| v6
```

The session ignores canceled completed requests and defers the remaining processing to the event loop. During processing, it calculates FPS from the first buffer's timestamp, reads each buffer's sequence and bytes used per plane, and prints request metadata if the option is enabled. If the sink's processRequest returns false, normal completion handling does not requeue the request immediately. Instead, sinkRelease attempts reuse when the requestProcessed signal connected at startup arrives. If there is no sink or it returns true, and the capture limit has not been reached, the normal path attempts reuse immediately. Check the sink implementation to determine when it actually emits the signal.

## Capture and submission counts have separate limits

When the capture limit is reached, normal completion handling signals completion and returns. A separate queue limit also applies to submission attempts on the release path.

```mermaid
flowchart TB
  v1["Increment completion count <br/>after sink processing"]
  v2["Capture limit reached"]
  v3["Emit captureDone and return"]
  v4["Reuse after sink release"]
  v5["Check queue limit"]
  v6["Attempt camera submission"]
  v1 -->|"Continue when a nonzero <br/>limit is reached"| v2
  v2 -->|"Signal completion"| v3
  v4 -->|"Check before submission"| v5
  v5 -->|"Allow if the limit is 0 or <br/>has not been reached"| v6
```

Even if the sink holds the request, the session increments the completion count after sink processing and result output. When a nonzero capture limit is reached, it emits captureDone and returns from normal completion handling. If the sink later sends a release signal, sinkRelease attempts reuse and calls the queue function without checking the completed capture count, but it does not submit to the camera if the queue count is at or above the limit. A limit of 0 disables both limit checks. The queue count increments before the camera submission call, so it cannot be assumed to count successful submissions.

## Request results and controls are cleared even when buffers are retained

ReuseBuffers retains existing stream-to-buffer associations while resetting the request state for the next submission.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["ReuseBuffers"]
  v3["Retain existing buffer <br/>associations"]
  v4["Reset controls and result <br/>metadata"]
  v5["Fence path"]
  v6["Default and buffer <br/>reassociation"]
  v1 -->|"Reset for reuse"| v2
  v2 -->|"Retain associations"| v3
  v2 -->|"Clear previous values"| v4
  v5 -->|"Consider reassociating with <br/>the required fences"| v6
```

Treating the request and its buffers as having the same state cannot explain how existing buffers are reused while previous controls and result metadata are cleared. New buffers do not appear in an empty buffer map, and whether the buffers' own frame metadata is cleared has not been verified here. The specification says not to use this flag with fences, so consider resetting with Default and reassociating the buffers with the required fences. If a previous fence remains on a buffer, it must first be retrieved. Controls needed for the next submission must be prepared again. If the session has a script and the queue limit has not been exceeded, it merges the values corresponding to the current queue count. See the IPA exchange in the next chapter to learn how each frame's settings and results are produced.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
