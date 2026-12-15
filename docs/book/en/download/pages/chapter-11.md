# Why Hasn't the Completion Notification Arrived After the Last Buffer Was Filled?

Review copy

## Completed Requests Wait Their Turn

A request completion notification may not arrive immediately, even after the last buffer is filled.

```mermaid
flowchart TB
  v1["Last buffer complete"]
  v2["Explicit request completion"]
  v3["Earlier request pending"]
  v4["Completion notification"]
  v1 -->|"Does not automatically <br/>complete"| v2
  v2 -->|"Notifies in submission order"| v4
  v3 -->|"Delays notification of <br/>later requests while pending"| v4
```

Although all buffers are complete, the handler must explicitly complete the request. A completed request waits for notification if an earlier submitted request is pending; Camera emits the completion signal when its turn comes. Canceled requests can also be notified, so the signal alone does not establish that capture succeeded or that environment-specific post-processing is complete.

## Android Stores Settings and Results Separately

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
  v1 -->|"Stores through a separate <br/>unique pointer"| v3
  v2 -->|"Provides metadata operations"| v4
  v3 -->|"Provides metadata operations"| v4
  v4 -->|"Updates if the tag for a <br/>single arithmetic or enum <br/>value exists"| v5
  v4 -->|"Adds if the tag for a <br/>single arithmetic or enum <br/>value is absent"| v6
```

Treating settings and results as one state makes it hard to tell whether a value for the same tag is an input or a result. When setEntry receives a single arithmetic or enum value, it updates an existing tag with updateEntry or adds a missing tag with addEntry. Add and update overloads exist for arrays and containers, but the same automatic branching has not been confirmed. Separate fields alone do not reveal how tags are converted or how results are generated and delivered.

## Scope of Protection for Pending Post-Processing

Android tracks streams requiring post-processing in a map and designates a mutex to protect it.

```mermaid
flowchart TB
  v1["Pending post-processing map"]
  v2["Streams requiring <br/>post-processing"]
  v3["streamsProcessMutex#95;"]
  v1 -->|"Tracks"| v2
  v3 -->|"Is designated to protect"| v1
```

Result metadata represents result information, while the pending map represents streams requiring post-processing. The same protection designation is not attached to settings, result metadata, or completion state. The declaration alone does not establish whether locks are actually acquired or the order of post-processing.

## How Does GStreamer Hand Off Completed Requests?

GStreamer queues a completed request if it matches and has not been canceled, then resumes the streaming task.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["Front wrapper in submission <br/>queue"]
  v3["Match check after unlock"]
  v4["Matched and not canceled"]
  v5["Mismatch or cancellation"]
  v6["Completion queue insertion"]
  v7["Unlock"]
  v8["Task resumption"]
  v1 -->|"Reads metadata and dequeues <br/>the wrapper under lock#95;"| v2
  v2 -->|"Releases the lock and <br/>checks for a match"| v3
  v3 -->|"Proceeds if matched and not <br/>canceled"| v4
  v3 -->|"Does not enqueue if <br/>mismatched or canceled"| v5
  v4 -->|"Enqueues under a separate <br/>lock#95; acquisition"| v6
  v6 -->|"Releases the lock after <br/>insertion"| v7
  v7 -->|"Calls gst#95;task#95;resume after <br/>unlocking"| v8
```

When submitting a request, camera submission and wrapper insertion occur under the same lock\_ acquisition. The callback reads metadata and removes the front wrapper under the lock, then releases the lock and checks whether the requests match. Submission-order notification on the common path supports matching against the front wrapper, but the code does not check the submission return value and accesses the front before checking whether the queue is empty. It therefore does not guarantee a match if submission fails or other submitters are present.

## What the Empty Queue Return Value Means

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
  v2 -->|"Returns without processing <br/>pads"| v5
  v1 -->|"Dequeues under lock#95; if a <br/>request is available"| v3
  v3 -->|"Releases the lock and <br/>processes"| v4
  v4 -->|"Returns if the queue is <br/>empty immediately after <br/>dequeue and no other error <br/>occurs"| v6
  v4 -->|"Returns according to <br/>conditions if requests <br/>remain or processing fails"| v7
```

If the queue is initially empty, the function returns -ENOBUFS immediately. If it dequeues the last request, it returns the same value after per-pad processing even if no other error occurs. If requests remain in the queue after dequeue and processing succeeds, it can return 0; buffer acquisition or copy failures can lead to -EPIPE. Pad processing takes place outside the lock, consistent with the rule against holding lock\_ when calling other graph elements. When both locks are needed, stream_lock is acquired before lock\_.

## What to Check After Notification

After receiving a completion signal, check the request status and any remaining processing in the relevant environment separately.

The exact notification timing, handler-specific conditions for calling completion, and actual Android post-processing order are not established here. Check the relevant handler's completion call conditions and the Android post-processing implementation. For GStreamer, check whether a callback occurs if submission fails, whether it is synchronous, which threads are involved, and whether other submitters exist.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
