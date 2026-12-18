# Why a buffer cannot be added to a new request after completion when a fence remains

Review copy

## Why is a completed buffer rejected?

If a fence remains on a buffer after a fence wait fails, the buffer cannot be added to a new request.

```mermaid
flowchart TB
  v1["Buffer after wait failure"]
  v2["Remaining fence check"]
  v3["Registration rejected"]
  v4["Caller retrieves fence"]
  v5["Registration retry"]
  v1 -->|"Check during registration"| v2
  v2 -->|"Reject if a fence remains"| v3
  v3 -->|"Retrieve before reuse"| v4
  v4 -->|"Retry after retrieval"| v5
```

It is easy to expect that a completed buffer can be reused immediately, but a buffer with an unsignaled fence is rejected. When the caller retrieves the fence, ownership passes to the caller. A retry must also pass stream validity and duplicate checks to succeed.

## What is transferred during registration?

On successful registration, the request adds the buffer to the set awaiting completion and transfers ownership of a valid new fence to the buffer.

```mermaid
flowchart TB
  v1["Registration attempt"]
  v2["Stream check"]
  v3["Existing fence check"]
  v4["Duplicate stream check"]
  v5["Error return"]
  v6["Buffer registration"]
  v7["New fence check"]
  v8["Fence ownership transfer"]
  v9["Success without fence <br/>transfer"]
  v1 -->|"Check the stream"| v2
  v2 -->|"Return if null"| v5
  v2 -->|"Check if valid"| v3
  v3 -->|"Return if a fence exists"| v5
  v3 -->|"Check if no fence exists"| v4
  v4 -->|"Return if duplicate"| v5
  v4 -->|"Register if not duplicate"| v6
  v6 -->|"Check the new fence"| v7
  v7 -->|"Transfer if present and <br/>valid"| v8
  v7 -->|"Do not transfer ownership <br/>if absent or invalid"| v9
```

A null stream returns -EINVAL; a remaining fence or duplicate stream returns -EEXIST. On failure, ownership of the supplied new fence remains with the caller. Even on success, ownership is not transferred if the new fence is absent or invalid. The caller must keep the buffer valid until the request completion callback.

## What changes when a fence signals or times out?

Processing a signal removes its fence and notification, but the caller must retrieve any fences left after a timeout.

```mermaid
flowchart TB
  v1["Request preparation"]
  v2["Per-fence notification setup"]
  v3["Notification check"]
  v4["Immediately ready"]
  v5["Asynchronous wait"]
  v6["Fence signal handling"]
  v7["Remaining notification check"]
  v8["Ready on final signal"]
  v9["Timeout handling"]
  v10["Ready after cancellation"]
  v1 -->|"Inspect pending buffers"| v2
  v2 -->|"Check notifications"| v3
  v3 -->|"Notify immediately if none <br/>exist"| v4
  v3 -->|"Wait if any exist"| v5
  v5 -->|"Handle the signal"| v6
  v6 -->|"Remove the fence and <br/>notification"| v7
  v7 -->|"Keep waiting if any remain"| v5
  v7 -->|"Remove the timer and notify <br/>if none remain"| v8
  v5 -->|"Handle timer expiry"| v9
  v9 -->|"Clear notifications and <br/>cancel"| v10
```

If there are no fences during preparation, readiness is reported immediately. If fences exist, the request waits for notifications and starts a timer only when the timeout is nonzero. The final signal also removes the timer. On timeout, the request clears the remaining notifications, cancels the request, and reports readiness.

## Is a buffer complete when its fence is gone?

Processing a fence signal alone cannot determine whether a buffer is complete.

```mermaid
flowchart TB
  v1["Buffer awaiting completion"]
  v2["Fence notification set"]
  v3["Signal handling"]
  v4["Notification removal"]
  v5["Buffer completion check"]
  v6["Request completion callback"]
  v1 -->|"Create a notification if a <br/>fence exists"| v2
  v2 -->|"Handle when activated"| v3
  v3 -->|"Remove the corresponding <br/>entry"| v4
  v1 -->|"Wait separately for <br/>completion"| v5
  v1 -->|"Caller retains buffer until <br/>callback"| v6
```

Treating the two waits as one cannot explain how a buffer without a fence can still be awaiting completion. The tests check cancellation and retrieval of an unsignaled fence and the absence of fences on a signaled request, but they do not provide execution results. When implementing reuse, handle retrieved fences appropriately and check the return values from registration and queuing directly.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
