# How do Android and GStreamer handle completed requests and results?

Review copy

## Completed requests wait their turn

Request completion may not be signaled immediately, even after the last buffer is filled.

```mermaid
flowchart TB
  v1["Last buffer completed"]
  v2["Explicit request completion"]
  v3["Earlier request pending"]
  v4["Completion notification"]
  v1 -->|"Does not automatically <br/>complete the request"| v2
  v2 -->|"Notifies when its <br/>submission-order turn <br/>arrives"| v4
  v3 -->|"Delays later request <br/>notifications while pending"| v4
```

All buffers may be finished, but the handler must explicitly mark the request complete. A completed request waits for notification if an earlier submitted request is still pending; Camera emits the completion signal when its turn arrives. Canceled requests can also be signaled, so the signal alone does not establish successful capture or completion of environment-specific post-processing.

## Android stores settings and results separately

The Android request descriptor stores input settings and result metadata in separate fields.

```mermaid
flowchart TB
  v1["Request descriptor"]
  v2["Input settings"]
  v3["Result metadata"]
  v4["Single-value setEntry"]
  v5["Update existing tag"]
  v6["Add missing tag"]
  v1 -->|"Stores by value"| v2
  v1 -->|"Stores in a separate unique <br/>pointer"| v3
  v2 -->|"Provides metadata operations"| v4
  v3 -->|"Provides metadata operations"| v4
  v4 -->|"Updates if the single <br/>arithmetic or enum value#39;s <br/>tag exists"| v5
  v4 -->|"Adds if the single <br/>arithmetic or enum value#39;s <br/>tag is missing"| v6
```

Treating settings and results as one state makes it hard to tell whether a value for the same tag is an input or a result. When setEntry receives a single arithmetic or enum value, it updates an existing tag with updateEntry or adds a missing tag with addEntry. Arrays and containers have add and update overloads, but the same automatic branching has not been confirmed. Separate fields alone do not reveal tag conversion or how results are generated and delivered.

## Scope of protection for pending post-processing

Android tracks streams needing post-processing in a map and designates a mutex to protect it.

```mermaid
flowchart TB
  v1["Pending post-processing map"]
  v2["Streams needing <br/>post-processing"]
  v3["streamsProcessMutex#95;"]
  v1 -->|"Tracks"| v2
  v3 -->|"Is designated to protect"| v1
```

Result metadata represents result information, while the pending map represents streams needing post-processing. The same protection is not designated for settings, result metadata, or completion state. The declaration alone does not establish actual lock acquisition or post-processing order.

## How does GStreamer hand off completed requests?

GStreamer queues completed requests that match and have not been canceled, then resumes the streaming task.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["Front wrapper in submission <br/>queue"]
  v3["Match check after unlock"]
  v4["Matched and not canceled"]
  v5["Mismatch or cancellation"]
  v6["Insert into completion queue"]
  v7["Unlock"]
  v8["Resume task"]
  v1 -->|"Reads metadata and removes <br/>the wrapper under lock#95;"| v2
  v2 -->|"Unlocks, then checks"| v3
  v3 -->|"Proceeds if matched and not <br/>canceled"| v4
  v3 -->|"Does not enqueue if <br/>mismatched or canceled"| v5
  v4 -->|"Inserts under a separate <br/>lock#95; acquisition"| v6
  v6 -->|"Unlocks after insertion"| v7
  v7 -->|"Calls gst#95;task#95;resume after <br/>unlocking"| v8
```

When submitting a request, camera submission and wrapper insertion occur under the same lock\_ acquisition. The callback reads metadata and removes the front wrapper under the lock, then unlocks and checks whether the requests match. Submission-order notification on the common path supports matching against the front wrapper, but the code does not check the submission return value and accesses the front before checking for an empty queue. It therefore does not guarantee correct matching after submission failure or when other submitters are present.

## What the empty-queue return value means

Even if processRequest returns -ENOBUFS, it may have processed one request during that call.

```mermaid
flowchart TB
  v1["Check completion queue"]
  v2["Queue initially empty"]
  v3["Remove one request"]
  v4["Process pads outside lock"]
  v5["Immediate -ENOBUFS"]
  v6["-ENOBUFS after processing"]
  v7["Other return value"]
  v1 -->|"Detects an initially empty <br/>queue"| v2
  v2 -->|"Returns without processing <br/>pads"| v5
  v1 -->|"Removes a request under <br/>lock#95; if available"| v3
  v3 -->|"Unlocks and processes"| v4
  v4 -->|"Returns if the queue was <br/>empty immediately after <br/>removal and no other error <br/>occurred"| v6
  v4 -->|"Returns according to <br/>conditions if requests <br/>remain or processing fails"| v7
```

If the queue is initially empty, the function immediately returns -ENOBUFS. If it removes the last request, it returns the same value after processing each pad, even when no other error occurs. It can return 0 if requests remain after removal and processing succeeds; buffer acquisition or copy failure can lead to -EPIPE. Pad processing occurs outside the lock, in keeping with the rule against holding lock\_ when calling other graph elements. When both locks are needed, stream_lock is acquired before lock\_.

## What to check after notification

After receiving a completion signal, check the request status and any remaining processing in the relevant environment separately.

The exact notification timing, the conditions for each handler's completion call, and Android's actual post-processing order are not established within this scope. Inspect the handler's completion-call conditions and Android's post-processing implementation. For GStreamer, check whether a callback occurs after submission failure, whether it is synchronous, which threads are involved, and whether other submitters exist.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
