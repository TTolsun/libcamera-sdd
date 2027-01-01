# External Buffers and Fences

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Before the camera writes to image memory (a buffer) still in use by a display, it must wait for a signal (a Fence) that the previous operation has finished. A Request groups the buffers for one capture. If only one of two Fences signals before timeout, the Request is cancelled, but the buffers differ in which Fence remains to reclaim.

The app can supply external buffers or use `FrameBufferAllocator`. Compare each memory region (plane) with the device format using its file descriptor (fd), starting offset and length. Plane counts alone cannot establish compatibility. Compare the count accepted by the handler with the actual allocation too. UVC fails with `-ENOMEM` if the driver allocates fewer buffers than requested.

Responsibility for a Fence moves to the buffer only when `Request::addBuffer()` returns 0 and the Fence is valid. Pass the Fence in a named variable and check both the return value and the state of the variable.

The 300 ms limit applies only to waiting for Fence signals. Capture and completion notification can take longer. After a timeout, wait for Request completion and call `releaseFence()` on each buffer. To register a buffer again before prior use ends, pass the valid Fence you retrieved along with it. Before writing to memory directly, the app must have the buffer back and confirm that prior use has ended.

[From Camera Discovery to Capture Start · Start capture](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [Buffers and stream start needed for queuing](#d1-fig-vendor-first-frame)

[Buffer allocation and registration](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) · [Fence waiting and reclamation](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html)

## Prerequisites and buffer responsibility for first-frame waiting

This section explains the conditions under which you can wait for the first frame after configuration succeeds, and who is responsible for the Buffers. A frame is a single captured video image.

### Stream configuration versus buffer memory

The app first sets the stream's resolution and pixel format.

Successful configuration means that the format, size, and buffer count have been decided. It does not mean that the memory for the image has been passed to the device, so the first frame may not arrive even if configuration succeeds.

`StreamConfiguration` holds the buffer count (`bufferCount`), byte interval between rows (`stride`), and frame size (`frameSize`).

A separate `FrameBuffer` points to the actual memory. Each plane that holds part of the image data has an fd identifying its memory, an offset specifying its start, and a length specifying its size.

### UVC slot preparation, stream start and buffer queuing

The `UVC handler` is in charge of UVC cameras. A handler is a libcamera component that does the processing suited to a type of device, and libcamera is a library for working with cameras.

To wait for the first frame, the following three steps must succeed in order.

1. Import slots are prepared. Importing lets the device receive and use buffers that already exist, and a slot is the place where such a buffer goes.
2. Start the stream. This is the step where the video device, which sends and receives video data, begins operating.
3. Queue registration. This step passes the `fd` of the previously secured buffer to the device so that the buffer waits for its turn to be filled with video.

`FrameBufferAllocator` is an optional allocator that an application can use to create buffers. Even when you use buffers created by this allocator, UVC only prepares the requested number of `DMABUF` slots at start. `DMABUF` is a method where the device receives and uses memory shared through an `fd`. Each buffer's `fd` is passed when the buffer is queued. So even if allocation and start succeed, a problem with a buffer itself can show up at queueing.

### <a id="d1-fig-vendor-first-frame"></a>Buffers and stream start needed for queuing

You can wait for the first frame only after buffer allocation and stream start are both in place, and queueing has also succeeded.

Buffers must be allocated, import slots prepared and the stream started successfully. Passing the fd and queuing must then succeed before the first frame can be awaited.

> Buffers and stream start needed for queuing  
> Application · A / Apply configuration  
> After camera acquired  
> Format finalized  
> Go to B  
> Configuration succeeded  
> Go to C  
> Buffer provider · B / Allocate buffers  
> Configuration succeeded  
> Buffer needed  
> Go to E  
> UVC handler · C / Prepare import slots  
> Camera start called  
> Success  
> video device · D / Start stream  
> Slot preparation succeeded  
> Success  
> UVC handler · E / Pass fd and queue  
> Request arrives after buffer allocation and start succeed  
> v1 · Application · Apply configuration  
> v1 → v2 · Format finalized  
> v1 → v3 · Configuration succeeded  
> v2 · Buffer provider · Allocate buffers  
> v2 → v5 · Buffer needed  
> v3 · UVC handler · Prepare import slots  
> v3 → v4 · Success  
> v4 · video device · Start stream  
> v4 → v5 · Success  
> v5 · UVC handler · Pass fd and queue

### Return values and error logs by stage

A request is a unit of work containing the buffers and control values used for capture. The application submits a request with `Camera::queueRequest`. The call passes the request to the handler and returns immediately, so a return value of 0 does not mean that queueing to the device succeeded.

Ask the supplier for the return values and error logs of allocation, import, start, and queueing. Each step must succeed before you can wait for the first frame. If there is a record of a failure, identify at which step it failed.

### Owners of buffer supply, deletion and reclamation

First settle the following three things with the supplier.

1. Decide who supplies the buffers. The application can provide buffers from an external device or an external allocator. When it has no way to obtain buffers, it can choose `FrameBufferAllocator`.
2. It determines who deletes the buffers. The application owns the buffers that the allocator created. A Buffer that has been queued and has not yet completed must not be deleted. The allocator's release function `free` does not check whether a Buffer is in use, so the application must enforce this itself.
3. Decide who reclaims external Buffers. This must be stated in the supplier-side contract.

## Plane layouts acceptable to the device

For an external buffer, compare the supplier’s plane layout with the plane count required by the device format. For example, if the buffer has two planes and the device expects one, the first offset must be zero and the second must equal the first length. Both fds must refer to the same memory object. If the device also expects two planes, the queue passes fds without offsets. Verify how the second plane is located.

### Contiguity by first offset, lengths and shared memory

Multiple planes can use the same `fd` and separate their positions with `offset`. The planes of `FrameBuffer` correspond to the color components of the pixel Format. The number of V4L2 planes that the device Format requires can differ from this. V4L2 is the interface through which programs on Linux work with video devices.

The table below is a simplified example of 640×480 video with a brightness component plane (0) and a color difference component plane (1). `offset` is the start position, `length` is the length, and the end position is the sum of the two. The unit is bytes.

| Layout | Plane | `fd` | `offset` | `length` | End position |
| --- | --- | --- | --- | --- | --- |
| Adjacent layout | 0 | 10 | 0 | 307200 | 307200 |
| Adjacent layout | 1 | 10 | 307200 | 153600 | 460800 |
| Layout with gaps | 0 | 10 | 0 | 307200 | 307200 |
| Layout with gaps | 1 | 10 | 311296 | 153600 | 464896 |

A contiguous layout starts at offset 0. Each subsequent offset equals the sum of the preceding lengths. The file descriptors must be identical or refer to the same memory object with the same inode.

A layout with adjacent planes meets these conditions, but a layout with a 4096-byte gap is non-contiguous. The result is stored in the buffer, and creation does not fail solely because the buffer is non-contiguous.

### Memory positions of planes and a gap within one fd

The connecting lines do not show processing order or time order. They show the order of memory positions within the same fd 10. Plane 1 ends at 464896. These values are illustrative examples and were not measured on a real device.

> Memory positions of planes and a gap within one fd  
> UML / Activity  
> Plane 0 · offset 0  
> length 307200  
> \[Adjacent in memory\]  
> Gap · offset 307200  
> length 4096  
> \[Adjacent in memory\]  
> Plane 1 · offset 311296  
> length 153600  
> v1 · Plane 0 · offset 0  
> v1 → v2 · Adjacent in memory  
> v2 · Gap · offset 307200  
> v2 → v3 · Adjacent in memory  
> v3 · Plane 1 · offset 311296

### V4L2 plane-count checks and offset forwarding limits

The next result depends on the number of V4L2 planes in the device format.

- If the device Format has one plane, a two-plane Buffer with a gap is rejected by the queue check with `-EINVAL` (an error that reports an invalid value or request).
- If the device Format has two planes, the counts are equal, so the contiguity check is not performed. However, the queuing code passes only `fd` to the device and does not pass `offset`.

Even when the check passes, verify that the driver locates the second plane correctly. · [How the code checks plane contiguity](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html#dev-offset-contiguity)

### Vendor confirmation of plane values and offset support

Ask the supplier to confirm the following three things.

1. The actual values of `fd`, `offset`, and `length` for each plane
2. Plane count of the device Format
3. Whether a nonzero `offset` is supported

If the device Format has one plane and the Buffer has a gap, queuing is rejected. If there are two planes, decide only after also checking whether a nonzero `offset` is supported.

## Requested buffer count handling by handler

This section explains the criteria for deciding whether the requested number of buffers is used as is. The result depends on the handler responsible for the camera.

### RkISP1 minimum of four buffers

The number 4 is not a minimum that applies to all cameras. This value is `kRkISP1MinBufferCount` of RkISP1. RkISP1 is the name of the image processing unit built into some Rockchip chips, and of its driver.

The RkISP1 path internally uses parameter buffers, which hold processing settings, and statistics buffers, which hold image statistics. A comment in the code says that 4 pairs of these two buffers are needed for smooth operation without frame drops.

If you request 3 from RkISP1, configuration validation does not accept this as valid unchanged, and raises it to 4 when adjusting. A value of 4 or 5 is not adjusted by this condition. Generating the default configuration also sets 4.

### UVC requested count and driver allocation

In the UVC path, stream configuration validation resets `bufferCount` to 4. Stream start and frame buffer export use the validated and applied stream configuration value. This value must be distinguished from the number of buffers actually allocated by the driver. The results of requesting buffer slots from the device are as follows.

- If the driver allocates fewer than requested, it fails with `-ENOMEM` (an error meaning that buffers or memory could not be allocated).
- It passes if the driver allocates more than requested.

If import succeeds, space is created for the requested number of entries that map buffer indices to memory.

### Comparison with the vendor-supported count range

Ask the supplier to confirm the supported minimum and maximum counts and the number actually allocated. If fewer are allocated than requested, a `-ENOMEM` failure occurs, so compare the requested count with the supplier's supported range.

## Usability conditions for completed image data and metadata

This section explains the criteria for deciding whether the image and additional information of a completed buffer may be used. Receiving a completion notification does not mean that both can be used.

### Valid fields and image handling by status

A Buffer has the image and also metadata, which is the completion information. `status` is the completion status, `sequence` is the frame sequence number, and `timestamp` is the capture time. `bytesused` is the number of bytes that the data occupies in a plane.

Check `status` first. In the table below, depending on the state in the first column, you can trust only the values in the second column. The third column is how to handle the image.

| `status` | Usable values | Video processing |
| --- | --- | --- |
| `FrameSuccess` | All fields | Can be used. |
| `FrameError` | `status`, `sequence`, `timestamp` | It is not treated as a normal image. |
| `FrameCancelled` | `status` | Not used. |
| `FrameStartup` | All fields | It is recommended not to consume it. |

### Request completion versus buffer success

A Buffer with a normal image has `status` equal to `FrameSuccess`. For any other status, follow the handling method in the table.

Confirm with the supplier and the application owner that Buffer success is not judged only from the notification that the request has completed.

### Timestamp validity, metadata lifetime and bytesused scope

`SensorTimestamp` is the capture time stored in the request metadata. UVC fills this item with the buffer's `timestamp` without checking `status`. So do not assume a value is valid just because it is present. Check the buffer's `status` first, then use the value.

Buffer metadata is valid from the time the Buffer completes. It is no longer valid once the Buffer is reused in a new request or deleted.

`bytesused` includes the padding bytes added to each line of the image (line padding). In compressed formats, this value can differ from frame to frame.

## Residual state and buffer reclamation after failures

This section explains what remains at each failure point, and who must reclaim the buffers and when. The remaining state differs from point to point, so responsibility is also assigned per point.

### Cache, queue record and notification duties by failure point

The cache records the link between the device's Buffer numbers (indexes) and memory, and whether each is in use. `memoryType_` is the memory type value that the device object remembers. The queue record is the list of buffers that have entered the device queue.

`VIDIOC_QBUF` asks the driver to queue a buffer, and `queueBuffer` registers one buffer through that call. `streamOff` stops the device stream. `requestCompleted` is the request completion notification, and `FrameCancelled` is the status of a canceled buffer.

| Failure point | State that remains in UVC | Responsibilities to check |
| --- | --- | --- |
| Import: a cache already exists | The existing cache and `memoryType_` remain as they are. | Whoever created the existing cache must release it. |
| Import: count request fails | There is no cache, and `memoryType_` is `DMABUF`. | Retry conditions must be defined. |
| Stream start failed | It releases the cache and does not revert `memoryType_`. | You need to check whether the release request failed. |
| Queuing failure (`-EINVAL` from the plane check, `VIDIOC_QBUF` error, and so on) | `queueBuffer` returns a negative value. The index taken from the cache is returned, and the cache is kept. The common processing code cancels the request. | The application must reclaim the Buffers after it receives `requestCompleted`. |
| Stream stop failed | The cache is released, but if buffers remain in the queue, the queue record remains. `FrameCancelled` completion notifications for the remaining buffers are not raised by `streamOff`. | You must define the conditions for reclaiming Buffers without depending on completion notifications, and recovery procedures such as whether to reopen the device. Do not assume that reopening the device will recover it. |

### Leftover state on import/start/queue/stop

The four branches are different failures. They are not steps that happen in order.

> Leftover state on import/start/queue/stop  
> UVC buffer lifecycle · Identify failure point  
> Error occurred  
> Import  
> Return without release call;  
> existing cache or DMABUF  
> remains  
> Import failed  
> Start  
> Release cache, keep mode  
> Stream start failed  
> Queue  
> Return index, keep cache  
> Queueing failed  
> Stop  
> Cache released, queue records  
> remain, no cancel notification  
> Stop fails with buffers remaining  
> v1 · UVC buffer lifecycle · Identify failure point  
> v1 → v2 · Import  
> v2 · UVC buffer lifecycle · Return without release call; existing cache or DMABUF remains  
> v1 → v3 · Start  
> v3 · UVC buffer lifecycle · Release cache, keep mode  
> v1 → v4 · Queue  
> v4 · UVC buffer lifecycle · Return index, keep cache  
> v1 → v5 · Stop  
> v5 · UVC buffer lifecycle · Cache released, queue records remain, no cancel notification

### Buffer and request completion notices after queuing failure

A queuing failure cannot be detected from the return value of `Camera::queueRequest`. If the handler returns an error while putting a request into the device, the common processing code shared by all handlers cancels the request and sends notifications in the following order.

1. It changes the Buffers that are not yet completed to the cancelled state, and sends `bufferCompleted`, the Buffer completion notification, for each Buffer.
2. It sets the request status to `RequestCancelled`.
3. It sends `requestCompleted` after all previously submitted requests have finished. This is because request completions are delivered in the order of submission.

Therefore, even if you receive the buffer completion notification first, keep the request and the Buffer until you receive `requestCompleted` for that request. If an earlier request is still outstanding, the notification is delayed accordingly.

### streamOff cancellation scope and stop-failure recovery limits

Cancellation on a queuing failure differs from cancellation by `streamOff`: if queuing fails, the common processing code cancels that request even if the stream is not stopped, while `streamOff` directly cancels the buffers already queued in the device queue on stop.

UVC does not check or record the result of `streamOff`. Therefore, even if `Camera::stop`, which stops the camera, returns 0, this is not enough to conclude that the device stopped normally.

In addition, `Camera::stop` checks that no requests remain before it returns. If requests remain, it may not be able to return normally.

Reopening the device is not a recovery method with a guaranteed effect. Therefore, the acceptance procedure does not assume that reopening alone achieves recovery.

## Real-device records required for acceptance

This section explains the records to obtain from the supplier in order to make the acceptance decision. Knowing how the code behaves must be kept distinct from confirming the result on an actual device.

Request the following values as records from a real device.

1. The `fd`, `offset`, and `length` of each plane, and the number of planes in the device Format
2. The `bufferCount` requested in the configuration, the adjusted count, and the number allocated by the driver
3. Return values and error logs for allocation, import, start, queue registration, and stop
4. `status`, `sequence`, `timestamp`, and `bytesused` of the completed Buffer

If a failure is recorded, identify where it occurred and apply the previously assigned responsibility for reclaiming resources. If queue registration fails, reclaim the buffer after receiving `requestCompleted`.

If a test result is marked skipped (SKIP), it is neither a pass nor a failure. Do not use a skipped test as verification evidence for any behavior.

## Fence meaning and responsibility by outcome

Responsibility for cleaning up the fence is determined by the registration result and the signal result.

### Ownership relations of buffers, fences, and fds

A buffer is memory that holds image data, and a fence is a signal that indicates an earlier use has finished. The file descriptor wrapped by a fence is a number that identifies an operating system resource. One party must be responsible for cleanup so the descriptor is neither left open nor closed twice.

### Requests and buffer registration

A request is a unit of work that holds the buffers and control values used for capture and is queued to the camera. libcamera processes the request.

The application attaches a buffer to a request through a registration call and can pass a fence with it.

The registration function reports the result through its return value. `0` means success, and a negative number means failure.

### Fence handling on successful registration and signal arrival

In the normal case, the registration returns `0`, and the library waits for the fence signal. When the signal arrives, the library closes the fence.

The wait has a time limit, and expiry after that limit passes is called a timeout. When processing of a request ends, the library calls a function that the application registered in advance, which is called the request completion callback.

Reclaiming means taking out the fence left on the Buffer, so that the caller takes over responsibility for it. `releaseFence()` does this. If the Buffer has no fence, it returns null, a value that points to nothing.

### Fence responsibility by registration and signal outcome

At registration, record the return value and Fence validity. After completion, record the reclamation result for each buffer.

| When to check | Observation | Application action |
| --- | --- | --- |
| Registration | Return value `0` and a valid Fence | Keep the buffer until Request completion. The buffer owns the Fence, so do not close it separately. |
| Registration | Negative return value | The caller retains a Fence passed in a named variable. Reuse it or close it. |
| Completion | The buffer’s Fence signalled | The library removed and closed the Fence. Do not close it again. |
| Cancellation on timeout | The buffer’s Fence did not signal | Reclaim the Fence from the buffer after Request completion. Wait for previous access to end before reusing the memory. |

If all Fences signal, `releaseFence()` returns null for every buffer after completion. One null result cannot establish success for all buffers.

### Fences left with the caller after failed registration or invalidity

`std::move()` is a C++ expression that permits a move, but it does not move anything by itself. If you pass a named fence variable, the caller still owns that fence after registration fails. Even if registration succeeds, an invalid fence is not moved, so check both the return value and the fence's validity.

Even if the return value is `0`, a fence that is null or invalid is not moved to the buffer.

## Ownership contract based on registration return values

This explains the condition under which a registration call transfers ownership of the fence, that is, the responsibility for cleaning up the fence.

The buffer takes ownership of the fence only when `Request::addBuffer()` succeeds and the fence is valid. If registration fails, the caller can reuse or clean up the retained fence.

### Contract conditions for fence passing and buffer pointers

We recommend including the following conditions in the app integration rules.

- The caller keeps the fence in a named variable and then passes it on.
- The caller checks the return value and also checks whether the variable is empty.
- The buffer pointer must not be null. The implementation does not check whether the buffer is null.

### Rejection conditions for -EINVAL and -EEXIST

`-EINVAL` is the case where the stream pointer is null. The implementation checks only whether the stream is null.

`-EEXIST` is a value meaning that registration was rejected because of something that already exists. It is returned when a previous fence remains on the Buffer, or when the same stream already has a Buffer.

### Destruction of unmoved temporary fences

A temporary fence is one created directly at the call site, without being stored in a named variable. If a temporary fence is not moved, it is destroyed when that call statement ends, and if its fd was valid, the fd is closed with it.

The caller cannot obtain that fence again.

### Fence fate by result and passing form

This diagram shows an example of passing a valid fence. Responsibility for the fence depends on the return value and on how the fence was passed. Even if `Request::addBuffer()` returns 0, ownership of the fence is not transferred to the buffer if the fence is null or invalid.

> Fence fate by result and passing form  
> Application · Request valid Fence registration  
> Buffer and fence ready  
> Registration succeeds  
> Fails, held by name  
> Fails, passed as  
> temporary  
> Buffer · Own fence  
> Returns 0, fence  
> valid  
> Application · Keep  
> fence  
> Negative return,  
> named variable  
> Temporary object ·  
> Destroyed, fd  
> closed  
> Negative return,  
> temporary fence  
> v1 · Application · Request valid Fence registration  
> v1 → v2 · Registration succeeds  
> v1 → v3 · Fails, held by name  
> v1 → v4 · Fails, passed as temporary  
> v2 · Buffer · Own fence  
> v3 · Application · Keep fence  
> v4 · Temporary object · Destroyed, fd closed

### Fence validity check limited to the fd number

"`Valid`" only means that the fd number is 0 or greater. This check does not verify whether the fd is actually open or whether it is of a type that can be used as a fence.

Therefore, the side that creates the fence must guarantee that it passes an fd that is open and usable as a fence.

## Scope of signal waiting and timeout

Explains the intervals where the `300ms` time limit applies and where it does not apply.

When a request is queued to the camera, the library waits for the Buffer's fence signal before submitting the request to the device. Submitting to the device means handing the request to the camera device so that it is used for capture.

A pipeline handler is the part of the library responsible for the processing that differs for each kind of device. The pipeline handler applies `300ms` to this wait.

In the normal case, all signals arrive within the time limit, and the request becomes eligible for submission to the device.

| Item | Behavior |
| --- | --- |
| Start point | It is when the request enters the queue and starts preparing to wait. |
| Scope of application | There is one timer per request, not one per fence. |
| Some signals arrive | The timer is not restarted. |
| Request without a fence | Preparation finishes immediately, without a timer. |

### Device submission or cancellation by signal

A single timer for one request limits the wait for all fences.

> Device submission or cancellation by signal  
> Library · Start fence wait  
> Request with fences  
> All signals arrive  
> Some signals missing  
> Library · Eligible for device  
> submission  
> All signals within 300 ms  
> Library · Cancel request  
> 300 ms expired  
> v1 · Library · Start fence wait  
> v1 → v2 · All signals arrive  
> v1 → v3 · Some signals missing  
> v2 · Library · Eligible for device submission  
> v3 · Library · Cancel request

### Limits of the 300ms fence wait bound

`300ms` is the upper bound of the fence wait. It does not limit the device's capture time or the time until the request completion callback.

Completion callbacks follow the order in which requests were queued. A callback can therefore arrive later than the expiry time.

The library determines whether a fence has signaled by whether a notification has occurred that the fence's fd is readable. There is no processing that separately queries the error state of the fence.

The side that produces the signal must take responsibility for making the signal arrive within the time limit.

## Observed outcomes of partial signaling and expiry

This explains the state in which the request and Buffer end up when only some of the signals have arrived.

Take as an example a request in which a fence is attached to each of buffers A and B of two streams. In this case, the signal for A arrives within `300ms` and the signal for B does not arrive.

In this case, the whole request completes with `RequestCancelled`, which indicates a cancelled status. Even though A received its signal, it has not yet been submitted to the device, so it is cancelled as well. The same applies if the request has additional Buffers without a fence.

In the table below, the left column is the item to observe, and the other two columns are the results for each Buffer.

| Observed item | Buffer A | Buffer B |
| --- | --- | --- |
| Fence | Closed at signal time | Remains in the buffer |
| Buffer result | Cancellation | Cancellation |
| `releaseFence()` after completion | Null | Remaining fence |

### Differing fence states of two buffers

The two Buffers are cancelled together, but their remaining fences differ.

Consider A and B belonging to the same request, each with a valid fence. If A's signal is processed as a notification and its fence is released, but the 300 ms readiness timer expires while B is still waiting, both buffers are cancelled together.

If only A signals before timeout, reclamation after Request completion returns null for A and a Fence for B. The two buffers belong to the same Request but have different outcomes.

> Differing fence states of two buffers  
> Library · Close fence A  
> Only A signaled  
> 300 ms expired  
> Library · Cancel both buffers  
> Expired without B signal  
> Check buffer A  
> Check buffer B  
> Application · Reclaiming A  
> returns null  
> After request completion  
> Application · Reclaim fence B  
> After request completion  
> v1 · Library · Close fence A  
> v1 → v2 · 300 ms expired  
> v2 · Library · Cancel both buffers  
> v2 → v3 · Check buffer A  
> v2 → v4 · Check buffer B  
> v3 · Application · Reclaiming A returns null  
> v4 · Application · Reclaim fence B

### Fence signals versus buffer and request completion

A fence signal is not Buffer completion. The signal satisfies one of the readiness conditions for submission to the device.

The library sends a buffer completion notification when it finishes processing one buffer. When this notification arrives first, the request may still be in `RequestPending`, the state in which it is still being processed.

Therefore, the rule is that the fence is retrieved after the request completion callback.

### Unsignaled fences retained after camera stop cancellation

Even when waiting requests are cancelled because the camera is stopped, fences that have not signaled remain on the Buffer. Therefore, the reclaim procedure must not be placed only in timeout handling; it must also be placed in cancellation handling.

## Conditions for fence release and buffer re-registration

Who owns the Fence? An unsignalled Fence stays on the buffer. After the Request completes, the app takes responsibility for it with `releaseFence()`.

### Order of fence release and re-registration

1. Checks the cancellation status in the request completion callback.
2. The buffer pointer is kept separately.
3. `releaseFence()` is called on each Buffer. If the result is not null, responsibility for that fence passes to the caller.
4. Checks whether the earlier work has finished, or decides whether to pass the same fence again to the next registration.
5. Add the Buffer to a request whose corresponding stream is empty, and check the return value. In the normal case, `0` is returned.

### Ownership transfer of the remaining fence

> Ownership transfer of the remaining fence  
> UML / Activity  
> Application · Confirm cancel completion  
> Request completion callback  
> \[After completion\]  
> Application · Retrieve via releaseFence  
> Fence remains  
> \[Ownership acquired\]  
> Application · Decide handling  
> Review prior work state  
> \[Wait method settled\]  
> Application · Re-add to empty request  
> Decide buffer reuse  
> v1 · Application · Confirm cancel completion  
> v1 → v2 · After completion  
> v2 · Application · Retrieve via releaseFence  
> v2 → v3 · Ownership acquired  
> v3 · Application · Decide handling  
> v3 → v4 · Wait method settled  
> v4 · Application · Re-add to empty request

### Release, closing, and safety confirmation

| Behavior | Meaning |
| --- | --- |
| Reclaiming | Responsibility moves from the Buffer to the caller. The fd remains open. |
| Close | This cleans up the caller's fd. It is not an operation that sends a signal. |
| Safety check | Determines whether the earlier work has finished using the Buffer. |

**Clear the Request before adding the buffer again.** Use the default `reuse()` or create a fresh request. Avoid `ReuseBuffers` here because it bypasses Fence checks.

If prior access has ended, add the buffer without a Fence. Otherwise pass the reclaimed valid Fence with the buffer to `addBuffer()`. If this fails, a Fence passed from a named variable remains with the caller. Reuse it or close it.

Retrieving or closing the Fence does not end the previous operation. Successful registration does not give the app immediate write access. Before writing to the memory, check that the previous operation has finished and the app has the buffer back. · [Fence ownership by outcome](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html#dev-ownership-results)

### Re-registration conditions rejected with -EEXIST

If re-registering a buffer fails with `-EEXIST`, check whether a previous fence remains on the buffer. Even after reclaiming the fence, the same error is returned if the request already has a buffer registered for the same stream.

### Reuse conditions for requests with fences

`reuse()` is a function that resets a request so that it can be used again without creating a new one. A request that uses fences either uses the default `reuse()`, which empties the Buffers, or is newly created.

`ReuseBuffers` is an option value that lets a request be used again while keeping the previously added Buffer. This approach does not go through the fence check, so the contract is that it is not used.

## GStreamer Sample Retention, Copy Choice, and Memory Reclamation Tests

The memory in this section is not a buffer imported from outside but a buffer allocated directly by libcamerasrc. First decide whether the product processes a sample briefly or retains it to read again later. Retaining the original for a long time reduces the frames available for reuse and can prevent new requests from being submitted.

For data to be retained for a long time, consider copying the pixels into separate memory owned by the app and then releasing the original sample. Creating only a new GstBuffer object while sharing the memory is not an independent copy. Check that the copy API in use creates separate memory.

Set the retention limit on the target device based on the number of buffers actually allocated to the stream and the processing delay. During streaming, the return of the last plane normally means only that the frame can be reused, not that its memory has been reclaimed. To measure reclamation, confirm that the NULL transition has completed and that the pool and source element have released their allocator references. Also confirm that all outstanding holders, including samples, buffers, and memory objects, have released their references, then compare usage with the baseline across repeated cycles. Choose an observation method whose validity has been confirmed on the target device, such as fd or dma-buf usage. The items below have not yet been verified on a device.

| Choice or test | What to observe | Pass criterion |
| --- | --- | --- |
| Retention limit | Record frame arrival while increasing the number of retained samples. | The required frame rate and latency must be met at the product limit. |
| Independent copy | Read the pixels of the copy after releasing the original. | The pixels must match the reference values and the original frame must be used again. |
| Last reference | Release the references one at a time after the NULL transition. | The remaining holders must be explainable and there must be no error during release. |
| Reclaiming | Confirm completion of the NULL transition, release of the pool and source allocator references, and release by all outstanding holders, including samples, buffers, and memory objects, then repeatedly compare usage at the pre-start baseline, during retention, and after release. | Usage measured after confirming these release conditions must be within the set baseline range and must not grow across repeated cycles. |

[GStreamer sample lifetime](https://ttolsun.github.io/libcamera-sdd/en/gstreamer-memory-lifetime-developers.html)
