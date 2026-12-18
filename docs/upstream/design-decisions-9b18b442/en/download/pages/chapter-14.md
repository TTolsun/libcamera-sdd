# Why can restarting succeed after a failed start?

Review copy

## What remains after a failed start?

If an error occurs after only some requests are submitted during startup, the running flag remains set. A restart can then return success without submitting the remaining requests.

```mermaid
flowchart TB
  v1["Start request"]
  v2["Running flag check"]
  v3["Immediate success"]
  v4["Camera start"]
  v5["Start failure"]
  v6["Running flag set"]
  v7["Pending request submission"]
  v8["Partial submission failure"]
  v9["Pending list retained"]
  v10["All submissions succeed"]
  v11["Pending list cleared"]
  v12["Restart request"]
  v1 -->|"Check the flag"| v2
  v2 -->|"Return if set"| v3
  v2 -->|"Start if clear"| v4
  v4 -->|"Return on failure"| v5
  v4 -->|"Set the flag on success"| v6
  v6 -->|"Submit pending requests"| v7
  v7 -->|"Return if submission fails <br/>partway"| v8
  v8 -->|"Keep the list"| v9
  v7 -->|"Complete if all succeed"| v10
  v10 -->|"Clear the list"| v11
  v9 -->|"Allow a restart"| v12
  v12 -->|"Check the flag"| v2
```

Previously submitted requests are not rolled back, and even successfully submitted requests remain on the pending list. This submission failure path does not itself change the request pool or available count, but a separate, non-canceled completion callback can increase the available count. If the camera itself fails to start, the function returns before setting the running flag. It clears the list only when all submissions succeed.

## Who owns the pending requests?

The request pool owns the requests; the pre-start pending list stores only pointers to them.

```mermaid
flowchart TB
  v1["Request pool check"]
  v2["Range error"]
  v3["Allocated buffer access"]
  v4["Buffer attachment check"]
  v5["Attachment failure"]
  v6["Running state check"]
  v7["Pending list storage"]
  v8["Control merge"]
  v9["Camera queue check"]
  v10["Queue call scheduled"]
  v11["Queue error"]
  v1 -->|"Return if out of range"| v2
  v1 -->|"Access if in range"| v3
  v3 -->|"Attach the buffer"| v4
  v4 -->|"Return on failure"| v5
  v4 -->|"Check on success"| v6
  v6 -->|"Store if not yet running"| v7
  v6 -->|"Merge if running"| v8
  v8 -->|"Request queueing"| v9
  v9 -->|"Schedule if the check passes"| v10
  v9 -->|"Return if the check fails"| v11
```

The code first checks the request pool bounds, but it does not separately check the size of the allocated buffer array accessed with the same index. Buffer attachment failure becomes ENOMEM, and EACCES from queueing while running becomes EBUSY. Successful queueing does not mean the code waits for capture to complete.

## Is the list restored if stopping fails?

Stopping while running first clears the pending list. If the camera fails to stop, the function returns without restoring the list and leaves the running flag set.

```mermaid
flowchart TB
  v1["Running flag check"]
  v2["Pre-start pool reuse"]
  v3["Pending list cleared"]
  v4["Camera stop"]
  v5["Stop failure return"]
  v6["Running flag cleared"]
  v7["Waiter notification"]
  v1 -->|"Reuse if clear"| v2
  v1 -->|"Clear the list if set"| v3
  v3 -->|"Call stop"| v4
  v4 -->|"Return on failure"| v5
  v4 -->|"Clear the flag on success"| v6
  v6 -->|"Wake waiters"| v7
```

The failure path for stopping while running does not itself directly change the request pool or available count, but a separate, non-canceled completion callback can increase the available count. If the running flag is already clear, the code reuses the requests in the pool but leaves the pending list intact. The proxy clears its own buffer flags even if the stop call fails. Requests not yet submitted to the camera cannot be assumed to be canceled by stopping it.

## Does a buffer become available if notification fails?

For a non-canceled completion, the code records the completion, reuses the request, and increments the available count even if event notification fails.

```mermaid
flowchart TB
  v1["Completion status check"]
  v2["Immediate return on <br/>cancellation"]
  v3["Completion record"]
  v4["Event notification"]
  v5["Notification failure log"]
  v6["Default request reuse"]
  v7["Available count increment"]
  v8["Waiter notification"]
  v1 -->|"Return if canceled"| v2
  v1 -->|"Record if not canceled"| v3
  v3 -->|"Write the event"| v4
  v4 -->|"Log if the write size <br/>differs"| v5
  v5 -->|"Continue to reuse"| v6
  v4 -->|"Reuse if the write size <br/>matches"| v6
  v6 -->|"Increment the count"| v7
  v7 -->|"Wake waiters"| v8
```

The completion callback does not directly change the pending list. Default reuse clears the request's buffer attachments, so they must be attached again on the next submission. Retrieving the completion list clears only the records; the available count is consumed separately. A wait decrements the count if the system is running when it wakes, while a non-blocking check decrements it whenever it is at least 1, regardless of the running state.

## What has been verified about buffer counts and reuse?

The excerpts do not establish a contract requiring the request count to equal the allocated buffer count, so check how the caller keeps the two counts aligned.

```mermaid
flowchart TB
  v1["Request count argument"]
  v2["Request pool"]
  v3["Pending pointers"]
  v4["Completion records"]
  v5["List retrieval"]
  v6["Pending list cleared"]
  v7["Request pool cleared"]
  v8["Allocated buffers freed"]
  v9["Allocator"]
  v10["Allocated buffers"]
  v1 -->|"Create the specified number <br/>of requests"| v2
  v2 -->|"Store pointers to requests"| v3
  v2 -->|"Record non-canceled <br/>completions"| v4
  v4 -->|"Copy and clear the records"| v5
  v3 -->|"Clear before freeing"| v6
  v6 -->|"Then clear the pool"| v7
  v7 -->|"Then free the buffers"| v8
  v9 -->|"Allocate buffers"| v10
  v10 -->|"Free the buffers"| v8
```

A request pool bounds check is not the same as checking the allocated buffer array size. Treating them as one responsibility can obscure the conditions for accessing both with the same index. A separate capture test creates one request per allocated buffer, retains the buffer on completion, and requeues the request. It checks for at least twice as many completions as buffers and checks that the completion count matches the successful buffer count. No execution results or verification of partial V4L2 failures were provided. Next, check the actual caller's buffer count contract and cleanup path after failure. The provided material also does not establish a direct connection between Android descriptors and this path.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
