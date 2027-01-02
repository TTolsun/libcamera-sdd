# GStreamer Caps and Stream Renegotiation

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Downstream means the elements later in the pipeline that receive video. Caps describe conditions such as video format and size. Video may still fail to appear even after downstream says it can accept the caps. The acceptance query is only one step. Caps delivery, buffer preparation, camera start, submission of a Request representing one capture, and frame delivery still follow.

A pad is a connection point of a GStreamer element. A peer pad is the pad connected at the opposite end. A pool prepares buffers in advance, lends them out, and takes them back. `libcamerasrc` assigns one stream to each source pad and queries the peer's caps. After configuring the camera, it submits the pool's buffers in a Request. Stride, the byte distance between the start of one image row and the next, is another value to examine. Runtime renegotiation uses the same negotiation function, but the path after a failure differs from that of the initial negotiation.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Negotiation order for an adjusted configuration](#d1-fig-developers-adjusted-result-acceptance)

## Conversion between caps and stream configuration

The center of negotiation is gst_libcamera_src_negotiate. For each pad, it builds supported candidates with gst_libcamera_stream_formats_to_caps and calls gst_pad_peer_query_caps with them as the filter. If the result is empty, negotiation fails. If there are candidates, gst_libcamera_configure_stream_from_caps picks one and transfers it into a `StreamConfiguration`.

For size, it picks the value close to the default configuration, but a candidate with fixed width and height, if present, is used before range candidates. Closeness is calculated as the product of the width difference and the height difference, so the difference is 0 even when only one dimension matches. If the desired size is clear, it is better to specify both width and height in the downstream caps.

Format names must not be copied over as they are either. For example, RGB in GStreamer corresponds to BGR888 in libcamera. The frame rate is read from the first structure in each pad's caps; if the fraction field is absent, 30fps is used. With multiple pads, the value of the last processed pad remains. If FrameDurationLimits is unsupported, a warning is issued and that control setting is skipped; if supported, it is limited to the time range.

| caps field | Mapped setting |
| --- | --- |
| format | `pixelFormat` |
| width and height | size |
| colorimetry | colorSpace |
| framerate | FrameDurationLimits control |

## Applying adjusted results and caps acceptance

Even if downstream requests 1280x720, validate may adjust it to a different size. If only the size changes, to 1280x960 for instance, and the number of stream configurations stays the same, the status is `Adjusted`, and the element leaves an info message and then calls `Camera::configure` with the adjusted configuration. If the status is `Invalid` or the configure call fails, negotiation ends there. The exception is that an `Adjusted` result may also come from validate removing stream configurations, which reduces their number. The element compares the configuration count with the pad count by an assert right after the initial generateConfiguration, and after configure succeeds it does not check the count again but accesses one configuration per pad. If there are fewer configurations than pads, this is an out-of-range access with undefined behaviour, so normal error reporting such as a negotiation failure return or a bus error cannot be guaranteed. Therefore support only combinations in which the number of outputs the product requires is preserved after validate, and confirm on the product that video with allowed caps keeps arriving on all pads.

gst_pad_peer_query_accept_caps is called only when the status is `Adjusted`. At this point the camera configuration has already been applied, so a rejection by downstream cannot be taken to mean that the camera returns to the previous configuration. With multiple pads, a later pad may also fail after new caps have been delivered to an earlier pad.

Even after the query passes, gst_pad_push_event, allocator creation and preparation of any required copy pool remain. If any one of them fails, the negotiation function returns `false`.

The case where the validate result is `Adjusted`.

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

## Runtime renegotiation and failure reporting

The streaming task checks for a pad's renegotiation request with gst_pad_check_reconfigure. Even when there is a request, it does not stop the camera right away. It queries the peer with the current caps as the filter, and only when the result is empty or its first structure differs from the current one does it perform `Camera::stop`, clearRequests and renegotiation in turn.

If the initial negotiation fails, it empties initControls\_, reports an error, stops the task and returns. A runtime failure also calls GST_ELEMENT_FLOW_ERROR and gst_task_stop, but there is no return. gst_task_stop does not end the function that is currently running, so the same iteration goes on to `Camera::start`, request submission and completed request processing.

The return value of `Camera::start` is not checked here. The fact that it was called therefore must not be taken to mean that the camera has restarted. An application that receives the error must decide whether to take down the pipeline or change the conditions and build it again.

There is a separate path for when the result of pushing a buffer downstream is NOT_NEGOTIATED. If at least one pad has the renegotiation mark, the condition above is checked again in a later iteration. If none has the mark, the task stops, and this branch itself does not post an element error message.

The case where the negotiation function returns `false` at runtime.

| Behavior after failure | Initial negotiation | Runtime renegotiation |
| --- | --- | --- |
| Error report and task stop calls | Performed | Performed |
| Immediate function return | Return | Does not return |
| Camera start in the same flow | Not called | Called |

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

## Buffer pools and request submission

`GstLibcameraSrcState::queueRequest` creates a Request with createRequest and hands it to a RequestWrap. It then obtains a buffer from the pool of every pad and adds it. If even one cannot be obtained, it returns `-ENOBUFS`, and as the RequestWrap is destroyed, it releases the references of the buffers already added and cleans up the Request as well. The task may wait until a buffer return signal or the completion of another request wakes it again.

If Request creation fails, the `-ENOMEM` branch reports a resource error, stops the task and returns immediately. createRequest is also allowed in the `Configured` state, but `Camera::queueRequest` requires the `Running` state. Successful creation therefore does not mean successful submission.

The element also does not check the return value of `Camera::queueRequest`, puts the RequestWrap into the queue and returns 0. If submission is rejected, there is no basis for expecting a completion signal for that Request, and the buffers it holds may stay tied up in the queue. When there is no video, check both submission rejections and completion signals in the libcamera log.

When a normally submitted request completes, processRequest sends the buffers downstream. If downstream does not support video meta and the `stride` differs, they are first copied into buffers from a separate pool.

The case where buffers were obtained for some pads and then the next pad failed.

### Request cleanup on buffer shortage

> Request cleanup on buffer shortage  
> Request creation  
> RequestWrap owns the Request.  
> 1  
> Create  
> Per-pad buffer acquisition  
> Obtained buffers are added to the Request in turn.  
> 2  
> Acquire  
> Pool acquisition abort  
> It returns `-ENOBUFS` and does not submit.  
> 3  
> Failure  
> Held resource release  
> The references of the added buffers and the Request  
> are cleaned up.  
> 4  
> Cleanup  
> Next signal wait  
> A return or completion signal wakes the task again.  
> 5  
> Wait  
> The case where buffers were obtained for some pads and then the next pad  
> failed.  
> v1 · Create · Request creation · RequestWrap owns the Request.  
> v2 v1 → v2 · Acquire · Per-pad buffer acquisition · Obtained buffers are added to the Request in turn. · v1\>v2  
> v3 v2 → v3 · Failure · Pool acquisition abort · It returns `-ENOBUFS` and does not submit. · v2\>v3  
> v4 v3 → v4 · Cleanup · Held resource release · The references of the added buffers and the Request are cleaned up. · v3\>v4  
> v5 v4 → v5 · Wait · Next signal wait · A return or completion signal wakes the task again. · v4\>v5

[GStreamer output combination and renegotiation tests](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#vendor-gst-test) · [Stream candidates and paths](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html) · [Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) · [Request cancellation and reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html) · [Reconfiguration failure](https://ttolsun.github.io/libcamera-sdd/en/reconfigure-request-validation-developers.html)

[GStreamer sample lifetime](https://ttolsun.github.io/libcamera-sdd/en/gstreamer-memory-lifetime-developers.html)
