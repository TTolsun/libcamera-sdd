# Connecting Existing V4L2 Applications to libcamera

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Suppose you want to connect a V4L2 capture application that already works well to a libcamera camera. `Running` it through libcamerify lets you try the application code as is. However, the way the application makes its calls must fall within what the compatibility layer supports.

[Connection Paths from Apps to Cameras](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-stack) · [Capture Flow on One Original fd](#d1-fig-vendors-normal-capture-flow)

## Call Sites to Check First in the Application

Running the app with `libcamerify` lets the compatibility layer intercept the C library’s open and openat calls and their variants. `SystemDevices` lists the system device numbers associated with a camera. The opened node’s device number must be on that list to reach the camera.

If no camera matches, the real device is opened as is, and the libcamerify -d log shows a No camera found for message with the path. Code that duplicates an fd with dup2 or fcntl is not intercepted and should be avoided.

First look at the code where the application opens the device. If it is not connected, check the message and path in the libcamerify -d log.

The supported scope is single-planar VIDEO_CAPTURE, MMAP memory, and one Stream. An application that needs USERPTR, DMABUF input, multiplanar capture, or multiple Streams cannot be connected as is.

An ioctl that is not on the supported list, including control calls such as QUERYCTRL, G_CTRL, and S_CTRL, fails with ENOTTY. If you must have such features, consider an implementation that uses the libcamera API directly.

Compare the ioctl calls your application uses with the supported list below.

The compatibility layer is built when the meson v4l2 option is not disabled. The default is auto; to enable it explicitly, specify -Dv4l2=enabled.

After installation, run the application by placing its launch command after libcamerify -d. The -d option turns on compatibility layer logging.

A `QUERYCAP` driver of libcamera identifies the compatibility layer. Neither this result nor a successful `open` proves that the camera was acquired.

Cleanup depends on how far capture progressed. If you stopped after `QBUF` but before `STREAMON`, `STREAMOFF` alone leaves pending entries. Unmap the buffers and free them with a zero-count `REQBUFS` before configuring again.

Test the case where another process is using the camera only in a separate test process that can safely be terminated.

If the log shows Failed to acquire camera, make no further configuration calls, terminate the process, and start it again. Closing and reopening in the same process is not a way to recover, because the internal reference count goes wrong.

| Purpose | Supported ioctls, VIDIOC\_ prefix omitted |
| --- | --- |
| Device and input queries | QUERYCAP, ENUMINPUT, G_INPUT, S_INPUT |
| Priority | G_PRIORITY, S_PRIORITY |
| Format | ENUM_FMT, ENUM_FRAMESIZES, G_FMT, TRY_FMT, `S_FMT` |
| Buffer | `REQBUFS`, QUERYBUF, PREPARE_BUF, `QBUF`, `DQBUF`, EXPBUF |
| Stream and frame interval | `STREAMON`, `STREAMOFF`, G_PARM, S_PARM |

## Call Sequence for Normal Capture

Let us follow the sequence up to the point where the application receives one frame. It is safest to handle buffer setup, waiting, and release through the single original fd that was opened first.

After `S_FMT`, read back the returned format and size, because the requested values may be adjusted.

Pass buffers to `QBUF` in order starting from index 0. `DQBUF` does not pick out the buffer that actually completed but returns indexes in sequence. You must therefore queue the same indexes again in the order you received them. Changing the return order because some frame processing finishes later can make the returned index disagree with the image content, so also test that each index matches its image.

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

## Returned count and Release Conditions

Even if `REQBUFS` requests four buffers, size arrays and loops from the returned `count`. Wait for downstream users to finish before requeuing with `QBUF` or releasing the buffer.

Match the failing call and its error code with the compatibility layer log. · [Buffer control by file object](https://ttolsun.github.io/libcamera-sdd/en/v4l2-buffer-request-pool-developers.html#buffer-ownership)

Test restart after stopping and resolution changes separately, using the app’s actual call sequence. If `STREAMON` fails on restart, do not retry it in a loop. Check each return value as you issue `STREAMOFF`, unmap every mapping with `munmap` and issue `REQBUFS` with count zero. For a successful restart, label the old image A and the new one B. The first `DQBUF` must use a current-run completion record and show B. An old record or A means failure. Withhold judgment if the record cannot be traced.

If the app stops before consuming all completions, the first `DQBUF` after reallocation may reflect a previous run. A smaller new `count` also risks an out-of-bounds access in an internal array.

**Restart test.** Keep the buffer count unchanged. Capture marker A before stopping, switch to marker B while stopped and keep B in view after restarting. Log the run and buffer index in the app and check the first image. Seeing B alone does not establish that the completion record is new.

In an instrumented compatibility layer, save the run ID at Request submission. In `requestComplete()`, tag the completion record with the saved ID, even if the callback runs after a restart. Trace which index each record updates in `updateBuffers()`. For the index returned by the first `DQBUF`, compare the run tag of the applied record with the current run. Pass if the runs match and the image shows B. Fail if the record is stale or the image shows A. Indices can be reused, so leave the result inconclusive if you cannot trace the record.

| Situation | Application action | Point to check |
| --- | --- | --- |
| `REQBUFS` success | QUERYBUF and mmap for the returned count | No reuse of the requested number as is |
| Failure of a `REQBUFS` that allocates buffers | Stop buffer ioctls and mmap on every fd opened for that camera and restart the process | No assumption that closing and reopening recovers |
| `EAGAIN` from `DQBUF` | Wait again with poll for a nonblocking fd | Blocking mode determined by the setting at open |
| ERROR flag | No use of that frame as a normal result | Distinction between `DQBUF` success and frame validity |
| EXPBUF fd handoff | Close the fd separately after the receiver finishes using it | Check of the fd value even when the return value is 0 |
| `STREAMON` failure | `STREAMOFF`, munmap, and `REQBUFS` with count 0 instead of repeating `STREAMON` | Return values of the release calls as well |
| Stop after `QBUF` only, before `STREAMON` | Release with `REQBUFS` count 0 and configure again before any new `QBUF` | `STREAMOFF` alone does not empty the pending list |
| Restart after stopping during capture | Set up again in this order: `STREAMOFF`, every munmap, `REQBUFS` with count 0, `S_FMT`, a new `REQBUFS`, QUERYBUF and mmap, `QBUF`, and `STREAMON` | `QBUF` right after the stop can fail with ENOMEM for cancelled buffers, and old completion records can remain even after setting up again, so test restart separately |
| Buffer release with count 0 | Request after `STREAMOFF` and every munmap | `EBUSY` while mappings or running state remain |
| Resolution change and reconfiguration | Call `STREAMOFF`, every munmap, `REQBUFS` with count 0, `S_FMT`, and a new `REQBUFS` in that order | `S_FMT` and `REQBUFS` with count above 0 do not guard against mappings or running state for you |

[Application features and integration paths](https://ttolsun.github.io/libcamera-sdd/en/index.html#key-features) · [Per-file control and shared pool](https://ttolsun.github.io/libcamera-sdd/en/v4l2-buffer-request-pool-developers.html)
