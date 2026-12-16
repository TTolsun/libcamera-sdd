# Capture Session Completion and Request Reuse

Review copy

## Sink Buffer Retention and Waiting for Reuse

Even a completed capture request cannot be requeued immediately while the sink is using its buffers.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["Check results"]
  v3["Request held by sink"]
  v4["Waiting for reuse"]
  v1 -->|"Check results if the limit <br/>has not yet been reached"| v2
  v2 -->|"Sink may hold the request"| v3
  v3 -->|"Defer while held"| v4
```

Request completion does not guarantee that its buffers are available for reuse. After reading the results, the session must still account for whether the sink holds the request. If the capture limit has already been reached when processing starts, it returns before reading the results.

## Sink Release Signal and Requeueing Paths

If the sink holds a request, the session attempts to reuse it after receiving a release signal. The diagram below shows where the release and normal paths diverge depending on whether the sink holds the request.

```mermaid
flowchart TB
  v1["Completion handling"]
  v2["Sink returns false"]
  v3["Release signal"]
  v4["Reuse attempt"]
  v5["No sink or sink returns true"]
  v6["Normal path reuse attempt"]
  v1 -->|"Continue if the sink holds <br/>the request"| v2
  v2 -->|"Wait for the signal"| v3
  v3 -->|"Invoke release handling"| v4
  v1 -->|"Continue if the sink does <br/>not hold the request"| v5
  v5 -->|"Continue if the capture <br/>limit has not been reached"| v6
```

The session ignores cancelled completed requests and defers processing the rest to the event loop. During processing, it calculates FPS from the first buffer's timestamp, reads each buffer's sequence and bytes used per plane, and prints request metadata if the option is enabled.

If the sink's processRequest returns false, normal completion handling does not immediately requeue the request. When the requestProcessed signal connected at startup arrives, sinkRelease attempts to reuse it, but the sink implementation must be checked to determine when the signal occurs. If there is no sink or it returns true, the normal path immediately attempts reuse if the capture limit has not been reached.

## Completed Capture Count and Queue Submission Limit

Even after normal completion handling ends because the capture limit was reached, a separate queue limit check applies if the sink releases the request later.

```mermaid
flowchart TB
  v1["Increment completion count <br/>after sink processing"]
  v2["Capture limit reached"]
  v3["Emit captureDone and return"]
  v4["Reuse after sink release"]
  v5["Queue limit check"]
  v6["Camera submission attempt"]
  v1 -->|"Continue when a nonzero <br/>limit is reached"| v2
  v2 -->|"Signal completion"| v3
  v4 -->|"Check before submission"| v5
  v5 -->|"Allow if the limit is 0 or <br/>has not been reached"| v6
```

The session increments the completion count after sink processing and result output, even if the sink holds the request. When a nonzero capture limit is reached, it emits captureDone and returns from normal completion handling.

When sinkRelease later receives the release signal, it attempts to reuse and queue the request without checking the completed capture count. However, it does not submit the request to the camera if the queue count is at or above the limit. A limit of 0 disables both limit checks. Because the queue count increments before the camera submission call, it cannot be assumed to equal the number of successful submissions.

## Completion Callback and Event Loop Processing

A long-running completion callback can block the CameraManager thread, affecting internal camera pipeline processing and real-time performance. The current cam session defers processing of non-cancelled requests to the event loop.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["CameraManager thread"]
  v3["Event loop"]
  v4["Process completed request"]
  v1 -->|"Run on this thread"| v2
  v1 -->|"Defer non-cancelled requests"| v3
  v3 -->|"Process later"| v4
```

The design documentation recommends avoiding prolonged blocking of the CameraManager thread. The current cam session ignores cancelled requests and processes the remaining completed requests later, but deferring processing alone does not make buffers held by the sink available for reuse. The release timing depends on the sink implementation.

## Preserving Buffer Associations and Resetting Request State

Using ReuseBuffers when reusing a request resets its state while preserving existing stream-to-buffer associations.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["ReuseBuffers"]
  v3["Preserve buffer associations"]
  v4["Reset controls and result <br/>metadata"]
  v5["Fence path"]
  v6["Default and buffer <br/>reassociation"]
  v1 -->|"Reset for reuse"| v2
  v2 -->|"Preserve associations"| v3
  v2 -->|"Clear previous values"| v4
  v5 -->|"Consider reassociating <br/>buffers with required fences"| v6
```

ReuseBuffers clears previous controls and result metadata, but does not create new buffers in an empty buffer map. It is not established here whether it also clears the frame metadata on the buffers themselves.

The specification says not to use this flag with fences. Consider resetting with Default and reassociating the buffers with the required fences. If a buffer still has a previous fence, reclaim it first.

Controls needed for the next submission must be prepared again. If the session has a script and the queue limit has not been exceeded, it merges the values corresponding to the current queue count. The next chapter's discussion of IPA exchange explains how each frame's settings and results are produced.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`Documentation/guides/application-developer.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/Documentation/guides/application-developer.rst)

Automated checks only. Human review pending.
