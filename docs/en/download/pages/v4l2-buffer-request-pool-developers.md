# Per-File Buffer Control and the Shared Request Pool in the Compatibility Layer

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Suppose one process opens a camera to get A, dups A, and then opens the same device again to get B. There are three fds but two file objects, and one pool of Buffers and Requests. What differs per file is the permission to operate on that pool.

<details open>
<summary>Terms in this document: Request, Process, dup, fd, and 16 more</summary>

- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from `Camera::queueRequest` does not mean processing has finished, so check the completion result separately.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **dup**: dup is a call that creates a new fd referring to the same already open item.
- **fd**: An fd is a number a program uses to refer to an open file or device.
- **eventfd**: A Linux fd that produces a read event when a value is written to it. Tests use it as a substitute for a fence.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.
- **`QBUF`**: A V4L2 operation that queues a Buffer, which the compatibility layer attaches to a Request and either submits immediately or holds until streaming starts.
- **`EBUSY`**: `EBUSY` is an error returned when a request cannot be handled in the current state. In the Android camera open path, it is passed up from a lower layer when the camera is not in the Available state or `PipelineHandler` fails to acquire the camera. In the V4L2 compatibility layer, for example, it can be returned when a file without buffer control calls `QBUF`, when `S_FMT` is called while a file with higher priority exists, or when `REQBUFS` with count 0 is called while mappings or streaming remain.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **`REQBUFS`**: `REQBUFS` is a call that requests video buffers, or asks to release them when the count is zero.
- **ioctl**: ioctl is a call a program uses to send setup or control requests to a device.
- **`DQBUF`**: `DQBUF` is the call an app uses to get back information about a finished video buffer.
- **`STREAMON`**: A V4L2 operation that starts video streaming, for which the compatibility layer starts the Camera and then submits pending Requests.
- **`STREAMOFF`**: `STREAMOFF` is a call that asks video streaming to stop.
- **QUERYBUF**: QUERYBUF is a call that reports a buffer's length, offset, and state.
- **`S_FMT`**: A V4L2 operation that sets the video format, which the compatibility layer checks and then applies through the Camera `configure()` function.
- **ENOMEM**: An error code indicating that the required memory or Buffer could not be obtained.
- **`EAGAIN`**: `EAGAIN` is an error that `DQBUF` can return on a nonblocking device when no frame is ready yet.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Changes in File Objects and Reference Count](#d1-fig-developers-files-and-proxy)

## Three fds and a Shared Proxy

The first function to open is `V4L2CompatManager::openat`. It opens the real device and checks whether it is a camera node. If it matches, the function closes the real fd, associates the eventfd number with a V4L2CameraFile, and then returns the eventfd.

`V4L2CompatManager::dup` associates the same file object with one more new number. Opening again creates a new file object.

Responsibilities are divided among four classes.

V4L2CompatManager maps fds to file objects, and V4L2CameraFile holds values that differ for each open, such as priority and `nonBlocking`. V4L2CameraProxy, called Proxy for short, manages V4L2 state and `owner_`, the permission to operate on Buffers. `V4L2Camera` handles the Camera and the Request pool.

The `requestPool_` of `V4L2Camera` owns the Request objects. The `pendingRequests_` of the same class is a list of pointers to those waiting for submission and does not own them. Files differ in whether they are `owner_`, but they share this pool.

Completion notification uses the original eventfd number stored in the file object. If the original fd is closed and only the duplicate fd remains, reads and writes go to a closed number. If the number is reused, there is also a risk of accessing a different file. This judgment comes from reading the code and has not been reproduced by execution.

### <a id="d1-fig-developers-files-and-proxy"></a>Changes in File Objects and Reference Count

> Changes in File Objects and Reference Count  
> First file object creation  
> The `refcount_` of Proxy becomes 1, and at this point  
> the open of `V4L2Camera` acquires the camera.  
> 1  
> Open A  
> Sharing of the same object  
> The duplicate fd points to the file object of A, and  
> `refcount_` remains 1.  
> 2  
> Dup A  
> Separate object creation  
> B has a new file object and eventfd, and the `refcount_`  
> of the same Proxy becomes 2.  
> 3  
> Open B  
> This is the case where camera acquisition succeeds, and A and B are  
> names used to aid understanding.  
> v1 · Open A · First file object creation · The `refcount_` of Proxy becomes 1, and at this point the open of `V4L2Camera` acquires the camera.  
> v2 v1 → v2 · Dup A · Sharing of the same object · The duplicate fd points to the file object of A, and `refcount_` remains 1. · v1\>v2  
> v3 v2 → v3 · Open B · Separate object creation · B has a new file object and eventfd, and the `refcount_` of the same Proxy becomes 2. · v2\>v3

## Acquisition and Release of File Ownership

Proxy compares `owner_` with the address of the file object, not the fd number. If A is the owner, the duplicate fd of A also passes. A `QBUF` from B gets `EBUSY` after passing the index check.

acquire is called from two places. `V4L2CameraProxy::vidioc_s_fmt` calls it after checking priority and before validating the format. Ownership can therefore remain even if format configuration fails. `V4L2CameraProxy::vidioc_reqbufs` calls it after finishing allocation and array setup when count is greater than 0.

release is called from `REQBUFS` with count 0 and from `V4L2CameraProxy::close` when a file object is destroyed.

Comments and code must also be read separately. The header comment states that anyone may call ioctls when there is no owner. However, `QBUF`, `DQBUF`, and `STREAMON` require the calling file to be the owner. In contrast, `STREAMOFF` can pass when there is no owner, and QUERYBUF and mmap do not check ownership.

Priority checks exist in `S_FMT`, `REQBUFS`, `STREAMON`, and `STREAMOFF`. If another file has a higher priority, even the owner can receive `EBUSY` from these calls.

| Value | What it manages | When it changes or ends |
| --- | --- | --- |
| shared_ptr | File object lifetime | Destruction when all references from fd entries and mapping entries are gone |
| `refcount_` | Number of file objects that have the camera open | Opening and destruction of file objects |
| `owner_` | File object that operates on Buffers | acquire and release |

## Creation of Index-Linked Pools

For a request with count greater than 0, `V4L2CameraProxy::vidioc_reqbufs` first releases any existing pool. This path does not check the running state or remaining mappings. It then calls `V4L2Camera::configure`, stores the adjusted count in `bufferCount_`, and calls `V4L2Camera::allocBuffers`.

`V4L2Camera::allocBuffers` allocates Buffers and passes indexes starting from 0 to createRequest of the Camera as cookies. `requestPool_` owns the created Requests. Proxy then creates the same number of v4l2_buffer entries.

For index 2, the third entry of the Request pool, the third Buffer of the allocator, and the third entry of the V4L2 state array correspond to one another.

This design assumes that the number of allocated Buffers matches count, but that match has not been verified here.

If Request creation fails partway, only the request pool is cleared and ENOMEM is returned. Buffers already allocated are not freed. The count in the response is 0, but `bufferCount_` keeps the previously stored number. A subsequent QUERYBUF or `QBUF` can pass the index check and read outside the bounds of the empty state array.

| Failure point | Remaining state | Next calls needing caution |
| --- | --- | --- |
| configure | Existing pool released and existing ownership kept | No assumption that new configuration and allocation succeeded |
| Buffer allocation | `bufferCount_` remaining with an empty state array | Risk of out-of-bounds access in QUERYBUF and `QBUF` |
| Request creation | Allocated Buffers also remaining in addition to the state above | No inference of internal reset from the count 0 of the failure response alone |

## Link Between Queuing and Completion

For a `QBUF` before `STREAMON`, `V4L2Camera::qbuf` attaches a Buffer to a Request and keeps it in `pendingRequests_`. A `QBUF` while running submits immediately.

The completion callback, `V4L2Camera::requestComplete`, stores the index from the cookie and the result, then notifies the waiting application.

A blocking `DQBUF` unlocks `proxyMutex_` before waiting, because holding the lock would prevent calls such as `STREAMOFF` on the same Proxy from entering. After waking, `DQBUF` checks the running state again. On a nonblocking file, the call returns `EAGAIN` if there is no completion.

`DQBUF` does not select the completed index directly but cycles `currentBuf_` in order. This structure relies on the assumption that buffers are queued from index 0 and complete in the same order. If the order diverges, the returned index can differ from the actual completion.

### Path of a Request Result to the Application

> Path of a Request Result to the Application  
> Holding in the pending list  
> `QBUF` attaches the Buffer to the Request for the  
> index and puts it in `pendingRequests_`.  
> 1  
> Queue  
> Submission to Camera  
> streamOn starts the Camera and then calls  
> `queueRequest`.  
> 2  
> Start  
> Result storage and notification  
> requestComplete stores the result, writes to the  
> eventfd, calls reuse, and wakes waiters in turn.  
> 3  
> Done  
> Return of the cycling index  
> `DQBUF` applies the result to the state array and  
> returns the entry at `currentBuf_`.  
> 4  
> Reclaim  
> This is the flow of one Buffer queued before `STREAMON` and completed  
> normally.  
> v1 · Queue · Holding in the pending list · `QBUF` attaches the Buffer to the Request for the index and puts it in `pendingRequests_`.  
> v2 v1 → v2 · Start · Submission to Camera · streamOn starts the Camera and then calls `queueRequest`. · v1\>v2  
> v3 v2 → v3 · Done · Result storage and notification · requestComplete stores the result, writes to the eventfd, calls reuse, and wakes waiters in turn. · v2\>v3  
> v4 v3 → v4 · Reclaim · Return of the cycling index · `DQBUF` applies the result to the state array and returns the entry at `currentBuf_`. · v3\>v4

## Partial Submission Failure and Stop

Suppose that of two pending Requests, only the second submission fails. `V4L2Camera::streamOn` empties `pendingRequests_` only after every submission succeeds. Because it returns partway, the first Request, already submitted, also stays in the list. The Camera has started and `isRunning_` is `true`.

So calling `STREAMON` again and receiving 0 does not submit the remaining Request or recover anything.

Calling reuse on a Request returns it to the pending-submission status, and by default it also detaches the attached Buffers. `STREAMOFF` while running clears the pending list and calls stop, but the cancellation callback ends without notification or reuse. A cancelled Request therefore keeps its Buffer, and the next `QBUF` of the same index can fail with ENOMEM.

`STREAMOFF` while not running calls reuse on the whole pool but does not empty `pendingRequests_`. Calling `QBUF`, `STREAMOFF`, and `QBUF` before `STREAMON`, or stopping and queuing again after a start failure, puts the same Request in the list twice. `REQBUFS` with count 0 empties this list.

If stop fails, `isRunning_` remains `true` and the step that wakes waiters is not reached. Even so, the pending list and the Buffer flags in Proxy are already cleared.

Even when `STREAMOFF` succeeds, it does not empty the completion list `completedBuffers_`, `bufferAvailableCount_`, which decides whether to wait, or the eventfd value. The completion list and `bufferAvailableCount_` remain after `REQBUFS` with count 0 as well. After a restart or reallocation, an old completion can be applied to the new state array, and if the new count is smaller this can cause an out-of-bounds access.

### Residual State After a Second Submission Failure

> Residual State After a Second Submission Failure  
> Successful Camera start  
> `isRunning_` becomes `true`.  
> 1  
> Start  
> Successful first submission  
> The first Request is delivered to the Camera.  
> 2  
> 1st  
> Submission error return  
> The running state and the two entries in the pending  
> list remain as they were.  
> 3  
> 2nd  
> Response that looks like success  
> `STREAMON` returns 0 but does not submit the  
> remaining Request.  
> 4  
> Retry  
> `Running` state cleanup  
> `STREAMOFF` clears the pending list and calls stop,  
> and the result must be checked.  
> 5  
> Stop  
> This is a hypothetical case traced by reading the code, not an execution  
> result.  
> v1 · Start · Successful Camera start · `isRunning_` becomes `true`.  
> v2 v1 → v2 · 1st · Successful first submission · The first Request is delivered to the Camera. · v1\>v2  
> v3 v2 → v3 · 2nd · Submission error return · The running state and the two entries in the pending list remain as they were. · v2\>v3  
> v4 v3 → v4 · Retry · Response that looks like success · `STREAMON` returns 0 but does not submit the remaining Request. · v3\>v4  
> v5 v4 → v5 · Stop · `Running` state cleanup · `STREAMOFF` clears the pending list and calls stop, and the result must be checked. · v4\>v5

## Two Release Paths and Change Checks

`REQBUFS` with count 0 returns `EBUSY` if mappings remain or streaming is running. If it passes, it cleans up the pending list, request pool, and Buffers, clears the count and array in Proxy, and then gives up ownership.

close is different. If references from dup or mappings remain, the file object is not yet destroyed. Even when the owning file is destroyed, the pool and stream are kept if other files exist.

Cleanup of the last file does not call stop, but deletes the request pool and allocator and then calls release on the Camera. The pending list, `isRunning_`, completion records, and the count and array in Proxy remain.

If you close while running and open again, `STREAMON` can return 0 without starting and `REQBUFS` with count 0 can return `EBUSY`. Nor can you assume that release succeeds while running. Because pending entries can point to freed Requests, normal shutdown must not be left to close alone.

Acquisition failure on the first open also needs examination. The file constructor discards the return value of the Proxy open, so the open call of the application can succeed. Closing this file decrements `refcount_`, an unsigned integer, from 0 to its maximum value, and the very next open skips camera acquisition.

Check this close and reopen error path by injecting the failure into a test double rather than on real hardware.

The safety of concurrent access to the manager map and of unlocked reads of `isRunning_` is also not considered guaranteed.

| Change point | Parts to trace together | Regression tests |
| --- | --- | --- |
| File open | Return value of Proxy open, fd entries, and `refcount_` | Close and reopen after acquisition failure in a test double |
| Pool creation | Allocator, request pool, `bufferCount_`, and state array | Partway failure of createRequest |
| Submission start | `isRunning_`, pending list, and attached Buffers | Restart after failure of the second `queueRequest` |
| Stop | Both `STREAMOFF` branches, pending list, completion list, `bufferAvailableCount_`, and eventfd | stop failure, requeuing after a stop before `STREAMON`, and start after stop and reallocation with unreceived completions |
| Release | Mapping references, pending list, `isRunning_`, and Proxy state | close with dup and mappings remaining, and reopen after the last close while running |

[Import failures and memoryType\_](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html#dev-import-failure) · [Buffer completion and ordered request signals](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html#order) · [Cancellation responsibility for device and pending requests](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html#stop) · [State and error conversion in the compatibility layer](https://ttolsun.github.io/libcamera-sdd/en/reconfigure-request-validation-developers.html#error-conversion) · [V4L2 App Connection](https://ttolsun.github.io/libcamera-sdd/en/v4l2-buffer-request-pool-vendors.html)
