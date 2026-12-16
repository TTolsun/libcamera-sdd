# Common request submission and ordered completion

Review copy

## Waiting for request completion after the last buffer

A capture request completion notification may not arrive immediately after the last buffer completes.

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

Although a request might seem complete as soon as all its buffers finish, the handler must separately complete the whole request after any necessary work. Even if the request has been completed, application notification waits until earlier submitted requests have finished.

## Request controls and per-stream buffers

A cam session includes frame controls and a buffer for each stream in a single request.

```mermaid
flowchart TB
  v1["cam request"]
  v2["Control list"]
  v3["Per-stream buffers"]
  v4["Result metadata"]
  v1 -->|"Contains"| v2
  v1 -->|"Associates with each stream"| v3
  v1 -->|"Makes available for <br/>retrieval"| v4
```

In the multiple-stream case, the session creates as many requests as the smallest number of buffers allocated to any stream, and adds the buffer at the same index from each stream to each request. It aborts configuration if allocation or buffer addition fails; this does not mean every application must include every stream. The session submits requests after the camera starts successfully. If a script is present, it merges the controls for the corresponding queue number immediately before submission, overwriting existing values. It does not submit if the capture limit has already been reached. The handler must configure the device so the request parameters apply to the frames captured into the supplied buffers, but the actual time of application cannot be determined here.

## Request readiness and device queue submission

The handler passes the request at the front of the pending queue to the device queue function only when the request is ready and the device queue has capacity.

```mermaid
flowchart TB
  v1["Front request"]
  v2["Not ready"]
  v3["Device queue full"]
  v4["Ready and queue has capacity"]
  v5["Device queue function"]
  v6["Cancelled request"]
  v1 -->|"Waits if not ready"| v2
  v1 -->|"Waits if the queue is full"| v3
  v1 -->|"Proceeds when both <br/>conditions are met"| v4
  v4 -->|"Passes to the function if <br/>not cancelled"| v5
  v4 -->|"Completes without passing <br/>to the function if already <br/>cancelled"| v6
```

For example, when the device queue reaches capacity, the next request remains in the pending queue. Even when capacity becomes available, a later request is not queued ahead of an unready front request, even if the later request is ready. A readiness signal or request completion can trigger queue processing again, but both conditions are checked again. If the device queue function fails, the request is cancelled and completed. The excerpt does not establish the full readiness process or every trigger for reprocessing.

## Buffer completion tracking and explicit request completion

The handler signals and tracks each buffer's completion, then separately and explicitly completes the whole request.

```mermaid
flowchart TB
  v1["Individual buffer completion"]
  v2["Buffer tracking update"]
  v3["Last buffer completion"]
  v4["Additional handler work"]
  v5["Explicit request completion"]
  v1 -->|"Updates tracking after <br/>signaling"| v2
  v2 -->|"Checks whether all buffers <br/>are complete"| v3
  v3 -->|"Additional work may remain <br/>if needed"| v4
  v3 -->|"Does not automatically <br/>complete"| v5
  v4 -->|"Calls after finishing the <br/>work"| v5
```

completeBuffer signals buffer completion, updates the tracking state, and returns whether all buffers are complete. Treating the last buffer completion and request completion as one event would leave no room to explain the work the handler may need to perform afterward. The handler explicitly calls completeRequest, and cancelled requests can also be completed. The handler must not access the request after completeRequest returns.

## Completion notifications in submission order and result output

Even when a request is completed, its notification waits for submission order if an earlier request is still pending.

```mermaid
flowchart TB
  v1["Earlier request pending"]
  v2["Later request completed"]
  v3["Later request notification"]
  v4["cam result output"]
  v1 -->|"Defers until the earlier <br/>request completes"| v3
  v2 -->|"Notifies in submission order"| v3
  v3 -->|"Outputs when conditions are <br/>met"| v4
```

If an earlier request is Pending, notification is held even if a later request completes first. For a completed request that was not cancelled, the cam session prints each buffer's sequence and the bytes used in each plane; if the option is enabled, it also prints request metadata. Cancelled requests and requests processed after the capture limit has already been reached return before this output. After reviewing completion notifications, see the next chapter for when the session can reuse a request for capture after reading its results.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

Automated checks only. Human review pending.
