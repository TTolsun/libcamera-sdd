# Can a request complete if frame generation fails?

Review copy

## Can a failed frame still complete a request?

A buffer whose frame generation failed still emits a completion signal, which can lead to request completion.

```mermaid
flowchart TB
  v1["Frame generation result"]
  v2["Error buffer"]
  v3["Successful buffer"]
  v4["Buffer completion signal"]
  v5["All buffers complete check"]
  v6["Request completion"]
  v7["Incomplete buffer under <br/>common contract"]
  v8["Submission queue head check"]
  v9["Pending head"]
  v10["Non-Pending head"]
  v11["No incomplete buffers check"]
  v12["Request notification"]
  v1 -->|"Mark as error if nonzero"| v2
  v1 -->|"Keep as successful if zero"| v3
  v2 -->|"Emit completion signal"| v4
  v3 -->|"Emit completion signal"| v4
  v4 -->|"Check completion"| v5
  v5 -->|"Proceed if all are complete"| v6
  v5 -->|"Skip the completion call if <br/>any buffers remain <br/>incomplete under the common <br/>contract"| v7
  v6 -->|"Check after completing the <br/>request"| v8
  v8 -->|"Stop notifications if <br/>Pending"| v9
  v8 -->|"Select if not Pending"| v10
  v10 -->|"Verify that no buffers <br/>remain incomplete"| v11
  v11 -->|"Remove and notify after <br/>verification"| v12
```

Although a generation failure might seem to prevent request completion, the virtual camera marks the buffer as an error and still emits a completion signal. Treating buffer and request completion as one operation cannot explain why request completion is handled separately after the error buffer is reported. The current virtual implementation supports only one stream, and the incomplete buffer branch in the diagram represents a general condition of the common completion contract. Even after a request is marked complete, notifications stop if the head of the submission queue is Pending; otherwise, an ASSERT verifies that the head has no incomplete buffers.

## When is a virtual request processed?

Virtual queue registration records a target time, schedules processing, and returns without waiting for completion.

```mermaid
flowchart TB
  v1["Common queue"]
  v2["Limit and readiness check"]
  v3["Device queue registration"]
  v4["Target time recording"]
  v5["Processing scheduling"]
  v6["Target time wait"]
  v7["Buffer pair copy"]
  v8["Frame processing"]
  v9["Registration deferred"]
  v1 -->|"Check the head"| v2
  v2 -->|"Stop if the limit is <br/>reached or the head is not <br/>ready"| v9
  v2 -->|"Remove and pass on the head <br/>if possible"| v3
  v3 -->|"Record in the virtual <br/>implementation"| v4
  v4 -->|"Schedule through the queue"| v5
  v5 -->|"Wait in the scheduled task"| v6
  v6 -->|"Copy after waiting"| v7
  v7 -->|"Process the copied pairs"| v8
```

The common path removes the ready head from the queue before placing it in the device queue to handle reentrancy. The virtual implementation records the later of the current time and the previous target plus the frame period as SensorTimestamp, records FrameDuration, and then schedules work. The work waits until the target time, then copies the stream configuration and buffer pointer pairs. It avoids continuing to traverse the original buffer map because the application may already manage the request when the last buffer signal returns.

## Does generation failure change the completion condition?

The virtual callback decides whether to call completeRequest based on the return value of completeBuffer, not the generation result.

```mermaid
flowchart TB
  v1["Image conversion"]
  v2["Generation result check"]
  v3["FrameError marking"]
  v4["Buffer completion signal"]
  v5["completeBuffer call"]
  v6["All buffers complete check"]
  v7["completeRequest call"]
  v8["Completion call skipped <br/>under common contract"]
  v1 -->|"Pass the return value"| v2
  v2 -->|"Mark as error if nonzero"| v3
  v2 -->|"Emit the signal if zero"| v4
  v3 -->|"Emit the signal even on <br/>error"| v4
  v4 -->|"Call from the callback"| v5
  v5 -->|"Return the tracking result"| v6
  v6 -->|"Call if true"| v7
  v6 -->|"Skip if false"| v8
```

The image generator returns -1 for unsupported formats and passes through conversion errors for supported formats. Virtual processing marks a nonzero result as FrameError but still emits a completion signal. Common completion handling first reports the buffer to the application, then returns whether all buffers are complete. If the return value is true, the virtual callback calls completeRequest; if false, it does not. Because the current virtual implementation supports only one stream, the false branch with other buffers remaining represents a general condition of the common contract.

## What happens when a UVC buffer is missing or ready?

UVC passes registration errors to common cancellation and does not check the completion return value in the buffer-ready callback.

```mermaid
flowchart TB
  v1["UVC queue entry"]
  v2["Stream buffer check"]
  v3["Missing buffer error"]
  v4["Control processing"]
  v5["Control result check"]
  v6["Device buffer registration"]
  v7["Registration result check"]
  v8["Registration success"]
  v9["Common cancellation"]
  v10["UVC buffer-ready callback"]
  v11["Timestamp recording and <br/>buffer completion"]
  v12["Request completion call"]
  v1 -->|"Find the buffer"| v2
  v2 -->|"Return an error if missing"| v3
  v3 -->|"Cancel in the common caller"| v9
  v2 -->|"Process controls if present"| v4
  v4 -->|"Pass the result"| v5
  v5 -->|"Return the error and cancel <br/>if negative"| v9
  v5 -->|"Register if nonnegative"| v6
  v6 -->|"Pass the result"| v7
  v7 -->|"Return the error and cancel <br/>if negative"| v9
  v7 -->|"Return 0 if nonnegative"| v8
  v8 -->|"Invoke the callback when <br/>the buffer-ready signal <br/>arrives"| v10
  v10 -->|"Record the buffer timestamp <br/>and complete the buffer"| v11
  v11 -->|"Call without checking the <br/>return value"| v12
  v9 -->|"Call after cancellation"| v12
```

If the target stream buffer is missing, UVC returns -ENOENT. If control processing or device buffer registration returns a negative value, it returns that error. The common caller cancels and completes the request for any nonzero device registration result. Return values from individual control conversions are not checked, and the UVC caller does not treat a positive control-setting return value as an error. When the separate ready callback arrives, it copies the buffer timestamp to SensorTimestamp and unconditionally calls completeRequest after completeBuffer.

## When does the completion call notify the application?

After marking the request complete, completeRequest sends notifications according to the state of the head of the submission-order queue.

```mermaid
flowchart TB
  v1["Request completion call"]
  v2["Request completion"]
  v3["Queue head check"]
  v4["Pending head"]
  v5["Non-Pending head"]
  v6["No incomplete buffers ASSERT"]
  v7["Queue removal and <br/>notification"]
  v8["Pending request reprocessing"]
  v1 -->|"Complete the request"| v2
  v2 -->|"Check the head"| v3
  v3 -->|"Stop returning requests if <br/>Pending"| v4
  v3 -->|"Select if not Pending"| v5
  v5 -->|"Verify buffer state"| v6
  v6 -->|"Return the request after <br/>verification"| v7
  v7 -->|"Check the next head"| v3
  v4 -->|"Reprocess pending requests"| v8
  v3 -->|"Reprocess when the queue is <br/>empty"| v8
```

If the head is Pending, the code stops returning requests. Otherwise, it uses ASSERT to verify that the head has no incomplete buffers, then removes it from the queue and notifies the application. Thus, even if a later request is marked complete first, it may not be reported immediately while an earlier request is Pending. Incomplete buffers must not be treated as a normal separate waiting condition. The handler must not access the request after the call returns, and the common code then retries registration of pending requests.

## What can the test verify?

The provided test checks successful counts and reuse for a single stream, but does not show execution results for either failure path.

The test counts successful buffers and completed requests in vimc, and reuses requests with their buffers. The target is twice the number of allocated buffers; the test passes if it receives at least that many and the two counts match. The expected value printed in the failure log is twice the actual threshold. Next, run the test in the relevant environment and reproduce virtual generation failure and UVC registration error separately to check the completion signals and request states.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
