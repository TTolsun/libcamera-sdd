# External Buffers and Fences

Review copy

English translation · human review pending. Review states below refer to the Korean source.

To hand a Buffer that the display device is still reading back to the camera, you must first wait for the signal that it has finished. If time expires when only one of the two Buffers' signals has arrived, the Request is cancelled, but the Fence remaining on each Buffer differs.

<details open>
<summary>Terms in this document: Fence, Request, FrameBufferAllocator, fd, and 15 more</summary>

- **Fence**: An object that wraps, as an fd, the ready signal announcing that earlier work has finished.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **FrameBufferAllocator**: An optional allocator that creates buffers through the camera when it is difficult for the application to obtain buffers elsewhere.
- **fd**: An fd is a number a program uses to refer to an open file or device.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **bufferCount**: A configuration value giving the number of buffers to use for one stream.
- **Stride**: The number of bytes in memory from the start of one image line to the start of the next.
- **FrameBuffer**: A FrameBuffer is an Object that holds the Memory layout of the Planes for a Frame together with completion Metadata. Check the storage layout and capture result separately: they describe different things.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **inode**: a number that identifies a file object. It is used to compare whether different fds point to the same object.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **SKIP**: A test result marked as skipped (SKIP) is neither a success nor a failure. A skipped test is not used as verification evidence for any behavior.
- **File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.
- **std::move**: A cast that turns an object into one that can be moved from. It does not perform the move by itself.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **EEXIST**: The error code used when an operation is rejected because of an item that already exists.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

An Application can provide externally allocated Buffers or use FrameBufferAllocator, and you should confirm with the supplier that each Plane's fd, offset and length match the device Format. Responsibility for a Fence moves to the Buffer only when Request::addBuffer() returns 0 and the Fence is valid, so pass it in a named Variable and check both the return value and the state of the Variable. The 300ms limit applies only to waiting for the Fence signal and does not limit the time until capture or completion notification. In case of expiry, after the Request completes, check releaseFence() on every Buffer, handle any remaining Fence, and reuse the Buffer only after confirming that the earlier use has finished.

[From Camera Discovery to Capture Start · Start capture](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [Buffers and stream start needed for queuing](#d1-fig-vendor-first-frame)

[Buffer allocation and registration](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) · [Fence waiting and reclamation](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html)

## Prerequisites and buffer responsibility for first-frame waiting

This section explains the conditions under which you can wait for the first frame after configuration succeeds, and who is responsible for the Buffers. A frame is a single captured video image.

### Stream configuration versus buffer memory

The application is the program that uses the camera. A stream is one output through which the camera sends out video. The application first sets the stream's resolution and pixel Format (the way pixels are represented as data).

Successful configuration means that the Format, size, and Buffer count have been decided. It does not mean that the memory to hold the image has been passed to the device. So the first frame may not arrive even if configuration succeeds.

StreamConfiguration holds bufferCount, the number of buffers; stride, the byte distance between rows; and frameSize, the size of a frame. A separate FrameBuffer points to the actual memory. Each plane that holds part of the image data has an fd identifying its memory, an offset specifying its start, and a length specifying its size.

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
> The first frame can be awaited only if buffer allocation and stream start  
> are both complete and queueing then succeeds.  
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

A request is a unit of work that holds the Buffers and control values to use for capture. The application submits a request with `Camera::queueRequest`. Even if this function returns 0, it does not mean that queueing to the device succeeded. This is because the function passes the request to the handler side for processing and returns immediately.

Ask the supplier for the return values and error logs of allocation, import, start, and queueing. Each step must succeed before you can wait for the first frame. If there is a record of a failure, identify at which step it failed.

### Owners of buffer supply, deletion and reclamation

First settle the following three things with the supplier.

1. Decide who supplies the buffers. The application can provide buffers from an external device or an external allocator. When it has no way to obtain buffers, it can choose `FrameBufferAllocator`.
2. It determines who deletes the buffers. The application owns the buffers that the allocator created. A Buffer that has been queued and has not yet completed must not be deleted. The allocator's release function `free` does not check whether a Buffer is in use, so the application must enforce this itself.
3. Decide who reclaims external Buffers. This must be stated in the supplier-side contract.

## Plane layouts acceptable to the device

This section explains how to determine whether the device can accept the plane layout of a Buffer.

### Contiguity by first offset, lengths and shared memory

Multiple planes can use the same `fd` and separate their positions with `offset`. The planes of `FrameBuffer` correspond to the color components of the pixel Format. The number of V4L2 planes that the device Format requires can differ from this. V4L2 is the interface through which programs on Linux work with video devices.

The table below is a simplified example of 640×480 video with a brightness component plane (0) and a color difference component plane (1). `offset` is the start position, `length` is the length, and the end position is the sum of the two. The unit is bytes.

| Layout | Plane | `fd` | `offset` | `length` | End position |
| --- | --- | --- | --- | --- | --- |
| Adjacent layout | 0 | 10 | 0 | 307200 | 307200 |
| Adjacent layout | 1 | 10 | 307200 | 153600 | 460800 |
| Layout with gaps | 0 | 10 | 0 | 307200 | 307200 |
| Layout with gaps | 1 | 10 | 311296 | 153600 | 464896 |

For a buffer to be considered contiguous, the first offset must be 0, and each subsequent offset must equal the sum of the preceding lengths. All fd values must be the same or have the same inode identifying the same memory object. A layout with adjacent planes meets these conditions, but a layout with a 4096-byte gap is non-contiguous. The result is stored in the buffer, and creation does not fail solely because the buffer is non-contiguous.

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
> Connectors show memory position order within the same fd 10, not processing  
> or time order. Plane 1 ends at 464896. These values are illustrative  
> examples, not measurements from a real device.  
> v1 · Plane 0 · offset 0  
> v1 → v2 · Adjacent in memory  
> v2 · Gap · offset 307200  
> v2 → v3 · Adjacent in memory  
> v3 · Plane 1 · offset 311296

### V4L2 plane-count checks and offset forwarding limits

The next result depends on the number of V4L2 planes in the device format.

- If the device Format has one plane, a two-plane Buffer with a gap is rejected by the queue check with `-EINVAL` (an error that reports an invalid value or request).
- If the device Format has two planes, the counts are equal, so the contiguity check is not performed. However, the queuing code passes only `fd` to the device and does not pass `offset`.

Therefore, passing the check alone must not be taken to mean that the driver (the software that operates the device) interprets the position of the second plane correctly.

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

The UVC path uses the `bufferCount` of the stream configuration as it is. The results of requesting buffer slots from the device are as follows.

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

`VIDIOC_QBUF` is a call that asks the driver to queue a buffer. `queueBuffer` is a function that registers one buffer with this call. `streamOff` is a function that stops the device's stream. The request completion notification is `requestCompleted`, and `FrameCancelled` is the status of a canceled buffer.

The table below shows, in order, the failure point, the state left in UVC at that time, and the responsibility to check.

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
> The four branches are distinct failures, not sequential steps.  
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

Cancellation on a queuing failure differs from cancellation by `streamOff`. If queuing fails, the common processing code cancels that request even if the stream is not stopped. On stop, `streamOff` directly cancels the buffers already queued in the device queue.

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

If a failure is recorded, identify where it occurred and apply the previously assigned responsibility for reclaiming resources. If queue registration fails, reclaim the buffer after receiving requestCompleted.

If a test result is marked skipped (SKIP), it is neither a pass nor a failure. Do not use a skipped test as verification evidence for any behavior.

## Fence meaning and responsibility by outcome

Responsibility for cleaning up the fence is determined by the registration result and the signal result.

### Ownership relations of buffers, fences, and fds

A buffer is memory that holds image data, and a fence is a signal that indicates an earlier use has finished. The file descriptor wrapped by a fence is a number that identifies an operating system resource. One party must be responsible for cleanup so the descriptor is neither left open nor closed twice.

### Requests and buffer registration

A request is a unit of work that holds the Buffers and control values to use for capture and is queued to the camera. libcamera, the library that handles cameras, processes this request.

Registration is the call with which the application attaches a buffer to a request. A fence can be passed along at this time, and the side that calls the registration function is called the caller.

The registration function reports the result through its return value. `0` means success, and a negative number means failure.

### Fence handling on successful registration and signal arrival

In the normal case, the registration returns `0`, and the library waits for the fence signal. When the signal arrives, the library closes the fence.

The wait has a time limit, and expiry after that limit passes is called a timeout. When processing of a request ends, the library calls a function that the application registered in advance, which is called the request completion callback.

Reclaiming means taking out the fence left on the Buffer, so that the caller takes over responsibility for it. `releaseFence()` does this. If the Buffer has no fence, it returns null, a value that points to nothing.

### Fence responsibility by registration and signal outcome

Each row in the table below is one outcome. The second column is who holds the fence at that point, and the third column is what the application has to do.

| Result | Holder of the fence | Application's responsibility |
| --- | --- | --- |
| Successful registration: return value `0`, valid fence | Buffer | The passed fence is not closed separately, and the Buffer is kept until the request completes. |
| Failed registration: negative return value | The caller, if it was kept in a named variable | Reuses or closes the fence. |
| Signal arrives | The library takes it from the buffer and closes it | It does not reclaim or close that fence. |
| Timeout | An unsignaled fence remains in the buffer | Reclaims it after request completion and decides how to handle it. |

When testing the situation in which all signals arrive, the expected result is that the request completes and `releaseFence()` returns null.

However, the fact that one Buffer returned null must not by itself lead to the judgment that all signals have arrived. Even when only some signals arrive and the request is cancelled, a Buffer that received its signal returns null.

### Fences left with the caller after failed registration or invalidity

std::move() is a C++ expression that permits a move, but it does not move anything by itself. If you pass a named fence variable, the caller still owns that fence after registration fails. Even if registration succeeds, an invalid fence is not moved, so check both the return value and the fence's validity.

Even if the return value is `0`, a fence that is null or invalid is not moved to the buffer.

## Ownership contract based on registration return values

This explains the condition under which a registration call transfers ownership of the fence, that is, the responsibility for cleaning up the fence.

The buffer takes ownership of the fence only when Request::addBuffer() succeeds and the fence is valid. If registration fails, the caller can reuse or clean up the retained fence.

### Contract conditions for fence passing and buffer pointers

It is recommended that the rules for integrating an application include the following conditions. Below, a stream means one output through which the camera delivers video, and a pointer means a value that points to an object.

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

Who is responsible for the fence depends on the return value and on how the fence was passed.

> Fence fate by result and passing form  
> Application · Request fence registration  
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
> Fence responsibility depends on the return value and how the fence is  
> passed.  
> v1 · Application · Request fence registration  
> v1 → v2 · Registration succeeds  
> v1 → v3 · Fails, held by name  
> v1 → v4 · Fails, passed as temporary  
> v2 · Buffer · Own fence  
> v3 · Application · Keep fence  
> v4 · Temporary object · Destroyed, fd closed

### Fence validity check limited to the fd number

Here, "valid" only means that the fd number is 0 or greater. This check does not verify whether the fd is actually open or whether it is of a type that can be used as a fence.

Therefore, the side that creates the fence must guarantee that it passes an fd that is open and usable as a fence.

## Scope of signal waiting and timeout

Explains the intervals where the `300ms` time limit applies and where it does not apply.

When a request is queued to the camera, the library waits for the Buffer's fence signal before submitting the request to the device. Submitting to the device means handing the request to the camera device so that it is used for capture.

A pipeline handler is the part of the library responsible for the processing that differs for each kind of device. The pipeline handler applies `300ms` to this wait.

In the normal case, all signals arrive within the time limit, and the request becomes eligible for submission to the device.

The table below shows how the timer behaves for each item in the left column. A queue is a list where requests wait for their turn to be processed.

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
> One timer per request limits the wait for all fences.  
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

Consider A and B belonging to the same request, each with a valid fence. If A's signal is processed as a notification and its fence is released, but the 300 ms readiness timer expires while B is still waiting, both buffers are cancelled together. After the request completes, reclaiming A returns null, while B's fence can be reclaimed. The diagram below also assumes these conditions.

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
> Both buffers are cancelled together, but their remaining fences differ.  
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

This explains the conditions for reusing a cancelled request's Buffer in the next capture.

The library does not close an unsignaled fence and leaves it in the buffer. The application decides how to handle the remaining fence.

### Order of fence release and re-registration

1. Checks the cancellation status in the request completion callback.
2. The buffer pointer is kept separately.
3. `releaseFence()` is called on each Buffer. If the result is not null, responsibility for that fence passes to the caller.
4. Checks whether the earlier work has finished, or decides whether to pass the same fence again to the next registration.
5. Add the Buffer to a request whose corresponding stream is empty, and check the return value. In the normal case, `0` is returned.

### Ownership transfer of the remaining fence

Reclaiming is a transfer of responsibility. Confirming that the memory is safe to use is a separate step.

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
> Retrieval transfers responsibility; verifying memory-use safety is a  
> separate step.  
> v1 · Application · Confirm cancel completion  
> v1 → v2 · After completion  
> v2 · Application · Retrieve via releaseFence  
> v2 → v3 · Ownership acquired  
> v3 · Application · Decide handling  
> v3 → v4 · Wait method settled  
> v4 · Application · Re-add to empty request

### Release, closing, and safety confirmation

The three operations are different from one another. The table below shows the scope of what each operation means.

| Behavior | Meaning |
| --- | --- |
| Reclaiming | Responsibility moves from the Buffer to the caller. The fd remains open. |
| Close | This cleans up the caller's fd. It is not an operation that sends a signal. |
| Safety check | Determines whether the earlier work has finished using the Buffer. |

Reclaiming or closing the fence does not make the memory safe to use. If the signal has not arrived, earlier work may still be using the Buffer.

### Re-registration conditions rejected with -EEXIST

If registration is rejected with -EEXIST, check whether a previous fence remains on the buffer. Even after reclaiming it, the same error is returned if the request already has a buffer registered for the same stream.

### Reuse conditions for requests with fences

`reuse()` is a function that resets a request so that it can be used again without creating a new one. A request that uses fences either uses the default `reuse()`, which empties the Buffers, or is newly created.

`ReuseBuffers` is an option value that lets a request be used again while keeping the previously added Buffer. This approach does not go through the fence check, so the contract is that it is not used.
