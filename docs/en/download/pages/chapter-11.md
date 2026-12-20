# Request queue and completion order boundary

Current edition · Human review pending

## Front request and device queue limit

If the front request is not prepared, later requests stay in the queue even if they finish preparing first. No path through doQueueRequests is confirmed where a request skips ahead to the device.

```mermaid
flowchart TB
  v1["Pending request loop"]
  v2["Device queue at limit"]
  v3["Front request not prepared"]
  v4["break: later requests wait <br/>too"]
  v5["pop then doQueueRequest"]
  v1 -->|"check queue size first"| v2
  v2 -->|"equals limit"| v4
  v2 -->|"has room"| v3
  v3 -->|"prepared#95; false"| v4
  v3 -->|"front is prepared"| v5
```

Each pass of the doQueueRequests loop first checks the device queue limit, then checks only prepared\_ of the front request. If either check trips, it breaks, so request B stays in the queue even after it is prepared, until front request A is prepared. Only when A is prepared does it pop A and pass it to doQueueRequest.

The limit check includes requests that have finished but not yet been notified, as long as they remain in queuedRequests\_. So even if A is prepared, B does not leave while the device queue is full. The value of maxQueuedRequestsDevice\_ for the handler in use is not in this material, so you need to check it directly.

300ms is the preparation time limit passed to prepare, and the timer starts only when there is a fence. So this value has nothing to do with when request completion is notified to the app. Meanwhile, PipelineHandler::stop cancels waiting requests without checking prepared\_ and passes them to doQueueRequest. These requests end as cancellation completions, so they do not skip ahead to the device; details are in section 4.

## Ready signal and reprocessing

The queue condition on the doQueueRequests path is not checked just once. It is rechecked from the start each time a prepared-complete signal fires or a request completes.

```mermaid
flowchart TB
  v1["prepare call"]
  v2["No fence"]
  v3["Waiting on fence"]
  v4["Timeout cancel"]
  v5["prepared signal"]
  v6["Recheck doQueueRequests"]
  v1 -->|"no fence"| v2
  v1 -->|"fence present"| v3
  v2 -->|"send without timer"| v5
  v3 -->|"last notifier cleared"| v5
  v3 -->|"timeout"| v4
  v4 -->|"send after cancel"| v5
  v5 -->|"signal connected"| v6
```

The prepared-complete signal goes out in three cases. With no fence, prepare sends immediately without a timer. With a fence, it clears the timer and sends when the last notifier is cleared. On timeout, it cancels the whole request with cancel and then sends.

300ms is not the deadline for notifying the app of request completion; it is the fence wait limit. After prepare registers all fence notifiers, the timer starts when notifiers remain to wait and the limit is not zero. Even while waiting for an earlier request, this request's fence wait can end. This limit determines when cancellation happens, not when notification happens.

If the timeout cancels a request, bufferCompleted goes out immediately only for the buffers still waiting. But the request status stays Pending until completeRequest is called, so the app's request completion notification is delayed separately. See sections 3 and 4 for when notifications for cancelled requests are sent.

The prepared-complete signal connects to doQueueRequests, which reruns the limit check and the front-request ready check in the same order. If the front request is still not prepared, the later request, which became prepared through cancellation, also stays in the queue. This conclusion applies only to the doQueueRequests path. PipelineHandler::stop is the exception: it cancels waiting requests without checking prepared\_ and passes them to doQueueRequest. Section 4 covers this.

## Separation of buffer completion signal and request completion notice

After both requests enter the device queue, if later request B finishes first, the buffer completion signal goes out right away. But the request completion notice is held until earlier request A finishes, and B keeps counting against the limit.

```mermaid
flowchart TB
  v1["B completeBuffer call"]
  v2["bufferCompleted sent <br/>immediately"]
  v3["B completeRequest call"]
  v4["Front A is Pending"]
  v5["B stays in queue, holds <br/>limit"]
  v6["A done, notify A and B"]
  v1 -->|"buffer signal first"| v2
  v1 -->|"handler completes directly"| v3
  v3 -->|"notify loop starts"| v4
  v4 -->|"stop if Pending"| v5
  v5 -->|"when A completes"| v6
```

Unlike the fence delay in the previous section, this case happens after A and B have already entered the device queue. When the handler calls completeBuffer, the bufferCompleted signal goes out first, and then the buffer is removed from the waiting buffer set. Even if completeBuffer returns true, the request does not end automatically, so the handler must call completeRequest directly for the status to be set to RequestComplete or RequestCancelled.

What holds B's notice is the notify loop in completeRequest. This loop notifies only non-Pending requests, starting from the front of queuedRequests\_, and stops when front request A is Pending. So B stays in the list with its status changed. Since this list size is used for the limit check, B takes a slot while it remains.

When A finishes, A and B are notified in succession, and then doQueueRequests is called. Cancellation and normal completion go out on the same signal, so a subscriber must check the request's status to tell them apart.

Whether the buffer signal of the later request actually reaches the app before the earlier request's notice depends on when the handler calls completeBuffer. This cannot be confirmed from the source. Look in the handler in use for where completeBuffer and completeRequest are each called.

## Same completion path for cancellation and device queue failure

Requests already cancelled and requests whose device queue function failed both gather at the same completeRequest. Their notice waits behind any earlier request that is still Pending.

```mermaid
flowchart TB
  v1["doQueueRequests path"]
  v2["stop path"]
  v3["doQueueRequest enqueue"]
  v4["device queue function fails"]
  v5["completeRequest"]
  v6["hold if front Pending"]
  v1 -->|"front prepared, has room"| v3
  v2 -->|"call directly, no check"| v3
  v3 -->|"cancel flag skips function"| v5
  v3 -->|"no flag, nonzero return"| v4
  v4 -->|"call cancelRequest"| v5
  v5 -->|"notify loop proceeds"| v6
```

On the doQueueRequests path, a cancelled request must first be prepared at the front of the waiting queue and have room in the device queue before it can enter the delivery stage. By contrast, PipelineHandler::stop takes the waiting requests moved out by swap, cancels them after stopDevice, and then calls doQueueRequest directly without checking prepared\_ or maxQueuedRequestsDevice\_.

Regardless of the path, a request enters queuedRequests\_, receives a sequence number, and then checks the cancel flag. So an already cancelled request also consumes a number and ends with completeRequest without calling the device queue function. If there is no flag but the device queue function returns a nonzero value, cancelRequest cancels it and then completes it. At that point, a buffer completion signal goes out first for each waiting buffer.

A device queue failure is not passed back to the caller as a return value. It is observed as the buffer cancel signal and the RequestCancelled status. Because the notice after completion follows the same rules as a normal request, if an earlier request is Pending, the failed request also stays in the queue with its status changed and takes up a limit slot.

A buffer in an error state other than FrameCancelled does not turn the request into a cancellation, so it can end as RequestComplete. For requests notified during stop, check whether status is RequestCancelled.

## State and validity boundary for applying a configuration

Configuration goes to the handler only when the state is allowed and validate returns Valid. Adjusted and Invalid are both rejected with the same error.

```mermaid
flowchart TB
  v1["State check"]
  v2["return negative error"]
  v3["clear Stream then validate"]
  v4["reject with -EINVAL"]
  v5["handler configure"]
  v6["return handler error"]
  v7["rebuild active stream list"]
  v1 -->|"state not allowed"| v2
  v1 -->|"state allowed"| v3
  v3 -->|"not Valid"| v4
  v3 -->|"Valid"| v5
  v5 -->|"handler error"| v6
  v5 -->|"handler success"| v7
```

Camera judges only the state and validity itself and leaves actual stream configuration to the handler. If the state is not Acquired or Configured, it returns the negative error as is; the docs and state tests show this as -EACCES. If allowed, it first clears Stream to nullptr for every StreamConfiguration and then calls validate. If the result is not Valid, it rejects with the same -EINVAL whether the result is Adjusted or Invalid.

The change that clears Stream stays on the configuration object, so it remains in effect even after rejection. By contrast, emptying activeStreams\_ runs after handler success. So when the request is rejected or the handler returns an error, the previous active streams are kept. A handler error is returned as received.

After the handler succeeds, the active stream list is refilled and the Stream connection is checked. Whether the code runs after a Fatal log when the connection is empty is not confirmed, so the return value is not asserted. Other side effects that validate leaves on the configuration object, and the internals of the rkisp1 handler, are also not confirmed by the material.

Check whether configure in the handler in use connects a Stream to every StreamConfiguration.

## Check order for request creation and submission

A request can be created in Configured or Running, but submission is possible only in Running. Submission checks proceed in order: state, ownership, then request contents.

```mermaid
flowchart TB
  v1["Running check"]
  v2["Ownership check"]
  v3["Request content check"]
  v4["Handler queue after patch"]
  v5["Reject return"]
  v1 -->|"if Running"| v2
  v1 -->|"else state error"| v5
  v2 -->|"same camera"| v3
  v2 -->|"different gives -EXDEV"| v5
  v3 -->|"all pass"| v4
  v3 -->|"content problem -EINVAL"| v5
```

createRequest returns nullptr if the state is not Configured or Running, and registers the created request with the handler. For submission, if the state is not Running it fails at the first check with a state error. The state test shows that submitting a Request created directly in the Configured state gets -EACCES. Because it does not reach the ownership check, whether a request from another camera is involved does not show at this stage.

In Running, a request made by another camera is rejected with -EXDEV. Then requests that are not Pending, requests that do not use the camera's control info, requests with no buffer, and requests holding a buffer that is not an active stream are all rejected with -EINVAL.

If all checks pass, patchControlList fills in the controls. A control is added only when AnalogueGainMode or ExposureTimeMode is present in the camera controlInfo and the request does not yet have it. Then PipelineHandler::queueRequest is called with the Queued type. The subsequent code is cut off in the excerpt, so the return value is not confirmed.

addBuffer returns -EINVAL if stream is null, and -EEXIST if the buffer still has a fence or the same stream is duplicated. The body of reuse is not in the material. When submission is rejected, check the return code to see which check triggered it.

## cam request creation, submission limits, and discarding cancelled requests

cam returns a creation step failure immediately, checks the capture limit just before submission, merges control values only when a script exists, and discards cancelled requests without output.

```mermaid
flowchart TB
  v1["queueRequest wrapper"]
  v2["return 0 at limit"]
  v3["merge script controls"]
  v4["count up then submit"]
  v5["requestComplete"]
  v6["discard cancelled request"]
  v7["processRequest schedule"]
  v1 -->|"capture limit reached"| v2
  v1 -->|"script present"| v3
  v1 -->|"no script"| v4
  v3 -->|"after merge"| v4
  v4 -->|"completion signal"| v5
  v5 -->|"RequestCancelled"| v6
  v5 -->|"other states"| v7
```

cam allocates buffers for each stream, reduces nbuffers to the minimum of the allocated counts, and puts the i-th buffer of every stream into the i-th request. Allocation failure and request creation failure return -ENOMEM. Buffer add failure returns the error as received. If it returns mid-loop, requests already created remain in requests\_.

The submit wrapper returns 0 without error when the capture limit is reached. So if the capture limit is smaller than the number of submissions in the start loop, the remaining requests are silently not submitted. This is not an error. Check in the options in use which is smaller, the capture limit or the buffer count.

Below the limit, control values for that frame are merged with OverwriteExisting only when a script exists. Without one, the counter is incremented and the request is submitted immediately with no merge. The counter increments regardless of submission success. If submission fails in the start loop, it stops the camera and sink and returns the error.

Cancelled requests are discarded with no output, no count, and no resubmission. The rest print an info line in processRequest, and if the metadata option is on, print control names and values line by line. When the sink holds a request, requeue is false, so processRequest does not resubmit. sinkRelease later calls queueRequest after reuse.

When the limit is reached, it emits captureDone and does not resubmit. Any request arriving after that returns without output. The resubmission path does not check the return value. The capture test looks at the same flow with a single vimc stream and does not check completion order or device queue failure.
