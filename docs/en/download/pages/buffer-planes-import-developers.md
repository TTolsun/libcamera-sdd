# Buffer allocation and registration

Review copy

English translation · human review pending. Review states below refer to the Korean source.

While one video frame is being received from a UVC camera, the same Memory goes through export, import and registration in the device queue in turn. The fact that a Buffer has been created does not mean that the device is ready to fill it.

<details open>
<summary>Terms in this document: UVC, FrameBufferAllocator, FrameBuffer, Request, and 19 more</summary>

- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **FrameBufferAllocator**: An optional allocator that creates buffers through the camera when it is difficult for the application to obtain buffers elsewhere.
- **FrameBuffer**: A FrameBuffer is an Object that holds the Memory layout of the Planes for a Frame together with completion Metadata. Check the storage layout and capture result separately: they describe different things.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **Fence**: An object that wraps, as an fd, the ready signal announcing that earlier work has finished.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **DMA-BUF**: a Linux buffer object that shares the same memory between a device and a process through a file descriptor.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.
- **inode**: a number that identifies a file object. It is used to compare whether different fds point to the same object.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **bufferCount**: A configuration value giving the number of buffers to use for one stream.
- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

FrameBufferAllocator::allocate() prepares a FrameBuffer to hold one video frame. With UVC, Memory created by the device is exported as DMA-BUF so that it can be shared. When capture starts, PipelineHandlerUVC prepares for import with importBuffers(), and queueRequestDevice() calls queueBuffer() to register the Buffer in the device queue. The Cache of the video device Object records which DMA-BUF is associated with and in use for each Index, the device's Buffer number. A completed Buffer is taken out with dequeueBuffer() and completes the Request by way of imageBufferReady(). When stopping, releaseBuffers() is called after streamOff().

[UVC single-frame request and completion · Pipeline Handler](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-frame) · [State transitions through stop results and UVC release](#d1-fig-dev-streamoff-state)

[External Buffers and Fences](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-vendors.html)

## Buffer movement for one UVC frame

UVC is a standard that defines how video devices, such as webcams, communicate with a computer over USB. libcamera is an open-source library for handling cameras on Linux and other systems. A program receives one image, that is, one frame, through libcamera.

FrameBuffer holds the memory layout and capture result for one frame, and FrameBufferAllocator can optionally create buffers. A stream is one image output, and a request is a unit of work containing the buffer and controls to use for that output.

A pipeline handler is an object that takes care of the processing that differs by device type, and `PipelineHandlerUVC` takes care of UVC cameras. This object exchanges Buffers through a video device object. The video device object handles one V4L2 video device. V4L2 is the Kernel interface in Linux through which programs control video devices.

Buffer handling involves two kinds of preparation. Exporting means taking a Buffer created by the device out as a dmabuf that can also be used elsewhere. A dmabuf is a Linux buffer object that lets a device and a Process use the same memory together. Importing means preparing the device to receive and use an existing dmabuf.

The video device object remembers two values. `memoryType_` is the memory type of the buffers. `MMAP` uses buffers allocated by the driver, and `DMABUF` receives and uses dmabufs. `cache_` is a buffer cache that records, for each buffer number (index) of the device, which dmabuf is attached and whether it is in use.

### From buffer export to release after stop

In the UVC example that uses an allocator, one frame is processed in the following order.

1. The allocator's `allocate` function exports the Buffers. The call goes through `exportFrameBuffers` and reaches `exportBuffers`. After exporting, it empties the device's Buffer management.
2. The `start` function of the UVC handler imports Buffers with `importBuffers`. On success, the memory type becomes `DMABUF` and an empty cache is created.
3. If there are start controls, it applies them. It then turns on video transfer (streaming) with `streamOn`.
4. The `queueRequestDevice` function of the handler finds the Buffer in the request and applies the control values. It then registers the Buffer in the device's waiting line (queue) with `queueBuffer`.
5. When the device finishes processing, `dequeueBuffer` dequeues the completed buffer. `bufferReady`, the notification that the buffer is ready, is emitted. `imageBufferReady` receives this notification and completes the request.
6. When stopping, `stopDevice` turns off streaming with `streamOff`. It then releases the device's buffer management with `releaseBuffers`.

### Serial allocator, handler, video calls

This shows only the normal path of one frame, laid out serially.

> Serial allocator, handler, video calls  
> UML / Activity  
> Allocator · Export buffers  
> Configuration complete  
> \[Buffers obtained\]  
> UVC handler · Import buffers  
> Camera start  
> \[Success\]  
> Video device · Stream on  
> Import succeeded  
> \[Success\]  
> Video device · Queue buffer  
> Request arrives  
> \[Device completion\]  
> UVC handler · Complete buffer and request  
> Completed buffer received  
> \[Later stop\]  
> UVC handler · Stop and release  
> Camera stop called  
> Shows only the normal path of one frame, serialized.  
> v1 · Allocator · Export buffers  
> v1 → v2 · Buffers obtained  
> v2 · UVC handler · Import buffers  
> v2 → v3 · Success  
> v3 · Video device · Stream on  
> v3 → v4 · Success  
> v4 · Video device · Queue buffer  
> v4 → v5 · Device completion  
> v5 · UVC handler · Complete buffer and request  
> v5 → v6 · Later stop  
> v6 · UVC handler · Stop and release

### Request cancellation after queueing failure

The program submits a request with `Camera::queueRequest`. This function hands over the request asynchronously and then returns 0 without waiting for the actual processing. Therefore, a failure in step 4 cannot be detected from this return value.

If step 4 has no Buffer matching the request, `-ENOENT` is returned. `ENOENT` is the error code meaning that a required entry does not exist.

When `queueRequestDevice` returns an error, the common handling function `PipelineHandler::doQueueRequest` calls `cancelRequest`. The results are as follows.

- Buffers that have not yet finished move to the cancelled state, and a completion notification `bufferCompleted` is emitted for each Buffer.
- The request state changes from pending, `RequestPending`, to cancelled, `RequestCancelled`.
- The request completion notification `requestCompleted` is delivered in the order in which the requests were submitted. If an earlier request is still pending, `completeRequest` delays delivery.

This cancellation path is separate from the path in step 6, where `streamOff` directly cancels the Buffers in the device queue.

## Separation of stream configuration and buffer allocation

The stream configuration struct holds desired values such as Format, size, and Buffer count. Each Buffer holds its own memory ranges. The allocator keeps a Buffer list for each stream.

`allocate` creates a new list, and `free` deletes the list. If a list for the same stream already exists, `allocate` returns `-EBUSY` and keeps the existing list. Therefore, to use the same allocator after reconfiguring with a different format or size, you must first `free` the previous list.

The export function `exportBuffers` requests buffers of the `MMAP` type from the driver and creates `FrameBuffer` objects. It then requests zero buffers to clear the device's Buffer management. The exported buffers remain. Whether it succeeds or fails, this function does not create a cache and does not change `memoryType_`.

### Device buffer bookkeeping cleared after export

The exported buffers remain, but the device's readiness to use its queue does not.

> Device buffer bookkeeping cleared after export  
> UML / Activity  
> Video device · Request MMAP buffers  
> No existing cache  
> \[Buffers obtained\]  
> Video device · Create FrameBuffer  
> Requested count obtained  
> \[Creation succeeded\]  
> Video device · Clear device buffer  
> management  
> All buffers created successfully  
> Exported buffers remain, but device queue readiness does not.  
> v1 · Video device · Request MMAP buffers  
> v1 → v2 · Buffers obtained  
> v2 · Video device · Create FrameBuffer  
> v2 → v3 · Creation succeeded  
> v3 · Video device · Clear device buffer management

### Allocation and release checks and creation failures

- If export returns a negative value, the allocator erases the newly created list entry.
- For a stream that the allocator does not know, `free` returns `-EINVAL`, which means an invalid request.
- `free` does not check whether a buffer is in use.

The documentation requires allocation after the camera is configured and while it is stopped. However, the body of `allocate` has no code that directly checks the state. The comment on `free` lists `-EACCES`, which means a disallowed state, but there is no such check.

`createBuffers`, which creates buffers inside the device object, returns `-EINVAL` if a cache already exists. This differs from the `-EBUSY` stated in the comment, so you should go by the implementation. For failures after that point, the return value depends on when they occur.

- If the `REQBUFS` call that requests a number of buffers from the driver fails, that error is returned.
- If the number obtained is insufficient, it returns `-ENOMEM`. `ENOMEM` is an error code meaning that memory or Buffers could not be obtained.
- If creating the Buffers fails after they were successfully obtained, it requests 0, empties the entire output list, and then returns `-EINVAL`.

The return value of the zero-count request sent after a successful export is not checked.

## Plane offsets and contiguity detection

A plane is one memory region that holds part of the data of one image. Each plane is described by three values.

- `fd` is a file descriptor, a number that refers to a dmabuf.
- `offset` is the position of the plane in bytes from the start of that memory.
- `length` is the length of the plane in bytes.

The constructor that runs when a `FrameBuffer` is created examines the planes one by one and determines whether the memory is contiguous. Both of the following conditions are required for it to be determined contiguous.

1. Each `offset` must start at 0 and equal the cumulative sum of the preceding `length` values.
2. Every `fd` must be equal to the `fd` of the first plane or point to the same inode.

An inode is a number that identifies a file object. Even a `fd` with a different number can point to the same dmabuf, so the comparison uses the inode.

The result of the determination is stored in `isContiguous_`. Therefore, if `offset` is not 0, it is non-contiguous even if there is only one plane.

The default value of `offset` is `kInvalidOffset`, which means it has not been initialized. For each plane it examines, the constructor uses `ASSERT` to check that the value is not this one. `ASSERT` is an assertion that confirms a condition is true. `length` has no default initial value, so you must fill it in.

### Plane contiguity: offset and memory checks

This loop does not check any planes after the first mismatch.

> Plane contiguity: offset and memory checks  
> FrameBuffer · A / Assert offset is not invalid  
> Plane loop  
> Valid offset  
> B / Compare offset with running sum (starts at 0)  
> Valid offset  
> Matches running sum  
> Go to C  
> Differs from running sum  
> Go to E  
> C / Compare fd with first fd  
> Matches running sum  
> Different fd  
> Go to D  
> Same fd  
> Go to F  
> D / Compare inode with first fd  
> Different fd  
> Different inode  
> Go to E  
> Same inode  
> Go to F  
> E / Mark non-contiguous and stop loop  
> Differs from running sum / Different inode  
> F / Add length, move to next plane  
> Same fd / Same inode  
> The loop stops at the first mismatch.  
> v1 · FrameBuffer · Assert offset is not invalid  
> v1 → v2 · Valid offset  
> v2 · FrameBuffer · Compare offset with running sum (starts at 0)  
> v2 → v3 · Matches running sum  
> v2 → v5 · Differs from running sum  
> v3 · FrameBuffer · Compare fd with first fd  
> v3 → v4 · Different fd  
> v3 → v6 · Same fd  
> v4 · FrameBuffer · Compare inode with first fd  
> v4 → v5 · Different inode  
> v4 → v6 · Same inode  
> v5 · FrameBuffer · Mark non-contiguous and stop loop  
> v6 · FrameBuffer · Add length, move to next plane

### Early exit and validation gaps in plane checks

- The check stops at the first non-contiguous plane. An invalid `offset` in a later plane is not checked here.
- The documentation states that planes must not overlap, but the constructor has no code that checks for overlap or out-of-range values.
- The function that reads the inode returns 0 if `fd` is invalid.
- If the `fstat` call that reads the inode fails, a log is written at Fatal, the most severe level.

## Two device open methods and initial state

The video device object must open the device before it handles buffers. Right after the object is created, the buffer type `bufferType_` is in the `CAPTURE_MPLANE` family, that is, video capture using multiple planes. At this point, `memoryType_` is `MMAP`, and the operating state `state_` is `Stopped`, which means stopped.

When the device is opened, `bufferType_` is set again to match the device capabilities or the argument passed in the call. The open function `open` has two forms. One opens the device without an argument, and the other takes an already open file descriptor.

| Item | `open` with no arguments | `open` that takes a descriptor |
| --- | --- | --- |
| File descriptor | Open the device node in non-blocking mode. | Duplicates what it receives. |
| Kernel API version | Rejects versions below 5.0.0. | This check is absent. |
| Streaming support | If it is absent, reject. | If it is absent, reject. |
| Buffer type | Depending on the device capabilities, it sets video or metadata input or output. | Only the specified video capture or video output is accepted. |

A device node is an access point that the operating system provides so that a device can be opened. Non-blocking is a mode that does not wait when there is nothing to process right away. Metadata is information that accompanies the video.

Both methods create a notifier object that reports buffer completion and leave it disabled. Then `initFormats` initializes the device's Format list. The notification is turned on when the first Buffer is queued.

### From file descriptor setup to format initialization

The differences between the two ways of opening are summarized in the table in the body text.

> From file descriptor setup to format initialization  
> UML / Activity  
> video device · Prepare file descriptor  
> open call  
> \[Success\]  
> video device · Check device capabilities  
> Descriptor ready  
> \[Pass\]  
> video device · Create disabled notifier  
> Capability and type checks pass  
> \[Next\]  
> video device · Initialize format list  
> After notifier creation  
> The table in the text summarizes the differences between the two open  
> methods.  
> v1 · video device · Prepare file descriptor  
> v1 → v2 · Success  
> v2 · video device · Check device capabilities  
> v2 → v3 · Pass  
> v3 · video device · Create disabled notifier  
> v3 → v4 · Next  
> v4 · video device · Initialize format list

### File descriptor cleanup after open failure

A failure partway through opening returns an error. Neither of the two `open` functions contains code that closes the opened File descriptor. The destructor, which runs when the object is destroyed, calls `close`. To check which resources remain immediately after a failure, you also need to look at the implementation of `close`.

## RkISP1 buffer counts and path startup

RkISP1 is the name of the ISP built into some Rockchip chips, and of its driver. An ISP is a processing unit that turns raw Sensor data into usable images. The RkISP1 pipeline handler starts several components in a different way from UVC.

RkISP1 has main path and self path as candidate output paths. main path starts when `isEnabled` is true. self path starts when both `hasSelfPath_` and `isEnabled` are true.

### Minimum buffer count and ISP internal buffers

bufferCount is the number of buffers for one stream, and kRkISP1MinBufferCount is 4 during configuration validation. A setting below 4 is not accepted as valid and is raised to 4 when adjusted. For non-RAW images, four parameter buffers for passing configuration values and four buffers for receiving statistics are allocated.

A dewarper is a device that performs tasks such as lens distortion correction after the ISP output. When this device is used, 4 internal Buffers of the ISP are exported from main path. However, the count passed when starting main path is the `bufferCount` of the main stream.

### Buffer import and streaming in RkISP1Path::start

Each path starts with `RkISP1Path::start`. This function imports buffers and turns on streaming. If both succeed, it sets `running_`, which records whether the path has started, to true.

```
reject if running_ is true
import Buffers with importBuffers
turn streaming on with streamOn
if turning it on fails, call releaseBuffers
on success, set running_ to true
```

### Duplicate start rejection and startup failure cleanup

- If `running_` is already true, `-EBUSY` is returned to prevent a duplicate start.
- If `importBuffers` fails, it returns without a separate release.
- If `streamOn` fails, `releaseBuffers` is called.

If self path fails to start, the rollback action registered earlier stops main path.

### Main path stop after self path startup failure

This is the case where the second start fails while both paths are active.

> Main path stop after self path startup failure  
> UML / Activity  
> RkISP1 handler · Start main path  
> main path active  
> \[Success\]  
> RkISP1 handler · Attempt self path start  
> self path exists and is active  
> \[Failure\]  
> RkISP1 handler · Roll back main path  
> self start fails  
> Case where the second start fails with both paths active.  
> v1 · RkISP1 handler · Start main path  
> v1 → v2 · Success  
> v2 · RkISP1 handler · Attempt self path start  
> v2 → v3 · Failure  
> v3 · RkISP1 handler · Roll back main path

The handling of import and start failures is similar to UVC. However, RkISP1 additionally has a `running_` check and cleans up several components in reverse order.

## <a id="d1-dev-import-failure"></a>Import failures and memoryType\_

`importBuffers` requests a number of buffers from the driver so that the device can receive dmabufs, and creates an empty cache. This function does not allocate memory.

```
if a cache exists, return an error
change memoryType_ to DMABUF
request a buffer count from the driver
if it fails or falls short, return an error
create an empty cache of the requested size
```

It first checks whether a cache exists, and then changes `memoryType_`. This order is why the state after a failure differs.

| Condition | Return value | `memoryType_` | `cache_` |
| --- | --- | --- | --- |
| Cache already exists | `-EINVAL` | No change | Existing cache |
| `REQBUFS` call failure | The corresponding error | `DMABUF` | None |
| Too few obtained | `-ENOMEM` | `DMABUF` | None |

### Memory type and cache state by failure cause

Even for the same import failure, the remaining memoryType\_ and cache differ.

> Memory type and cache state by failure cause  
> video device · Check for cache  
> importBuffers call  
> Conflict  
> Request failure  
> video device · Keep existing  
> method and cache  
> Cache exists  
> video device · Only DMABUF  
> method remains  
> No cache and buffer request fails  
> The same import failure can leave different memoryType\_ and cache states.  
> v1 · video device · Check for cache  
> v1 → v2 · Conflict  
> v1 → v3 · Request failure  
> v2 · video device · Keep existing method and cache  
> v3 · video device · Only DMABUF method remains

`start` of UVC returns immediately, without `releaseBuffers`, if the import fails. If applying control values or `streamOn` fails after a successful import, it calls `releaseBuffers` and returns the original error.

`releaseBuffers` deletes the cache and requests 0 buffers from the driver. It does not reset `memoryType_` to `MMAP`. UVC discards the error from this release request.

### Boundary conditions for allocated count and existing cache

- If fewer are obtained than requested, it makes another request, this time for 0, and then returns `-ENOMEM`.
- It succeeds if more are obtained than requested. In this case, the size of the cache is the number requested by the caller, not the number obtained.
- When a cache already exists, the remaining mode may be `MMAP` or it may be `DMABUF`.
- The documentation comment says `-EBUSY`, but the implementation returns `-EINVAL`.

## Queue check order and index return

`queueBuffer` is a function that registers one buffer in the device queue. To register it, one free index must be obtained from the cache. The function performs its checks in the following order.

1. If the device is stopping, it returns `-ESHUTDOWN`. This error means that an operation was requested on a target that is stopping.
2. If there is no cache, a Fatal log is written, and the return value in the code is `-ENOENT`.
3. If there is no free index, `-ENOENT` is returned.
4. If the Buffer has fewer planes than the device Format requires, `-EINVAL` is returned.
5. If the number of planes differs from that of the device Format and it is non-contiguous, it returns `-EINVAL`.

If the check passes, it calls `QBUF`, which hands the Buffer to the Kernel. On success, it records the Buffer in the queue record `queuedBuffers_`. If the queue was empty, it also turns on completion notification.

### Scope guard index return on failure

A scope exit guard is an object that automatically runs a set action when execution leaves the function. If a failure occurs after an index is obtained, this guard calls `put` to give the index back. So the caller does not return the index directly. On success, the guard is released.

The failures that the guard handles are as follows.

- Plane check failed
- When there are gaps between the data while merging the planes to be sent to the output device into one
- `QBUF` failure

### Cache index return and device queueing

On a failure after the index is acquired, the scope exit guard returns it.

> Cache index return and device queueing  
> Cache index · Occupied  
> Free index lookup succeeds  
> Failure  
> Success  
> Cache index · Return to free  
> Plane check or QBUF fails  
> Cache index · Queued to device  
> QBUF succeeds  
> After an index is acquired, the scope exit guard returns it on failure.  
> v1 · Cache index · Occupied  
> v1 → v2 · Failure  
> v1 → v3 · Success  
> v2 · Cache index · Return to free  
> v3 · Cache index · Queued to device

### Limits of cache recovery and plane validation

- If acquiring the index itself fails, the guard has not been created yet, so there is also no index to return.
- `put` reverts only the in-use mark. It does not restore the updated plane attachments or the usage order.
- When comparing buffers, the cache checks only `fd` and `length`, and does not check `offset`.
- If the number of planes equals that of the device Format, contiguity is not checked. It passes the check above even if it is non-contiguous or `offset` is not 0.

Registration with the `DMABUF` method passes only `fd` and does not pass `offset`. Therefore, **Passing the check does not mean that the `offset` layout can be considered applied to the device.**

## Completion handling and metadata validity

`dequeueBuffer` takes out a buffer that has finished processing, using a kernel call named `DQBUF`. If the index taken out is in the queue record, it returns the index to the cache and deletes the queue record.

Next, it writes the Buffer's metadata. Metadata here is the information that holds the completion status `status`, sequence number `sequence`, time `timestamp`, and bytes used per plane `bytesused`. If V4L2 has set the error flag, the status is `FrameError`; otherwise, it is `FrameSuccess`. The sequence number and time are recorded as well.

The values that can be read differ depending on the state.

| `status` | Readable range |
| --- | --- |
| `FrameSuccess` | All fields |
| `FrameError` | `status`, `sequence`, `timestamp` |
| `FrameCancelled` | `status` |
| `FrameStartup` | All fields, and use for video is not recommended |

### From completed buffer cleanup to request completion

Request completion in UVC does not mean that the Buffer succeeded.

> From completed buffer cleanup to request completion  
> UML / Activity  
> video device · Dequeue completed buffer  
> Completion notification  
> \[Valid\]  
> video device · Clear index and queue record  
> Index is queued  
> \[Next\]  
> video device · Record status and timestamp  
> Cleanup done  
> \[Completion signal\]  
> UVC handler · Complete request  
> bufferReady received  
> UVC request completion does not imply buffer success.  
> v1 · video device · Dequeue completed buffer  
> v1 → v2 · Valid  
> v2 · video device · Clear index and queue record  
> v2 → v3 · Next  
> v3 · video device · Record status and timestamp  
> v3 → v4 · Completion signal  
> v4 · UVC handler · Complete request

### Dequeue failures and unchecked buffer status in UVC

If `DQBUF` fails or returns an index that is not in the queue record, `dequeueBuffer` returns `nullptr`. In this case, `bufferReady` is not emitted. In both cases, it returns before `put` and before the queue record is deleted. Therefore, `dequeueBuffer` does not change the cache occupancy, `queuedBuffers_`, or `memoryType_`.

UVC's imageBufferReady puts timestamp into the request's SensorTimestamp and completes the request without checking status. If bufferReady sent by a successful streamOff for a cancelled buffer reaches this function, it reads an invalid timestamp, so the application must check the buffer's status separately from request completion.

## Buffer and queue state by streamOff result

`streamOff` is a function that turns streaming off and cleans up the buffers left in the device queue. If the device is not streaming and the queue is also empty, it returns 0 immediately. Otherwise, it stops the watchdog timer and then asks the kernel to stop. The watchdog timer is a timer that checks whether buffer completion arrives within a set time.

If the stop succeeds, processing follows this order.

1. Changes the state to `Stopping`.
2. It returns the cache occupancy of the remaining buffers, then cancels the buffers so that `bufferReady` is emitted.
3. It clears the queue records and turns off completion notification.
4. Changes the state to `Stopped`.

The order in which canceled buffers are processed is not defined.

If the stop fails, an error is returned. The state, queue records, cache occupancy, and completion notifications remain as they were before the call. No cancel signal is emitted either.

### <a id="d1-fig-dev-streamoff-state"></a>State transitions through stop results and UVC release

On the failure branch, it cannot be assumed that a normal stopped state has been reached.

If buffers remain recorded in the queue and a cache exists when `STREAMOFF` fails, calling releaseBuffers while the stop failure state persists removes the cache but does not clear those queue records. In this case, the queue cannot be considered to have reached a normal stopped state. The remaining queue records shown in the diagram below correspond to this condition.

> State transitions through stop results and UVC release  
> video device · Streaming with buffers queued  
> Queueing and start succeed  
> Success  
> Failure  
> video device · Normal stop  
> STREAMOFF succeeds  
> video device · Stop-failure  
> state persists  
> STREAMOFF fails  
> UVC release  
> video device · Queue records remain without  
> cache  
> releaseBuffers called  
> The failure branch cannot be considered to have reached the normal stopped  
> state.  
> v1 · video device · Streaming with buffers queued  
> v1 → v2 · Success  
> v1 → v3 · Failure  
> v2 · video device · Normal stop  
> v3 · video device · Stop-failure state persists  
> v3 → v4 · UVC release  
> v4 · video device · Queue records remain without cache

### Post-stop handling in UVC and RkISP1

`stopDevice` of UVC calls `releaseBuffers` without checking the result of `streamOff`. If the stop failed and Buffers remained in the queue, the cache is gone, and only the queue records and the previous state may remain.

`RkISP1Path::stop` releases the buffers and sets `running_` to false even after logging a failure warning. If `running_` is already false, it does nothing.

### Unsafe cache access for indices left after release

If a remaining index completes when there is no cache, `dequeueBuffer` will call `cache_->put` without checking whether the cache exists. The same risk exists when a later `streamOff` succeeds and cleans up the remaining queue.

## cam processing order and test coverage

`cam` is a program that captures video with libcamera. The output handler is an object that receives and processes completed requests in `cam`.

`cam` starts capture in the following order.

1. It calls `allocate` for each stream.
2. It creates as many requests as the smallest of the per-stream allocation counts.
3. If there is an output handler, it starts it.
4. It starts the camera.
5. It queues the requests.

### From buffer allocation to request queueing

Shows the normal path where an output handler exists.

> From buffer allocation to request queueing  
> UML / Activity  
> cam · Allocate buffers  
> Configuration complete  
> \[Success\]  
> cam · Create requests  
> All stream allocations succeeded  
> \[Then\]  
> cam · Start output processor  
> Output processor exists  
> \[Success\]  
> cam · Start camera  
> Output preparation succeeded  
> \[Success\]  
> cam · Queue requests  
> Camera start succeeded  
> Shows the normal path with an output processor.  
> v1 · cam · Allocate buffers  
> v1 → v2 · Success  
> v2 · cam · Create requests  
> v2 → v3 · Then  
> v3 · cam · Start output processor  
> v3 → v4 · Success  
> v4 · cam · Start camera  
> v4 → v5 · Success  
> v5 · cam · Queue requests

On a normal stop, the camera is stopped, the output handler is released, and then the requests and the allocator are deleted in turn.

### Error conversion and missing buffer status checks in cam

- Whatever error `allocate` produces, `cam` changes it to `-ENOMEM` and returns that. Therefore, the original cause cannot be determined from this value alone.
- If the call that queues a request fails, it stops the camera and the output handler.
- In completion handling, the part that reads and prints `timestamp` and `bytesused` does not check the Buffer's `status`.

### Coverage and exclusions of buffer-related tests

| Test | Scope to check |
| --- | --- |
| `request_buffers` | Returned count when allocating 8 buffers |
| `buffer_sharing` | Four exports and imports, 30-frame cycling, stop |
| `capture`, `buffer_import` | Number of successful buffers and completed requests with the default configuration |
| `buffer_cache` | Cache selection and return |
| `mapped-buffer` | How a Buffer is mapped to memory addresses in the program, and how that object is moved |

These tests do not check import failure, re-registration after a `QBUF` failure, stop failure, a non-zero `offset`, or metadata handling for each status.

## Buffer failure boundary tests on target devices

When you change failure handling, check the main branches with the tests below. In particular, check the following separately on the target device: the Kernel state after a failed stop, the driver's limit on the number of Buffers and its interpretation of `offset`, and resource cleanup after a failure partway through opening the device.

1. Create each of these cases: a conflict with an existing cache, a failed count request, and an insufficient number of allocated buffers. Record the return value and `memoryType_`.
2. While an earlier request is still pending, make the queueing step that follows index acquisition fail. Check the order of `bufferCompleted`, the request state, and `requestCompleted`. After receiving the request completion notification, queue the same Buffer again.
3. Register a Buffer with a non-zero `offset` on the target device and check the image contents.
4. Make the stop request fail, then trace the cache, the queue records, and late-arriving completions.

## Review scope for buffer failure handling changes

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Import, start, queueing, and stop are handled separately. So the failed stage lets you narrow down which cache and queue records to inspect. |
| Code to open first | First, open `importBuffers`, which `PipelineHandlerUVC::start` calls, and check the order of the cache check, the `memoryType_` change, and the check of the acquired count. |
| Example change | If you fix the stop failure handling, decide the condition under which `stopDevice` calls `releaseBuffers` after checking the result of `streamOff`. Then check accesses to the remaining `queuedBuffers_` and the removed `cache_`. |
| Scope of impact | If you change the code to keep the cache after a stop failure, the next `importBuffers` returns `-EINVAL` because of the existing cache. So you must also decide on the restart procedure. |
| Regression tests | Try testing whether you get `-ENOMEM` and no cache when fewer are obtained than requested, and whether the same Buffer can be queued again after `requestCompleted` if you make `QBUF` fail after obtaining an index. |

[Start with the relevant section](#d1-dev-import-failure)
