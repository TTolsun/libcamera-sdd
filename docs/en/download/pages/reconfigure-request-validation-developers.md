# Request Validity after Reconfiguration Failure

Review copy

English translation · human review pending. Review states below refer to the Korean source.

After capturing with configuration A and then failing while applying configuration B, a Request for A may still pass the checks. Do not conclude from acceptance alone that the settings and Objects of A can still be used safely.

<details open>
<summary>Terms in this document: Request, Stream, pipeline handler, Thread, and 19 more</summary>

- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from `Camera::queueRequest` does not mean processing has finished, so check the completion result separately.
- **Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **`EACCES`**: `Camera::queueRequest` returns `-EACCES` without queuing the Request when the camera is not in the `Running` state. It checks for disconnection first, however, and returns `-ENODEV` if the camera is disconnected.
- **`EINVAL`**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **LOG**: A macro that records a message at a given severity, where Fatal severity aborts the process regardless of whether NDEBUG is defined, unlike a debug assertion.
- **ASSERT**: A debug assertion macro that logs a Fatal message and aborts the process when its condition is `false`, but does not evaluate the condition in builds that define NDEBUG.
- **NDEBUG**: A build macro that, when defined, disables ASSERT debug checks but does not disable the Fatal abort behavior of LOG.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **`S_FMT`**: A V4L2 operation that sets the video format, which the compatibility layer checks and then applies through the Camera `configure()` function.
- **`QBUF`**: A V4L2 operation that queues a Buffer, which the compatibility layer attaches to a Request and either submits immediately or holds until streaming starts.
- **`STREAMON`**: A V4L2 operation that starts video streaming, for which the compatibility layer starts the Camera and then submits pending Requests.
- **`EBUSY`**: `EBUSY` is an error returned when a request cannot be handled in the current state. In the Android camera open path, it is passed up from a lower layer when the camera is not in the Available state or `PipelineHandler` fails to acquire the camera. In the V4L2 compatibility layer, for example, it can be returned when a file without buffer control calls `QBUF`, when `S_FMT` is called while a file with higher priority exists, or when `REQBUFS` with count 0 is called while mappings or streaming remain.
- **EXDEV**: EXDEV is an error code indicating here that a Request was submitted to a Camera other than the one that created it.
- **EEXIST**: The error code used when an operation is rejected because of an item that already exists.
- **ENOMEM**: An error code indicating that the required memory or Buffer could not be obtained.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

`Camera::configure()` replaces the active Stream list after the Handler successfully applies the configuration. `queueRequest()` checks the camera state, ownership, Request status and settings list, and Buffers, then checks whether each Buffer's Stream Pointer is in the active list.

The following test-double scenario shows the limits of the internal checks. Do not try it on a real device.

If configuration fails at the Handler stage, A's Streams may remain in the list. Therefore, even if `configure()` for B fails after `stop()`, a Request for A may pass the checks if `start()` succeeds again and the Request is prepared again and submitted.

An identical Stream Pointer does not reveal whether the size or Format has changed, and some of B's settings may already have been applied to the device. Passing the checks therefore does not mean that use is safe.

To resume safely, wait until `configure()` returns 0 for the configuration you will use, then prepare new Buffers and Requests with that configuration's Streams. Submit only after `start()` has also succeeded.

[Configuration and Request Lifetimes · Camera](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Check points met by a Request of A](#d1-fig-developers-validity)

[Request handling and recovery](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html)

## Conditions behind submitting as is

Assume that `configure()` for B fails in the pipeline handler after `stop()` on the Camera has finished. The pipeline handler is responsible for configuration and capture for each device type, and a Camera that succeeded with A remains in the `Configured` state after this failure.

The `Configured` state only means that the state check of a `start()` call can be passed, not that start succeeds or that the A device settings are preserved. The submission analysis below is an assumption for reading the code decisions, not a procedure for reusing old objects on a real device.

## Order of preceding checks in queueRequest

`queueRequest()` does not check `activeStreams_` first. An error returned by an earlier check therefore cannot show whether the Stream of A remains.

Even when all preceding checks pass and 0 is returned, this means that the request was handed to the handler thread. If device submission fails afterward, the Request may be cancelled.

### <a id="d1-fig-developers-validity"></a>Check points met by a Request of A

If a request is submitted without calling `start()` after A is stopped, a connected Camera returns `-EACCES` at the state check. Even assuming that `start()` succeeded, submitting a completed or cancelled Request without `reuse()` returns `-EINVAL` at the `Pending` check.

If `reuse()` and Buffer setup are done and every other condition is met, the Request may be accepted with a return value of 0 because the Stream of A remains in `activeStreams_` after the handler failure. This acceptance does not guarantee that the objects of A are valid or safe.

> Check points met by a Request of A  
> Connection and running check  
> A disconnected Camera returns `-ENODEV`, and a Camera  
> that is not running returns `-EACCES`.  
> 1  
> State  
> Creating Camera check  
> A Request created by another Camera returns `-EXDEV`.  
> 2  
> Owner  
> `Pending` and controls check  
> A status other than `Pending`, or a different base map  
> for controls, returns `-EINVAL`.  
> 3  
> Request  
> Buffer presence check  
> A Request without any Buffer returns `-EINVAL`.  
> 4  
> Buffer  
> Stream address lookup  
> A Stream pointer missing from `activeStreams_` returns  
> `-EINVAL`.  
> 5  
> Stream  
> Immediately after stop, the first check rejects the request. Later  
> checks assume start succeeded and earlier checks passed.  
> v1 · State · Connection and running check · A disconnected Camera returns `-ENODEV`, and a Camera that is not running returns `-EACCES`.  
> v2 v1 → v2 · Owner · Creating Camera check · A Request created by another Camera returns `-EXDEV`. · v1\>v2  
> v3 v2 → v3 · Request · `Pending` and controls check · A status other than `Pending`, or a different base map for controls, returns `-EINVAL`. · v2\>v3  
> v4 v3 → v4 · Buffer · Buffer presence check · A Request without any Buffer returns `-EINVAL`. · v3\>v4  
> v5 v4 → v5 · Stream · Stream address lookup · A Stream pointer missing from `activeStreams_` returns `-EINVAL`. · v4\>v5

## State changes by failure point

After passing the state check, `configure()` clears the Stream pointers of the input configuration and revalidates it. An `Adjusted` revalidation result is also rejected, and because input values may have been adjusted, the failed object is not regarded as the valid configuration of A.

After `setFormat()` succeeds, UVC returns `-EINVAL` if the returned format differs from the request. The function does not restore the previous format, so the A settings held by the Camera may differ from the device's actual format. UVC is a specification for USB video devices.

If the handler succeeds but does not attach a Stream, LOG(Camera, Fatal) leads to `std::abort()`. The list cleanup and `-EINVAL` return written after it in the code are not reached in this execution, and NDEBUG, which disables ASSERT, is not the same mechanism as LOG(Fatal).

| Failure point | Camera state | `activeStreams_` | Input configuration and result |
| --- | --- | --- | --- |
| Connection or state check | Existing state | No update | Return before pointer reset |
| Revalidation | Acquired or `Configured` | No update | Pointer reset and possible value adjustment |
| Handler error | Acquired or `Configured` | No update | Possible change of some values or pointers |
| Missing Stream after success | Process termination | No later observation possible | Fatal log |

### Update boundary inside configure

> Update boundary inside configure  
> State condition check  
> Only a connected Camera in the Acquired or `Configured`  
> state proceeds.  
> 1  
> Entry  
> Stream pointer removal  
> The Stream links of the input configuration are  
> changed to `nullptr`.  
> 2  
> Reset  
> Input configuration revalidation  
> Only a `Valid` result is passed to the handler.  
> 3  
> Validate  
> Handler configuration  
> A nonzero value is returned to the caller unchanged.  
> 4  
> Apply  
> Active list replacement  
> The list and configuration are filled with the Stream  
> objects of the successful handler, then the state  
> changes to `Configured`.  
> 5  
> Update  
> The success path after passing the state check; an intermediate failure  
> does not reach the later Camera state update.  
> v1 · Entry · State condition check · Only a connected Camera in the Acquired or `Configured` state proceeds.  
> v2 v1 → v2 · Reset · Stream pointer removal · The Stream links of the input configuration are changed to `nullptr`. · v1\>v2  
> v3 v2 → v3 · Validate · Input configuration revalidation · Only a `Valid` result is passed to the handler. · v2\>v3  
> v4 v3 → v4 · Apply · Handler configuration · A nonzero value is returned to the caller unchanged. · v3\>v4  
> v5 v4 → v5 · Update · Active list replacement · The list and configuration are filled with the Stream objects of the successful handler, then the state changes to `Configured`. · v4\>v5

## Object differences versus configuration differences

Even assuming that A and B use different Stream objects, a failed B handler does not newly register the B object in `activeStreams_`. Cases where B succeeds and fails must be separated to read correctly why a Request of A is rejected.

If the same Stream pointer is attached again in B, the ownership check cannot distinguish the configuration change. For example, the UVC success path attaches the same stream\_ object, but this fact is no evidence that the Buffer of A fits the size and format of B.

| Assumption | Stream lookup for A | Limit of interpretation |
| --- | --- | --- |
| Successful B configuration with a different object | `-EINVAL` | Conditional on passing the preceding checks |
| Failed B handler with a different object | Pass possible | Previous list remaining |
| Successful B configuration with the same object | Pass possible | No size or format comparison |
| Failed B handler with the same object | Pass possible | Uncertainty of actual device settings |

## State and error conversion in the compatibility layer

If the `S_FMT` call fails, do not call `QBUF` until a new configuration succeeds and Buffers are allocated again. Check this counterexample only on a test double.

`configure()` in `V4L2Camera` changes the internal config\_ to the new value before calling the Camera and does not restore the previous value on failure. If the UVC handler fails, the Stream in the internal configuration may be `nullptr`.

If `QBUF` is then called while the previous Buffers are still allocated, `qbuf()` may read an empty Buffer list out of bounds before `addBuffer()` performs its checks, and the process may crash.

In `S_FMT`, V4L2CameraProxy converts every `configure()` error from vcam\_ to `-EINVAL` and finally sets errno to `EINVAL`. Errors from earlier acquisition or format checks follow different paths, so not every `EINVAL` from `S_FMT` is classified as the same cause.

In `streamOn()`, the running flag remains set even if submission of pending Request objects fails partway after a successful `start()`. The next `STREAMON` may return 0, so do not interpret this as acceptance of all pending Request objects.

| Call boundary | Result before conversion | Category delivered to the app |
| --- | --- | --- |
| `configure()` in `S_FMT` | Negative error | `EINVAL` |
| `start()` or submission in `STREAMON` | `-EACCES` | `EBUSY` |
| Submission in `QBUF` | `-EACCES` | `EBUSY` |
| Submission in `STREAMON` or `QBUF` | `-EXDEV` or `-EINVAL` | Kept as EXDEV and `EINVAL` respectively |
| `addBuffer()` in `QBUF` | `-EEXIST` or another negative error returned by `addBuffer()` | ENOMEM |

## Code reading to narrow down the cause

First confirm the `configure()` return value and failure point, then identify which check in `queueRequest()` fails first.

When the libcamera API is called directly, the `-EINVAL` from `addBuffer()` rejecting a `nullptr` Stream is not a result of reaching the Stream lookup in `queueRequest()`. `QBUF` on the V4L2 compatibility path may access an empty Buffer list before reaching that rejection, so do not interpret it the same way.

When making changes, wait for the new `configure()` to succeed, then build Buffer and Request objects using `stream()` from that configuration. For further background, see revalidation in chapter 4, partial application in chapter 6, submission in chapter 9, and reuse in chapter 10.

[Validation of added configurations and configure rechecks](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html#dev-configure-revalidation) · [Settings left after configuration failure](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html#dev-state-after-configure-failure) · [Head request preparation and submission queues](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html#queue) · [Resubmission failure by immediate rejection or cancellation after acceptance](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html#resubmit-failure) · [Point at which request resumption is allowed](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html#validity)

[Per-file control and shared pool](https://ttolsun.github.io/libcamera-sdd/en/v4l2-buffer-request-pool-developers.html)
