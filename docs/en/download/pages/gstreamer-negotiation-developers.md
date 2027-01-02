# GStreamer output and sample lifetime

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A preview can remain blank even after the next element accepts the proposed video format. The camera must still start, capture requests must be submitted, and frames must reach the application. If the application retains a frame, its original memory can remain allocated after the preview is shut down.

[Connection Paths from Apps to Cameras](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-stack) · [Negotiation order for an adjusted configuration](#d1-fig-developers-adjusted-result-acceptance)

## Adjusted output conditions and acceptance

Set caps, which describe conditions such as video format and size, after each pad, the connection point on an element. Select the camera with camera-name and the use of each pad with stream-role, and use a src\_%u request pad for each additional output. Set the same framerate on every pad.

The negotiation entry point, gst_libcamera_src_negotiate, queries each connected peer for supported conditions and converts a candidate into a stream configuration. A candidate with both width and height fixed takes priority over a range, so specify both when the required size is known. Format names can differ, and GStreamer RGB maps to libcamera BGR888.

When validation returns `Adjusted`, the element applies the adjusted camera configuration before checking whether each peer accepts it. A later pad can reject the conditions after an earlier pad has received them, and rejection does not guarantee that the camera returns to its previous configuration. Buffer preparation and capture still follow acceptance, so check that frames with acceptable conditions keep arriving on every pad.

If validation removes output configurations and leaves fewer than the number of pads, later access has undefined behavior and normal error reporting is not guaranteed. Support only combinations that retain the required number of outputs after validation, and verify them on the target device.

### <a id="d1-fig-developers-adjusted-result-acceptance"></a>Negotiation order for an adjusted configuration

> Negotiation order for an adjusted configuration  
> Candidate adjustment  
> validate changes some requested values.  
> 1  
> Validate  
> Camera configuration  
> `Camera::configure` applies the adjusted configuration.  
> 2  
> Apply  
> Pad acceptance  
> Query each pad for acceptance. A later pad may reject  
> after an earlier pad has received the event.  
> 3  
> Query  
> caps event delivery  
> Immediately after acceptance, send new caps to that  
> pad, then repeat the query and delivery for the next  
> pad.  
> 4  
> Send  
> Buffer and pool setup  
> Allocation must succeed for negotiation to finish.  
> 5  
> Allocate  
> The case where the validate result is `Adjusted`.  
> v1 · Validate · Candidate adjustment · validate changes some requested values.  
> v2 v1 → v2 · Apply · Camera configuration · `Camera::configure` applies the adjusted configuration. · v1\>v2  
> v3 v2 → v3 · Query · Pad acceptance · Query each pad for acceptance. A later pad may reject after an earlier pad has received the event. · v2\>v3  
> v4 v3 → v4 · Send · caps event delivery · Immediately after acceptance, send new caps to that pad, then repeat the query and delivery for the next pad. · v3\>v4  
> v5 v4 → v5 · Allocate · Buffer and pool setup · Allocation must succeed for negotiation to finish. · v4\>v5

[Accepting preview and RAW outputs](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#vendor-basics)

## Renegotiation failure and capture requests

A request to change conditions during streaming does not immediately stop the camera. The source queries the peer using the current conditions and stops the camera, clears pending requests, and renegotiates only if the result is empty or its first structure differs from the current one.

If initial negotiation fails, the source reports an error, stops the task, and returns. If renegotiation fails during streaming, it reports an error and requests a task stop, but the same iteration continues to `Camera::start` and submission of a Request, which represents one capture. The start return value is not checked, so the call alone does not establish that the camera restarted.

`GstLibcameraSrcState::queueRequest` obtains a buffer from the pool that prepares buffers for each pad. If any buffer is unavailable, it releases those already obtained and may wait. `Pending` capture settings such as exposure time remain available for a retry. Only after obtaining all buffers does it transfer the settings to the Request and consume them from the pending list. If Request creation fails, it reports a resource error and stops. Because the return value of `Camera::queueRequest` is not checked, do not assume the settings will be retried automatically if submission is rejected. When frames are missing, inspect both submission rejection logs and completion signals. After an error, rebuild the pipeline with verified conditions and set the required controls again.

### Same iteration after renegotiation failure

> Same iteration after renegotiation failure  
> Capture stop  
> The camera is stopped and the completion queue is  
> emptied.  
> 1  
> Stop  
> Error and stop request  
> The error is reported and a task stop is requested.  
> 2  
> Failure  
> Camera start call  
> The return value is not checked.  
> 3  
> Start  
> Request creation and submission  
> The task function keeps running.  
> 4  
> Submit  
> The case where the negotiation function returns `false` at runtime.  
> v1 · Stop · Capture stop · The camera is stopped and the completion queue is emptied.  
> v2 v1 → v2 · Failure · Error and stop request · The error is reported and a task stop is requested. · v1\>v2  
> v3 v2 → v3 · Start · Camera start call · The return value is not checked. · v2\>v3  
> v4 v3 → v4 · Submit · Request creation and submission · The task function keeps running. · v3\>v4

[Adjustment and revalidation before application](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html#dev-configure-revalidation)

## Retained samples and original buffer handoff

A sample received by the application refers to a GstBuffer, which holds one or more GstMemory objects containing image data. On the original path, that memory wraps the camera frame planes. Retaining samples for too long can reduce the frames available for reuse and leave new requests waiting.

When preparing a request, RequestWrap uses `attachBuffer()` to add the frame buffer to the Request and stores the GstBuffer pointer in its cookie for later retrieval. After completion, `processRequest()` retrieves the pointer with `detachBuffer()` and clears the cookie. For a cancelled request or one not submitted because a buffer was unavailable, RequestWrap releases the remaining buffer references.

The source copies into a separate pool when the camera and GStreamer row strides differ, downstream video metadata support has not been confirmed, and the format is not ENCODED. It releases the original buffer reference after copying, so retaining the copy does not hold the original frame. For long retention, copy pixels into application-owned memory and release the original sample. Verify that the chosen copy API actually creates separate memory.

### GstBuffer pointer handoff across a Request

> GstBuffer pointer handoff across a Request  
> Buffer taken from the pool  
> The memory of all planes of the frame is attached to  
> the GstBuffer.  
> 1  
> Acquire  
> attachBuffer call  
> The cookie holds the GstBuffer pointer.  
> 2  
> Prequeue  
> `requestCompleted` handling  
> The RequestWrap moves to the completed queue.  
> 3  
> Complete  
> detachBuffer call  
> The pointer is taken over and the cookie is changed to  
> 0.  
> 4  
> Process  
> The case in which a request is submitted and completes normally.  
> v1 · Acquire · Buffer taken from the pool · The memory of all planes of the frame is attached to the GstBuffer.  
> v2 v1 → v2 · Prequeue · attachBuffer call · The cookie holds the GstBuffer pointer. · v1\>v2  
> v3 v2 → v3 · Complete · `requestCompleted` handling · The RequestWrap moves to the completed queue. · v2\>v3  
> v4 v3 → v4 · Process · detachBuffer call · The pointer is taken over and the cookie is changed to 0. · v3\>v4

## Reference release and read limits after shutdown

When the source element transitions to NULL, it stops the camera and releases the allocator references held by the pools and source. Memory held by a retained sample can still reference the allocator, so the NULL transition alone does not establish that the original memory has been freed.

All memory planes of a frame must be returned before that frame can be reused. A buffer shell returning to its pool or the last plane being returned can make the frame reusable, but neither alone establishes that the memory has been freed. Check whether other samples or buffers still hold the same memory.

The existing test checks for a crash when a retained sample is released after the transition to NULL. It does not read pixels after the transition or measure reclaimed memory. Test any required post-shutdown reading and pixel preservation separately on the product. To assess reclamation, confirm that all holders have released their references, then compare usage repeatedly with a metric validated on the target device.

### Shutdown order with a retained sample

> Shutdown order with a retained sample  
> Source element cleanup  
> The memory of the sample continues to reference the  
> allocator.  
> 1  
> NULL  
> End of the last sample reference  
> The memory is returned if there is no other holder.  
> 2  
> Unref  
> Allocator dispose  
> The FrameWraps in the queues are deleted.  
> 3  
> Dispose  
> Allocator finalize  
> The manager reference is deleted after the buffer  
> allocator.  
> 4  
> Finalize  
> The case in which a sample holding original memory becomes the last user  
> of the allocator.  
> v1 · NULL · Source element cleanup · The memory of the sample continues to reference the allocator.  
> v2 v1 → v2 · Unref · End of the last sample reference · The memory is returned if there is no other holder. · v1\>v2  
> v3 v2 → v3 · Dispose · Allocator dispose · The FrameWraps in the queues are deleted. · v2\>v3  
> v4 v3 → v4 · Finalize · Allocator finalize · The manager reference is deleted after the buffer allocator. · v3\>v4

[Recovering fences after a partial signal](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#vendor-partial-signal)
