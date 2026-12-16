# In what order do requests complete after submission to the device?

Review copy

## Why completion waits after the last buffer finishes

A capture request's completion notification may not arrive immediately after the last buffer finishes.

```mermaid
flowchart TB
  v1["Last buffer completion"]
  v2["Handler request completion"]
  v3["Earlier request still <br/>pending"]
  v4["Application notification"]
  v1 -->|"Does not automatically <br/>complete"| v2
  v2 -->|"Notifies in submission order"| v4
  v3 -->|"Defers until the earlier <br/>request completes"| v4
```

Even when all buffers are complete, the handler must finish any required work and separately complete the request as a whole. If an earlier submitted request is still incomplete, the application notification waits even after this request has been completed.

## What a request contains

A cam session puts a frame's controls and each stream's buffer together in one request.

```mermaid
flowchart TB
  v1["cam request"]
  v2["Control list"]
  v3["Per-stream buffers"]
  v4["Result metadata"]
  v1 -->|"Contains"| v2
  v1 -->|"Associates with each stream"| v3
  v1 -->|"Makes available for <br/>inspection"| v4
```

In a multiple-stream example, the session creates as many requests as the smallest number of buffers allocated to any stream. For each request index, it adds the buffer at that index from each stream. It stops setup if allocation or buffer addition fails; this does not mean every application must include every stream. It submits requests after the camera starts successfully. If a script is present, it merges the controls for the corresponding queue number immediately before submission, overwriting existing values. It does not submit if the capture limit has already been reached. The handler must configure the device so that the request parameters apply to the frame captured into the provided buffers, but the actual timing of their application cannot be determined here.

## When is a submitted request passed to the device?

The handler passes the request at the front of the queue to the device queue function only when the request is ready and the device queue has capacity.

```mermaid
flowchart TB
  v1["Front request"]
  v2["Not ready"]
  v3["Device queue full"]
  v4["Ready with queue capacity"]
  v5["Device queue function"]
  v6["Cancelled request"]
  v1 -->|"Waits until ready"| v2
  v1 -->|"Waits when full"| v3
  v1 -->|"Proceeds when both <br/>conditions are met"| v4
  v4 -->|"Passes through if not <br/>cancelled"| v5
  v4 -->|"Completes without passing <br/>through if already cancelled"| v6
```

For example, when the device queue reaches capacity, the next request remains in the queue. Even when capacity becomes available, a later ready request does not go ahead of an unready request at the front. A readiness signal or request completion can trigger queue processing again, but both conditions are checked again. If the device queue function fails, the request is cancelled and completed. The excerpt does not reveal the full preparation process or every trigger for reprocessing.

## The boundary between buffer completion and request completion

The handler signals and tracks each buffer's completion, then explicitly completes the request as a separate step.

```mermaid
flowchart TB
  v1["Individual buffer completion"]
  v2["Buffer tracking update"]
  v3["Last buffer completion"]
  v4["Additional handler work"]
  v5["Explicit request completion"]
  v1 -->|"Updates after signaling"| v2
  v2 -->|"Checks whether all buffers <br/>are complete"| v3
  v3 -->|"Additional work may be <br/>needed"| v4
  v3 -->|"Does not automatically <br/>complete"| v5
  v4 -->|"Calls after finishing work"| v5
```

completeBuffer signals buffer completion, updates tracking state, and returns whether all buffers are complete. Treating the last buffer's completion and request completion as one event would leave no room to explain the work the handler may need to do afterward. The handler explicitly calls completeRequest, and cancelled requests can also be completed. After completeRequest returns, the handler must not access that request.

## From completion notification to the next check

Even when a request is completed, its notification waits for submission order if an earlier request is still pending.

```mermaid
flowchart TB
  v1["Earlier request pending"]
  v2["Later request completed"]
  v3["Later request notification"]
  v4["cam result output"]
  v1 -->|"Defers until completion"| v3
  v2 -->|"Proceeds in submission order"| v3
  v3 -->|"Proceeds when output <br/>conditions are met"| v4
```

If an earlier request is Pending, notification is held even if a later request completes first. For a completed request that was not cancelled, the cam session prints each buffer's sequence number and the bytes used per plane; it also prints request metadata if the option is enabled. Cancelled requests and requests processed after the capture limit has already been reached return before this output. After checking the completion notification, see the next chapter to learn when the session can reuse the request for capture after reading the results.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
