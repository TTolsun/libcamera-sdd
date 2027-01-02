# Existing V4L2 app integration

Review copy

English translation · human review pending. Review states below refer to the Korean source.

An application that already shows a preview may not produce the same image as soon as it is connected to another camera. A compatibility layer connects the application's device calls to libcamera, but the capture method and call sequence must fall within its supported range.

[Connection Paths from Apps to Cameras](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-stack) · [Capture Flow on One Original fd](#d1-fig-vendors-normal-capture-flow)

## Supported Applications and Capture Sequence

The compatibility layer supports single-plane VIDEO_CAPTURE, MMAP memory, and one stream. Applications requiring USERPTR, DMABUF input, multi-plane capture, or multiple streams cannot use it unchanged. With the VIDIOC\_ prefix omitted, the supported ioctls are QUERYCAP, ENUMINPUT, G_INPUT, S_INPUT, G_PRIORITY, S_PRIORITY, ENUM_FMT, ENUM_FRAMESIZES, G_FMT, TRY_FMT, `S_FMT`, `REQBUFS`, QUERYBUF, PREPARE_BUF, `QBUF`, `DQBUF`, EXPBUF, `STREAMON`, `STREAMOFF`, G_PARM, and S_PARM. Ioctls outside this list, including QUERYCTRL, G_CTRL, and S_CTRL, fail with ENOTTY.

The meson v4l2 option defaults to auto and can be explicitly enabled with -Dv4l2=enabled. After installation, place the application command after libcamerify -d to enable logging. Inspect `V4L2CompatManager::openat` for the compatibility layer's device connection. If the opened node's device number does not match the SystemDevices list associated with a camera, the real device is opened unchanged and the log reports No camera found for followed by the path.

After checking that the QUERYCAP driver is libcamera, use one original file descriptor to configure the format and prepare buffers. `S_FMT` may adjust the requested format and size, so check what it returns. After QUERYBUF and mmap, queue buffers with `QBUF` from index 0 and then call `STREAMON`.

A successful open and the QUERYCAP result do not establish that the camera was acquired. If the log reports Failed to acquire camera, stop configuring the device, exit the process, and start it again.

### <a id="d1-fig-vendors-normal-capture-flow"></a>Capture Flow on One Original fd

> Capture Flow on One Original fd  
> Device and format setup  
> Call open, QUERYCAP, format and size enumeration,  
> and `S_FMT` in that order.  
> 1  
> Prepare  
> MMAP buffer setup  
> After `REQBUFS`, call QUERYBUF and mmap for each  
> buffer, specifying PROT_READ and MAP_SHARED.  
> 2  
> Buffers  
> Buffer queuing and start  
> `QBUF` from index 0, then call `STREAMON`.  
> 3  
> Start  
> Frame reception and return  
> Repeat poll, `DQBUF`, frame processing, and `QBUF` of  
> the same index.  
> 4  
> Loop  
> Stop and resource release  
> Call `STREAMOFF`, every munmap, `REQBUFS` with count  
> 0, and close in that order.  
> 5  
> Teardown  
> This shows the case where every call succeeds, and the return value of  
> each step must be checked separately.  
> v1 · Prepare · Device and format setup · Call open, QUERYCAP, format and size enumeration, and `S_FMT` in that order.  
> v2 v1 → v2 · Buffers · MMAP buffer setup · After `REQBUFS`, call QUERYBUF and mmap for each buffer, specifying PROT_READ and MAP_SHARED. · v1\>v2  
> v3 v2 → v3 · Start · Buffer queuing and start · `QBUF` from index 0, then call `STREAMON`. · v2\>v3  
> v4 v3 → v4 · Loop · Frame reception and return · Repeat poll, `DQBUF`, frame processing, and `QBUF` of the same index. · v3\>v4  
> v5 v4 → v5 · Teardown · Stop and resource release · Call `STREAMOFF`, every munmap, `REQBUFS` with count 0, and close in that order. · v4\>v5

## Per-File Control and the Shared Pool

A file descriptor is a number referring to an open file object. If a process opens A, duplicates it with dup, and separately opens the same camera as B, it has three descriptors and two file objects sharing one pool of buffers and Requests, each Request representing one capture.

V4L2CameraProxy manages buffer control by file object, so a duplicate of A shares A's control when A is the owner. `QBUF` on B can return `EBUSY` even after passing the index check, and another file with higher priority can cause the owner to receive `EBUSY` on calls such as `S_FMT` or `STREAMON`.

`S_FMT` acquires control before validating the format, so control can remain held even if configuration fails. Completion notification uses the original descriptor stored in the file object, so avoid closing it while retaining only a duplicate. Duplication through dup2 or fcntl is not intercepted and should also be avoided.

### Changes in File Objects and Reference Count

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

[Memory and slots for a UVC frame](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html#dev-allocation)

## Returned Buffer Count and Result Handoff

Even if `REQBUFS` requests four buffers, size the application's arrays and loops using the returned count. Perform QUERYBUF and mmap for that count, and requeue or release a buffer only after any downstream consumer has finished using it. `V4L2CameraProxy::vidioc_reqbufs` is the entry point for buffer setup.

For `QBUF` before streaming starts, `V4L2Camera::qbuf` attaches a buffer to the Request for its index and places it in the pending list. During streaming, it submits the Request immediately. On completion, `V4L2Camera::requestComplete` records the result and notifies the application, but `DQBUF` returns indices in sequence rather than selecting the actual completed index.

Requeue the same indices in the order received and test that each returned index matches its image. If `DQBUF` returns `EAGAIN` on a nonblocking file, wait again with poll. Do not use an image marked with the ERROR flag as a valid result.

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

## Partial Failure and Two Release Paths

If the second Request submission fails during `STREAMON`, the camera can remain running and the first Request can remain in the pending list. A later `STREAMON` returning 0 does not mean the remaining requests were recovered, so check the results of `STREAMOFF` and the release calls.

For reconfiguration, call `STREAMOFF`, munmap every mapping, and issue `REQBUFS` with count 0 before `S_FMT` and preparation of new buffers. `REQBUFS` with count 0 returns `EBUSY` while mappings or streaming remain, and `STREAMOFF` alone does not clear the pending list if buffers were queued before `STREAMON`.

Close does not replace that release sequence. A duplicate or mapping can keep the file object alive, and closing the last file while streaming does not guarantee a stop, so clean up explicitly first.

If a buffer-allocation `REQBUFS` fails, stop buffer ioctls and MMAP on every descriptor for that camera and restart the process. Old completion records can survive a stop and reallocation, and a smaller new count creates a risk of accessing beyond the internal array. In a restart test, keep the buffer count unchanged and use different visual markers before and after the stop. In a test build of the compatibility layer, record the run identifier when each Request is submitted, attach it to the completion record in requestComplete, and trace the index updated by updateBuffers. The test passes only if the record for the index returned by the first `DQBUF` belongs to the current run and the image shows the new marker. An old record or old marker is a failure; if the record's origin cannot be established, leave the result undetermined.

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

[Cancelling device and waiting requests](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html#stop)
