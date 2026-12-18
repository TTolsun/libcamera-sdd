# Why is there no completion notification when a later request finishes first?

Review copy

## When do completion and notification differ?

Even if a later request sent to the device finishes first, its completion notification waits while an earlier request is Pending.

```mermaid
flowchart TB
  v1["Earlier request sent to <br/>device"]
  v2["Later request sent to device"]
  v3["Later request completes"]
  v4["Check status at front of <br/>list"]
  v5["Send completion <br/>notification for completed <br/>request"]
  v6["Stop at first Pending <br/>request"]
  v1 -->|"Check at front of list"| v4
  v2 -->|"May finish first"| v3
  v3 -->|"Check after completion"| v4
  v4 -->|"Remove and notify if not <br/>Pending"| v5
  v5 -->|"Check next request at front"| v4
  v4 -->|"Stop if Pending"| v6
```

Once the earlier request also completes, completion notifications are sent in order for requests that are not Pending, starting at the front of the list and stopping at the next Pending request. Treating the preparation queue and completion list as having the same responsibility cannot explain why notifications remain ordered when device processing completes out of order.

## What is checked before accepting requests?

A configuration is applied only if the state permits it and the configuration is fully valid. Submission requires a running camera and a valid request.

```mermaid
flowchart TB
  v1["Configuration state check"]
  v2["Configuration validation"]
  v3["Handler applies <br/>configuration"]
  v4["Check stream connections"]
  v5["Check submission state and <br/>request"]
  v6["Request submission"]
  v1 -->|"Proceed if allowed"| v2
  v2 -->|"Proceed if Valid"| v3
  v3 -->|"Check on success"| v4
  v4 -->|"Check after connection"| v5
  v5 -->|"Allow if checks pass"| v6
```

If configuration validation returns Adjusted or Invalid, the configuration is not applied. Handler errors are also returned unchanged. If a stream connection is missing after success, the active list is cleared and an error is returned. Submission is also documented to check camera ownership, Pending status and the control list, and to reject requests without buffers. Buffers must remain valid until the completion callback, and fences left after a timeout must be recovered before reuse.

## When does cam skip submission?

cam skips submission because of the capture limit only when the limit is nonzero and the submission count has reached it.

```mermaid
flowchart TB
  v1["Prepare request"]
  v2["Check submission limit"]
  v3["Return on reaching limit"]
  v4["Check for script"]
  v5["Merge controls"]
  v6["Increment submission count"]
  v7["Submit to Camera"]
  v1 -->|"Proceed"| v2
  v2 -->|"Return if nonzero limit <br/>reached"| v3
  v2 -->|"Otherwise check"| v4
  v4 -->|"Merge if present"| v5
  v4 -->|"Increment if absent"| v6
  v5 -->|"Increment after merging"| v6
  v6 -->|"Submit after incrementing"| v7
```

cam attaches buffers with the same index from each stream to each request and returns failures from request creation or buffer addition. If a script exists, cam merges its controls for the current count with overwrite enabled immediately before submission. It increments the count and submits even without a script. The count increases before the submission result is received. The handler must configure the device so those controls apply to the frames in the request buffers, but the specific implementation is not shown here.

## What if the front request is slow to become ready?

Queue processing stops if the request at the front is not ready or the device limit is reached, even if a later request is ready.

```mermaid
flowchart TB
  v1["Enqueue request"]
  v2["Check fences"]
  v3["Immediate ready signal"]
  v4["Wait for fences"]
  v5["Cancel on timeout"]
  v6["Asynchronous ready signal"]
  v7["Reprocess queue"]
  v8["Check device limit"]
  v9["Check readiness at front"]
  v10["Stop processing"]
  v11["Remove ready request"]
  v12["Device submission path"]
  v1 -->|"Start preparation"| v2
  v2 -->|"Signal if no fences"| v3
  v2 -->|"Wait if fences exist"| v4
  v4 -->|"Cancel on timeout"| v5
  v4 -->|"Signal readiness when all <br/>fences signal"| v6
  v5 -->|"Signal readiness after <br/>cancellation"| v6
  v3 -->|"Invoke"| v7
  v6 -->|"Invoke"| v7
  v7 -->|"Check first"| v8
  v8 -->|"Stop if list size equals <br/>maximum"| v10
  v8 -->|"Check if size differs from <br/>maximum"| v9
  v9 -->|"Stop if not ready"| v10
  v9 -->|"Remove if ready"| v11
  v11 -->|"Process after removal"| v12
  v12 -->|"Check again if requests <br/>remain queued"| v8
```

The handler queues the request and starts preparation with a 300ms timeout. It sends a ready signal when all fences signal, or cancels the request and then signals on timeout. Ready signals and request completion trigger reprocessing. A ready request at the front is removed from the queue before being passed to the device submission path. Thus, while an earlier request remains at the front of the preparation queue, a later request cannot bypass it for device submission.

## Which signal comes first if device submission fails?

If device submission fails, each remaining buffer is canceled and its buffer completion signal is sent before the request is completed. However, request completion notification waits if an earlier request is Pending.

```mermaid
flowchart TB
  v1["Register before device <br/>submission"]
  v2["Check cancellation"]
  v3["Device submission"]
  v4["Submission failure"]
  v5["Cancel and signal remaining <br/>buffers"]
  v6["Explicit request completion"]
  v7["Check front of completion <br/>list"]
  v8["Notify in order"]
  v9["Stop at first Pending <br/>request"]
  v1 -->|"Check after registration"| v2
  v2 -->|"Complete if already canceled"| v6
  v2 -->|"Submit if not canceled"| v3
  v3 -->|"Fail if nonzero"| v4
  v4 -->|"Cancel remaining buffers"| v5
  v5 -->|"Complete after signaling"| v6
  v6 -->|"Check list"| v7
  v7 -->|"Remove and notify if not <br/>Pending"| v8
  v8 -->|"Check next request at front"| v7
  v7 -->|"Stop if Pending"| v9
```

An already canceled request is completed without submission to the device. Normal buffer completion sends a signal, updates tracking and returns whether it was the last buffer, but does not automatically complete the request. The handler must therefore complete it explicitly after any necessary work. Request status is determined by an internal cancellation flag. Completion of a canceled buffer can set the flag, and the request cancellation path also sets it even if no buffers remain. The handler must not access the request after the completion call returns.

## What should the application check?

cam does not process canceled requests and defers processing of other requests to the event loop.

If the capture limit has already been reached when processing begins, further processing is also skipped. A single-stream test was written to count normally completed requests and successful buffers and check that the counts match, but no execution results were provided. Next, check how the handler in use writes metadata and cam’s output handling, which was omitted here.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
