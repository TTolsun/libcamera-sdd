# Why hasn’t the capture completion notification arrived after the last buffer finished?

Review copy

## Why the wait continues after the last buffer

A capture request completion notification may not arrive immediately after the last buffer finishes.

```mermaid
flowchart TB
  v1["Last buffer complete"]
  v2["Handler completes request"]
  v3["Earlier request still <br/>pending"]
  v4["Application notification"]
  v1 -->|"Does not automatically <br/>complete"| v2
  v2 -->|"Notifies in submission order"| v4
  v3 -->|"Defers until earlier <br/>request completes"| v4
```

Once all buffers finish, the request might seem ready to complete immediately, but the handler must separately complete the whole request after finishing any necessary work. Even if that request has been marked complete, the application notification waits if an earlier submitted request has not finished.

## What a request contains

A cam session puts a frame's controls and each stream's buffer into one request.

```mermaid
flowchart TB
  v1["cam request"]
  v2["Control list"]
  v3["Per-stream buffers"]
  v4["Result metadata"]
  v1 -->|"Contains"| v2
  v1 -->|"Associates buffers with <br/>streams"| v3
  v1 -->|"Makes available for lookup"| v4
```

In the multiple-stream example, the session creates as many requests as the smallest number of buffers allocated to any stream, and adds each stream's buffer at the same index to each request. It stops configuration if allocation or buffer addition fails; this does not mean every application must include every stream. It submits requests after the camera starts successfully. If a script is present, it merges controls for the corresponding queue number immediately before submission, overwriting existing values. It does not submit if the capture count limit has already been reached. The handler must configure the device so that the request parameters apply to the frame captured in the provided buffers, but the actual point of application cannot be determined here.

## When is a submitted request passed to the device?

The handler passes the request at the front of the pending queue to the device queue function only when it is ready and the device queue has room.

```mermaid
flowchart TB
  v1["Front request"]
  v2["Not ready"]
  v3["Device queue full"]
  v4["Ready and queue has room"]
  v5["Device queue function"]
  v6["Cancelled request"]
  v1 -->|"Waits until ready"| v2
  v1 -->|"Waits when full"| v3
  v1 -->|"Proceeds when both <br/>conditions are met"| v4
  v4 -->|"Passes if not cancelled"| v5
  v4 -->|"Completes without passing <br/>if already cancelled"| v6
```

For example, when the device queue reaches capacity, the next request stays in the pending queue. Even if room becomes available, a later ready request is not queued ahead of an unready request at the front. A readiness signal or request completion can trigger queue processing again, but both conditions are checked again. If the device queue function fails, the handler cancels and completes the request. The excerpt does not establish every step in preparation or every trigger for reprocessing.

## The boundary between buffer completion and request completion

The handler signals and tracks completion of each buffer, then explicitly completes the whole request separately.

```mermaid
flowchart TB
  v1["Individual buffer complete"]
  v2["Buffer tracking update"]
  v3["Last buffer complete"]
  v4["Additional handler work"]
  v5["Explicit request completion"]
  v1 -->|"Updates after signaling"| v2
  v2 -->|"Checks whether all buffers <br/>are complete"| v3
  v3 -->|"May leave additional work <br/>for the handler"| v4
  v3 -->|"Does not automatically <br/>complete"| v5
  v4 -->|"Calls after finishing work"| v5
```

completeBuffer signals buffer completion, updates the tracking state, and returns whether all buffers are complete. Treating completion of the last buffer and completion of the request as one event would leave no room to explain the work the handler may need to do afterward. The handler explicitly calls completeRequest, and cancelled requests can also be completed. The handler must not access the request after completeRequest returns.

## From completion notification to the next check

Even when a request is marked complete, its notification waits for submission order if an earlier request is still pending.

```mermaid
flowchart TB
  v1["Earlier request pending"]
  v2["Later request marked <br/>complete"]
  v3["Later request notification"]
  v4["cam result output"]
  v1 -->|"Defers until earlier <br/>request completes"| v3
  v2 -->|"Proceeds in submission order"| v3
  v3 -->|"Proceeds when output <br/>conditions are met"| v4
```

If an earlier request is Pending, the notification is held back even if a later request is marked complete first. For a completed request that was not cancelled, the cam session prints each buffer's sequence and the bytes used per plane, and also prints request metadata if the option is enabled. The session returns before this output for cancelled requests or requests processed after the capture count limit has already been reached. After checking the completion notification, see the next chapter to learn when the session can reuse the request for capture after reading the results.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
