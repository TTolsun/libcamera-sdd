# Request completion across environments and Android shutdown and JPEG error handling

Review copy

## Early stream deletion and buffer lifetime conflicts

When a camera closes while processing capture requests on Android, pending buffers must also complete safely. Previously, deleting streams before stopping freed their buffers, and accessing those buffers during stop caused a crash.

At the time, CameraDevice::processCaptureRequest added CameraStream buffers to the request according to stream type. The diagram compares when early deletion frees buffers with when stop uses them to complete cancellation.

```mermaid
flowchart TB
  v1["processCaptureRequest"]
  v2["Stream buffers added to <br/>request"]
  v3["Early stream deletion"]
  v4["Buffer release"]
  v5["Cancellation completion <br/>during stop"]
  v6["Freed buffer access"]
  v1 -->|"Adds buffers by stream type"| v2
  v3 -->|"Frees buffers before stop"| v4
  v2 -->|"Is affected by stream <br/>deletion"| v4
  v3 -->|"Proceeds with completion if <br/>stopped after deletion"| v5
  v4 -->|"Crashes if accessed after <br/>release"| v6
  v5 -->|"May access buffers during <br/>completion"| v6
```

Stop marks buffers as FrameMetadata::FrameCancelled and completes them, so they must remain alive until then. Keeping streams alive until stop returns preserves that lifetime, but also retains the streams and their associated resources in the meantime.

## Android stop and resource release order

Currently, CameraDevice::close releases the camera after CameraDevice::stop finishes. CameraDevice::stop acquires the state mutex, calls Camera::stop, clears the descriptor queue and streams in order, and changes the state to Stopped.

The public Camera::stop contract requires pending requests to be cancelled and completed synchronously with an error status. The diagram shows how normal stop and a not-running or error return each lead to cleanup.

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
  v1 -->|"Calls with the state mutex <br/>held"| v2
  v2 -->|"Synchronously cancels and <br/>completes pending requests <br/>on normal stop"| v3
  v2 -->|"May return when not running <br/>or on error"| v4
  v3 -->|"Clears after return"| v5
  v4 -->|"Clears without checking the <br/>return value"| v5
  v5 -->|"Clears streams next"| v6
  v6 -->|"Destructor frees buffers, <br/>then the allocator"| v7
  v7 -->|"Calls release after cleanup"| v8
```

On a normal stop, cancellation completion for the same request precedes the return from Camera::stop. After it returns, the CameraStream destructor deletes allocated buffers before releasing the allocator.

Camera::stop returns without doing anything if the camera is not running, and it can also return an error. CameraDevice::stop continues cleanup without checking the return value, so cancellation completion and safe release cannot be assumed after an error return.

## Verifying cancellation completion and post-processing lifetimes

To verify a normal shutdown, follow the same request and check whether the request and its buffers are pending before stop and how each completes during stop. If any buffer is cancelled, the request status becomes RequestCancelled after all buffers complete.

Also observe whether cancellation completion precedes the return from Camera::stop during a normal stop.

```mermaid
flowchart TB
  v1["Pending request and buffers"]
  v2["Cancellation completion <br/>during normal stop"]
  v3["Stop return"]
  v4["Post-processing and <br/>callback lifetime check"]
  v5["Descriptor and stream <br/>deletion"]
  v1 -->|"Tracks buffers and status <br/>for the same request"| v2
  v2 -->|"Completes before return on <br/>normal stop under the <br/>public contract"| v3
  v3 -->|"Checks lifetime conditions <br/>before deletion"| v4
  v4 -->|"Requires verification to <br/>establish safe deletion"| v5
```

To establish that deletion is safe, post-processing must finish before deletion and no callbacks that could reference the objects may remain. These are necessary conditions, not a guarantee that the shutdown code shown waits for them separately.

Also check the results and buffer statuses delivered to Android. Verifying cancellation completion order and post-processing and callback lifetimes can explain normal shutdown in this case, but the available record cannot establish that those lifetimes are guaranteed or that cleanup is safe after a stop error.

## Ordered completion notification for common requests

As discussed in the previous chapter, request completion notification may not arrive immediately when the last buffer completes.

```mermaid
flowchart TB
  v1["Last buffer completion"]
  v2["Explicit request completion"]
  v3["Earlier request pending"]
  v4["Completion notification"]
  v1 -->|"Does not complete the <br/>request automatically"| v2
  v2 -->|"Notifies when the request’s <br/>turn in submission order <br/>arrives"| v4
  v3 -->|"Delays notification of <br/>later requests while pending"| v4
```

Even when a handler explicitly completes a request, Camera delays its completion signal until its turn if an earlier request is pending. The signal can also be emitted for requests cancelled during stop, so it alone does not establish successful capture or completion of Android post-processing.

## Android input settings and result metadata

The Android request descriptor stores input settings and result metadata separately. The diagram shows how the fields are stored and when single-value tags are updated.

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
  v4 -->|"Updates if the tag for a <br/>single arithmetic or enum <br/>value exists"| v5
  v4 -->|"Adds if the tag for a <br/>single arithmetic or enum <br/>value is missing"| v6
```

Input settings are stored by value and result metadata in a separate unique pointer, so it is possible to distinguish which field a tag belongs to. When setEntry receives a single arithmetic or enum value, it updates an existing tag with updateEntry or adds a missing tag with addEntry.

Arrays and containers have add and update overloads, but the same automatic branching has not been confirmed. Separate fields alone do not reveal how tags are transformed or results generated and delivered.

## Protection scope of the Android pending post-processing map

Android tracks streams requiring post-processing in a map.

```mermaid
flowchart TB
  v1["Pending post-processing map"]
  v2["Streams requiring <br/>post-processing"]
  v3["streamsProcessMutex#95;"]
  v1 -->|"Tracks streams"| v2
  v3 -->|"Is designated to protect <br/>the map"| v1
```

streamsProcessMutex\_ is designated to protect the pending post-processing map. Result metadata represents result information, while the map represents streams requiring post-processing; settings, result metadata, and completion status do not have the same protection designation.

This declaration alone does not establish whether the lock is actually acquired or the order of post-processing.

## GStreamer completion queue and streaming task

GStreamer enqueues a completed request and resumes the streaming task when the request matches the wrapper at the front of the submission queue and has not been cancelled. The diagram shows that the match is checked after unlocking, while queue insertion occurs in a separate lock\_ critical section.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["Front submission queue <br/>wrapper"]
  v3["Match check after unlock"]
  v4["Matched and not cancelled"]
  v5["Mismatch or cancellation"]
  v6["Completion queue insertion"]
  v7["Unlock"]
  v8["Task resume"]
  v1 -->|"Reads metadata and removes <br/>the wrapper under lock#95;"| v2
  v2 -->|"Checks the match after <br/>unlocking"| v3
  v3 -->|"Proceeds if matched and not <br/>cancelled"| v4
  v3 -->|"Does not enqueue if <br/>mismatched or cancelled"| v5
  v4 -->|"Enqueues under a separate <br/>lock#95; critical section"| v6
  v6 -->|"Unlocks after insertion"| v7
  v7 -->|"Calls gst#95;task#95;resume after <br/>unlocking"| v8
```

When submitting a request, camera submission and wrapper insertion occur in the same lock\_ critical section. The completion callback reads metadata and removes the front wrapper under the lock, then unlocks and checks whether the requests match.

A matching, non-cancelled request is added to the completion queue in a separate lock\_ critical section, and gst_task_resume is called after unlocking. Submission-order notification on the common path supports matching against the front wrapper, but the code does not check the submission return value and accesses the front before checking for an empty queue. It therefore does not guarantee a match if submission fails or other submitters exist.

## Completion queue processing and empty queue return values

Even if processRequest returns -ENOBUFS, that call may have processed one request.

```mermaid
flowchart TB
  v1["Completion queue lookup"]
  v2["Queue initially empty"]
  v3["One request dequeued"]
  v4["Pad processing outside lock"]
  v5["Immediate -ENOBUFS"]
  v6["-ENOBUFS after processing"]
  v7["Other return value"]
  v1 -->|"Checks whether the queue is <br/>initially empty"| v2
  v2 -->|"Returns without pad <br/>processing"| v5
  v1 -->|"Dequeues a request under <br/>lock#95; if present"| v3
  v3 -->|"Unlocks and processes the <br/>request"| v4
  v4 -->|"Returns if the queue was <br/>empty immediately after <br/>dequeue and no other error <br/>occurred"| v6
  v4 -->|"Returns according to <br/>conditions if requests <br/>remain or processing fails"| v7
```

If the queue is initially empty, the function immediately returns -ENOBUFS without processing pads. If a request is present, it dequeues one under lock\_ and processes each pad outside the lock. It returns the same value after processing if the queue was empty immediately after dequeue and no other error occurred.

If requests remain after dequeue and processing succeeds, it can return 0; buffer acquisition or copy failures can lead to -EPIPE. Pad processing runs outside the lock to avoid holding lock\_ when calling other graph elements. When both locks are needed, stream_lock is acquired before lock\_.

## JPEG output buffer capacity and reallocation

To receive the completed JPEG in the output buffer supplied by the Android framework, the result must remain in that buffer. According to a comment in the current EncoderLibJpeg, jpeg_mem_dest reallocates when space is insufficient, so the result may not be written to the original buffer.

The encoder passes the address and size of the output buffer's first plane to the memory destination.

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
  v1 -->|"Defines the proposed <br/>destination#39;s bounds"| v4
  v4 -->|"Limits capacity to account <br/>for the header"| v5
  v1 -->|"Post-processor determines <br/>the header location"| v6
  v5 -->|"Fails if available capacity <br/>is insufficient"| v7
```

Encoding completion alone does not establish that the original buffer contains a complete JPEG, and the excerpt does not show how the reallocated result is ultimately handled. The code proposes a custom memory destination that does not reallocate and reports failure when space is insufficient.

The post-processor places the header at jpegBufferSize minus the size of camera3_jpeg_blob. When implementing the bounded destination, JPEG data capacity must account for the actual buffer bounds and header space; captures with insufficient capacity cannot deliver a JPEG.

## Reporting JPEG capacity and buffer errors

If the proposed encoder is wired to return insufficient capacity as a negative error, the existing JPEG post-processor emits an error completion signal and returns. CameraStream converts that signal to a buffer error and passes it to CameraDevice.

CameraDevice sets the buffer status to error, sends CAMERA3_MSG_ERROR_BUFFER for the affected frame and stream, and then changes the request descriptor status to error.

```mermaid
flowchart TB
  v1["Encoder capacity shortage"]
  v2["Negative return"]
  v3["JPEG error completion"]
  v4["Buffer error status"]
  v5["Buffer error notification"]
  v6["Request descriptor error"]
  v7["Remaining post-processing <br/>completion"]
  v8["Error buffer return"]
  v1 -->|"Returns a negative error in <br/>the proposed implementation"| v2
  v2 -->|"Post-processor emits an <br/>error signal"| v3
  v3 -->|"Stream converts and <br/>forwards the status"| v4
  v4 -->|"Notifies with the frame and <br/>stream"| v5
  v5 -->|"Sets the status after <br/>notification"| v6
  v6 -->|"Removes the pending entry <br/>and waits for the rest"| v7
  v7 -->|"Delivers the result when <br/>all finish"| v8
```

If an internal buffer has finished post-processing, it is returned and its pending entry is removed. The result is delivered once all pending post-processing streams have finished.

The public camera3 contract requires an output buffer that cannot be filled to be returned with an error status and an ERROR_BUFFER notification. If the entire capture fails, all output buffers are returned in error, empty metadata and ERROR_REQUEST are sent, and individual ERROR_BUFFER or ERROR_RESULT notifications are not sent. The request descriptor's internal error status alone does not establish that a whole-capture failure was reported.

## Verifying JPEG success and insufficient capacity

Using the same request as a reference, verify both when the JPEG fits within the allowed capacity and when it exceeds it. After the result returns, check that the original framework buffer contains a complete JPEG and that header space is preserved.

For the insufficient-capacity path, apply the proposed limit and verify in order the encoder's negative return, the error notification for the affected frame and stream, and the return of the buffer with an error status. If other post-processing streams remain, wait for them before returning the result.

The custom memory destination and extended error handling are still code TODOs. The excerpt does not show the final handling of the reallocated result or Android camera JPEG CTS results, so conclusions for success and failure are limited to the buffer contents and reported status actually verified.

## Post-completion conditions by environment

After receiving a completion signal, check the request status and remaining environment-specific processing separately. The signal alone does not establish that post-processing has finished.

The exact notification time, each handler's completion call conditions, and Android's actual post-processing order were not established within this scope. Examine the relevant handler's completion call conditions and Android post-processing implementation. For GStreamer, check whether callbacks occur on submission failure, their synchrony, the threads involved, and whether other submitters exist.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`d1007485e4ee`](https://github.com/TTolsun/libcamera-sdd/commit/d1007485e4eeaf1f1c800ff954537ea6fe5cdcea) · [`src/android/camera_device.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_device.cpp) · [`src/libcamera/camera.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/camera.cpp) · [`src/android/camera_stream.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_stream.cpp) · [`src/libcamera/request.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/request.cpp) · [`src/android/camera_request.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_request.cpp) · [`src/android/jpeg/encoder_libjpeg.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/jpeg/encoder_libjpeg.cpp) · [`src/android/jpeg/post_processor_jpeg.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/jpeg/post_processor_jpeg.cpp) · [`include/android/hardware/libhardware/include/hardware/camera3.h`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/include/android/hardware/libhardware/include/hardware/camera3.h)

Automated checks only. Human review pending.
