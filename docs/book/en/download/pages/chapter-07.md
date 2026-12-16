# Capture session completion and request reuse

Review copy

## Sink buffer retention and waiting for reuse

A completed capture request is not immediately requeued if the sink is still using its buffers.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["Result inspection"]
  v3["Sink retains request"]
  v4["Waiting for reuse"]
  v1 -->|"Inspect if the limit has <br/>not been reached"| v2
  v2 -->|"Sink may retain the request"| v3
  v3 -->|"Defer reuse while retained"| v4
```

Once the buffers are filled and the request is complete, it is easy to expect another capture immediately. However, the sink may retain the request even after the session reads the results, so capture completion and buffer availability must be considered separately. If the capture limit has already been reached when processing starts, the session returns before reading the results.

## Sink release signal and requeueing paths

When the sink indicates that it has retained a request, the session waits for a release signal before attempting reuse.

```mermaid
flowchart TB
  v1["Completion processing"]
  v2["Sink returns false"]
  v3["Release signal"]
  v4["Reuse attempt"]
  v5["No sink or true return"]
  v6["Normal path reuse attempt"]
  v1 -->|"Continue if the sink <br/>retains the request"| v2
  v2 -->|"Wait for the signal"| v3
  v3 -->|"Trigger release handling"| v4
  v1 -->|"Continue if the sink does <br/>not retain the request"| v5
  v5 -->|"Continue if the capture <br/>limit has not been reached"| v6
```

The session ignores cancelled completed requests and defers processing of the others to the event loop. During processing, it calculates FPS from the first buffer's timestamp, reads each buffer's sequence and bytes used per plane, and prints request metadata if the option is enabled. If the sink's processRequest returns false, normal completion processing does not immediately requeue the request. Instead, sinkRelease attempts reuse when it receives the requestProcessed signal connected at startup. If there is no sink or it returns true, and the capture limit has not been reached, the normal path attempts reuse immediately. Check the sink implementation to determine when it actually emits the signal.

## Capture completion count and queue submission limit

When the capture limit is reached, normal completion processing signals completion and returns. A separate queue limit also applies to submission attempts on the release path.

```mermaid
flowchart TB
  v1["Completion count increment <br/>after sink processing"]
  v2["Capture limit reached"]
  v3["captureDone emission and <br/>return"]
  v4["Reuse after sink release"]
  v5["Queue limit check"]
  v6["Camera submission attempt"]
  v1 -->|"Continue when the nonzero <br/>limit is reached"| v2
  v2 -->|"Signal completion"| v3
  v4 -->|"Check before submission"| v5
  v5 -->|"Allow if the limit is zero <br/>or not yet reached"| v6
```

Even if the sink retains the request, the session increments the completion count after sink processing and result output. When it reaches a nonzero capture limit, it emits captureDone and returns from normal completion processing. If the sink later sends a release signal, sinkRelease attempts reuse and calls the queue function without checking the capture completion count, but does not submit to the camera if the queue count is at or above the limit. Neither limit check applies when the limit is zero. The queue count is incremented before the camera submission call, so it cannot be assumed to count successful submissions.

## Completion callbacks and event loop processing

Lengthy processing in a completion callback can block the CameraManager thread, affecting internal camera pipeline processing and real-time performance. The design documentation recommends avoiding prolonged blocking of this thread.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["CameraManager thread"]
  v3["Event loop"]
  v4["Completed request processing"]
  v1 -->|"Run on this thread"| v2
  v1 -->|"Defer non-cancelled requests"| v3
  v3 -->|"Process later"| v4
```

The current cam session ignores cancelled requests and defers processing of other completed requests to the event loop. Even with deferred processing, buffers cannot be reused while the sink retains the request, and the release timing depends on the sink implementation.

## Preserving buffer associations and resetting request state

ReuseBuffers preserves existing stream-to-buffer associations while resetting request state for the next submission.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["ReuseBuffers"]
  v3["Preserved buffer <br/>associations"]
  v4["Reset controls and result <br/>metadata"]
  v5["Fence usage path"]
  v6["Default and buffer <br/>reattachment"]
  v1 -->|"Reset for reuse"| v2
  v2 -->|"Preserve associations"| v3
  v2 -->|"Clear previous values"| v4
  v5 -->|"Consider reattachment with <br/>required fences"| v6
```

Treating requests and buffers as having the same state cannot explain how existing buffers can be reused while previous controls and result metadata are cleared. An empty buffer map does not gain new buffers, and it is not established here whether the buffers' own frame metadata is cleared. The specification says not to use this flag with fences, so consider resetting with Default and reattaching the buffers with the required fences. If a buffer still has a previous fence, it must first be retrieved. Controls needed for the next submission must be prepared again. If the session has a script and the queue limit has not been exceeded, it merges the values corresponding to the current queue count. See the IPA exchange in the next chapter for how each frame's settings and results are produced.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`Documentation/guides/application-developer.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/Documentation/guides/application-developer.rst)

Automated checks only. Human review pending.
