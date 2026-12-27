# Testing request capacity and completion order

Review copy

English translation · human review pending. Review states below refer to the Korean source.

In a capture test, several requests may be accepted even though the required number cannot be processed at the same time. Let's look separately at request acceptance and actual device registration.

<details open>
<summary>Terms in this document: buffer, UVC, Request, FrameMetadata, and 4 more</summary>

- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **FrameMetadata**: FrameMetadata holds a Buffer's completion status, sequence number, timestamp, and Bytes used per Plane. Do not judge a Frame's validity from the Request status alone; check the FrameMetadata status too.
- **CameraManager**: CameraManager is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Event Loop**: An Event Loop repeatedly takes and processes Events and Messages arriving on a Thread. Deferred deletions assigned to that Thread are not processed automatically while its Event Loop is stopped, so check the shutdown order.
- **DMA-BUF**: a Linux buffer object that shares the same memory between a device and a process through a file descriptor.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

Suppose there are four buffer slots available for the device. If all four are occupied, an attempt to register a fifth buffer fails because no slot is free. In UVC, this failure cancels the request, so reusing the same request requires the reuse procedure after completion. Once a buffer is returned and a slot becomes available, a new registration can be attempted. Check registration and return records alongside accepted request counts to determine the observed number of concurrent registrations, but do not treat those records alone as proof of maximum capacity.

**What happens if you register a fifth buffer when all four buffer slots are in use, and what does the common pipeline limit of 32 device requests guarantee?**

[UVC single-frame request and completion · Request](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-frame) · [Conditions for a Fifth Registration](#d1-fig-vendors-capacity)

[The path from UVC buffer registration failure to cancellation and completion notification](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html#uvc)

## Requests combining buffers and controls

In the assumed log, A and B are accepted, followed by completion of B's buffer and then A's buffer. The request completion signal log shows A followed by B.

A request groups the buffers used for a frame with the capture settings, called controls. Result information, called metadata, is also associated with the request. Unsupported controls must not be included.

## Completion signals in acceptance order

Acceptance is the stage at which Camera::queueRequest() schedules processing, while device submission passes a prepared request to the device. Even after the buffers complete, the pipeline must complete the request separately. If the later request B completes while the earlier accepted request A is still pending, B's request completion signal is held until A completes.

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

## Capture results after request acceptance

A return value of 0 from Camera::queueRequest() means that the upper-level checks and request acceptance succeeded. Device registration and capture success must be checked separately. A request rejected by the upper-level checks does not enter the queue.

In UVC, if control processing, acquisition of a free buffer slot, or device registration fails, the common pipeline cancels the request and handles its completion. Emission of its completion signal may also be delayed if an earlier request is still pending.

RequestComplete means that the request completed without being cancelled. It does not guarantee that the image is valid. FrameSuccess in FrameMetadata indicates a valid frame, while FrameError indicates that the data is corrupted or invalid.

FrameStartup means capture succeeded, but the frame is in the image quality startup phase and is recommended for non-use. With FrameCancelled, FrameMetadata fields other than status are invalid, and the request becomes RequestCancelled.

### Two Outcomes After Acceptance

> Two Outcomes After Acceptance  
> Request Acceptance  
> Camera::queueRequest() returns 0 if the request passes  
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
> v1 · Accept · Request Acceptance · Camera::queueRequest() returns 0 if the request passes the upper-level checks.  
> v2 v1 → v2 · Register · Successful Device Registration · If the device accepts the buffer, wait for buffer completion. · v1\>v2  
> v3 v1 → v3 · Register · Failed Device Registration · If registration fails, the common pipeline cancels the request. · v1\>v3  
> v4 · v2 → v4 · v3 → v4 · Complete · Result Check · Check the request status and frame status separately in the completion notification. · v2\>v4 · v3\>v4

## Acceptance criteria for capacity and notification order

Define concurrent request capacity as the number of requests actually registered with and processed by the device under the required conditions. Define completion order separately as the order in which requestCompleted is emitted for the same camera. Do not confuse it with callback execution time.

Completion signals are emitted from the CameraManager thread. With the default connection, a slot connected to an Object runs immediately if it is in the same thread, or in the receiving object's event loop if it is in another thread. Ensure that pointers and references used for asynchronous delivery remain valid.

Callbacks running on the CameraManager thread must not block for long. Pass the following tests only when they demonstrate the product's specified capacity and order. If the conditions cannot be created or signal emission cannot be verified, mark the requirement pending.

| Input | Observation | Judgment |
| --- | --- | --- |
| Accept the required number of requests with valid buffers. | Record each request's device registration and buffer return times and its frame status to establish how many requests were registered concurrently and how they were processed. | Pass if the required number of requests is registered with the device concurrently, those requests are processed, and the frames meet the product's validity criteria. |
| Submit A and B in order and create conditions in which B completes first. | Record buffer completion, request status finalization, and completion signal emission separately. | Pass the order criterion if the request completion signals are emitted for A and then B. |
| Create conditions that cause registration to fail. | Record the acceptance return value, subsequent request status, and completion signal. | Pass the failure handling criterion if a failure after successful acceptance results in cancellation and a completion notification. |
| Reverse completion order or the required load conditions cannot be produced. | No signal emission record is available for those conditions. | Mark requirements that could not be observed as pending. |

## Device testing and buffer preparation

The reverse completion order in this chapter is an assumption used to explain common completion handling. It is not a result measured or guaranteed on a UVC device. For an actual product, test concurrent request capacity and notification order separately using the complete configuration, including the device and driver.

See chapter 7 for the context of preparing requests and buffers. Continue to chapter 8 for fence ownership and readiness conditions.

[dmabuf supply and reclamation](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-vendors.html) · [Dividing fence responsibilities](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-vendors.html)
