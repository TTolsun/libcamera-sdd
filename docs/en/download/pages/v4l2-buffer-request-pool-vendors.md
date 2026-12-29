# Connecting Existing V4L2 Applications to libcamera

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Suppose you want to connect a V4L2 capture application that already works well to a libcamera camera. `Running` it through libcamerify lets you try the application code as is. However, the way the application makes its calls must fall within what the compatibility layer supports.

[Connection Paths from Apps to Cameras](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-stack) · [Capture Flow on One Original fd](#d1-fig-vendors-normal-capture-flow)

## Call Sites to Check First in the Application

The compatibility layer intercepts the open and openat families of C library calls. A connection is made only if the device number of the opened node is listed in the SystemDevices property of a camera.

If no camera matches, the real device is opened as is, and the libcamerify -d log shows a No camera found for message with the path. Code that duplicates an fd with dup2 or fcntl is not intercepted and should be avoided.

First look at the code where the application opens the device. If it is not connected, check the message and path in the libcamerify -d log.

The supported scope is single-planar VIDEO_CAPTURE, MMAP memory, and one Stream. An application that needs USERPTR, DMABUF input, multiplanar capture, or multiple Streams cannot be connected as is.

An ioctl that is not on the supported list, including control calls such as QUERYCTRL, G_CTRL, and S_CTRL, fails with ENOTTY. If you must have such features, consider an implementation that uses the libcamera API directly.

Compare the ioctl calls your application uses with the supported list below.

The compatibility layer is built when the meson v4l2 option is not disabled. The default is auto; to enable it explicitly, specify -Dv4l2=enabled.

After installation, run the application by placing its launch command after libcamerify -d. The -d option turns on compatibility layer logging.

A successful launch alone does not confirm the connection. Check that the driver value from QUERYCAP is libcamera.

A successful open or QUERYCAP does not guarantee that the camera was acquired, and the application cannot detect the failure from these return values alone.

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

Even if you request four buffers from `REQBUFS`, the returned count may differ. Base the application's loops and array sizes on the returned count. When passing image data to another part of the application, perform `QBUF` and release only after that use has finished.

Do not determine the cause from a single error code, but check the compatibility layer log as well.

Restarting after a stop and changing resolution must be tested separately using the actual call sequence of the application.

If you stop while completions have not been received, the old completion records can remain even after buffers are allocated again. The first `DQBUF` after a restart can reflect an old result, and if the new count is smaller there is a risk of going outside an internal array.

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
