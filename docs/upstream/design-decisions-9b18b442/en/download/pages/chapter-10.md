# Why doesn't the request wait on the new fence even though it was passed in?

Review copy

## What does the request wait for if registration is rejected?

Even if a new fence is passed in, the request does not wait on it if registration is rejected.

```mermaid
flowchart TB
  v1["Buffer registration attempt"]
  v2["Null stream check"]
  v3["Remaining fence check"]
  v4["Duplicate stream check"]
  v5["Registration succeeded"]
  v6["Registration rejected"]
  v1 -->|"Begin checking"| v2
  v2 -->|"Reject if null"| v6
  v2 -->|"Continue checking if <br/>non-null"| v3
  v3 -->|"Reject if a fence remains"| v6
  v3 -->|"Continue checking if no <br/>fence remains"| v4
  v4 -->|"Reject if duplicate"| v6
  v4 -->|"Register if not duplicate"| v5
```

If the stream is null, registration returns -EINVAL before checking for an existing fence or a duplicate stream. Otherwise, it first checks for a remaining fence on the buffer, then checks for a duplicate stream if no fence remains. Either condition returns -EEXIST. On rejection, the buffer map and completion waiting set remain unchanged, and the new fence is not moved. Whether preparation waits on an existing fence depends on whether the buffer is in this request's completion waiting set. If the checks pass, registration returns 0 and adds the buffer to the map and completion waiting set. If the same buffer is already in the set, a new element is not guaranteed. The caller must keep the registered buffer valid until the request completion callback.

## When does ownership of the new fence transfer?

Even after successful registration, the buffer takes ownership of the new fence only if it exists and is valid.

```mermaid
flowchart TB
  v1["Successful registration"]
  v2["New fence check"]
  v3["Buffer owns fence"]
  v4["No move"]
  v1 -->|"Check the fence"| v2
  v2 -->|"Move if present and valid"| v3
  v2 -->|"Do not move if invalid or <br/>absent"| v4
```

An invalid fence object is not moved, and an absent fence provides no object to move. The new fence is not moved on failure either, but a temporary object may reach the end of its lifetime after the call. The documentation says the request is applied to the hardware after all valid fences have signaled, and the library releases completed fences.

## Does capture finish when the fence signals?

When the last awaited fence signals, request preparation is complete, but that does not mean the buffer is complete.

```mermaid
flowchart TB
  v1["Start preparation"]
  v2["Pending buffer check"]
  v3["Fence notifier check"]
  v4["Immediate ready signal"]
  v5["Wait for fence notification"]
  v6["Handle fence signal"]
  v7["Remaining notifier check"]
  v8["Ready after last signal"]
  v9["Wait for buffer completion"]
  v1 -->|"Find fences"| v2
  v2 -->|"Create a notifier for each <br/>fence"| v3
  v3 -->|"Signal immediately if no <br/>notifiers exist"| v4
  v3 -->|"Wait if notifiers exist"| v5
  v5 -->|"Handle the notification"| v6
  v6 -->|"Remove the fence and <br/>notifier"| v7
  v7 -->|"Wait if notifiers remain"| v5
  v7 -->|"Remove the timer and signal <br/>if none remain"| v8
  v8 -->|"Distinguish readiness from <br/>buffer completion"| v9
  v4 -->|"Distinguish readiness from <br/>buffer completion"| v9
```

Even if a buffer whose new fence registration was rejected has an existing fence, preparation waits on that fence only if the buffer is already in this request's completion waiting set. If the buffer is not in the set, preparation does not wait on its existing fence. Preparation checks buffers in the set for fences and creates notifiers. If there are no notifiers, it marks the request ready and signals immediately. When a fence notification arrives, it removes the corresponding fence and notifier, then returns if other notifiers remain. When the last notifier is removed, it removes the timer, marks the request ready, and signals. This does not clear the completion waiting set, so treating readiness and buffer completion as the same state cannot account for a ready request whose buffer has not yet completed.

## What happens if no signal arrives?

A timeout of 0 waits without a timer. When a configured timeout expires, the request cancels the remaining buffers and signals readiness.

```mermaid
flowchart TB
  v1["Wait for fence notification"]
  v2["Timeout check"]
  v3["Wait without timer"]
  v4["Start timer"]
  v5["Expiration callback"]
  v6["Assert notifiers remain"]
  v7["Remove notifiers"]
  v8["Cancel request"]
  v9["Ready signal"]
  v10["Unsignaled fences remain on <br/>buffers"]
  v11["Caller retrieves fences"]
  v1 -->|"Check the timeout"| v2
  v2 -->|"Wait if 0"| v3
  v2 -->|"Start timer if nonzero"| v4
  v4 -->|"Call on expiration"| v5
  v5 -->|"Assert notifiers remain"| v6
  v6 -->|"Remove notifiers"| v7
  v7 -->|"Cancel the request"| v8
  v8 -->|"Mark ready and signal"| v9
  v8 -->|"Leave fences in place"| v10
  v10 -->|"Caller retrieves fences <br/>separately"| v11
```

Cancellation marks pending buffers canceled and signals completion for each, then clears the waiting set and timer. It leaves unsignaled fences on the buffers. The caller must retrieve those fences separately with releaseFence. A ready signal also occurs when preparation fails, and the cancellation function itself does not set the request's final status. Fences that have already signaled and been removed cannot be retrieved.

## What should you check before reusing a buffer?

The caller must retrieve remaining fences with releaseFence, handle them appropriately, and then register the buffer again.

```mermaid
flowchart TB
  v1["Canceled buffer"]
  v2["Retrieve remaining fence"]
  v3["Default request reuse"]
  v4["Buffer reregistration check"]
  v5["Registration succeeded"]
  v6["Registration failed"]
  v7["Camera queueing"]
  v1 -->|"Caller retrieves the fence"| v2
  v2 -->|"Handle the fence, then reset"| v3
  v3 -->|"Register again"| v4
  v4 -->|"Return success if checks <br/>pass"| v5
  v4 -->|"Return failure if another <br/>condition fails"| v6
  v5 -->|"May request queueing <br/>afterward"| v7
```

The caller is responsible for handling the retrieved fence and its file descriptor. Retrieval alone does not guarantee completion of external work. Default reuse clears the existing buffer map, but reregistration still checks the stream and remaining fences, returning 0 on success or a negative error on failure. Follow the documented condition not to use ReuseBuffers when using fences. The provided implementation alone does not establish the return conditions for camera queueing. A separate cam wrapper returns 0 without actually queueing when the capture limit is reached.

## Does a passing test verify both paths?

The provided test is written to verify the cancellation and signaling paths, but the excerpt alone cannot confirm that it passed or that both paths executed.

```mermaid
flowchart TB
  v1["Start test"]
  v2["Verify unsignaled request"]
  v3["Verify signaled request"]
  v4["Check final result"]
  v1 -->|"Expect cancellation and <br/>fence retrieval"| v2
  v1 -->|"Expect a signal at 10ms and <br/>normal completion"| v3
  v2 -->|"Reflect verification <br/>failures"| v4
  v3 -->|"Reflect failures from <br/>checks that ran"| v4
```

The test uses at least two buffers and two eventfds. It is configured to check cancellation status and retrieval of the same valid FD for the unsignaled request, and normal completion and absence of a fence for the signaled request. However, the final return does not check a minimum completion count, and the callback does not check the return values of reregistration or requeueing. Therefore, a passing test does not prove that the signaled request was verified. When checking directly, record completion of both requests and each return value.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
