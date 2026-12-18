# Why is the request still incomplete after the buffers return?

Review copy

## What is the request waiting for?

Even after all buffers return, the request remains incomplete if the IPA completion state is not ready.

```mermaid
flowchart TB
  v1["Request buffers"]
  v2["Buffer completion"]
  v3["IPA completion state"]
  v4["Request completion"]
  v1 -->|"Waits for completion"| v2
  v2 -->|"Allows completion when no <br/>buffers are pending"| v4
  v3 -->|"Allows completion when ready"| v4
```

For example, the request might seem ready to finish as soon as its last buffer returns, but the normal completion path also checks the state that waits for metadata. Merging controls into the processing list does not replace either condition.

## When are immediate controls merged?

Immediate controls are merged into the processing list when the request sequence number of the item at the front of the queue is less than or equal to the delayed context.

```mermaid
flowchart TB
  v1["Front request controls"]
  v2["Control classification"]
  v3["Delayed control list"]
  v4["Immediate control queue"]
  v5["Front sequence check"]
  v6["Merge and removal"]
  v7["Retained in queue"]
  v1 -->|"Classifies controls"| v2
  v2 -->|"Adds delayed controls"| v3
  v2 -->|"Adds remaining controls"| v4
  v4 -->|"Checks the front item"| v5
  v5 -->|"Merges if the sequence <br/>number is at or below the <br/>delayed context"| v6
  v5 -->|"Stops if the sequence <br/>number is greater"| v7
  v6 -->|"Checks the next front item"| v5
```

If the request sequence number is 10 and the delayed context is 9, the item remains in the queue; if the delayed context is 10, it is eligible for merging. The merge overwrites existing values and leaves the original request list untouched. If the front item is not yet eligible, later items are not inspected, so this does not establish a sorting guarantee for the entire queue.

## How does IPA handle controls and metadata?

IPA applies the request controls it receives and reports metadata according to where statistics are processed.

```mermaid
flowchart TB
  v1["IPA prepare entry"]
  v2["Request control application"]
  v3["Statistics location check"]
  v4["Inline statistics processing"]
  v5["Inline metadata report"]
  v6["Prepare complete signal"]
  v7["Separate statistics entry"]
  v8["Statistics processing <br/>condition check"]
  v9["Statistics buffer check"]
  v10["Early return"]
  v11["Non-inline metadata report"]
  v12["Statistics complete signal"]
  v1 -->|"Applies controls"| v2
  v2 -->|"Checks the location"| v3
  v3 -->|"Calls processing if inline"| v4
  v4 -->|"Reports when the call <br/>returns"| v5
  v5 -->|"Emits the signal"| v6
  v3 -->|"Finishes preparation if <br/>non-inline"| v6
  v7 -->|"Checks the condition"| v8
  v8 -->|"Checks the buffer if <br/>processing is needed"| v9
  v9 -->|"Returns if no buffer is <br/>available"| v10
  v9 -->|"Processes and reports if a <br/>buffer is available"| v11
  v8 -->|"Reports if processing is <br/>unnecessary"| v11
  v11 -->|"Emits the signal"| v12
```

If current or delayed request controls are present, the condition for skipping algorithm processing is not met. Even if an internal call returns early because inline statistics processing cannot find a buffer, the prepare caller continues and reports metadata. The provided scope does not show a call passing the earlier processing list as an IPA argument or a connection that turns the report into a completion state.

## What checks remain after the last buffer?

The normal completion check first verifies that no buffers are pending, then checks the IPA completion state.

```mermaid
flowchart TB
  v1["Stream buffer arrival"]
  v2["Front request match check"]
  v3["Request buffer completion"]
  v4["Return to stream"]
  v5["Completion check entry"]
  v6["Pending buffer check"]
  v7["IPA state check"]
  v8["Request completion and Idle"]
  v9["Still waiting"]
  v10["Pipeline retry"]
  v1 -->|"Checks for a match"| v2
  v2 -->|"Completes the buffer if it <br/>matches"| v3
  v2 -->|"Returns the buffer if it <br/>does not match"| v4
  v5 -->|"Checks pending buffers first"| v6
  v6 -->|"Returns if buffers remain"| v9
  v6 -->|"Checks the state if no <br/>buffers remain"| v7
  v7 -->|"Returns if IPA is incomplete"| v9
  v7 -->|"Completes the request if <br/>IPA is complete"| v8
  v8 -->|"Retries during state <br/>handling"| v10
  v9 -->|"Retries during IPA <br/>completion state handling"| v10
```

If the buffer matches the one assigned to the corresponding stream of the front request, it is completed as a request buffer; otherwise, it is returned to the stream. Within a request, each buffer must be completed exactly once. During IPA completion state handling, the pipeline is retried even if the completion check returns because buffers are pending. The diagram does not claim that buffer arrival directly invokes the completion check.

## Does a timeout wait for the same conditions?

Timeout cleanup cancels and returns buffers attached to remaining requests without waiting for the normal completion conditions.

```mermaid
flowchart TB
  v1["Camera timeout"]
  v2["Device stop"]
  v3["Remaining request check"]
  v4["Buffer attachment check"]
  v5["Attached buffer <br/>cancellation and completion"]
  v6["Request completion and <br/>removal"]
  v1 -->|"Stops the device"| v2
  v2 -->|"Checks remaining requests"| v3
  v3 -->|"Checks buffers"| v4
  v4 -->|"Cancels attached buffers"| v5
  v5 -->|"Completes the request after <br/>buffer cleanup"| v6
  v4 -->|"Completes the request if no <br/>buffers are attached"| v6
  v6 -->|"Checks the next request"| v3
```

Buffers already detached from a request are not completed again. Next, inspect the call in the actual product path that passes processing controls to IPA and the callback that turns metadata reports into a completion state.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
