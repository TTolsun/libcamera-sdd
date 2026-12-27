# Cancellation order at stop and request reuse conditions

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Different code handles cancellation for requests already queued to the device and requests not yet queued. Following what completion notification, request reset, and resubmission acceptance each guarantee shows when a request can be used again.

<details open>
<summary>Terms in this document: UVC, Request, EACCES, Thread, and 1 more</summary>

- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Request**: A unit of work that holds the buffers and control values for capture and is queued to the camera.
- **EACCES**: EACCES is an error code meaning that the camera is not in the state required when you call the queueRequest function of Camera. This function accepts a request only while the camera is in the Running state, so in any other state, such as before starting or while stopping, it rejects the request without queuing it. The code returns it as -EACCES, where the negative sign marks a failure and sets it apart from 0, which means success. A disconnected camera is checked before the state, and in that case the function returns -ENODEV instead.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Buffer**: A memory region used to hold data. In a camera system, it can be used to store and transfer image data between devices, and may hold a whole image or part of one depending on its use and format.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

**Why does the stop function first move pending requests aside, yet cancel them only after the device stop?**

[UVC single-frame request and completion · Request](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-frame) · [Cleanup order of the common stop function](#d1-fig-developers-stop)

## Camera state transitions for stop and restart

The stop function of the Camera class returns 0 immediately if the camera is not running. If running, it changes the state to CameraStopping, waits until the pipeline stop function finishes, and then changes it to CameraConfigured.

The start function proceeds only in the configured state and changes to CameraRunning only when pipeline start succeeds. The caller must synchronize functions that affect state, such as start and stop, so that they do not overlap.

| Stage | Camera state | New request acceptance |
| --- | --- | --- |
| Pre-stop | CameraRunning | Acceptance checks proceed |
| Stop in progress | CameraStopping | Access error |
| Stop return | CameraConfigured | Access error |
| Start success | CameraRunning | Acceptance checks resume |

## Cancellation responsibility for device and pending requests

The stop function of the PipelineHandler class swaps waitingRequests\_ with a local queue and then calls stopDevice. Requests handed to the device must be completed by stopDevice, and common code clears requests in the local queue by calling cancel and doQueueRequest in turn.

Pending requests also receive a sequence number in doQueueRequest and briefly enter queuedRequests\_. Because they are marked as cancelled, they move to completeRequest without a queueRequestDevice call.

### <a id="d1-fig-developers-stop"></a>Cleanup order of the common stop function

This prevents completion handling from queuing pending requests to the device again, and finishes the requests queued to the device earlier first. This order holds on the condition that stopDevice completes all requests on the device side.

> Cleanup order of the common stop function  
> Queue separation  
> Pending requests are moved to a local queue so that  
> completion handling cannot submit them again.  
> 1  
> Entry  
> stopDevice call  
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
> Function order on the condition that stopDevice completes all requests  
> handed to the device before returning.  
> v1 · Entry · Queue separation · Pending requests are moved to a local queue so that completion handling cannot submit them again.  
> v2 v1 → v2 · Device · stopDevice call · The device-specific implementation first completes the requests handed to the device. · v1\>v2  
> v3 v2 → v3 · Waiting · Sequential cancellation of remaining requests · cancel and doQueueRequest are called in local queue order. · v2\>v3  
> v4 v3 → v4 · Exit · Empty queue check · Both request queues are checked to be empty, and the request sequence number returns to 0. · v3\>v4

## Timing of completion notification and deferred callbacks

The completeRequest function removes a request from queuedRequests\_ and notifies only when the head request has finished. If a callback invoked directly in the same execution flow during stop resets the request and calls queueRequest, it receives -EACCES because the camera is not in the running state.

If the receiver object of a Signal belongs to another thread, the slot can run later. A work queue created by the application can also delay follow-up work, so do not read the return of stop as a guarantee that all application callback work has finished.

In UVC, stopDevice calls streamOff, and on success, cancelled buffers go through imageBufferReady to request completion. If streamOff fails, these cancellation notifications do not occur, yet releaseBuffers is called without checking the return value, and remaining requests can trip the empty queue check.

## Two reuse modes and remaining fences

Calling the reuse function after request completion returns the request status to RequestPending and clears controls and metadata. Move result values out first and set the needed settings again, and do not expect this function to reject a request still in progress.

Specifying ReuseBuffers reattaches the existing buffers, while the default mode clears the attachments and requires addBuffer again. Neither mode reclaims buffer fences, but the check that immediately rejects a remaining fence exists only in addBuffer.

cancel during stop can leave the fence on the buffer even though it removes the watcher and timer. For each buffer to be reused, call releaseFence and manage the lifetime of the returned fence. This call only transfers ownership of the fence, so before submitting, confirm that earlier use of the buffer has ended, for example through the signal of the reclaimed fence. If the next capture also needs a new fence, use the default mode instead of ReuseBuffers and register the buffer and fence together with addBuffer.

### Fence branches on the ReuseBuffers path

> Fence branches on the ReuseBuffers path  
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

## Resubmission failure by immediate rejection or cancellation after acceptance

The queueRequest function of the Camera class checks the state, the camera of the request, RequestPending status, controls, buffers, and streams. If these checks reject the request, handle the return value instead of waiting for a completion notification for that call.

A 0 return means that the pipeline call was handed over asynchronously. If queueRequestDevice fails later, cancelRequest proceeds with cancellation and completeRequest, and the notification is held back if earlier requests have not finished.

The message arrival order when queueRequest and stop are called concurrently from different threads is not determined from the code checked here alone. The application must coordinate resubmission and stop, and must not drop reclaim responsibility by guessing the internal delivery order of the library.

### Two observation paths for resubmission failure

> Two observation paths for resubmission failure  
> Acceptance checks  
> queueRequest checks the state and request contents.  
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
> v1 · Call · Acceptance checks · queueRequest checks the state and request contents.  
> v2 v1 → v2 · At once · Call error return · If a check fails, a negative value is returned and the completion notification path is not entered. · v1\>v2  
> v3 v1 → v3 · Accepted · Device queuing cancellation · If device queuing fails after a 0 return, it leads to request completion with cancelled status. · v1\>v3

## Regression checks for stop path changes

When changing the stop function, check notification order and emptying of both queues with both device requests and pending requests outstanding. Immediate resubmission from the completion callback, late resubmission, and both reuse modes with a remaining fence also need separate test cases.

UVC stop failure is not covered by success path testing, so keep it as an error injection case. Also check state and buffer release after start failure, but do not assume that a successful restart means automatic reset or resubmission of previous requests.

[Queue check order and index return](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html#dev-queue-index) · [Fence retrieval and request reuse](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html#dev-release-reuse) · [UVC buffer registration and error propagation](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html#uvc) · [Judging missed reclaim right after stop](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-vendors.html#stop)
