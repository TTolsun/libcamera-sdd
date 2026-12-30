# Lifetime of Memory Held by GStreamer Samples

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Frame memory can remain after an app keeps one sample and brings libcamerasrc down to the NULL state. This is because the buffer allocation objects underneath are also kept alive while a GstMemory attached to the sample references the allocator. The NULL transition therefore cannot be treated as the point of memory reclamation, and whether the pixels can still be read after the transition must be checked separately.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [GstBuffer pointer handoff across a Request](#d1-fig-developers-cookie-buffer-handoff)

## Source Memory Lifetime with Sample Retention and Copying

First, distinguish which memory the retained sample points to. A sample points to a GstBuffer that holds the video data, and the buffer links one or more GstMemory objects. On the original path, this memory is the planes of a camera frame allocated by libcamerasrc.

On the separate copy path, `processRequest()` copies the frame into a buffer from the video pool. It then immediately releases the reference to the original GstBuffer and sends the copy downstream. In this case, even if the app retains the copy, that copy does not hold on to the original frame.

The video pool is created when the `stride` of the camera differs from that of GstVideoInfo, the format is not ENCODED, and downstream support for video meta is not confirmed. No property that lets the app directly choose whether to copy has been confirmed. The rules by which a sample references a buffer are GStreamer behavior, so they must be checked in the version in use.

| Delivery path | Memory received downstream | References to the original frame |
| --- | --- | --- |
| Original | GstMemory wrapping the camera planes | They remain while the receiver holds it. |
| Separate copy | Memory of a video pool buffer | The source releases the original buffer after copying. |

## GstBuffer Handoff through the Cookie

The cookie is used to find which GstBuffer to push out when a request has completed. `attachBuffer()` of RequestWrap, called from `queueRequest()`, adds the `FrameBuffer` to the Request and stores the GstBuffer pointer in the cookie. After completion, `processRequest()` takes out the pointer with `detachBuffer()` and changes the cookie to 0.

qdata differs in direction and role. The cookie finds the GstBuffer from a `FrameBuffer`, while qdata finds, from a GstMemory, the FrameWrap that manages that plane. `attachBuffer()` obtains the `FrameBuffer` through the qdata of the first GstMemory.

A cancelled request, or a request that could not be submitted because of a buffer shortage, does not reach `detachBuffer()`. In this case, the RequestWrap destructor releases the reference to the GstBuffer remaining in the cookie.

The case in which a request is submitted and completes normally.

### <a id="d1-fig-developers-cookie-buffer-handoff"></a>GstBuffer pointer handoff across a Request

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

## Pool and Allocator References and Plane Return

`gst_libcamera_allocator_new()` creates a FrameWrap for each `FrameBuffer` of a stream. FrameWrap creates a GstMemory for each plane, and because DONT_CLOSE is specified, these memory objects do not close the fd. `gst_libcamera_allocator_prepare_buffer()` increases the outstanding count and the allocator reference by one each time it attaches a memory to a GstBuffer.

When the last reference to a GstMemory is released, `gst_libcamera_allocator_release()` revives the object and drops an allocator reference. If only one is returned in a two-plane frame, the FrameWrap is still in use. Both must be returned before it goes back to the FrameWrap queue of the allocator.

The queue of GstLibcameraPool separately holds the shell objects called GstBuffer. When a buffer is returned to the pool, reset_buffer detaches all memory. Even if the shell comes back, the frame cannot be reused while another reference holds on to a GstMemory. The return of a FrameWrap to its queue is also only readiness for reuse, not actual release of memory.

The case in which the original frame has two planes and their last references are released one after the other.

### Return of a two-plane frame

> Return of a two-plane frame  
> Two memories linked  
> There are two outstanding planes.  
> 1  
> Attach  
> End of references to one memory  
> One remains, so the FrameWrap does not go to the  
> queue.  
> 2  
> Return 1  
> End of the remaining references  
> The FrameWrap goes back to the queue and can be used  
> again.  
> 3  
> Return 2  
> The case in which the original frame has two planes and their last  
> references are released one after the other.  
> v1 · Attach · Two memories linked · There are two outstanding planes.  
> v2 v1 → v2 · Return 1 · End of references to one memory · One remains, so the FrameWrap does not go to the queue. · v1\>v2  
> v3 v2 → v3 · Return 2 · End of the remaining references · The FrameWrap goes back to the queue and can be used again. · v2\>v3

## Memory Retention after NULL and Test Limits

`gst_libcamera_src_task_leave()`, which runs on leaving the streaming task, stops the camera, empties the completed queue, and then releases the pools of the pads and the allocator reference of the source element. The allocator reference left by the memory of a sample is separate from this cleanup. The allocator keeps its `FrameBufferAllocator` and `CameraManager` references, and `FrameBufferAllocator` keeps a Camera reference.

When the last reference to the allocator ends, dispose deletes the FrameWraps in the queues. The following finalize deletes `FrameBufferAllocator` and lastly deletes the `CameraManager` reference.

gstreamer_memory_lifetime_test transitions to NULL while holding a sample and then checks that there is no crash when it is released in `cleanup()`. It does not map or read pixels after the transition and does not measure the amount reclaimed. The default ASan options of the test helper also turn off leak detection. Read safety, pixel preservation, and memory reclamation are not confirmed by this test alone.

The case in which a sample holding original memory becomes the last user of the allocator.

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

[GStreamer Sample Retention, Copy Choice, and Memory Reclamation Tests](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-vendors.html#vendor-sample-retention) · [Buffer allocation and registration](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) · [Request cancellation and reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html) · [GStreamer renegotiation](https://ttolsun.github.io/libcamera-sdd/en/gstreamer-negotiation-developers.html)
