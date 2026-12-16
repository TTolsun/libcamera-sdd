# Request completion across environments and Android shutdown and JPEG error handling

Review copy

## Deleting streams before stopping causes a buffer lifetime conflict

Android users expected the camera to close safely even while capture requests were in progress. Previously, however, streams were deleted before stopping, freeing buffers attached to requests. Accessing those buffers during stop caused a crash.

At the time, CameraDevice::processCaptureRequest added CameraStream buffers to a request according to the stream type. Cleaning up streams first violates the requirement that buffers remain alive while stop marks them FrameMetadata::FrameCancelled and completes them.

```mermaid
flowchart TB
  v1["processCaptureRequest"]
  v2["Stream buffers added to <br/>request"]
  v3["Early stream deletion"]
  v4["Buffer release"]
  v5["Cancellation completion <br/>during stop"]
  v6["Freed buffer access"]
  v1 -->|"Adds buffers according to <br/>stream type"| v2
  v3 -->|"Frees buffers before stop"| v4
  v2 -->|"Is affected by stream <br/>deletion"| v4
  v3 -->|"Proceeds with completion <br/>when stopped after deletion"| v5
  v4 -->|"Crashes if accessed after <br/>release"| v6
  v5 -->|"May access buffers during <br/>completion"| v6
```

Keeping streams alive until the stop call returns preserves the buffer lifetime needed for cancellation completion. The shutdown path must retain the streams and related resources in the meantime.

## Android stop and resource release order

CameraDevice::close currently calls CameraDevice::stop and then releases the camera. CameraDevice::stop acquires the state mutex, calls Camera::stop, clears the descriptor queue and streams in that order, and changes the state to Stopped.

The public Camera::stop contract promises to synchronously cancel and complete pending requests in an error state. On a normal stop, cancellation of the same request completes before stop returns. The CameraStream destructor then clears allocated buffers before releasing the allocator.

```mermaid
flowchart TB
  v1["close"]
  v2["Camera::stop"]
  v3["Normal stop"]
  v4["Not running or error"]
  v5["Descriptor queue deletion"]
  v6["Stream deletion"]
  v7["Buffer and allocator release"]
  v8["Camera release"]
  v1 -->|"Acquires the state mutex <br/>and calls stop"| v2
  v2 -->|"Synchronously cancels and <br/>completes pending requests <br/>on normal stop"| v3
  v2 -->|"May return if not running <br/>or on error"| v4
  v3 -->|"Clears after return"| v5
  v4 -->|"Clears without checking the <br/>return value"| v5
  v5 -->|"Clears next"| v6
  v6 -->|"Destructor releases <br/>buffers, then the allocator"| v7
  v7 -->|"Calls release after cleanup"| v8
```

Camera::stop returns without action if the camera is not running and may also return an error. CameraDevice::stop currently continues cleanup without checking the return value, so an error return alone does not establish that cancellation completed or release is safe.

## Conditions for verifying cancellation completion and post-processing lifetimes

Track the same request to check whether it and its buffers are pending before stop, and how each buffer and the request complete during a normal stop. If any buffer is cancelled, the request state becomes RequestCancelled after all buffers complete.

On a normal stop, observe whether request cancellation completes before Camera::stop returns. Before deleting descriptors and streams, also verify that post-processing has finished and no callbacks remain that could reference those objects. These are necessary lifetime conditions; they do not mean the shutdown code shown waits separately.

```mermaid
flowchart TB
  v1["Pending request and buffers"]
  v2["Cancellation completion <br/>during normal stop"]
  v3["Stop return"]
  v4["Post-processing and <br/>callback lifetime check"]
  v5["Descriptor and stream <br/>deletion"]
  v1 -->|"Tracks buffers and state of <br/>the same request"| v2
  v2 -->|"Completes before return on <br/>normal stop under the <br/>public contract"| v3
  v3 -->|"Checks lifetime conditions <br/>before deletion"| v4
  v4 -->|"Requires verification to <br/>determine whether deletion <br/>is safe"| v5
```

Also check the results and buffer states delivered to Android. Verifying cancellation completion order and post-processing and callback lifetimes can explain normal shutdown in this case, but the supplied record alone cannot establish the latter guarantees or safety when stop fails.

## Ordered completion notification for common requests

A request completion notification may not arrive immediately when the last buffer is filled, including for requests cancelled during stop.

```mermaid
flowchart TB
  v1["Last buffer completion"]
  v2["Explicit request completion"]
  v3["Earlier request pending"]
  v4["Completion notification"]
  v1 -->|"Does not complete the <br/>request automatically"| v2
  v2 -->|"Notifies when its <br/>submission-order turn <br/>arrives"| v4
  v3 -->|"Delays later request <br/>notifications while pending"| v4
```

Although notification may seem imminent once all buffers complete, the handler must explicitly complete the request. Even a completed request waits for notification if an earlier submitted request is pending; Camera emits the completion signal when its turn arrives. Cancelled requests can also be notified, so the signal alone does not establish successful capture or completion of environment-specific post-processing.

## Android input settings and result metadata

The Android request descriptor stores input settings and result metadata in separate fields.

```mermaid
flowchart TB
  v1["Request descriptor"]
  v2["Input settings"]
  v3["Result metadata"]
  v4["Single-value setEntry"]
  v5["Existing tag update"]
  v6["Missing tag addition"]
  v1 -->|"Stores by value"| v2
  v1 -->|"Stores in a separate unique <br/>pointer"| v3
  v2 -->|"Provides metadata operations"| v4
  v3 -->|"Provides metadata operations"| v4
  v4 -->|"Updates if the tag exists <br/>for a single arithmetic or <br/>enum value"| v5
  v4 -->|"Adds if the tag is absent <br/>for a single arithmetic or <br/>enum value"| v6
```

Treating settings and results as one state makes it hard to tell whether a value for the same tag is an input or a result. Passing a single arithmetic or enum value to setEntry updates an existing tag with updateEntry or adds a missing tag with addEntry. Arrays and containers have add and update overloads, but the same automatic branch has not been confirmed. Separate fields alone do not reveal tag conversion or result generation and delivery.

## Protection scope of the Android post-processing pending map

Android tracks streams requiring post-processing in a map and designates a mutex to protect it.

```mermaid
flowchart TB
  v1["Pending post-processing map"]
  v2["Streams requiring <br/>post-processing"]
  v3["streamsProcessMutex#95;"]
  v1 -->|"Tracks streams"| v2
  v3 -->|"Is designated to protect <br/>the map"| v1
```

Result metadata represents result information, while the pending map represents streams requiring post-processing. The same protection designation does not apply to settings, result metadata, or completion state. The declaration alone does not establish actual lock acquisition or post-processing order.

## JPEG output buffer capacity and reallocation

The Android framework expects to receive the completed JPEG in the output buffer supplied with the capture request. However, according to the current EncoderLibJpeg comment, jpeg_mem_dest reallocates when space is insufficient, so the result may not be written to the original buffer.

The encoder passes the address and size of the output buffer's first plane to the memory destination. Assuming that completed encoding means the original buffer contains the complete result fails if reallocation occurs. The excerpt does not establish how the reallocated result is ultimately handled.

```mermaid
flowchart TB
  v1["Output buffer plane"]
  v2["Current memory destination"]
  v3["Reallocated memory"]
  v4["Proposed bounded destination"]
  v5["JPEG data space"]
  v6["Blob header space"]
  v7["Insufficient capacity error"]
  v1 -->|"Passes address and size"| v2
  v2 -->|"Reallocates if space is <br/>insufficient"| v3
  v1 -->|"Defines the proposed <br/>destination bounds"| v4
  v4 -->|"Limits capacity to account <br/>for the header"| v5
  v1 -->|"Post-processor determines <br/>the header location"| v6
  v5 -->|"Fails if available capacity <br/>is insufficient"| v7
```

The code proposes a custom memory destination that prevents reallocation and reports failure when space is insufficient. An implementation must define the actual buffer bounds and JPEG data capacity with the post-processor placing the header at jpegBufferSize minus the size of camera3_jpeg_blob. Preserving the original buffer and header space means a JPEG cannot be delivered for captures with insufficient capacity.

## JPEG capacity exhaustion and buffer error propagation

If the proposed encoder is wired to return a negative error for insufficient capacity, the existing JPEG post-processor emits an error completion signal and returns. CameraStream converts the signal to a buffer error and passes it to CameraDevice.

CameraDevice first sets the buffer state to error, sends CAMERA3_MSG_ERROR_BUFFER for the affected frame and stream, and then sets the request descriptor state to error. It returns the post-processed internal buffer if present and delivers the result when all pending post-processing streams have finished.

```mermaid
flowchart TB
  v1["Encoder capacity exhaustion"]
  v2["Negative return"]
  v3["JPEG error completion"]
  v4["Buffer error state"]
  v5["Buffer error notification"]
  v6["Request descriptor error"]
  v7["Remaining post-processing <br/>completion"]
  v8["Error buffer return"]
  v1 -->|"Returns an error in the <br/>proposed implementation"| v2
  v2 -->|"Post-processor emits an <br/>error signal"| v3
  v3 -->|"Stream converts and passes <br/>the status"| v4
  v4 -->|"Notifies with the frame and <br/>stream"| v5
  v5 -->|"Sets the state after <br/>notification"| v6
  v6 -->|"Removes the pending entry <br/>and waits for the rest"| v7
  v7 -->|"Delivers the result when <br/>all finish"| v8
```

The public camera3 contract requires an output buffer that cannot be filled to be returned in an error state and ERROR_BUFFER to be reported. A separate rule applies when the entire capture fails: return all output buffers in error, send empty metadata and ERROR_REQUEST, and do not send individual ERROR_BUFFER or ERROR_RESULT notifications. The request descriptor's internal error state alone does not establish that a full capture failure was reported.

## Verification conditions for JPEG success and insufficient capacity

Using the same request as a basis, check both cases: the JPEG fits within the allowed capacity and it exceeds that capacity. After the result is returned, check whether the original framework buffer contains a complete JPEG and whether header space was preserved.

For the insufficient-capacity path, apply the proposed limit and then verify the encoder's negative return, the error notification for the affected frame and stream, and the return of the buffer in an error state, in that order. If other post-processing streams remain, wait until the result is returned.

The custom memory destination and extended error handling remain code TODOs. The excerpt does not show the final handling of the reallocated result or Android camera JPEG CTS results, so the checks above remain to be performed. Conclusions are limited to what verification establishes about buffer contents and reported states for success and failure.

## GStreamer completion queue and streaming task

GStreamer queues completed requests that match and are not cancelled, then resumes the streaming task.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["Front wrapper in submission <br/>queue"]
  v3["Match check after unlock"]
  v4["Matched and not cancelled"]
  v5["Mismatch or cancellation"]
  v6["Completion queue insertion"]
  v7["Unlock"]
  v8["Task resume"]
  v1 -->|"Reads metadata and removes <br/>the wrapper under lock#95;"| v2
  v2 -->|"Checks after releasing the <br/>lock"| v3
  v3 -->|"Proceeds if matched and not <br/>cancelled"| v4
  v3 -->|"Does not queue if <br/>mismatched or cancelled"| v5
  v4 -->|"Inserts under a separate <br/>lock#95; section"| v6
  v6 -->|"Releases the lock after <br/>insertion"| v7
  v7 -->|"Calls gst#95;task#95;resume after <br/>unlocking"| v8
```

When submitting a request, camera submission and wrapper insertion occur in the same lock\_ section. The callback reads metadata and removes the front wrapper under the lock, then unlocks and checks for a request match. Submission-order notifications in the common path support matching against the front wrapper, but the code does not check the submission return value and accesses the front before checking for an empty queue. It therefore does not guarantee matching if submission fails or other submitters exist.

## Completion queue processing and empty queue return values

Even if processRequest returns -ENOBUFS, it may have processed one request during that call.

```mermaid
flowchart TB
  v1["Completion queue check"]
  v2["Initially empty queue"]
  v3["One request dequeued"]
  v4["Pad processing outside lock"]
  v5["Immediate -ENOBUFS"]
  v6["-ENOBUFS after processing"]
  v7["Other return value"]
  v1 -->|"Detects an initially empty <br/>queue"| v2
  v2 -->|"Returns without pad <br/>processing"| v5
  v1 -->|"Dequeues under lock#95; if a <br/>request exists"| v3
  v3 -->|"Unlocks and processes the <br/>request"| v4
  v4 -->|"Returns if the queue was <br/>empty immediately after <br/>dequeue and no other error <br/>occurred"| v6
  v4 -->|"Returns according to <br/>conditions if requests <br/>remain or processing fails"| v7
```

If the queue is initially empty, the function immediately returns -ENOBUFS. If it dequeues the last request, it returns the same value after per-pad processing even if no other error occurs. It may return 0 if requests remain after dequeue and processing succeeds; buffer acquisition or copy failure may lead to -EPIPE. Pad processing occurs outside the lock to comply with the rule against holding lock\_ when calling other graph elements. When both locks are needed, stream_lock is acquired before lock\_.

## Post-completion processing conditions by environment

After receiving a completion signal, check the request state and remaining processing for the relevant environment separately.

The exact notification timing, handler-specific conditions for calling completion, and actual Android post-processing order are not established here. Examine each handler's completion-call conditions and the Android post-processing implementation. For GStreamer, check whether a callback occurs on submission failure, whether it is synchronous, which threads are involved, and whether other submitters exist.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`d1007485e4ee`](https://github.com/TTolsun/libcamera-sdd/commit/d1007485e4eeaf1f1c800ff954537ea6fe5cdcea) · [`src/android/camera_device.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_device.cpp) · [`src/libcamera/camera.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/camera.cpp) · [`src/android/camera_stream.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_stream.cpp) · [`src/libcamera/request.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/request.cpp) · [`src/android/camera_request.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_request.cpp) · [`src/android/jpeg/encoder_libjpeg.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/jpeg/encoder_libjpeg.cpp) · [`src/android/jpeg/post_processor_jpeg.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/jpeg/post_processor_jpeg.cpp) · [`include/android/hardware/libhardware/include/hardware/camera3.h`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/include/android/hardware/libhardware/include/hardware/camera3.h)

Automated checks only. Human review pending.
