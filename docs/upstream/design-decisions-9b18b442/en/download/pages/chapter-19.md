# Can a request be missing a buffer even after all buffers are acquired?

Review copy

## When do buffers from the two pads enter the request?

Even if buffers are acquired from both pads, a buffer may be missing from the request if registration fails.

```mermaid
flowchart TB
  v1["Acquire from pad pool"]
  v2["Acquisition failure"]
  v3["Registration check"]
  v4["Registration success"]
  v5["Registration failure"]
  v6["Submission attempt"]
  v1 -->|"Return early on failure"| v2
  v1 -->|"Check on success"| v3
  v3 -->|"Register if the check passes"| v4
  v3 -->|"Do not register if rejected"| v5
  v4 -->|"Acquire from the next pad <br/>if one remains"| v1
  v5 -->|"Acquire from the next pad <br/>if one remains"| v1
  v4 -->|"Proceed when acquisition is <br/>complete for all pads"| v6
  v5 -->|"Proceed when acquisition is <br/>complete for all pads"| v6
```

If acquisition from the second pad's pool fails, the wrapper is destroyed and nothing is submitted. The destructor cleans up only buffers registered in the request map, so if registration of the earlier buffer failed, subsequent cleanup of its reference is not confirmed. Even after successful acquisition, registration is rejected if the stream is null, the buffer has a remaining fence, or the stream is a duplicate. Treating acquisition and registration as the same success cannot explain this distinction. The caller checks neither registration nor submission return values, so attempting submission after all acquisitions and returning 0 does not mean the camera accepted or completed the request.

## Who cleans up a buffer that failed registration?

The wrapper's detach operation and destructor cleanup apply to buffers registered in the request map.

```mermaid
flowchart TB
  v1["New buffer registration <br/>attempt"]
  v2["Existing buffer in map"]
  v3["Rejected new buffer"]
  v4["New buffer cookie"]
  v5["Detach by stream"]
  v6["Detached buffer cookie"]
  v7["Wrapper destruction"]
  v8["Undetached cookie"]
  v1 -->|"Keep the existing entry if <br/>the stream is a duplicate"| v2
  v1 -->|"Reject the new buffer if <br/>the stream is a duplicate"| v3
  v3 -->|"Set the cookie even after <br/>rejection"| v4
  v2 -->|"Find the buffer by its <br/>stream"| v5
  v5 -->|"Read and clear the found <br/>buffer#39;s cookie"| v6
  v2 -->|"Clean up the buffer if it <br/>is not detached"| v7
  v7 -->|"Release and clear the <br/>remaining reference"| v8
```

Detach returns null if the stream is absent from the map, but if a new buffer was rejected for a duplicate stream, it can read and clear the previously registered buffer's cookie. The new buffer also gets a cookie regardless of registration success, so its reference may remain outside the map. The provided scope does not establish how it is reclaimed outside the wrapper destructor's traversal. The completion handler uses the detach result without checking it, so normal delivery of a missing buffer cannot be assumed.

## What happens when a Direct fence remains?

Request preparation completes immediately only if no fence notifications remain after all pending buffers are checked. Getting a fence back is separate from a successful capture.

```mermaid
flowchart TB
  v1["Pending buffer traversal"]
  v2["Per-buffer fence check"]
  v3["Fence notification creation"]
  v4["Traversal completion and <br/>notification check"]
  v5["Ready notification"]
  v6["Timeout check"]
  v7["Fence signal wait"]
  v8["Signaled fence retrieval"]
  v9["Timeout cancellation"]
  v10["Direct completion callback"]
  v11["Request status check"]
  v12["Result delivery"]
  v1 -->|"Check a pending buffer if <br/>one exists"| v2
  v1 -->|"Check notifications if no <br/>buffers are pending"| v4
  v2 -->|"Create a notification if a <br/>fence exists"| v3
  v2 -->|"Check the next buffer if <br/>there is no fence and <br/>another buffer exists"| v2
  v3 -->|"Check the next buffer if <br/>one exists"| v2
  v2 -->|"Check notifications if <br/>there is no fence and this <br/>is the last buffer"| v4
  v3 -->|"Check notifications if this <br/>is the last buffer"| v4
  v4 -->|"Notify immediately if no <br/>notifications remain"| v5
  v4 -->|"Check the timeout if <br/>notifications remain"| v6
  v6 -->|"Create a timer and wait if <br/>the timeout is nonzero"| v7
  v6 -->|"Wait without a timer if the <br/>timeout is 0"| v7
  v7 -->|"Retrieve and close the <br/>fence when it signals"| v8
  v8 -->|"Wait if other notifications <br/>remain"| v7
  v8 -->|"Notify when all <br/>notifications are gone"| v5
  v7 -->|"Cancel when the timer <br/>expires"| v9
  v9 -->|"Clear notifications and <br/>notify"| v5
  v5 -->|"Restore remaining fences <br/>when the completion <br/>callback arrives"| v10
  v10 -->|"Check the status after <br/>restoration"| v11
  v11 -->|"Report an error and <br/>complete all buffers with <br/>error status if the request <br/>is not complete"| v12
  v11 -->|"Perform any required <br/>post-processing and deliver <br/>the result if complete"| v12
```

Android stores Direct frame buffers created from dmabuf in the request descriptor and transfers a valid acquire fence to the buffer only when registration succeeds. It does not check the registration return value, and the provided scope does not establish what happens to the supplied fence on failure. Even if one buffer has no fence, it waits if notifications for other buffers remain. It retrieves and closes signaled fences but does not retrieve remaining fences when canceling on timeout. The subsequent Direct completion callback retrieves remaining fences, restores them to the descriptor, and checks the request status. If the status is not RequestComplete, it reports an error and completes all buffers with error status. Result delivery transfers ownership of the descriptor's fence as the release fence and sets the acquire fence to -1, so a returned fence does not mean buffer processing succeeded. A fence that has already signaled may leave nothing to restore. A remaining fence must be retrieved from a buffer before it is registered again, and the buffer reuse flag must not be used when using fences.

## How do post-processing and completion delivery differ?

Android post-processing reaches the worker only after destination preparation succeeds, while GStreamer cancellation ends in the completion callback.

```mermaid
flowchart TB
  v1["Android post-processing <br/>entry"]
  v2["Destination fence check"]
  v3["Fence wait"]
  v4["Destination buffer <br/>preparation"]
  v5["Worker queue"]
  v6["Synchronous error"]
  v7["GStreamer completion <br/>callback"]
  v8["Canceled wrapper cleanup"]
  v9["Completion queue processing"]
  v10["Copy or delivery error"]
  v1 -->|"Check the destination fence"| v2
  v2 -->|"Wait if valid"| v3
  v2 -->|"Prepare the buffer if no <br/>fence exists"| v4
  v3 -->|"Prepare the buffer if the <br/>wait succeeds"| v4
  v3 -->|"Return on failure"| v6
  v4 -->|"Queue the work on success"| v5
  v4 -->|"Return on failure"| v6
  v7 -->|"Clean up and exit if <br/>canceled"| v8
  v7 -->|"Proceed if not canceled"| v9
  v9 -->|"Return if copying or <br/>another operation fails"| v10
```

Internal and Mapped wait for a valid destination fence, or prepare the destination buffer immediately if there is no fence. If the wait or preparation fails, they do not queue the work; successful work is processed on a separate thread. Android delivers descriptors whose required processing is complete to the result callback in queue order. On cancellation, GStreamer cleans up the wrapper and ends the callback. In separate completion processing, it stops the task with -EPIPE if acquiring a buffer for copying or copying fails.

## Which behavior has been confirmed?

For the two-stream test to pass, pad linking and the pipeline start request must not fail, and no error or EOS may occur during the following 2 seconds.

The test connects the default pad and the request pad each to a queue and fakesink, then requests a transition to PLAYING. The request must not return an immediate failure, and the test is skipped if no camera supports two streams. The provided material includes no test execution results, buffer count verification, or results from injecting registration and fence failures. Next, check the relevant implementation and failure injection tests to determine how buffers outside the map and queues are actually cleaned up when registration or submission fails.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
