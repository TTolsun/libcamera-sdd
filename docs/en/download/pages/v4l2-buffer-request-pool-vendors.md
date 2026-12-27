# Connecting Existing V4L2 Applications to libcamera

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Suppose you want to connect a V4L2 capture application that already works well to a libcamera camera. `Running` it through libcamerify lets you try the application code as is. However, the way the application makes its calls must fall within what the compatibility layer supports.

<details open>
<summary>Terms in this document: V4L2, libcamera, libcamerify, fd, and 25 more</summary>

- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **libcamerify**: libcamerify is a script that runs an app with the V4L2 compatibility layer preloaded.
- **fd**: An fd is a number a program uses to refer to an open file or device.
- **MMAP**: A memory method that uses buffers allocated by the V4L2 driver.
- **Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.
- **USERPTR**: USERPTR is a method that uses app-provided memory for video buffers, and this compatibility layer does not support it.
- **DMA-BUF**: a Linux buffer object that shares the same memory between a device and a process through a file descriptor.
- **QUERYCTRL**: QUERYCTRL (VIDIOC_QUERYCTRL) is the V4L2 ioctl for querying control information, but it is not on this compatibility layer's supported list, so calling it on a camera fd opened through the layer fails with ENOTTY.
- **ioctl**: ioctl is a call a program uses to send setup or control requests to a device.
- **ENOTTY**: ENOTTY is the error the compatibility layer returns for an ioctl request it does not support.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **QUERYCAP**: QUERYCAP is a call that reports a device's driver name and capabilities.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **ENUMINPUT**: In this compatibility layer, ENUMINPUT (VIDIOC_ENUMINPUT) reports only one input, at index 0, with the camera type (V4L2_INPUT_TYPE_CAMERA) and the QUERYCAP card value as its name, and fails with `EINVAL` for any other index.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **`S_FMT`**: A V4L2 operation that sets the video format, which the compatibility layer checks and then applies through the Camera `configure()` function.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **`REQBUFS`**: `REQBUFS` is a call that requests video buffers, or asks to release them when the count is zero.
- **QUERYBUF**: QUERYBUF is a call that reports a buffer's length, offset, and state.
- **`QBUF`**: A V4L2 operation that queues a Buffer, which the compatibility layer attaches to a Request and either submits immediately or holds until streaming starts.
- **`DQBUF`**: `DQBUF` is the call an app uses to get back information about a finished video buffer.
- **EXPBUF**: EXPBUF is a call that asks for a separate fd so a video buffer can be shared with another component.
- **`STREAMON`**: A V4L2 operation that starts video streaming, for which the compatibility layer starts the Camera and then submits pending Requests.
- **`STREAMOFF`**: `STREAMOFF` is a call that asks video streaming to stop.
- **`EAGAIN`**: `EAGAIN` is an error that `DQBUF` can return on a nonblocking device when no frame is ready yet.
- **ERROR**: The ERROR flag marks a returned buffer whose frame has an error and should not be used as a good result.
- **ENOMEM**: An error code indicating that the required memory or Buffer could not be obtained.
- **`EBUSY`**: `EBUSY` is an error returned when a request cannot be handled in the current state. In the Android camera open path, it is passed up from a lower layer when the camera is not in the Available state or `PipelineHandler` fails to acquire the camera. In the V4L2 compatibility layer, for example, it can be returned when a file without buffer control calls `QBUF`, when `S_FMT` is called while a file with higher priority exists, or when `REQBUFS` with count 0 is called while mappings or streaming remain.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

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
