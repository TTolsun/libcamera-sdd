# Buffer allocation and device queueing

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A webcam preview may look as though each image goes straight to the screen, but receiving memory created by the device does not mean it is ready to capture. Different components have separate jobs as they hand that memory back to the device and receive the result.

[UVC single-frame request and completion](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-frame) · [Device buffer bookkeeping cleared after export](#d1-fig-dev-allocation)

## Memory and slots for a UVC frame

For UVC, the USB video device standard used by webcams, `FrameBuffer` holds the memory layout and result for one frame. A stream is one video output, and a Request is a unit of work containing the buffer and controls for that output. `FrameBufferAllocator::allocate()` optionally prepares buffers. It must be called after configuration while the camera is stopped, but it does not check that state itself.

The video device exports its allocated memory as DMA-BUF, a Linux buffer that can be shared with other devices. `exportBuffers()` clears the device buffer slots while leaving the exported `FrameBuffer` available, so slots must be prepared again for capture.

If the allocator already has a list for the same stream, `allocate()` returns `-EBUSY` and keeps it. After changing the configuration, remove the old list with `free()` before reusing the allocator, and note that `free()` does not check whether buffers are in use.

### <a id="d1-fig-dev-allocation"></a>Device buffer bookkeeping cleared after export

> Device buffer bookkeeping cleared after export  
> UML / Activity  
> Video device · Request MMAP buffers  
> No existing cache  
> \[Buffers obtained\]  
> Video device · Create `FrameBuffer`  
> Requested count obtained  
> \[Creation succeeded\]  
> Video device · Clear device buffer  
> management  
> All buffers created successfully  
> v1 · Video device · Request MMAP buffers  
> v1 → v2 · Buffers obtained  
> v2 · Video device · Create `FrameBuffer`  
> v2 → v3 · Creation succeeded  
> v3 · Video device · Clear device buffer management

## Plane positions and memory contiguity

A plane is a region holding part of an image. Its fd is a descriptor referring to a DMA-BUF, while offset and length give its starting position and size in bytes.

The `FrameBuffer` constructor checks that the first plane has an offset of 0 and that each later offset equals the sum of the preceding lengths. All descriptors must also match or refer to the same inode, which identifies a file object, so even a single plane is noncontiguous when its first offset is not 0.

The constructor asserts that each offset it visits is initialized, but stops at the first mismatch and does not check for overlap or out of bounds regions. A contiguous classification alone does not guarantee successful device queueing.

### Plane contiguity: offset and memory checks

> Plane contiguity: offset and memory checks  
> `FrameBuffer` · A / Assert offset is not invalid  
> Plane loop  
> `Valid` offset  
> B / Compare offset with running sum (starts at 0)  
> `Valid` offset  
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
> v1 · `FrameBuffer` · Assert offset is not invalid  
> v1 → v2 · `Valid` offset  
> v2 · `FrameBuffer` · Compare offset with running sum (starts at 0)  
> v2 → v3 · Matches running sum  
> v2 → v5 · Differs from running sum  
> v3 · `FrameBuffer` · Compare fd with first fd  
> v3 → v4 · Different fd  
> v3 → v6 · Same fd  
> v4 · `FrameBuffer` · Compare inode with first fd  
> v4 → v5 · Different inode  
> v4 → v6 · Same inode  
> v5 · `FrameBuffer` · Mark non-contiguous and stop loop  
> v6 · `FrameBuffer` · Add length, move to next plane

[External buffer plane layout](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#vendor-plane-layout)

## Import and device queueing

When capture starts, `PipelineHandlerUVC::start` calls `importBuffers()` to prepare device slots for existing DMA-BUFs. The function allocates no memory, and on success the memory type becomes DMABUF and an empty cache is created to track slot associations. It then applies any start controls and calls `streamOn()` to start streaming. If applying controls or starting streaming fails after a successful import, it releases the device buffer bookkeeping.

An existing cache causes `-EINVAL`, while too few available slots cause a request for zero slots followed by `-ENOMEM`. If the count request fails or supplies too few slots, `memoryType_` remains DMABUF without a cache, and UVC start returns immediately after the import failure.

Next, `queueRequestDevice()` finds the buffer in the Request and registers it with the device through `queueBuffer()`. Separating import preparation from queueing helps narrow down which cache and queue records to inspect when a step fails. If plane validation or `QBUF` fails after an index is acquired, the index is marked free again, but its associations and usage order are not restored. DMABUF queueing does not pass the offset.

Even if `Camera::queueRequest()` returns 0, later device queueing can fail. Unfinished buffers and the request are then cancelled, so check for `RequestCancelled` and `requestCompleted`, and allow for the completion notification to be delayed by an earlier pending request.

### Cache index return and device queueing

> Cache index return and device queueing  
> Cache index · Occupied  
> Free index lookup succeeds  
> Failure  
> Success  
> Cache index · Return to free  
> Plane check or `QBUF` fails  
> Cache index · Queued to device  
> `QBUF` succeeds  
> v1 · Cache index · Occupied  
> v1 → v2 · Failure  
> v1 → v3 · Success  
> v2 · Cache index · Return to free  
> v3 · Cache index · Queued to device

[Buffer registration and conditional ownership transfer](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html#dev-add-buffer)

## Completion and valid metadata

After device processing, `dequeueBuffer()` retrieves the buffer, clears its cache index and queue record, and records the result status, sequence, timestamp, and bytes used per plane. UVC `imageBufferReady()` receives the completion signal and completes the request. The application learns that the Request is complete through the `requestCompleted` notification. Ownership of the Request created by `Camera::createRequest()` belongs to the caller, so the application can delete it in the completion handler or reset it with `Request::reuse()` and use it again.

A completed Request still requires a separate buffer status check. All fields are valid for FrameSuccess, only status, sequence, and timestamp are valid for FrameError, and only status is valid for `FrameCancelled`. FrameStartup has all fields valid, but use of the image is discouraged.

Because `imageBufferReady()` copies timestamp into `SensorTimestamp` without checking status, it reads an invalid value for a buffer cancelled during stop. If `DQBUF` fails or returns an index absent from the queue record, `dequeueBuffer()` returns `nullptr` without emitting a completion signal.

### From completed buffer cleanup to request completion

> From completed buffer cleanup to request completion  
> UML / Activity  
> video device · Dequeue completed buffer  
> Completion notification  
> \[`Valid`\]  
> video device · Clear index and queue record  
> Index is queued  
> \[Next\]  
> video device · Record status and timestamp  
> Cleanup done  
> \[Completion signal\]  
> UVC handler · Complete request  
> `bufferReady` received  
> v1 · video device · Dequeue completed buffer  
> v1 → v2 · `Valid`  
> v2 · video device · Clear index and queue record  
> v2 → v3 · Next  
> v3 · video device · Record status and timestamp  
> v3 → v4 · Completion signal  
> v4 · UVC handler · Complete request

[UVC request acceptance and submission](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html#request)

## Stop failure and the remaining queue

When stopping succeeds, `streamOff()` cancels remaining buffers and clears their cache occupancy and queue records. If the stop request fails, it returns an error and leaves the previous state, queue records, cache occupancy, and completion notification unchanged without emitting cancellation signals.

UVC `stopDevice()` calls `releaseBuffers()` without checking that result. If buffers remained queued when stopping failed, the cache can disappear while the queue records and previous state remain, so the device cannot be considered normally stopped.

In that state, a late completion or a later successful `streamOff()` cleanup can reach cache\_-\>put without checking whether the cache exists. Start with the `importBuffers()` call in `PipelineHandlerUVC::start`, then inspect `stopDevice()` and `dequeueBuffer()` to see where the cache and queue records can diverge.

### State transitions through stop results and UVC release

> State transitions through stop results and UVC release  
> video device · Streaming with buffers queued  
> Queueing and start succeed  
> Success  
> Failure  
> video device · Normal stop  
> `STREAMOFF` succeeds  
> video device · Stop-failure  
> state persists  
> `STREAMOFF` fails  
> UVC release  
> video device · Queue records remain without  
> cache  
> releaseBuffers called  
> v1 · video device · Streaming with buffers queued  
> v1 → v2 · Success  
> v1 → v3 · Failure  
> v2 · video device · Normal stop  
> v3 · video device · Stop-failure state persists  
> v3 → v4 · UVC release  
> v4 · video device · Queue records remain without cache
