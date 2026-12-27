# Request Processing, Stop and Recovery

Review copy

English translation · human review pending. Review states below refer to the Korean source.

If you restart immediately after stopping, one of the returned Requests may be cancelled again. A completion notification means only that processing of that Request has ended, not that Fence recovery has also finished.

<details open>
<summary>Terms in this document: Request, Fence, Thread, Stream, and 8 more</summary>

- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from `Camera::queueRequest` does not mean processing has finished, so check the completion result separately.
- **Fence**: An object that wraps, as an fd, the ready signal announcing that earlier work has finished.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **`FrameMetadata`**: `FrameMetadata` holds a Buffer's completion status, sequence number, timestamp, and Bytes used per Plane. Do not judge a Frame's validity from the Request status alone; check the `FrameMetadata` status too.
- **`CameraManager`**: `CameraManager` is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.
- **Event Loop**: An Event Loop repeatedly takes and processes Events and Messages arriving on a Thread. Deferred deletions assigned to that Thread are not processed automatically while its Event Loop is stopped, so check the shutdown order.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **`EACCES`**: `Camera::queueRequest` returns `-EACCES` without queuing the Request when the camera is not in the `Running` state. It checks for disconnection first, however, and returns `-ENODEV` if the camera is disconnected.
- **`ENODEV`**: In `Camera::queueRequest`, `-ENODEV` is returned when the camera is disconnected. The function checks for disconnection before checking the `Running` state, so first check the camera connection when you receive this error.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

An application submits a Request with `Camera::queueRequest()` and receives the result through `requestCompleted`. Completion signals are emitted in acceptance order, but the execution order of callbacks on different threads is not guaranteed.

For products that use their own work Queue, we recommend storing the capture session number with each item to prevent late resubmission from a previous session.

A return value of 0 means successful acceptance, so check the Request status and Frame status separately. After `stop()`, reconcile the notification for each accepted Request and the Fences remaining on its Buffers before preparing the Request again.

If switching configurations fails, use the following as your product's criterion for resuming. After `configure()` returns 0 for the selected configuration, prepare new Streams, Buffers and Requests. Submit them only after `start()` also succeeds.

[UVC single-frame request and completion · Request](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-frame) · [Conditions for a Fifth Registration](#d1-fig-vendors-capacity)

[Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) · [Request cancellation and reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html) · [Reconfiguration failure](https://ttolsun.github.io/libcamera-sdd/en/reconfigure-request-validation-developers.html)

## Requests combining buffers and controls

In the assumed log, A and B are accepted, followed by completion of B's buffer and then A's buffer. The request completion signal log shows A followed by B.

A request groups the buffers used for a frame with the capture settings, called controls. Result information, called metadata, is also associated with the request. Unsupported controls must not be included.

## Capture results after request acceptance

A return value of 0 from `Camera::queueRequest()` means that the upper-level checks and request acceptance succeeded. Device registration and capture success must be checked separately. A request rejected by the upper-level checks does not enter the queue.

In UVC, if control processing, acquisition of a free buffer slot, or device registration fails, the common pipeline cancels the request and handles its completion. Emission of its completion signal may also be delayed if an earlier request is still pending.

RequestComplete means that the request completed without being cancelled. It does not guarantee that the image is valid. FrameSuccess in `FrameMetadata` indicates a valid frame, while FrameError indicates that the data is corrupted or invalid.

FrameStartup means capture succeeded, but the frame is in the image quality startup phase and is recommended for non-use. With `FrameCancelled`, `FrameMetadata` fields other than status are invalid, and the request becomes `RequestCancelled`.

### Two Outcomes After Acceptance

> Two Outcomes After Acceptance  
> Request Acceptance  
> `Camera::queueRequest()` returns 0 if the request passes  
> the upper-level checks.  
> 1  
> Accept  
> Register · Successful  
> Device Registration  
> If the device accepts the  
> buffer, wait for buffer  
> completion.  
> Register · Failed Device  
> Registration  
> If registration fails, the  
> common pipeline cancels the  
> request.  
> 2  
> Result Check  
> Check the request status and frame status separately  
> in the completion notification.  
> 3  
> Complete  
> A request accepted at the upper level subsequently succeeds or fails at  
> device registration.  
> v1 · Accept · Request Acceptance · `Camera::queueRequest()` returns 0 if the request passes the upper-level checks.  
> v2 v1 → v2 · Register · Successful Device Registration · If the device accepts the buffer, wait for buffer completion. · v1\>v2  
> v3 v1 → v3 · Register · Failed Device Registration · If registration fails, the common pipeline cancels the request. · v1\>v3  
> v4 · v2 → v4 · v3 → v4 · Complete · Result Check · Check the request status and frame status separately in the completion notification. · v2\>v4 · v3\>v4

## Completion signals in acceptance order

Acceptance is the stage at which `Camera::queueRequest()` schedules processing, while device submission passes a prepared request to the device. Even after the buffers complete, the pipeline must complete the request separately. If the later request B completes while the earlier accepted request A is still pending, B's request completion signal is held until A completes.

### Signal Emission When B Completes First

Assume that a single camera accepts requests A and B in that order and submits them to the device without fences. Even if B's buffer and request status complete first, the request completion signals are emitted for A and then B.

[Diagram of request completion signals when B finishes first](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html#fig-developers-order)

## Buffer capacity and request limits

Queue depth is the number of requests that can be held or processed at the same time, and it must be specified for a particular queue. In a per-camera queue, later requests may wait because the request at the front is not ready or because the device submission limit has been reached.

The four buffers in the default UVC configuration and the common pipeline's limit of 32 device requests are different resources. The buffer count is not necessarily the request limit, and the limit does not mean that the actual device and driver will accept 32 registrations.

For example, if four requests using one buffer each are registered and all four slots are in use, registration of a fifth buffer may fail because no slot is free. A slot tracks a device buffer. The actual result depends on the configuration, driver, and which buffers have completed by that point.

### <a id="d1-fig-vendors-capacity"></a>Conditions for a Fifth Registration

If all four slots are still in use when registration of the fifth buffer is attempted, registration may fail because no slot is available. The common pipeline limit of 32 device requests does not mean that the actual device and driver will accept registration of 32 requests. The result depends on the configuration, the driver, and whether earlier requests have completed by then.

> Conditions for a Fifth Registration  
> Buffer Slot Preparation  
> Prepare device slots for the configured number of  
> buffers.  
> 1  
> Start  
> Four Buffer Registrations  
> The buffers for four requests are registered and  
> occupy the slots.  
> 2  
> Register  
> Fifth Registration  
> The fifth buffer registration fails if no slot is  
> free.  
> 3  
> Attempt  
> Failed Request Completion  
> The common pipeline cancels the request and handles  
> its completion notification.  
> 4  
> Result  
> This example assumes a UVC configuration with all four slots in use and  
> no buffers returned.  
> v1 · Start · Buffer Slot Preparation · Prepare device slots for the configured number of buffers.  
> v2 v1 → v2 · Register · Four Buffer Registrations · The buffers for four requests are registered and occupy the slots. · v1\>v2  
> v3 v2 → v3 · Attempt · Fifth Registration · The fifth buffer registration fails if no slot is free. · v2\>v3  
> v4 v3 → v4 · Result · Failed Request Completion · The common pipeline cancels the request and handles its completion notification. · v3\>v4

## Acceptance criteria for capacity and notification order

Define concurrent request capacity as the number of requests actually registered with and processed by the device under the required conditions. Define completion order separately as the order in which `requestCompleted` is emitted for the same camera. Do not confuse it with callback execution time.

Completion signals are emitted from the `CameraManager` thread. With the default connection, a slot connected to an Object runs immediately if it is in the same thread, or in the receiving object's event loop if it is in another thread. Ensure that pointers and references used for asynchronous delivery remain valid.

Callbacks running on the `CameraManager` thread must not block for long. Pass the following tests only when they demonstrate the product's specified capacity and order. If the conditions cannot be created or signal emission cannot be verified, mark the requirement pending.

| Input | Observation | Judgment |
| --- | --- | --- |
| Accept the required number of requests with valid buffers. | Record each request's device registration and buffer return times and its frame status to establish how many requests were registered concurrently and how they were processed. | Pass if the required number of requests is registered with the device concurrently, those requests are processed, and the frames meet the product's validity criteria. |
| Submit A and B in order and create conditions in which B completes first. | Record buffer completion, request status finalization, and completion signal emission separately. | Pass the order criterion if the request completion signals are emitted for A and then B. |
| Create conditions that cause registration to fail. | Record the acceptance return value, subsequent request status, and completion signal. | Pass the failure handling criterion if a failure after successful acceptance results in cancellation and a completion notification. |
| Reverse completion order or the required load conditions cannot be produced. | No signal emission record is available for those conditions. | Mark requirements that could not be observed as pending. |

## Expected and observed results of immediate restart

Assume that on one camera, requests A and B are in the device, and request C is waiting for a fence, the signal that its buffer may be used. The user presses stop and then start right away, and the product reuses the returned requests as they are.

Because all three requests have returned, it is easy to expect them to be in the same state. However, a cancellation notification means that request processing has ended, not that the request is ready to be submitted again.

| Check target | Common expectation | Actual criterion |
| --- | --- | --- |
| Return of the stop call | Successful device stop | Separate check of device error records |
| Cancellation notification | Immediately reusable | Check of request reset and fence reclaim |
| Restart | Automatic return of previous requests | Explicit resubmission by the product |

## Judging missed reclaim right after stop

For request reclaim, we recommend confirming that the completion notification, `requestCompleted`, is seen exactly once for each successfully submitted request. Rather than comparing only the accepted count with the notification count, match the request identifiers assigned by the product one by one to tell omissions from duplicates.

A request for which `queueRequest` returned an error directly was not accepted, so remove it from the list awaiting this notification. In contrast, keep a request that returned 0 as a target for checking the cancellation notification, even if device queuing fails later.

### Differences in reclaim results for three requests

Assume that the buffer of the third request still holds an unsignalled fence, the signal that the buffer may be used. Resetting the request does not remove that fence. If the request is resubmitted with its buffers still attached, it waits for the remaining fence again and is cancelled again when no signal arrives within the preparation time limit.

Notification reclaim and fence reclaim therefore need to be separate acceptance items.

> Differences in reclaim results for three requests  
> Different waiting locations  
> A and B are in the device, and C is waiting for its  
> fence.  
> 1  
> Pre-stop  
> Cancellation reclaim of A and B  
> Buffers in the device are processed as cancelled, and  
> notifications for both requests are delivered.  
> 2  
> Dev stop  
> Cancellation reclaim of C  
> C, never queued to the device, also gets a  
> cancellation notification, but the fence on its buffer  
> remains.  
> 3  
> Cleanup  
> Separate check of notification and fence  
> After confirming the three notifications and  
> reclaiming the fence of C, also confirm that earlier  
> use of the buffer has ended before reusing it.  
> 4  
> Verdict  
> Assumes that the UVC device stop succeeds, A and B have not finished  
> before stop, and the fence of C has not been signalled.  
> v1 · Pre-stop · Different waiting locations · A and B are in the device, and C is waiting for its fence.  
> v2 v1 → v2 · Dev stop · Cancellation reclaim of A and B · Buffers in the device are processed as cancelled, and notifications for both requests are delivered. · v1\>v2  
> v3 v2 → v3 · Cleanup · Cancellation reclaim of C · C, never queued to the device, also gets a cancellation notification, but the fence on its buffer remains. · v2\>v3  
> v4 v3 → v4 · Verdict · Separate check of notification and fence · After confirming the three notifications and reclaiming the fence of C, also confirm that earlier use of the buffer has ended before reusing it. · v3\>v4

## Repeated restart mixed with late follow-up work

If the product hands follow-up work of the completion notification to its own work queue, work from the previous capture can run after restart. Because the camera is running at that point, a validly reset previous request can be accepted into the new capture.

The sequence number returns to 0 after stop, so do not tell capture runs apart by sequence number alone.

Consider a policy in which the product assigns a run number at each start and stores with each request the run number in effect when it was submitted. Just before resubmission, follow-up work compares the stored run number with the current value and does not resubmit if they differ. Recording the run number only when late work executes cannot identify previous requests.

### Two ways of handling work from a previous run

> Two ways of handling work from a previous run  
> Holding of follow-up work  
> The product, having received the completion  
> notification, places the request resubmission work in  
> its own queue.  
> 1  
> Stopping  
> Start of a new capture run  
> The camera returns to the running state.  
> 2  
> Restart  
> No check · Resubmission by  
> previous work  
> If the other acceptance  
> conditions are met, a previous  
> request can be mixed into the  
> new capture.  
> Checked · Discarding of  
> previous work  
> The product detects the run  
> mismatch and reclaims  
> resources without  
> resubmission.  
> 3  
> Assumes that the product defers resubmission after notification to  
> separate work. This does not mean that libcamera provides a run check.  
> v1 · Stopping · Holding of follow-up work · The product, having received the completion notification, places the request resubmission work in its own queue.  
> v2 v1 → v2 · Restart · Start of a new capture run · The camera returns to the running state. · v1\>v2  
> v3 v2 → v3 · No check · Resubmission by previous work · If the other acceptance conditions are met, a previous request can be mixed into the new capture. · v2\>v3  
> v4 v2 → v4 · Checked · Discarding of previous work · The product detects the run mismatch and reclaims resources without resubmission. · v2\>v4

## Decisions remaining after the failure screen

Assume that a user stops preview A, selects configuration B, and the switch fails. Returning the screen to A may seem sufficient, but a failure return does not mean that the device has reverted to the A settings.

Under the public contract, a Stream remains valid until the next `configure()` or `release()` call, and this is not limited to successful calls. Therefore, no promise should be made that the Stream and Request objects of A remain usable after a failure.

Here, a Stream is a video output flow, and a Request is an object that bundles Buffers and settings to request capture.

## Point at which request resumption is allowed

Base the product resumption condition on whether a new configuration has been committed, not on whether old requests are rejected. An old object that can pass internal checks is still no evidence that the size, format, and device state match.

### Product recovery branches after a switch failure

The product must first choose whether to recover by returning to A or retrying B. Assuming the Camera is connected and A has finished stopping, the recommendation in either case is to wait for a new `configure()` to return 0 and prepare Stream, Buffer, and Request objects again from its result before starting. Submit requests only after `start()` also returns 0.

Compare the output video with the size and format of the chosen configuration. This is a proposed product policy, not behavior that the library enforces in full.

> Product recovery branches after a switch failure  
> End of A capture  
> Check the return value of `stop()` and the retrieval  
> results of previous Request objects.  
> 1  
> Stop  
> B apply failure  
> Record the `configure()` error and hold capture  
> resumption.  
> 2  
> Switch  
> Success · New object setup  
> If `configure()` for the chosen  
> configuration, A or B,  
> returns 0, prepare Buffer and  
> Request objects with the  
> resulting Stream, then submit  
> after `start()` returns 0.  
> Failure · Capture kept  
> stopped  
> If `configure()` for the chosen  
> configuration or the following  
> `start()` fails, do not submit,  
> and hand over to the fault  
> response procedure.  
> 3  
> This proposed product policy assumes the Camera remains connected and  
> the process has not terminated.  
> v1 · Stop · End of A capture · Check the return value of `stop()` and the retrieval results of previous Request objects.  
> v2 v1 → v2 · Switch · B apply failure · Record the `configure()` error and hold capture resumption. · v1\>v2  
> v3 v2 → v3 · Success · New object setup · If `configure()` for the chosen configuration, A or B, returns 0, prepare Buffer and Request objects with the resulting Stream, then submit after `start()` returns 0. · v2\>v3  
> v4 v2 → v4 · Failure · Capture kept stopped · If `configure()` for the chosen configuration or the following `start()` fails, do not submit, and hand over to the fault response procedure. · v2\>v4

## Test execution that protects real devices

Separate tests that induce configuration failure from tests that misuse old Request objects. Do not resubmit old Buffer or Request objects on a real device; check this counterexample on a test double that does not reach hardware.

Before testing, obtain approval for the failure injection method and device protection conditions for the target product. Test revalidation rejection and device apply failure in the order shown in the diagram below.

State rejection is a separate test that calls `configure()` before A is stopped; confirm `-EACCES`, then stop A and end the test. Device disconnection is also a separate test; once `configure()` returns `-ENODEV`, record a halt without attempting reconfiguration on the same Camera.

Also check a device apply failure during the first configuration and a reconfiguration failure on a Camera with a history of success as separate cases.

### Test progression with protection conditions

> Test progression with protection conditions  
> Stop condition setup  
> Define device protection conditions and record items  
> before starting the test.  
> 1  
> Prepare  
> Normal A capture  
> Record the Request completion and video format of A  
> as baseline values.  
> 2  
> Baseline  
> Induced B switch failure  
> Stop A, apply one selected failure point, and check  
> the return value.  
> 3  
> Failure  
> New configuration apply  
> Prepare new objects only when `configure()` returns 0,  
> and submit the new Request after `start()` returns 0.  
> 4  
> Recovery  
> New capture verdict  
> Compare the completion status of the new Request and  
> the video size and format.  
> 5  
> Verify  
> Applies only to revalidation rejection and device apply failure on a  
> Camera that remains connected. Assumes an approved test environment  
> capable of injecting device failures, with no submission of old objects  
> to a real device.  
> v1 · Prepare · Stop condition setup · Define device protection conditions and record items before starting the test.  
> v2 v1 → v2 · Baseline · Normal A capture · Record the Request completion and video format of A as baseline values. · v1\>v2  
> v3 v2 → v3 · Failure · Induced B switch failure · Stop A, apply one selected failure point, and check the return value. · v2\>v3  
> v4 v3 → v4 · Recovery · New configuration apply · Prepare new objects only when `configure()` returns 0, and submit the new Request after `start()` returns 0. · v3\>v4  
> v5 v4 → v5 · Verify · New capture verdict · Compare the completion status of the new Request and the video size and format. · v4\>v5
