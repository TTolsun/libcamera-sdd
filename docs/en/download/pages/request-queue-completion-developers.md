# Request submission and completion

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A later preview frame may be ready first, yet its completion notification can wait for an earlier capture. The camera pipeline separates device processing from the ordering of capture completion notifications.

[UVC single-frame request and completion](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-frame) · [From Acceptance to Submission](#d1-fig-developers-queue)

## UVC request acceptance and submission

A Request groups stream buffers and capture controls for one capture and holds its result metadata. A zero return from the Camera `queueRequest` method means acceptance, not successful device registration or capture. The application must keep the Request and its associated buffers valid until it processes the completion notification.

The `PipelineHandler` `queueRequest` method then places the request in a waiting queue. If a Fence, the signal that a buffer's previous use has ended, has not signalled or the device request limit is reached, a later ready request waits behind the head request.

The doQueueRequests method passes ready requests from the head of the queue to queueRequestDevice. For UVC, that method handles the stream buffer and controls before calling queueBuffer on `V4L2VideoDevice`. If registration fails, the common code cancels the request and processes its completion.

### <a id="d1-fig-developers-queue"></a>From Acceptance to Submission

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

[Fence monitoring and the request timer](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html#dev-prepare-timeout)

## Buffer completion and request notification order

When a UVC buffer returns through the normal path, `UVCCameraData::imageBufferReady` records its timestamp and calls completeBuffer followed by `completeRequest`. The completeBuffer method signals buffer completion, but even the last buffer does not automatically complete the request. RequestComplete means processing has finished, but it does not guarantee a valid image. Check the Request status and each buffer's `FrameMetadata` status separately.

On the cancellation path, cancelRequest cancels each remaining buffer and signals its completion before completing the request. A device registration failure after acceptance takes this path, while a request rejected during initial acceptance does not.

If A and B are submitted in order without Fences, B may finish first, but its request completion signal is emitted after A's. This guarantee covers signal emission, not the order of callbacks running on different threads or the order of displayed log lines.

### Signal Emission When B Finishes First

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

[Capture success and concurrent capacity](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#outcome)

## cam completion and resubmission

To find where cam receives completion, start with `CameraSession::start`. It connects the `Camera::requestCompleted` signal to `CameraSession::requestComplete`. The common pipeline calls `Camera::requestComplete` in submission order. That Camera method emits the signal, and cam receives the completed request in `CameraSession::requestComplete`.

`CameraSession::requestComplete` returns immediately for a cancelled request. Otherwise, it uses `EventLoop::callLater` to defer `CameraSession::processRequest` to the event loop so that the `CameraManager` thread is not blocked by the subsequent processing. The event loop runs work submitted to it.

`CameraSession::processRequest` examines the buffer information and passes the request to a sink if one exists. A sink is a component that delivers frames to a destination such as a file or display. If the sink returns `true`, or there is no sink, the request can be reused immediately. If the sink returns `false`, cam waits until it releases the request.

During normal preview, the display device may still be showing an earlier buffer. Resubmitting that buffer to the camera at once could overwrite the image while it is being displayed. The display sink holds the request while the buffer is in use and returns it through the requestProcessed signal when it releases the buffer. `CameraSession::start` connects that signal to `CameraSession::sinkRelease`, allowing the session to reuse the returned request and its buffers.

When the number of processed frames reaches the capture limit, processRequest emits captureDone and does not resubmit the request. If the limit has not been reached and the sink permits immediate reuse, it resets the request with `Request::ReuseBuffers` to retain the buffers and passes it to `CameraSession::queueRequest`. When a sink returns a request later, sinkRelease reuses it in the same way. If the number of submissions has reached the configured limit, `queueRequest` does not send it to the camera again. A limit of zero applies no such count limit.

### cam request completion

> cam request completion  
> `requestCompleted`  
> Camera signals the completed request to the session  
> 1  
> Signal  
> requestComplete  
> CameraSession receives the completed request  
> 2  
> Receive  
> callLater  
> The event loop takes over processing to avoid blocking  
> the manager thread  
> 3  
> Defer  
> processRequest  
> CameraSession processes request information and passes  
> the request to the sink  
> 4  
> Process  
> processRequest  
> If the sink returns the request immediately the  
> session can reuse it  
> 5  
> Release  
> `queueRequest`  
> The session reuses the buffers and queues the request  
> if the capture limit permits  
> 6  
> Requeue  
> Cancelled requests are ignored and requests held by the sink are released  
> later  
> v1 · Signal · `requestCompleted` · Camera signals the completed request to the session  
> v2 v1 → v2 · Receive · requestComplete · CameraSession receives the completed request · v1\>v2  
> v3 v2 → v3 · Defer · callLater · The event loop takes over processing to avoid blocking the manager thread · v2\>v3  
> v4 v3 → v4 · Process · processRequest · CameraSession processes request information and passes the request to the sink · v3\>v4  
> v5 v4 → v5 · Release · processRequest · If the sink returns the request immediately the session can reuse it · v4\>v5  
> v6 v5 → v6 · Requeue · `queueRequest` · The session reuses the buffers and queues the request if the capture limit permits · v5\>v6

[Late completion notifications and buffer reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html#reuse-fence)

## RkISP1 completion after the image

On the normal non-RAW RkISP1 path, a capture can remain pending after its image buffer returns. Start with tryCompleteRequest, which checks that no request buffers remain, the image processing parameter buffer has returned, and metadata processing has finished.

For example, a statistics buffer may arrive, trigger processing by the image processing algorithm module IPA, and produce metadata before the parameter buffer returns. The request waits until all conditions are met, then the handler removes the internal frame information and calls `completeRequest`.

RAW does not wait for a parameter buffer and waits for metadataReady when the image completes normally. On the non-RAW path, a cancelled statistics buffer can satisfy the metadata processing condition without passing through IPA, so RequestComplete alone does not establish valid metadata.

### Join case where the parameter return is last

> Join case where the parameter return is last  
> Image buffer completes  
> No buffers remain, but both states are `false`.  
> 1  
> First  
> Statistics buffer arrives  
> It only requests processStats, and the states are  
> unchanged.  
> 2  
> Second  
> IPA metadata arrives  
> Only metadataProcessed becomes `true`, so the Request  
> still remains.  
> 3  
> Third  
> Parameter buffer returns  
> paramDequeued becomes `true` and all conditions are  
> satisfied.  
> 4  
> Fourth  
> One possible order for non-RAW without the dewarper is assumed.  
> v1 · First · Image buffer completes · No buffers remain, but both states are `false`.  
> v2 v1 → v2 · Second · Statistics buffer arrives · It only requests processStats, and the states are unchanged. · v1\>v2  
> v3 v2 → v3 · Third · IPA metadata arrives · Only metadataProcessed becomes `true`, so the Request still remains. · v2\>v3  
> v4 v3 → v4 · Fourth · Parameter buffer returns · paramDequeued becomes `true` and all conditions are satisfied. · v3\>v4

[Boundary between device control and image calculations](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html#call-boundary)

## File output and buffer return

If cam reports capture completion but no file appears, check capture completion and file output separately. The file sink FileSink reports open or write failures to standard error but still returns `true` from processing, so the exit code can be zero even when no file exists.

First check the `--file` option, the working directory, and file open or write errors. A partial write can also leave an incomplete file behind. KMSSink displays frames through a separate output path and holds a request while the display device uses its buffer, returning it later.

### Request retention and return in the display sink

> Request retention and return in the display sink  
> Display request  
> processRequest returns `false` and the sink retains the  
> Request.  
> 1  
> Accept  
> Display update completion  
> That Request remains as the buffer of the current  
> screen.  
> 2  
> Display  
> Completion of the next display update  
> The sink sends requestProcessed for the previous  
> Request.  
> 3  
> Replace  
> Request requeue  
> If the limit has not been reached, it is queued to the  
> camera again through sinkRelease.  
> 4  
> Return  
> This is the case where KMSSink has accepted a Request for display.  
> v1 · Accept · Display request · processRequest returns `false` and the sink retains the Request.  
> v2 v1 → v2 · Display · Display update completion · That Request remains as the buffer of the current screen. · v1\>v2  
> v3 v2 → v3 · Replace · Completion of the next display update · The sink sends requestProcessed for the previous Request. · v2\>v3  
> v4 v3 → v4 · Return · Request requeue · If the limit has not been reached, it is queued to the camera again through sinkRelease. · v3\>v4

[Capture completion and JPEG output](https://ttolsun.github.io/libcamera-sdd/en/hotplug-exclusive-access-vendors.html#jpeg-post-processing)
