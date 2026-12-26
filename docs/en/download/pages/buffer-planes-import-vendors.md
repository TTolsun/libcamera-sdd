# Buffer responsibilities and acceptance checks for missing first frames

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A frame buffer is the memory that holds the data for one image captured by the camera. When applying this buffer to a UVC camera, which follows the communication standard for video devices such as USB webcams, you can determine the acceptance conditions, the responsibility for reclaiming buffers after a failure, and the actual values to request from the supplier.

<details open>
<summary>Terms in this document: Buffer, USB, UVC, Format, and 5 more</summary>

- **Buffer**: Memory that holds the data of one captured image. The app and the camera take turns using it.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **inode**: a number that identifies a file object. It is used to compare whether different fds point to the same object.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **SKIP**: A test result marked as skipped (SKIP) is neither a success nor a failure. A skipped test is not used as verification evidence for any behavior.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

**What is needed to wait for the first frame after UVC camera configuration succeeds?**

[From Camera Discovery to Capture Start · Start capture](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [Buffers and stream start needed for queuing](#d1-fig-vendor-first-frame)

## Prerequisites and buffer responsibility for first-frame waiting

This section explains the conditions under which you can wait for the first frame after configuration succeeds, and who is responsible for the Buffers. A frame is a single captured video image.

### Stream configuration versus buffer memory

The application is the program that uses the camera. A stream is one output through which the camera sends out video. The application first sets the stream's resolution and pixel Format (the way pixels are represented as data).

Successful configuration means that the Format, size, and Buffer count have been decided. It does not mean that the memory to hold the image has been passed to the device. So the first frame may not arrive even if configuration succeeds.

`StreamConfiguration` holds the stream's settings. It includes `bufferCount`, the number of Buffers. It also has `stride`, the spacing in bytes that one line of video occupies in memory. `frameSize`, which gives the frame size, is there too.

A separate Buffer object called `FrameBuffer` holds the actual memory location. Video data is stored in one or more memory regions, and these regions are called planes. Each plane has `fd`, `offset`, and `length`. `fd` is a number that refers to the memory, `offset` is the start position within that memory, and `length` is the length of the region.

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

Planes are judged contiguous only if the first plane's `offset` is 0 and each later plane's `offset` equals the sum of the `length` values of all preceding planes. Each plane's `fd` must also be the same as the first plane's `fd`, or, if they differ, the two `fd` values must have the same inode. An inode is a number that identifies the object that `fd` refers to, so even if the `fd` values differ, they count as the same memory when the inode is the same. The adjacent layout is judged contiguous because the first `offset` is 0, the second `offset` equals the first `length`, and both planes refer to the same memory. The layout with a gap is judged non-contiguous because 4096 bytes are left empty. The result of this check is stored in the buffer. Non-contiguity alone does not make buffer creation fail.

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

During import, a cache is created that records the link between buffer numbers and memory. The size of this cache is the requested count, not the number the driver allocated.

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

## <a id="d1-vendor-failure-recovery"></a>Residual state and buffer reclamation after failures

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

A completed Buffer with a normal image has `status` equal to `FrameSuccess`. If queuing fails, the Buffer must be reclaimed after `requestCompleted` is received. If there is a failure record, identify the failure point and apply the reclaim responsibility for that point.

If a test result is marked skipped (SKIP), it is neither a pass nor a failure. Do not use a skipped test as verification evidence for any behavior.

## Agreements and success criteria for adoption

| What to check | In this chapter |
| --- | --- |
| Problem to solve | If you check the state left at each failure point separately, you can decide who must release the cache and reclaim the Buffers, and when. |
| Applicability conditions | This covers the UVC path. You must first agree on the buffer provider, who deletes the buffers, and who reclaims external buffers. |
| Where to start | Ask the supplier to first confirm the per-plane `fd`, `offset`, and `length` of `FrameBuffer`, the number of planes in the device format, and whether a nonzero `offset` is supported. |
| Success criteria | It is enough to observe that, on the normal path, `status` of the completed Buffer is `FrameSuccess`, and that, on a queuing failure, the Buffer is reclaimed after `requestCompleted` is received. |
| Next checks | Ask the supplier to make return values and error logs distinguish which step failed: allocation, import, start, queueing, or stop. |

[Start with the relevant section](#d1-vendor-failure-recovery)
