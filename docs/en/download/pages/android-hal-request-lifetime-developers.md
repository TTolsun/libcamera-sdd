# Android Request Descriptors and Per-Stream Result Lifetimes

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You take a picture, the shutter notification arrives, and the libcamera Request representing that capture completes, yet the JPEG result may still be waiting. The Android adapter in public libcamera delivers the result only after the required post-processing has finished and the results of earlier accepted Requests can be sent.

The request descriptor `Camera3RequestDescriptor` records the output buffer information and state for one Request, so it can track which outputs are still pending. `PostProcessorWorker`, a worker thread attached to an output stream, handles post-processing such as JPEG conversion, and the descriptor becomes ready to send only when all pending outputs have finished.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Creation and release of a request descriptor](#d1-fig-developers-descriptor-ownership)

## Request descriptor ownership and release timing

When processCaptureRequest receives an Android request, it creates a descriptor. The descriptor holds the per-output buffer information and settings, the libcamera Request and the result metadata. The cookie of the Request carries the descriptor address, so the completion callback can find the same descriptor again.

The descriptor does not own all the memory it points to. It points to the Android buffer handles it was given, and it borrows internal buffers from the CameraStream pool.

In the normal flow, processCaptureRequest places the descriptor in the `descriptors_` queue and returns 0 without checking the return value of `Camera::queueRequest`. If the request is rejected immediately, that descriptor may remain waiting for completion, along with subsequent results that must be sent in order. sendCaptureResults takes a completed descriptor out of the queue, calls `process_capture_result`, and then releases it. The stop function, described later, is a separate path that empties the queue without result callbacks.

The case where a request is accepted normally and needs post-processing.

### <a id="d1-fig-developers-descriptor-ownership"></a>Creation and release of a request descriptor

> Creation and release of a request descriptor  
> Descriptor creation  
> It is stored in the queue with the output information  
> and the Request.  
> 1  
> Accept  
> Descriptor lookup  
> The descriptor found through the cookie waits if  
> post-processing remains.  
> 2  
> Captured  
> Completion mark  
> Once all pending outputs have finished, it is ready  
> for delivery.  
> 3  
> PP done  
> Release after callback  
> The descriptor is released after its result is sent  
> from the head of the queue.  
> 4  
> Deliver  
> The case where a request is accepted normally and needs post-processing.  
> v1 · Accept · Descriptor creation · It is stored in the queue with the output information and the Request.  
> v2 v1 → v2 · Captured · Descriptor lookup · The descriptor found through the cookie waits if post-processing remains. · v1\>v2  
> v3 v2 → v3 · PP done · Completion mark · Once all pending outputs have finished, it is ready for delivery. · v2\>v3  
> v4 v3 → v4 · Deliver · Release after callback · The descriptor is released after its result is sent from the head of the queue. · v3\>v4

## Buffer supply and fence responsibility by stream type

Not every Android output maps one-to-one to a libcamera stream. Direct uses the Android buffer directly for capture, while Internal and Mapped read a captured source and write the result into the Android destination buffer. JPEG becomes Mapped if a non-JPEG configuration of the same size exists, and otherwise becomes Internal with an added NV12 configuration.

If the Direct output that is the source of a Mapped stream is absent from the current request, an internal buffer is borrowed and added to the source libcamera stream. A fence is a signal that indicates when a buffer may be used. The acquire fence of a Direct stream is passed to the Request, and if it remains in the `FrameBuffer` after completion, it is recovered and returned as release_fence.

For the destination fence of Internal and Mapped streams, `CameraStream::process` waits with poll, based on a limit of 300 ms, before queuing the job to the worker. On success it closes the fence, and on failure it returns the remaining fence as release_fence.

| Type | Capture source and destination | Destination fence handling |
| --- | --- | --- |
| Direct | Captures directly into the Android buffer. | Passes it to the Request and recovers any remaining fence. |
| Internal | Reads an internal buffer and writes into the Android buffer. | The adapter waits before post-processing. |
| Mapped | Reads the Direct source, or the internal buffer added in its place, and writes into the Android buffer. | The adapter waits before post-processing. |

## Success and failure paths of JPEG post-processing

When the Request completes normally, the adapter notifies the shutter, builds the result metadata and then starts post-processing. If encoding succeeds, PostProcessorJpeg records the JPEG size information in the destination buffer and adds ANDROID_JPEG_SIZE.

If a failure is detected in finding the source, waiting on the fence, preparing the destination or encoding, the buffer is marked as an error and CAMERA3_MSG_ERROR_BUFFER is notified. A borrowed internal buffer is returned to the pool when fence waiting or destination preparation fails, and when post-processing completion is reported, whether it succeeded or failed. The branch where the source is not found, however, has no call that returns the internal buffer to the pool.

A success status does not guarantee that the JPEG data is intact. On the libjpeg path, jpeg_mem_dest can reallocate different memory when space runs short, so the output is not written into the original buffer. No check that turns this situation into a failure is visible in the current code. The JEA encoder in ChromeOS builds takes a different path and must be checked separately.

Assumes a request whose libcamera Request completed normally.

### Post-processing flow for JPEG output

> Post-processing flow for JPEG output  
> Shutter notification  
> The capture time is reported before the  
> post-processing result.  
> 1  
> Complete  
> Source and destination check  
> The destination fence is awaited and the buffer is  
> prepared.  
> 2  
> Prepare  
> JPEG conversion by the worker  
> The worker thread reads the source and produces the  
> JPEG.  
> 3  
> Encode  
> Buffer status update  
> A detected failure becomes a buffer error, and the  
> descriptor completes when no work remains.  
> 4  
> Notify  
> Assumes a request whose libcamera Request completed normally.  
> v1 · Complete · Shutter notification · The capture time is reported before the post-processing result.  
> v2 v1 → v2 · Prepare · Source and destination check · The destination fence is awaited and the buffer is prepared. · v1\>v2  
> v3 v2 → v3 · Encode · JPEG conversion by the worker · The worker thread reads the source and produces the JPEG. · v2\>v3  
> v4 v3 → v4 · Notify · Buffer status update · A detected failure becomes a buffer error, and the descriptor completes when no work remains. · v3\>v4

## Android result delivery in acceptance order

Suppose request A, which needs JPEG, is accepted, followed by request B, which needs only preview. Even if B completes first, the result of B waits in the queue while post-processing for A remains. The shutter of B, however, is notified when the capture completion of B is processed, so it can arrive before the result of A.

The result also differs with the scope of the error. If the Request does not complete normally, CAMERA3_MSG_ERROR_REQUEST is notified and all output buffers are returned as errors, and neither shutter notification nor post-processing runs on this path.

If one post-processing buffer fails, only that buffer is changed to error and the other buffers keep their own status. The descriptor as a whole is also marked as an error, so partial_result is not set to 1. Both kinds of error result are delivered in queue order.

The case where A and B were accepted in that order and both captures succeeded.

### Waiting order of an earlier-finished request

> Waiting order of an earlier-finished request  
> A then B  
> The two descriptors are queued in acceptance order.  
> 1  
> Accept  
> Shutter and post-processing of A  
> A waits for the JPEG conversion to finish.  
> 2  
> A done  
> Shutter of B  
> B is complete, but its result stays behind A.  
> 3  
> B done  
> Delivery of A and B  
> The result of A is sent, followed by the result of B.  
> 4  
> A end  
> The case where A and B were accepted in that order and both captures  
> succeeded.  
> v1 · Accept · A then B · The two descriptors are queued in acceptance order.  
> v2 v1 → v2 · A done · Shutter and post-processing of A · A waits for the JPEG conversion to finish. · v1\>v2  
> v3 v2 → v3 · B done · Shutter of B · B is complete, but its result stays behind A. · v2\>v3  
> v4 v3 → v4 · A end · Delivery of A and B · The result of A is sent, followed by the result of B. · v3\>v4

## Lifetime risks of post-processing during stop

flush changes the state of a running camera to Flushing and calls stop on camera\_. It does not call `CameraStream::flush`, so the return of flush alone does not establish that all post-processing results have been delivered.

`CameraDevice::stop` is called from close and from new stream configuration. After stopping the camera, it empties descriptors\_ and releases streams\_. The wait for worker termination is part of stream release, and internal buffers are also freed before that wait.

Therefore, if post-processing is running, it may access descriptor information or internal buffers that have already been freed. This is a judgment from reading the code, not a defect reproduced by execution. When changing the shutdown path, check the order of blocking new jobs, finishing running jobs, handling results and releasing descriptors and buffers.

A request newly accepted during Flushing is completed with a request error. No call is visible here that recovers the fence of a Direct buffer from the Request or returns a borrowed internal buffer to the pool, so test these together. The ordinary Request failure path is also a target for checking internal buffer return.

Shows, in code order, the case where stop is called while post-processing work remains.

### Resource release order in stop

> Resource release order in stop  
> Camera stop  
> Calls stop on camera\_.  
> 1  
> 1  
> Descriptor queue clearing  
> Descriptors in the queue are released without result  
> callbacks.  
> 2  
> 2  
> Internal buffer release  
> The stream destructor first cleans up the internal  
> buffers and allocator.  
> 3  
> 3  
> Worker termination wait  
> It then waits for the worker thread to finish while  
> releasing members.  
> 4  
> 4  
> Shows, in code order, the case where stop is called while post-processing  
> work remains.  
> v1 · 1 · Camera stop · Calls stop on camera\_.  
> v2 v1 → v2 · 2 · Descriptor queue clearing · Descriptors in the queue are released without result callbacks. · v1\>v2  
> v3 v2 → v3 · 3 · Internal buffer release · The stream destructor first cleans up the internal buffers and allocator. · v2\>v3  
> v4 v3 → v4 · 4 · Worker termination wait · It then waits for the worker thread to finish while releasing members. · v3\>v4

[Acceptance tests for required Android outputs and JPEG error results](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html#vendor-android-results) · [Connection notification and acquisition](https://ttolsun.github.io/libcamera-sdd/en/hotplug-exclusive-access-developers.html) · [Stream candidates and paths](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html) · [Buffer allocation and registration](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) · [Fence waiting and reclamation](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html) · [Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) · [Request cancellation and reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html)
