# Why are pending requests canceled after the device stops?

Review copy

## What finishes first during a stop?

Pending requests are separated before the device stops and canceled from the front of the queue after the device stop call returns.

```mermaid
flowchart TB
  v1["Earlier request in device <br/>queue"]
  v2["Separated pending requests"]
  v3["Device stop returns"]
  v4["Pending request cancellation"]
  v5["Ordered return"]
  v1 -->|"Takes precedence in return <br/>order"| v5
  v2 -->|"Are canceled from the front"| v4
  v3 -->|"Starts after stop returns"| v4
  v4 -->|"Requests completion"| v5
```

For example, if an earlier request is in the device queue and the next request is waiting to be ready, the stop moves the latter to a separate queue so completion handling during the stop cannot send it back to the device. Pending requests are canceled only after the device stop call returns. If the earlier request is still pending, the completed later request also waits to be returned. The device-specific stop implementation cannot be determined here.

## Why do canceled requests need sequence numbers?

The stop path briefly adds canceled requests to the device queue and assigns them sequence numbers before passing them to completion handling.

```mermaid
flowchart TB
  v1["Separated request"]
  v2["Cancellation flag"]
  v3["Queue insertion and <br/>sequence assignment"]
  v4["Cancellation check"]
  v5["Completion handling"]
  v6["Device queueing"]
  v1 -->|"Cancels"| v2
  v2 -->|"Passes on"| v3
  v3 -->|"Checks cancellation"| v4
  v4 -->|"Completes if canceled"| v5
  v4 -->|"Passes on if not canceled"| v6
```

The request in this example is already canceled, so it goes to completion handling without being sent to the device. For a request that is not canceled, the pipeline attempts to queue it to the device and cancels it if the call fails. Completion handling returns requests in order and asserts that no buffers remain incomplete, so treating responsibility for completing buffers and request completion as a single step cannot explain that condition. The pipeline must not access the request after the completion function returns.

## When does the next request normally reach the device?

Normally, the pipeline checks the device queue limit and whether the front request is ready, then removes and processes it. When processing returns, it immediately checks the next pending request.

```mermaid
flowchart TB
  v1["Pending request received"]
  v2["Request preparation"]
  v3["Cancellation on preparation <br/>failure"]
  v4["Ready signal"]
  v5["Pending queue check"]
  v6["Device queue limit check"]
  v7["Front request readiness <br/>check"]
  v8["Removal from pending queue"]
  v9["Request processing"]
  v10["Request completion handling"]
  v11["Loop exit"]
  v1 -->|"Starts preparation"| v2
  v2 -->|"Specifies cancellation on <br/>failure"| v3
  v2 -->|"May signal readiness"| v4
  v4 -->|"Retries processing"| v5
  v5 -->|"Stops if no requests are <br/>pending"| v11
  v5 -->|"Checks limit if requests <br/>are pending"| v6
  v6 -->|"Stops if equal to limit"| v11
  v6 -->|"Checks readiness if not <br/>equal to limit"| v7
  v7 -->|"Stops if not ready"| v11
  v7 -->|"Removes if ready"| v8
  v8 -->|"Processes request"| v9
  v9 -->|"Repeats when processing <br/>returns"| v5
  v9 -->|"May invoke completion <br/>handling"| v10
  v10 -->|"Retries processing"| v5
```

After placing a request in the pending queue, the pipeline starts preparation using a 300 ms value. The documentation states that the request is canceled if preparation fails. If the front request is not ready, processing does not advance even if a later request is ready. A ready request is removed from the queue first to account for reentrancy. Completion handling may reenter during request processing, and once processing returns, the loop checks the next request without waiting for completion. Requests moved aside during a stop follow the cancellation completion path directly instead of this checking path.

## What does Android mark as an error?

In the Android completion path, if the request itself fails, the request and all output buffers in its descriptor are marked as errors.

```mermaid
flowchart TB
  v1["Android completion callback"]
  v2["Request status check"]
  v3["Whole request error"]
  v4["Descriptor completion call"]
  v5["Successful request <br/>post-processing"]
  v6["Individual buffer error"]
  v7["Request received during <br/>flush"]
  v8["Validation and preparation"]
  v9["Flush state check"]
  v1 -->|"Checks status"| v2
  v2 -->|"Reports an error if not <br/>complete"| v3
  v3 -->|"Calls completion handling"| v4
  v2 -->|"Processes if complete"| v5
  v5 -->|"Marks on missing source or <br/>sync failure"| v6
  v7 -->|"Validates and prepares first"| v8
  v8 -->|"Checks state on success"| v9
  v9 -->|"Reports an error if flushing"| v3
```

If fence handling fails for a Direct buffer and a fence remains, the completion callback restores the original acquire fence and marks the buffer successful. If the request is not in the successful completion state, it then reports a request error and marks all buffers as errors. After successful completion, a missing source buffer or failed synchronization post-processing marks only the affected buffer as an error. If metadata generation fails, it reports a result error and continues with empty metadata. In a separate submission path, a request that passes validation and preparation immediately triggers full error handling if a flush is in progress. If the pipeline is stopped and restart fails, the path returns that error. This excerpt alone cannot establish the connection between pipeline stop and the Android callback or the actual buffer return timing. Check the device stop implementation, the completion connection, and the buffer return path.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
