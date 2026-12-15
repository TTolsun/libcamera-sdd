# Why hasn't the completion notification arrived after the last buffer was filled?

Review copy

## Completed requests still wait their turn

The request completion notification may not arrive immediately after the last buffer is filled.

```mermaid
flowchart TB
  v1["Last buffer completed"]
  v2["Explicit request completion"]
  v3["Earlier request pending"]
  v4["Completion notification"]
  v1 -->|"Does not automatically <br/>complete the request"| v2
  v2 -->|"Notifies when the request#39;s <br/>turn in submission order <br/>arrives"| v4
  v3 -->|"Delays later requests#39; <br/>notifications while pending"| v4
```

Even when all buffers are complete, the handler must explicitly complete the request. A completed request waits for notification if an earlier submitted request is still pending. When its turn arrives, Camera emits a completion signal. Canceled requests can also trigger a notification, so the signal alone does not establish that capture succeeded or that environment-specific post-processing is complete.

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
  v4 -->|"Updates an existing tag for <br/>a single arithmetic or enum <br/>value"| v5
  v4 -->|"Adds a missing tag for a <br/>single arithmetic or enum <br/>value"| v6
```

Treating settings and results as one state makes it hard to tell whether a value for the same tag is an input or a result. When setEntry receives a single arithmetic or enum value, it updates an existing tag with updateEntry or adds a missing tag with addEntry. Add and update overloads exist for arrays and containers, but the same automatic branching has not been confirmed. Separate fields alone do not reveal how tags are transformed or results are generated and delivered.

## Scope of protection for pending post-processing

Android tracks streams needing post-processing in a map and specifies mutex protection for that map.

```mermaid
flowchart TB
  v1["Pending post-processing map"]
  v2["Streams needing <br/>post-processing"]
  v3["streamsProcessMutex#95;"]
  v1 -->|"Tracks"| v2
  v3 -->|"Is designated to protect"| v1
```

Result metadata represents result information, while the pending map represents streams requiring post-processing. The same protection annotation is not applied to settings, result metadata, or completion state. The declaration alone does not establish whether the lock is actually acquired or the order of post-processing.

## How does GStreamer hand off completed requests?

GStreamer queues completed requests that match and have not been canceled, then resumes the streaming task.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["Front wrapper in submission <br/>queue"]
  v3["Match check after unlock"]
  v4["Matched and not canceled"]
  v5["Mismatch or cancellation"]
  v6["Completion queue insertion"]
  v7["Unlock"]
  v8["Task resume"]
  v1 -->|"Reads metadata and removes <br/>the wrapper under lock#95;"| v2
  v2 -->|"Checks after releasing the <br/>lock"| v3
  v3 -->|"Proceeds if matched and not <br/>canceled"| v4
  v3 -->|"Does not enqueue if <br/>mismatched or canceled"| v5
  v4 -->|"Inserts in a separate lock#95; <br/>critical section"| v6
  v6 -->|"Releases the lock after <br/>insertion"| v7
  v7 -->|"Calls gst#95;task#95;resume after <br/>unlocking"| v8
```

When submitting a request, camera submission and wrapper insertion occur in the same lock\_ critical section. The callback reads metadata and removes the front wrapper under the lock, then releases the lock and checks whether the requests match. Submission-order notifications in the common path support matching against the front wrapper, but the code does not check the submission return value and accesses the front before checking for an empty queue. It therefore does not guarantee a match when submission fails or other submitters are present.

## What the empty-queue return value means

Even if processRequest returns -ENOBUFS, it may have processed one request during that call.

```mermaid
flowchart TB
  v1["Completion queue check"]
  v2["Queue initially empty"]
  v3["One request dequeued"]
  v4["Pad processing outside lock"]
  v5["Immediate -ENOBUFS"]
  v6["-ENOBUFS after processing"]
  v7["Other return value"]
  v1 -->|"Detects an initially empty <br/>queue"| v2
  v2 -->|"Returns without pad <br/>processing"| v5
  v1 -->|"Dequeues a request under <br/>lock#95; if one exists"| v3
  v3 -->|"Releases the lock and <br/>processes the request"| v4
  v4 -->|"Returns if the queue is <br/>empty immediately after <br/>dequeue and no other error <br/>occurs"| v6
  v4 -->|"Returns according to <br/>conditions if requests <br/>remain or processing fails"| v7
```

If the queue is initially empty, the function returns -ENOBUFS immediately. If it dequeues the last request, it returns the same value after per-pad processing even if no other error occurs. If requests remain after dequeue and processing succeeds, it can return 0; buffer acquisition or copy failures can lead to -EPIPE. Pad processing occurs outside the lock, in keeping with the rule against holding lock\_ when calling other graph elements. When both locks are needed, stream_lock is acquired before lock\_.

## What to check after notification

After receiving a completion signal, check the request status and any remaining processing in the relevant environment separately.

The exact notification timing, completion call conditions for each handler, and actual Android post-processing order are not established within this scope. Check the handler's completion call conditions and the Android post-processing implementation. For GStreamer, check whether a callback occurs on submission failure, whether it is synchronous, which threads are involved, and whether other submitters exist.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
