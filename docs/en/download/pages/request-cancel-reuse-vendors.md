# Acceptance criteria for request reclaim after stop and repeated restart

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The return of the stop call alone is not enough to judge that every request can be reused right away. This page explains why request notifications, fences left on buffers, and late follow-up work from the previous capture need separate checks.

<details open>
<summary>Terms in this document: Buffer, UVC, Request, libcamera, and 1 more</summary>

- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

**When all three requests come back as cancelled at stop, why can only one of them be cancelled again after restart?**

[UVC single-frame request and completion · Request](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-frame) · [Differences in reclaim results for three requests](#d1-fig-vendors-stop)

## Expected and observed results of immediate restart

Assume that on one camera, requests A and B are in the device, and request C is waiting for a fence, the signal that its buffer may be used. The user presses stop and then start right away, and the product reuses the returned requests as they are.

Because all three requests have returned, it is easy to expect them to be in the same state. However, a cancellation notification means that request processing has ended, not that the request is ready to be submitted again.

| Check target | Common expectation | Actual criterion |
| --- | --- | --- |
| Return of the stop call | Successful device stop | Separate check of device error records |
| Cancellation notification | Immediately reusable | Check of request reset and fence reclaim |
| Restart | Automatic return of previous requests | Explicit resubmission by the product |

## Judging missed reclaim right after stop

For request reclaim, we recommend confirming that the completion notification, requestCompleted, is seen exactly once for each successfully submitted request. Rather than comparing only the accepted count with the notification count, match the request identifiers assigned by the product one by one to tell omissions from duplicates.

A request for which queueRequest returned an error directly was not accepted, so remove it from the list awaiting this notification. In contrast, keep a request that returned 0 as a target for checking the cancellation notification, even if device queuing fails later.

### <a id="d1-fig-vendors-stop"></a>Differences in reclaim results for three requests

Assume that the buffer of the third request still holds an unsignalled fence, the signal that the buffer may be used. Resetting the request does not remove that fence. If the request is resubmitted with its buffers still attached, it waits for the remaining fence again and is cancelled again when no signal arrives within the preparation time limit. Notification reclaim and fence reclaim therefore need to be separate acceptance items.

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

The sequence number returns to 0 after stop, so do not tell capture runs apart by sequence number alone. Consider a policy in which the product assigns a run number at each start and stores with each request the run number in effect when it was submitted. Just before resubmission, follow-up work compares the stored run number with the current value and does not resubmit if they differ. Recording the run number only when late work executes cannot identify previous requests.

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

## Observed conditions for holding adoption

If any of the conditions below is observed, we recommend holding the acceptance verdict for repeated restart. This is a proposed product acceptance criterion and does not mean that libcamera checks every item automatically.

In particular, the UVC stopDevice function does not pass a device stop failure to the caller. Do not conclude that the device stopped normally from a record of a 0 stop return value alone. A 0 return in a non-running state, such as after camera disconnection, can also be a return without any stop work.

| Observed condition | Risk | Evidence for lifting the hold |
| --- | --- | --- |
| Missing notification for an accepted request | Missed resource reclaim | Per-request matching of notifications |
| Device stop failure log | Incomplete device state | Root cause fix and repeated testing |
| Unreclaimed fence | Repeated waiting and recancellation | Per-buffer reclaim records |
| Resubmission from a previous run | Mixing of capture results | Confirmation of per-run discarding |
| Only a 0 return secured after disconnection | Overlooked unreclaimed requests | Separate reclaim check for the disconnection case |

## Repeated test conditions and records to keep

Test stop timing in separate cases: a request in the device, a request waiting for a fence, and completion follow-up work still pending. For device queuing failure and stop failure, first determine how far the product test setup can inject them.

This source does not set the repetition count or the maximum reclaim time, so agree on them according to customer usage. Record untested timings as unconfirmed, not as passed.

| Record item | Value to keep | Acceptance judgment |
| --- | --- | --- |
| Capture run | Order of start and stop | Separation of requests by run |
| Acceptance result | Request identifier and return value | Determination of accepted targets |
| Completion notification | Request status and arrival time | No omissions or duplicates |
| Fence reclaim | Reclaim status per buffer | Confirmed handling of remaining fences |
| Device state | Error logs for stop and start | Confirmed cause of errors |

## Reclaim contract to settle before adoption

In the success criteria for the stop button, we recommend writing down notifications for accepted requests, fence handling, and blocking of previous-run work as separate items. The product also needs to decide which component monitors timeouts and reports omissions.

Checking the flow of public code alone cannot guarantee repeated restart on the target device. Decide on adoption based on records obtained from the actual device and the thread structure of the product.

[Real-device records required for acceptance](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-vendors.html#vendor-acceptance-values) · [Conditions for fence release and buffer re-registration](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-vendors.html#vendor-recovery) · [Acceptance criteria for capacity and notification order](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html#acceptance) · [Cancellation responsibility for device and pending requests](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html#stop)
