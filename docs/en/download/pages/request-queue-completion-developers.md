# Request submission and completion

Review copy

English translation · human review pending. Review states below refer to the Korean source.

An application may submit A and then B, and the video for B may be ready first. Even so, the Request completion Signal is not emitted for B first by skipping over A.

<details open>
<summary>Terms in this document: Request, Buffer, Callback, UVC and 10 more</summary>

- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from `Camera::queueRequest` does not mean processing has finished, so check the completion result separately.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Callback**: A function registered in advance to be called when a state change occurs.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **`ENODEV`**: In `Camera::queueRequest`, `-ENODEV` is returned when the camera is disconnected. The function checks for disconnection before checking the `Running` state, so first check the camera connection when you receive this error.
- **`EACCES`**: `Camera::queueRequest` returns `-EACCES` without queuing the Request when the camera is not in the `Running` state. It checks for disconnection first, however, and returns `-ENODEV` if the camera is disconnected.
- **EXDEV**: EXDEV is an error code indicating here that a Request was submitted to a Camera other than the one that created it.
- **`EINVAL`**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **`CameraManager`**: `CameraManager` is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **`FrameMetadata`**: `FrameMetadata` holds a Buffer's completion status, sequence number, timestamp, and Bytes used per Plane. Do not judge a Frame's validity from the Request status alone; check the `FrameMetadata` status too.
- **Event Loop**: An Event Loop repeatedly takes and processes Events and Messages arriving on a Thread. Deferred deletions assigned to that Thread are not processed automatically while its Event Loop is stopped, so check the shutdown order.
- **Fence**: An object that wraps, as an fd, the ready signal announcing that earlier work has finished.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

A Request is a unit of work that bundles per-Stream Buffers with capture settings. An accepted Request enters the queue of `PipelineHandler::queueRequest()` and, once ready, is passed to the device-specific `queueRequestDevice()`.

A return value of 0 from `Camera::queueRequest()` means only that the Request was accepted, not that capture succeeded. `completeBuffer()` reports a finished Buffer immediately, whereas `completeRequest()` reports only Requests whose status has been finalized, in order from the front of the queue.

Device processing and order management are separate, so the application can rely on a consistent Signal emission order even when completion timing differs between Handlers. However, the execution order of Callbacks on different Threads is not guaranteed.

[UVC single-frame request and completion · Request](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-frame) · [Signal Emission When B Finishes First](#d1-fig-developers-order)

[Request handling and recovery](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html)

## Request buffers and acceptance conditions

Imagine that an app submits A and then B to the same camera and observes B's buffer complete first. A is the earlier request and B is the later request, and each has one buffer.

A Request groups per-stream buffers with capture settings, called controls, and holds result information, called metadata. The ControlList of settings must contain only controls supported by the camera. Adding an unsupported control results in undefined behavior.

- `Camera::queueRequest` performs these checks in order and returns at the first failure. It returns `-ENODEV` if the camera is disconnected or `-EACCES` if the camera is connected but not `Running`.
- The function returns `-EXDEV` if another camera created the request, or `-EINVAL` if the request is not `Pending`.
- Check the control list's `infoMap()`. The function returns `-EINVAL` if it differs from the address of this camera's `controls()`.
- The function returns `-EINVAL` if there are no buffers or a buffer is associated with an inactive stream.

## Buffer completion and ordered request signals

Successful acceptance means `Camera::queueRequest` returned 0. It does not guarantee device registration or successful capture. In the figure below, submit means submission to the device, not acceptance.

In the normal completion path, `PipelineHandler::completeBuffer` emits `bufferCompleted` before removing the buffer from the pending set. A callback invoked immediately on the same thread can observe that the buffer is still in the set and the request is still `Pending`. `PipelineHandler::cancelRequest` does not call completeBuffer. It cancels each remaining buffer and emits `bufferCompleted`, then clears the pending set and calls `completeRequest`.

A request does not complete automatically when its last buffer finishes. Even if `PipelineHandler::completeRequest` finalizes B's state first, emission of B's `requestCompleted` signal is deferred while the earlier request A is `Pending`.

Once A's state is also finalized, `completeRequest` emits signals for A and B from the head of the queue and retries submission of waiting requests. This is the order of signal emission and does not guarantee the order of callbacks running on different threads or messages displayed in logs.

### <a id="d1-fig-developers-order"></a>Signal Emission When B Finishes First

Assume A and B each have one buffer, are accepted in order without fences, and are submitted to the device. Even if B's buffer finishes first and `completeRequest` is called for B first, request completion signals are emitted for A and then B.

> Signal Emission When B Finishes First  
> A  
> B  
> Device submission (submit)  
> Send A to the device first.  
> 1  
> Device submission (submit)  
> Send B to the device next.  
> 2  
> Processing complete  
> Notify buffer completion and finalize state. Defer  
> request notification.  
> 3  
> Processing complete  
> Notify buffer completion and finalize request state.  
> 4  
> Completion signal emitted  
> Emit A's request completion signal.  
> 5  
> Completion signal emitted  
> Emit B's request completion signal.  
> 6  
> This scenario illustrates common completion handling. It is not a  
> measurement of a UVC device or a guarantee of reverse-order completion.  
> v1 · A · Device submission (submit) · Send A to the device first.  
> v2 v1 → v2 · B · Device submission (submit) · Send B to the device next. · v1\>v2  
> v3 v2 → v3 · B · Processing complete · Notify buffer completion and finalize state. Defer request notification. · v2\>v3  
> v4 v3 → v4 · A · Processing complete · Notify buffer completion and finalize request state. · v3\>v4  
> v5 v4 → v5 · A · Completion signal emitted · Emit A's request completion signal. · v4\>v5  
> v6 v5 → v6 · B · Completion signal emitted · Emit B's request completion signal. · v5\>v6

## Head request preparation and submission queues

The accepted request pointer is passed to `PipelineHandler::queueRequest` on the `CameraManager` thread. The app must manage the lifetime of the Request and associated buffers so they remain valid until it handles the completion notification.

`waitingRequests_` tracks requests that are not yet ready or are waiting because of the device request limit. The prepared signal is connected to `PipelineHandler::doQueueRequests`, and A and B are prepared immediately because they have no fences.

Submission stops if an earlier request is not ready or the device request limit has been reached. Even if a later request is ready, it cannot overtake the head of the same camera's queue.

Requests are added to `Camera::Private`'s `queuedRequests_` immediately before device submission is attempted. Even after a request's status is finalized, it remains in the list and counts toward the device request limit while it waits for an earlier `Pending` request's completion signal to be emitted. Requests that fail preparation or registration may also enter this list for completion handling.

### From Acceptance to Submission

> From Acceptance to Submission  
> Processing Scheduled  
> `Camera::queueRequest` validates the request and  
> schedules processing.  
> 1  
> Accept  
> Queue Entry  
> `PipelineHandler::queueRequest` queues and prepares A.  
> 2  
> Prepare  
> Preparation Complete  
> The prepared signal wakes submission processing.  
> 3  
> Signal  
> Device Submission  
> doQueueRequests removes A from the head and attempts  
> device registration.  
> 4  
> Submit  
> The figure shows A's path when it has no fences and the device request  
> limit has spare capacity.  
> v1 · Accept · Processing Scheduled · `Camera::queueRequest` validates the request and schedules processing.  
> v2 v1 → v2 · Prepare · Queue Entry · `PipelineHandler::queueRequest` queues and prepares A. · v1\>v2  
> v3 v2 → v3 · Signal · Preparation Complete · The prepared signal wakes submission processing. · v2\>v3  
> v4 v3 → v4 · Submit · Device Submission · doQueueRequests removes A from the head and attempts device registration. · v3\>v4

## UVC buffer registration and error propagation

The common pipeline's default device request limit is 32, and UVC uses this value too. UVC's default buffer count of 4 is a separate resource. At startup, it prepares V4L2 buffer importing using the configured count, so the limit does not mean the actual device can register 32 requests.

`PipelineHandlerUVC::queueRequestDevice` finds the stream buffer, handles controls, and calls `V4L2VideoDevice::queueBuffer`.

If there is no empty V4L2 cache slot, control handling fails, or VIDIOC_QBUF fails, the error is returned through UVC to the common pipeline.

If registration fails after the higher-level request has already been accepted, common code calls cancelRequest to cancel the remaining buffers and handle completion. This differs from a request rejected by `Camera::queueRequest` at the outset. If an earlier request is `Pending`, emission of the request completion signal waits.

UVC connects the `video_` `bufferReady` signal to `UVCCameraData::imageBufferReady`. On the normal buffer-ready path, `V4L2VideoDevice::bufferAvailable` dequeues the buffer and emits this signal.

`imageBufferReady` records the buffer timestamp in `SensorTimestamp` and calls completeBuffer and `completeRequest` in order.

### Two Outcomes of UVC Device Registration

> Two Outcomes of UVC Device Registration  
> Buffer Registration Attempt  
> UVC checks the buffer and controls, then attempts  
> registration with queueBuffer.  
> 1  
> Attempt  
> Success · Device  
> Registration Succeeds  
> When VIDIOC_QBUF succeeds,  
> the device holds the buffer  
> and UVC waits for completion.  
> Failure · Error Propagation  
> and Cancellation  
> If slot acquisition or  
> VIDIOC_QBUF fails, the  
> error returns to the common  
> pipeline. It cancels the  
> remaining buffers and  
> completes the request. Signal  
> emission waits if an earlier  
> request is `Pending`.  
> 2  
> The request has already been accepted and UVC is attempting to register  
> it with the device.  
> v1 · Attempt · Buffer Registration Attempt · UVC checks the buffer and controls, then attempts registration with queueBuffer.  
> v2 v1 → v2 · Success · Device Registration Succeeds · When VIDIOC_QBUF succeeds, the device holds the buffer and UVC waits for completion. · v1\>v2  
> v3 v1 → v3 · Failure · Error Propagation and Cancellation · If slot acquisition or VIDIOC_QBUF fails, the error returns to the common pipeline. It cancels the remaining buffers and completes the request. Signal emission waits if an earlier request is `Pending`. · v1\>v3

## Request status and frame validity

RequestComplete means request processing has finished. It does not guarantee valid image data. If any buffer is cancelled, the request becomes `RequestCancelled`, so check the request status and `FrameMetadata` status separately.

`FrameMetadata::FrameSuccess` indicates a valid frame. With FrameError, data may be corrupted or invalid and only sequence and timestamp are valid. With `FrameCancelled`, fields other than status are invalid.

FrameStartup means capture succeeded but image quality is not suitable for use. UVC's `imageBufferReady` copies the timestamp without branching on status, so do not treat a `FrameCancelled` timestamp as a valid `SensorTimestamp`.

On registration failure, the common cancellation path cancels remaining buffers, emits `bufferCompleted` directly, and then completes the request.

By contrast, UVC's `stopDevice` calls `streamOff`. If VIDIOC_STREAMOFF succeeds in `streamOff`, it cancels buffers still queued to the device. It then emits `bufferReady`, delivering the buffers to `imageBufferReady`. completeBuffer records the buffer cancellation in the request.

## Signal emission logs and regression criteria

`Request::sequence` is a request tracking number assigned by common code immediately before device submission is attempted. The cookie is an identifier chosen by the app, and `FrameMetadata::sequence` is a stream frame number. Do not assume these numbers are the same.

Completion signals are emitted on the `CameraManager` thread. The default connection for an Object slot is synchronous on the same thread and asynchronous through the receiving object's event loop on a different thread. Check the actual connection type for direct connections and ordinary function connections as well.

When adding diagnostics, record the event type, cookie, request sequence number, thread, and observation time at both the emission and callback points.

Pointers used for asynchronous delivery must remain valid until receipt. Callbacks on the `CameraManager` thread must not block for long. After `completeRequest` returns, the pipeline must not access the request.

A regression test passes if A and B are controlled as assumed in the figure, B's buffer and state finish first, and `requestCompleted` is emitted for A and then B.

If only displayed logs were compared without observing the emission point, or reverse-order completion could not be reproduced with UVC, defer confirmation on that device. For earlier context on buffers and fences, see chapters 7 and 8.

[Buffer handling](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) · [Fence ownership and reclamation](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html)

[Control delays](https://ttolsun.github.io/libcamera-sdd/en/frame-control-history-developers.html)
