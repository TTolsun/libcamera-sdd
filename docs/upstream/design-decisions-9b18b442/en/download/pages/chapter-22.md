# After stopping, have the JPEG request's result and buffers all been returned?

Review copy

## What does stopping complete?

Stopping a JPEG request waiting for preparation may seem to return its result and buffers immediately, but post-processing and result delivery may still be pending.

```mermaid
flowchart TB
  v1["Android flush state check"]
  v2["Return without changes"]
  v3["Flushing state"]
  v4["Camera state and access <br/>check"]
  v5["Early camera return"]
  v6["Detach pending requests"]
  v7["Device stop"]
  v8["Cancel and complete <br/>detached requests"]
  v9["Stopped state"]
  v10["Separate shutdown cleanup"]
  v1 -->|"Return if not Running"| v2
  v1 -->|"Change state if Running"| v3
  v3 -->|"Request camera stop"| v4
  v4 -->|"Return if not running or <br/>access fails"| v5
  v4 -->|"Detach if running and <br/>access is allowed"| v6
  v6 -->|"Then stop the device"| v7
  v7 -->|"Cancel and complete after <br/>it returns"| v8
  v8 -->|"Change state after camera <br/>stop returns"| v9
  v5 -->|"Change state after camera <br/>stop returns"| v9
  v9 -->|"Handle cleanup in separate <br/>shutdown"| v10
```

If the state is not Running, flush returns immediately without changing it. Otherwise, it changes the state to Flushing, calls camera stop, and changes the state to Stopped regardless of the return value. On the normal path, when the camera is running and access is allowed, it first detaches pending requests so they cannot be resubmitted if completion handling reenters during device stop. After device stop returns, it cancels and completes the detached requests. The pipeline stop contract requires all pending requests to be canceled and completed with an error, and the code asserts that both the device and pending queues are empty after device stop and pending request cancellation. Requests already in the device may complete during device stop, but device-specific implementations have not been verified, and this contract does not imply that Android post-processing or result delivery has finished. Pipeline stop is not called if the camera is not running or the access check fails. The flush path shown does not call stream flush; a separate shutdown cleans up descriptors and streams without checking the camera stop return value.

## What changes depending on whether the 300ms timeout or stop happens first?

If the preparation timeout occurs before a normal stop, cancellation of waiting buffers starts first. If normal stop detaches pending requests first, cancellation and completion occur after device stop returns.

```mermaid
flowchart TB
  v1["Request preparation"]
  v2["Fence wait"]
  v3["Normal fence signal"]
  v4["Preparation timeout"]
  v5["Normal stop detaches <br/>pending requests"]
  v6["Prepared signal"]
  v7["Submission turn check"]
  v8["Canceled request completion"]
  v9["Normal request submission"]
  v1 -->|"Wait if there are fences to <br/>wait for"| v2
  v1 -->|"Signal immediately if there <br/>are no fences to wait for"| v6
  v2 -->|"Reclaim the signaled fence <br/>and remove its notifier"| v3
  v3 -->|"Continue waiting if fences <br/>remain"| v2
  v3 -->|"Disarm the timer and signal <br/>if this is the last fence"| v6
  v2 -->|"Cancel buffers and clean up <br/>if timeout occurs first"| v4
  v4 -->|"Signal prepared after <br/>cancellation"| v6
  v2 -->|"Normal stop may detach <br/>pending requests first"| v5
  v5 -->|"Cancel and complete after <br/>device stop returns"| v8
  v6 -->|"Check the submission turn <br/>in the pending queue"| v7
  v7 -->|"Assign a sequence number <br/>and complete if the request <br/>is canceled"| v8
  v7 -->|"Submit if the request is <br/>not canceled"| v9
```

Request preparation waits on acquire fences for Direct buffers. If the 300ms timeout occurs first, it removes notifiers for unsignaled fences, cancels each waiting buffer and signals buffer completion, then marks the request canceled, cleans up the wait list, notifiers, and timer, and signals prepared. The order among buffers is unspecified. On a normal signal, it reclaims the fence with releaseFence and removes its notifier; for the last fence, it disarms the timer and signals prepared. A prepared request still waits if the device queue is at its limit or the front request is not prepared. When a canceled request reaches its turn, it leaves the pending queue, temporarily enters the device queue, receives a sequence number, and completes without device submission; its completion signal may wait for earlier unfinished requests. A normal submission failure also cancels and completes the request, and buffer completion alone does not automatically complete it. Separately, a valid destination fence for an Internal or Mapped output is waited on when post-processing starts for a successful request. Each wait call has a 300ms limit, but retries for interrupted system calls and similar conditions mean the total can exceed 300ms; failure produces a synchronous post-processing error. A remaining Direct fence may be restored to buffer.fence in the Android completion callback and passed as a release fence during result delivery, but the full ownership path from timeout to restoration cannot be verified without the implementation of releaseFence.

## How do cancellation and post-processing failure differ?

A canceled request is reported as a whole-request error; if post-processing fails after a successful capture, the affected output buffer and descriptor are reported as errors.

```mermaid
flowchart TB
  v1["Request completion callback"]
  v2["Direct fence check"]
  v3["Request status check"]
  v4["Whole-request error <br/>completion"]
  v5["Successful request source <br/>check"]
  v6["Destination fence check"]
  v7["Start post-processing"]
  v8["Buffer error cleanup"]
  v9["Ordered result delivery"]
  v1 -->|"Check for a remaining fence"| v2
  v2 -->|"Restore the fence if <br/>present, then check the <br/>request"| v3
  v3 -->|"Complete all buffers with <br/>errors if the request fails"| v4
  v4 -->|"Wait for earlier results, <br/>then deliver"| v9
  v3 -->|"Check the source if the <br/>request succeeds"| v5
  v5 -->|"Mark the buffer as an error <br/>if the source is missing"| v8
  v5 -->|"Check the destination fence <br/>if the source exists"| v6
  v6 -->|"Proceed if no valid fence <br/>exists or the wait succeeds"| v7
  v6 -->|"Clean up with a synchronous <br/>error if the fence wait <br/>fails"| v8
  v7 -->|"Clean up with an error if <br/>post-processing fails to <br/>start or complete"| v8
  v7 -->|"Wait for delivery if <br/>post-processing succeeds <br/>and no entries remain"| v9
  v8 -->|"Wait for delivery if no <br/>entries remain"| v9
```

The completion callback restores any remaining Direct buffer fence to buffer.fence before checking the request status. If the request fails, it reports ERROR_REQUEST, marks all buffers as errors, and completes the descriptor without waiting for the post-processing pending map. For a successful request, if the source is missing or post-processing fails to start, it reports ERROR_BUFFER and marks the affected buffer and descriptor as errors. A valid destination fence for an Internal or Mapped output is waited on separately at the start of post-processing; a successful wait releases it, while failure returns a synchronous error. No internal buffer return call is visible in the missing-source branch, but on synchronous processing failure the pending entry is removed and any internal buffer is returned. Starting post-processing and manipulating the pending map use streamsProcessMutex\_, but asynchronous completion sets status and returns the internal buffer before taking the lock. When the last pending entry is removed, the descriptor completes and the result waits for earlier results. Result delivery passes any remaining buffer.fence to the framework as a release fence. The implementation of releaseFence is not provided, so the fence's full ownership path from timeout to restoration cannot be verified.

## What do results and settings reflect?

Result metadata combines some request settings with fixed values and capture metadata.

```mermaid
flowchart TB
  v1["Request preparation"]
  v2["Flush state check"]
  v3["Whole-request error"]
  v4["Stopped state check"]
  v5["Restart check"]
  v6["Restart error return"]
  v7["Descriptor queue and camera <br/>submission"]
  v8["Possible submission <br/>rejection"]
  v9["Ordered results"]
  v1 -->|"Check after preparation <br/>succeeds"| v2
  v2 -->|"Complete with an error if <br/>flushing"| v3
  v3 -->|"Wait for earlier results"| v9
  v2 -->|"Check if not flushing"| v4
  v4 -->|"Restart if stopped"| v5
  v5 -->|"Return an error if restart <br/>fails"| v6
  v5 -->|"Queue and submit if restart <br/>succeeds"| v7
  v4 -->|"Queue and submit if not <br/>stopped"| v7
  v7 -->|"Do not check the return <br/>value even if submission is <br/>rejected"| v8
  v7 -->|"Wait for earlier results <br/>when the descriptor <br/>completes"| v9
  v8 -->|"Delivery is uncertain <br/>because the descriptor may <br/>not complete"| v9
```

When settings are supplied, the last settings are updated, and the result includes some request settings, capture values, and fixed values. If metadata creation returns null, it reports ERROR_RESULT and continues buffer processing with an empty pack. An existing but invalid object does not take the ERROR_RESULT branch triggered by this null check. Only requests that pass validation and the preceding buffer and control preparation are completed with a whole-request error during flush; failure to restart after stopping returns an error. During normal submission, the descriptor is queued and the camera submission return value is not checked, so a rejected submission may leave the descriptor incomplete.

## Does insufficient JPEG space guarantee a buffer error?

The provided encoder alone does not establish that insufficient output space is reported as an Android buffer error.

```mermaid
flowchart TB
  v1["Output plane"]
  v2["JPEG compression"]
  v3["Insufficient space"]
  v4["Reallocation possible"]
  v5["Successful compression"]
  v6["Output size return"]
  v7["Post-processing error <br/>detection"]
  v1 -->|"Pass the plane"| v2
  v2 -->|"Space may run out"| v3
  v3 -->|"Reallocation may occur"| v4
  v4 -->|"Compression may complete <br/>successfully"| v5
  v2 -->|"Compression may complete <br/>successfully"| v5
  v5 -->|"Return the size"| v6
  v6 -->|"Error detection has not <br/>been verified"| v7
```

The encoder passes the entire first plane and documents the risk of reallocation when space runs out rather than preventing it. Preservation of blob space, the lifetime of reallocated memory, integer conversion of the returned size, and the post-processor's error detection have not been verified. The buffer error path described earlier applies only if the post-processor actually reports an error status.

## Do other submitters follow the same order?

GStreamer uses a separate wrapper queue, and this excerpt alone does not guarantee safety on submission failure or synchronous callbacks.

```mermaid
flowchart TB
  v1["Request submission and <br/>wrapper storage"]
  v2["Completion callback"]
  v3["Pop submitted wrapper"]
  v4["Match and cancellation check"]
  v5["Completion queue insertion"]
  v6["Task resume"]
  v7["Completion queue remaining <br/>check"]
  v8["Request processing"]
  v9["Processing result"]
  v1 -->|"May receive a completion <br/>callback"| v2
  v2 -->|"Pop under lock without <br/>checking for an empty queue"| v3
  v3 -->|"Check after releasing the <br/>lock"| v4
  v4 -->|"Enqueue if the request <br/>matches and is not canceled"| v5
  v5 -->|"Resume the task"| v6
  v5 -->|"Check in the processing <br/>function"| v7
  v7 -->|"Process if a request exists"| v8
  v7 -->|"Return ENOBUFS if initially <br/>empty"| v9
  v8 -->|"Return the processing result"| v9
  v8 -->|"May resume if requests <br/>remain and processing <br/>succeeds"| v6
```

Submission occurs under a lock, but its return value is not checked, so a failure may leave only the wrapper behind. The completion callback pops the front wrapper from the submission queue without checking whether it is empty, releases the lock, and checks for a matching request and cancellation. If the request does not match or was canceled, it skips insertion into the completion queue and task resumption. The processing function may return ENOBUFS if the completion queue is initially empty or after processing the last request when no other error occurred; failure to acquire or copy a buffer returns EPIPE. Safety involving synchronous callbacks, requests from other submitters, and the overall lock order requires separate verification.

## What should be checked before shutdown?

Even though code waits for the worker to exit, it does not establish that buffers and descriptors outlive all post-processing.

```mermaid
flowchart TB
  v1["Separate stream flush"]
  v2["Pending work error <br/>notification"]
  v3["Android shutdown"]
  v4["Descriptor cleanup"]
  v5["Stream destructor body"]
  v6["Allocated buffer cleanup"]
  v7["Allocator cleanup"]
  v8["Worker exit wait"]
  v1 -->|"Request asynchronous <br/>notification if a <br/>post-processor exists"| v2
  v3 -->|"Clean up after camera stop"| v4
  v4 -->|"Then delete streams"| v5
  v5 -->|"Clean up buffers first"| v6
  v6 -->|"Then release the allocator"| v7
  v7 -->|"Wait in the worker <br/>destructor after the <br/>destructor body"| v8
  v1 -->|"Distinguish from separate <br/>shutdown"| v3
```

When a post-processor exists, stream flush requests asynchronous notification of error completion for pending work. The worker destructor waits for exit but does not necessarily process the queue. Android shutdown deletes descriptors before streams without checking the camera stop return value, and the stream destructor body deletes allocated buffers before releasing the allocator. A virtual camera test is written to submit one buffer with the VideoRecording configuration, delete the allocator after stopping, and check return values for each state, but no execution results or canceled buffer status are provided. Verify device-specific stopping, post-processing callback lifetimes, and JPEG output boundaries directly.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
