# Stop, reconfiguration and request reuse

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Stopping a preview does not necessarily make the buffer used for the last frame ready for reuse. Even when a Request representing one capture has completed, the application must separately check whether the device and the buffer's previous user have finished with it.

[UVC single-frame request and completion](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-frame) · [Cleanup order of the common stop function](#d1-fig-developers-stop)

## Cancelling device and waiting requests

A frame's Request may already have reached the device or may still be waiting its turn. Start with `PipelineHandler::stop()` in the pipeline handler, which handles device-specific configuration and capture, to see where responsibility for the two cases divides.

The common code moves `waitingRequests_` into a local queue and calls `stopDevice()`. Separating the waiting queue first prevents waiting Requests from being submitted to the device while `stopDevice()` handles completions. Once the device-specific implementation completes the Requests already passed to the device, the common code calls cancel and doQueueRequest on the waiting Requests in order.

A cancelled waiting Request receives a sequence number and enters `queuedRequests_`, but `completeRequest` completes it without submitting it to the device. The ordering in which earlier device Requests are cleared first depends on `stopDevice` completing all Requests on the device side.

### <a id="d1-fig-developers-stop"></a>Cleanup order of the common stop function

> Cleanup order of the common stop function  
> Queue separation  
> `Pending` requests are moved to a local queue so that  
> completion handling cannot submit them again.  
> 1  
> Entry  
> `stopDevice` call  
> The device-specific implementation first completes the  
> requests handed to the device.  
> 2  
> Device  
> Sequential cancellation of remaining requests  
> cancel and doQueueRequest are called in local queue  
> order.  
> 3  
> Waiting  
> Empty queue check  
> Both request queues are checked to be empty, and the  
> request sequence number returns to 0.  
> 4  
> Exit  
> Function order on the condition that `stopDevice` completes all requests  
> handed to the device before returning.  
> v1 · Entry · Queue separation · `Pending` requests are moved to a local queue so that completion handling cannot submit them again.  
> v2 v1 → v2 · Device · `stopDevice` call · The device-specific implementation first completes the requests handed to the device. · v1\>v2  
> v3 v2 → v3 · Waiting · Sequential cancellation of remaining requests · cancel and doQueueRequest are called in local queue order. · v2\>v3  
> v4 v3 → v4 · Exit · Empty queue check · Both request queues are checked to be empty, and the request sequence number returns to 0. · v3\>v4

[Restart after stopping or changing configuration](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#stop)

## Late completion notifications and buffer reuse

`completeRequest` removes and reports a Request only when it is at the front of `queuedRequests_` and has finished. A callback in the same execution flow that calls `queueRequest` during stopping receives `-EACCES` because the camera is no longer running.

A callback on another thread or in an application work queue may run after `stop()` returns. After a restart, compare the capture session that scheduled the work with the one executing it and discard stale work without resubmitting its Request. The camera returns to the running state only after a successful start, and the caller must keep start and stop from overlapping.

After completion, `Request::reuse()` returns the state to `Pending` and clears controls and metadata, so save the results first and restore the required controls. `ReuseBuffers` retains the buffer connections, while the default mode requires `addBuffer` to reconnect them. Do not rely on reuse to reject a Request that is still being processed.

A Fence signals whether a buffer's previous use has finished, and it may remain in either reuse mode. Take any remaining Fence from each buffer with `releaseFence()` and verify that the previous use has ended. If the next capture needs a new Fence, use the default mode and register the buffer and Fence together with `addBuffer`.

### Fence branches on the ReuseBuffers path

> Fence branches on the `ReuseBuffers` path  
> Request state reset  
> The reuse function reattaches the same buffers to the  
> request.  
> 1  
> Notified  
> Retained · Waiting on the  
> previous fence again  
> On resubmission, prepare waits  
> for the remaining fence and  
> times out if no signal  
> arrives.  
> Reclaim · Detachment of the  
> previous fence  
> Detach it with releaseFence  
> and submit after confirming  
> that the buffer is ready for  
> use.  
> 2  
> Assumes that an unsignalled fence remains on the buffer of a cancelled  
> request whose completion notification has been received.  
> v1 · Notified · Request state reset · The reuse function reattaches the same buffers to the request.  
> v2 v1 → v2 · Retained · Waiting on the previous fence again · On resubmission, prepare waits for the remaining fence and times out if no signal arrives. · v1\>v2  
> v3 v1 → v3 · Reclaim · Detachment of the previous fence · Detach it with releaseFence and submit after confirming that the buffer is ready for use. · v1\>v3

[Recovering remaining fences and reusing buffers](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html#dev-release-reuse)

## Streams retained after reconfiguration failure

After capture stops, a handler failure while applying configuration B may leave the streams from configuration A in the active list. A stream is an output path. `Camera::configure()` replaces the list only after the handler succeeds, so the failed input configuration must not be treated as a valid copy of A.

With a test handler, a subsequent successful `start()` and an old Request that passes the other checks can lead `queueRequest()` to return 0. A matching stream pointer does not guarantee compatible dimensions and format or that configuration A remains on the device.

In UVC, the USB video device standard, a returned format that differs from the requested format causes an error even if `setFormat()` succeeded, and the function does not restore the previous format. Do not resubmit the old objects to a real device. After `configure()` succeeds for the intended configuration, prepare new buffers and Requests for its streams and submit them only after `start()` succeeds.

[Check actual outputs after capture restarts](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#stop)

### Update boundary inside configure

> Update boundary inside configure  
> State condition check  
> Only a connected Camera in the Acquired or `Configured`  
> state proceeds.  
> 1  
> Entry  
> Stream pointer removal  
> The Stream links of the input configuration are  
> changed to `nullptr`.  
> 2  
> Reset  
> Input configuration revalidation  
> Only a `Valid` result is passed to the handler.  
> 3  
> Validate  
> Handler configuration  
> A nonzero value is returned to the caller unchanged.  
> 4  
> Apply  
> Active list replacement  
> The list and configuration are filled with the Stream  
> objects of the successful handler, then the state  
> changes to `Configured`.  
> 5  
> Update  
> The success path after passing the state check; an intermediate failure  
> does not reach the later Camera state update.  
> v1 · Entry · State condition check · Only a connected Camera in the Acquired or `Configured` state proceeds.  
> v2 v1 → v2 · Reset · Stream pointer removal · The Stream links of the input configuration are changed to `nullptr`. · v1\>v2  
> v3 v2 → v3 · Validate · Input configuration revalidation · Only a `Valid` result is passed to the handler. · v2\>v3  
> v4 v3 → v4 · Apply · Handler configuration · A nonzero value is returned to the caller unchanged. · v3\>v4  
> v5 v4 → v5 · Update · Active list replacement · The list and configuration are filled with the Stream objects of the successful handler, then the state changes to `Configured`. · v4\>v5

[Adjustment and revalidation before application](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html#dev-configure-revalidation)

## Immediate rejection and cancellation after acceptance

`Camera::queueRequest` checks the camera state, the Request's camera and `Pending` state, its control list, buffers, and streams. The control list holds capture settings such as exposure time. If its infoMap does not point to this camera's control information map, the call rejects the Request with `-EINVAL`. Set the required values in the Request's existing control list instead of replacing the list. If the call immediately returns a negative error, handle the return value rather than waiting for a completion notification for that call.

[Point at which request resumption is allowed](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#stop)

A return value of 0 means the Request was passed asynchronously to the pipeline. If queueRequestDevice later fails, cancelRequest cancels and completes it through `completeRequest`, and the notification waits if an earlier Request has not finished.

In UVC, `streamOff` can fail without producing cancellation notifications, yet releaseBuffers is still called. Do not reuse an uncompleted Request or its buffers until the device has stopped and its use of those buffers has ended. Inspect `stopDevice` and `imageBufferReady` next, and coordinate stopping and resubmission in the application.

### Two observation paths for resubmission failure

> Two observation paths for resubmission failure  
> Acceptance checks  
> `queueRequest` checks the state and request contents.  
> 1  
> Call  
> At once · Call error return  
> If a check fails, a negative  
> value is returned and the  
> completion notification path  
> is not entered.  
> Accepted · Device queuing  
> cancellation  
> If device queuing fails after  
> a 0 return, it leads to  
> request completion with  
> cancelled status.  
> 2  
> Assumes that a reset request is submitted again and there is no race with  
> an ongoing stop call.  
> v1 · Call · Acceptance checks · `queueRequest` checks the state and request contents.  
> v2 v1 → v2 · At once · Call error return · If a check fails, a negative value is returned and the completion notification path is not entered. · v1\>v2  
> v3 v1 → v3 · Accepted · Device queuing cancellation · If device queuing fails after a 0 return, it leads to request completion with cancelled status. · v1\>v3
