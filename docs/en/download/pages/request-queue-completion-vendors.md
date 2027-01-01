# Request Processing, Stop and Recovery

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A Request groups settings and buffers for one capture. It may be cancelled again just after restart. Completion ends request processing. A Fence signalling the end of previous buffer use may still need to be reclaimed.

An application submits a Request with `Camera::queueRequest()` and receives the result through `requestCompleted`. Completion signals are emitted in acceptance order, but the execution order of callbacks on different threads is not guaranteed.

For products that use their own work Queue, we recommend storing the capture session number with each item to prevent late resubmission from a previous session.

A zero return from `queueRequest()` means acceptance. At completion require both `RequestComplete` and `FrameSuccess` on the intended buffer for a good image. On a cancelled request, ignore metadata other than status for a `FrameCancelled` buffer. At shutdown account for completion per request and Fence recovery per buffer.

If a configuration switch fails, keep capture stopped and choose the configuration to restore. With the camera still connected, wait for `configure()` to return 0, then prepare new buffers and Requests for the resulting streams. Submit them only after `start()` also returns 0.

[UVC single-frame request and completion · Request](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-frame) · [Conditions for a Fifth Registration](#d1-fig-vendors-capacity)

[Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) · [Request cancellation and reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html) · [Reconfiguration failure](https://ttolsun.github.io/libcamera-sdd/en/reconfigure-request-validation-developers.html)

## Requests combining buffers and controls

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

For each Request ID on one camera, log the return value of `queueRequest()`, the buffer completion time and the emission time of `requestCompleted`. Compare emission order with the acceptance order of calls that returned zero.

### Signal Emission When B Completes First

One camera accepts A then B and submits both without Fences. Even if B’s buffer and Request status finish first, the signal log must show A → B. Defer judgement if you only have callback times from different threads.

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

A and B return from the device, while C can be cancelled before reaching it. Even with all three notifications, check C’s buffer separately before reuse.

| Check target | Common expectation | Actual criterion |
| --- | --- | --- |
| Return of the stop call | Successful device stop | Separate check of device error records |
| Cancellation notification | Immediately reusable | Check of request reset and fence reclaim |
| Restart | Automatic return of previous requests | Explicit resubmission by the product |

## Judging missed reclaim right after stop

For request reclaim, we recommend confirming that the completion notification, `requestCompleted`, is seen exactly once for each successfully submitted request. Rather than comparing only the accepted count with the notification count, match the request identifiers assigned by the product one by one to tell omissions from duplicates.

A request for which `queueRequest` returned an error directly was not accepted, so remove it from the list awaiting this notification. In contrast, keep a request that returned 0 as a target for checking the cancellation notification, even if device queuing fails later.

### Differences in reclaim results for three requests

Resetting C does not remove an unsignalled Fence from its buffer. Resubmitting with that buffer still attached can cause another timeout and cancellation.

To restart with the same configuration, check both the `stop()` result and device error logs. Account for each accepted request’s completion, reclaim remaining Fences and discard resubmission jobs from the previous run. Defer reuse if shutdown or recovery is uncertain. Prepare the requests again and resubmit only after `start()` returns zero.

Record the notification count per Request and the Fence retrieval result per buffer separately. When C completes, call `releaseFence()` on each of its buffers. `null` means no Fence remains on that buffer. If a Fence is returned, the app takes responsibility for it. Retrieval alone does not end prior use. In this test, confirm that prior use has ended before resubmitting the buffer. · [Test with only one of two Fences signalled](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-vendors.html#vendor-partial-signal)

> Differences in reclaim results for three requests  
> Different waiting locations  
> Unfinished UVC requests A and B are in the device; C  
> waits for an unsignalled fence.  
> 1  
> Pre-stop  
> Cancellation reclaim of A and B  
> When UVC stop succeeds, device buffers A and B are  
> cancelled and both requests are notified.  
> 2  
> Dev stop  
> Cancellation reclaim of C  
> C, never queued to the device, is also notified of  
> cancellation, but its buffer fence remains.  
> 3  
> Cleanup  
> Separate notification and fence checks  
> Confirm all three notifications, reclaim C's fence,  
> and confirm earlier buffer use has ended before reuse.  
> 4  
> Verdict  
> Assumes that the UVC device stop succeeds, A and B have not finished  
> before stop, and the fence of C has not been signalled.  
> v1 · Pre-stop · Different waiting locations · Unfinished UVC requests A and B are in the device; C waits for an unsignalled fence.  
> v2 v1 → v2 · Dev stop · Cancellation reclaim of A and B · When UVC stop succeeds, device buffers A and B are cancelled and both requests are notified. · v1\>v2  
> v3 v2 → v3 · Cleanup · Cancellation reclaim of C · C, never queued to the device, is also notified of cancellation, but its buffer fence remains. · v2\>v3  
> v4 v3 → v4 · Verdict · Separate notification and fence checks · Confirm all three notifications, reclaim C's fence, and confirm earlier buffer use has ended before reuse. · v3\>v4

## Repeated restart mixed with late follow-up work

If the product hands follow-up work of the completion notification to its own work queue, work from the previous capture can run after restart. Because the camera is running at that point, a validly reset previous request can be accepted into the new capture.

The sequence number returns to 0 after stop, so do not tell capture runs apart by sequence number alone.

Store the capture session ID when submitting the Request. Drop the work if its ID differs from the current session just before resubmission. Assigning the ID when the job runs would conceal stale work.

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

After a failed switch, do not probe recovery by submitting the old Request. Acceptance cannot confirm that the size, format and device state agree. · [State retained at each failure point](https://ttolsun.github.io/libcamera-sdd/en/reconfigure-request-validation-developers.html#configure-failures)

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
> Record A's Request completion and video format as  
> baseline values.  
> 2  
> Baseline  
> Induced B switch failure  
> Stop A, apply one selected failure point, and check  
> the return value.  
> 3  
> Failure  
> Apply new configuration  
> Prepare new objects only when `configure()` returns 0;  
> submit the new Request after `start()` returns 0.  
> 4  
> Recovery  
> Verify · New capture verdict  
> If `configure()` and `start()`  
> succeed, compare the new  
> Request completion status and  
> video size and format.  
> Verify · Stop on failure  
> If `configure()` or `start()`  
> fails, stop submission and  
> capture.  
> 5  
> Applies only to revalidation rejection and device apply failure on a  
> Camera that remains connected. Assumes an approved test environment  
> capable of injecting device failures, with no submission of old objects  
> to a real device.  
> v1 · Prepare · Stop condition setup · Define device protection conditions and record items before starting the test.  
> v2 v1 → v2 · Baseline · Normal A capture · Record A's Request completion and video format as baseline values. · v1\>v2  
> v3 v2 → v3 · Failure · Induced B switch failure · Stop A, apply one selected failure point, and check the return value. · v2\>v3  
> v4 v3 → v4 · Recovery · Apply new configuration · Prepare new objects only when `configure()` returns 0; submit the new Request after `start()` returns 0. · v3\>v4  
> v5 v4 → v5 · Verify · New capture verdict · If `configure()` and `start()` succeed, compare the new Request completion status and video size and format. · v4\>v5  
> v6 v4 → v6 · Verify · Stop on failure · If `configure()` or `start()` fails, stop submission and capture. · v4\>v6

## Acceptance tests for required Android outputs and JPEG error results

The Android adapter in public libcamera provides stream configuration, JPEG and NV12 post-processing, and result and error notification. Vendors must decide the output combinations and sizes required by the target product and verify them down to the actual data. The pass criteria here are proposals for acceptance testing and have not yet been verified on a real device.

Check the output configuration in `CameraDevice::configureStreams`. The JPEG implementation starts at the encoder selection in `PostProcessorJpeg::configure`, where ChromeOS builds use EncoderJea and other builds use EncoderLibJpeg. For the maximum JPEG size, check both `CameraDevice::maxJpegBufferSize` and jpegBufferSize of the target buffer backend.

For JPEG, verify the size information and the actual decoding result even when the buffer status is OK. In particular, do not assume that insufficient space in libjpeg is reported as a buffer error. The pass criteria for the flush test follow the camera3.h contract for device API 3.3, which this adapter declares. Under that contract, `flush()` must return only when no requests or buffers remain outstanding, and must return within 1000 ms. This is a requirement to verify by testing, not behavior that the current implementation guarantees.

| Test | Observed result | Pass criterion |
| --- | --- | --- |
| Output combinations required by the product | Configuration return value and buffer status per output | Every combination configures and the data of each output is correct. |
| Complex scene at maximum size and quality, including thumbnail | JPEG size, buffer capacity, decoding result | The data and the trailing size information fit within the buffer and the image decodes. |
| Induced JPEG space shortage | Buffer status, error notification, actual data | Corrupted or empty output is not delivered as OK. |
| Post-processing destination fence exceeding 300 ms | Buffer error, release_fence, result order | The error and fence of the affected buffer are delivered and acceptance order is preserved. |
| libcamera request failure | Request error, shutter, status of all buffers | A request error and errors for all buffers are delivered, with no shutter. |
| flush with concurrent request submission during post-processing | `flush()` return timing, per-request errors, buffer status and return count, release_fence | `flush()` returns within 1000 ms with no requests or buffers outstanding, and every output buffer has been returned exactly once, with none missing or duplicated. Requests in process at the time of the call either complete normally or end with errors matching the scope of the failure. Requests newly submitted after `flush()` starts and before it returns get a request error, with all output buffers returned in error. The release_fence of an error buffer is the received acquire fence if it was not waited on, or -1 if the wait has completed. |
| close and reconfiguration during post-processing | Crashes, memory access errors, shutdown time | No errors or hangs occur in repeated tests. |
| Repeated request failures and flush | Internal buffer count and memory usage | Neither keeps growing with the number of repetitions. |

[Android requests and results](https://ttolsun.github.io/libcamera-sdd/en/android-hal-request-lifetime-developers.html)
