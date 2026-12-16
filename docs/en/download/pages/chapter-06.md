# Common request submission and ordered completion

Review copy

## Waiting for request completion after the last buffer

The application may not receive a request completion notification even after the last buffer completes. Notification timing depends on the handler completing the request and the state of earlier requests.

```mermaid
flowchart TB
  v1["Last buffer completes"]
  v2["Handler completes request"]
  v3["Earlier request still <br/>pending"]
  v4["Application notification"]
  v1 -->|"Does not automatically <br/>complete request"| v2
  v2 -->|"Notifies in submission order"| v4
  v3 -->|"Delays until earlier <br/>requests complete"| v4
```

Even after all buffers complete, the handler must finish any required work and separately complete the entire request. After the request is completed, notification to the application is delayed if an earlier submitted request has not finished.

## Request controls and per-stream buffers

Requests submitted by a cam session contain controls to apply to the frame and buffers for each stream. Result metadata is also available from the request.

```mermaid
flowchart TB
  v1["cam request"]
  v2["Control list"]
  v3["Per-stream buffers"]
  v4["Result metadata"]
  v1 -->|"Contains"| v2
  v1 -->|"Associates with each stream"| v3
  v1 -->|"Makes available for lookup"| v4
```

In the multi-stream example, the session creates as many requests as the smallest number of buffers allocated to any stream. Each request contains the buffer at the same index for each stream. If allocation or buffer addition fails, setup stops. This does not mean every application must include every stream in each request.

The session submits requests after successfully starting the camera. If a script is present, it merges the controls for the corresponding queue number immediately before submission, overwriting existing values. It does not submit if the capture count limit has already been reached.

The handler must configure the device so that the request parameters apply to the frames captured into the provided buffers. The actual timing of their application cannot be determined here.

## Request readiness and device queue submission

The handler advances the request at the front of the pending queue only when it is ready and the device queue has capacity.

```mermaid
flowchart TB
  v1["Front request"]
  v2["Not ready"]
  v3["Device queue full"]
  v4["Ready and queue has capacity"]
  v5["Device queue function"]
  v6["Canceled request"]
  v1 -->|"Waits if not ready"| v2
  v1 -->|"Waits if queue is full"| v3
  v1 -->|"Advances when both <br/>conditions are met"| v4
  v4 -->|"Passes request if not <br/>canceled"| v5
  v4 -->|"Completes without passing <br/>if already canceled"| v6
```

When the device queue reaches capacity, the next request remains in the pending queue. Even when capacity becomes available, a ready request behind the front request is not queued first if the front request is not ready.

If a request that meets the conditions is already canceled, it is completed without being passed to the device queue function. If it is passed and the function fails, the request is canceled and completed. A readiness signal or request completion may restart queue processing, but both conditions are checked again. The excerpt does not reveal the full preparation process or every trigger for reprocessing.

## Buffer completion tracking and explicit request completion

Buffer completion and request completion are handled separately.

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
  v3 -->|"Does not automatically <br/>complete request"| v5
  v4 -->|"Calls after finishing work"| v5
```

completeBuffer signals buffer completion, updates the tracking state, and returns whether all buffers are complete. Automatically completing the request solely when the last buffer completes would not explain how the handler has room to perform necessary work afterward.

The handler explicitly calls completeRequest and can also complete canceled requests. The request must not be accessed after completeRequest returns.

## Completion notifications in submission order and result output

A completed request waits for notification if an earlier submitted request is still pending.

```mermaid
flowchart TB
  v1["Earlier request pending"]
  v2["Later request completed"]
  v3["Later request notification"]
  v4["cam result output"]
  v1 -->|"Delays notification until <br/>completion"| v3
  v2 -->|"Proceeds in submission order"| v3
  v3 -->|"Proceeds if output <br/>conditions are met"| v4
```

While an earlier request is Pending, notification of a later request is held even if the later request completes first. The time a request is completed can therefore differ from the time the application receives its notification.

For completed requests that were not canceled, the cam session prints each buffer's sequence number and bytes used per plane. It also prints request metadata if the option is enabled. Canceled requests and requests processed after the capture count limit has already been reached return before output.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

Automated checks only. Human review pending.
