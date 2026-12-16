# Frame Buffers and Capture Device Import Preparation

Review copy

## Separating Frame Memory from Device Preparation

Even after cam allocates buffers for capture, the device must prepare separately to accept them.

```mermaid
flowchart TB
  v1["cam frame buffers"]
  v2["Device import preparation"]
  v3["Capture queue"]
  v1 -->|"Provides buffers later"| v3
  v2 -->|"Prepares to manage incoming <br/>buffers"| v3
```

Allocating buffers may seem to complete device preparation, but cam allocates per-stream buffers and attaches them to requests before starting the camera, while the device prepares for import later. Import preparation itself does not allocate frame memory. Treating these responsibilities as one cannot explain a state where memory is available but the device is not yet ready to accept it. Some applications provide buffers externally, so cam's allocation order does not apply in every case.

## Minimum and User-Defined Stream Buffer Counts

Previously, rkisp1 always changed bufferCount to 4 when validating a stream configuration. A larger count specified by the user for allocation with FrameBufferAllocator was not preserved.

To address this, validation was changed to preserve larger user-specified counts while maintaining a minimum of 4. That change adjusted counts below 4 to 4 and marked the configuration as adjusted. Current active paths prepare for import using each stream's bufferCount.

```mermaid
flowchart TB
  v1["Specified bufferCount"]
  v2["Previous validation"]
  v3["Validation after the change"]
  v4["Set to 4"]
  v5["Preserve larger count"]
  v6["Adjust to minimum of 4"]
  v1 -->|"Uses previous validation"| v2
  v2 -->|"Always overwrites"| v4
  v1 -->|"Uses validation after the <br/>change"| v3
  v3 -->|"Preserves counts above 4"| v5
  v3 -->|"Marks adjusted if below 4"| v6
  v3 -->|"Keeps 4 unchanged"| v4
```

A stream's buffer count does not determine the scale of every operation. Currently, cam creates requests based on the smallest number of buffers allocated to any stream.

## Passing Buffer Counts to Active Paths

When the main path is active, the pipeline passes its stream's bufferCount to the path, which prepares to import the same number of buffers.

```mermaid
flowchart TB
  v1["Active main stream"]
  v2["Start main path"]
  v3["Import preparation"]
  v4["Inactive main path"]
  v5["Skip start call"]
  v6["Existing and active self <br/>stream"]
  v7["Start self path"]
  v1 -->|"Passes bufferCount"| v2
  v2 -->|"Passes the same count"| v3
  v4 -->|"Skips start"| v5
  v6 -->|"Passes its own bufferCount"| v7
  v7 -->|"Prepares using its own count"| v3
```

The self path also receives its own stream's count only when it exists and is active. Sensor size and RAW format support are separate conditions that narrow configuration candidates earlier; the full process by which the result is applied to the final stream configuration and device is not established here. When using the dewarper, separately provisioned ISP internal main path buffers use the minimum buffer count, so the passed count does not represent every internal buffer count.

## DMABUF Import and Streaming Start

importBuffers requests the supplied count from the driver using DMABUF and, on success, creates a cache with the same number of entries for index association.

```mermaid
flowchart TB
  v1["Import request"]
  v2["Cache creation"]
  v3["Import failure"]
  v4["Streaming start attempt"]
  v5["Running state"]
  v6["Release prepared resources"]
  v1 -->|"Creates cache if the driver <br/>request succeeds"| v2
  v1 -->|"Returns if a cache exists <br/>or the request fails"| v3
  v2 -->|"Attempts start after <br/>preparation succeeds"| v4
  v4 -->|"Sets running state if start <br/>succeeds"| v5
  v4 -->|"Releases resources if start <br/>fails"| v6
```

If import fails, streaming is not started; if starting fails, the prepared resources are released. Starting an already running path returns -EBUSY. When a cache already exists, the import implementation returns -EINVAL, although the comment says -EBUSY. This scope does not establish how the requested count maps to actual driver resources or whether success on this path leads to the entire camera starting.

## Buffer Queueing and Return Notification

When an actual buffer is queued to the capture device, the device can fill it with data and return it.

```mermaid
flowchart TB
  v1["Actual buffer"]
  v2["Queue buffer"]
  v3["Capture device"]
  v4["Return attempt"]
  v5["Returned buffer"]
  v6["No buffer"]
  v7["bufferReady"]
  v1 -->|"Provides buffer"| v2
  v2 -->|"Passes index and file <br/>descriptors if conditions <br/>are met"| v3
  v3 -->|"Can return a filled buffer"| v4
  v4 -->|"Can return a buffer"| v5
  v4 -->|"Can return null"| v6
  v5 -->|"Emits notification"| v7
```

queueBuffer obtains an index from the cache and passes the DMABUF file descriptors, but it cannot queue the buffer if the device is stopping, the cache is absent, or the plane count and contiguity conditions are not met. If dequeueBuffer returns null, bufferReady is not emitted. A buffer notification alone does not establish that a request has completed.

## Stopping a Path and Releasing Buffer Management

A running path attempts to stop streaming and then releases buffer management resources.

```mermaid
flowchart TB
  v1["Running path"]
  v2["Stop attempt"]
  v3["Release buffer management"]
  v4["Clear running state"]
  v5["Path not running"]
  v6["Return immediately"]
  v1 -->|"Attempts to stop streaming"| v2
  v2 -->|"Calls release regardless of <br/>success"| v3
  v3 -->|"Clears running state after <br/>release"| v4
  v5 -->|"Returns without work on stop"| v6
```

Because resource release is called even if streamOff fails, this flow alone cannot guarantee that streaming stopped successfully. When request completion is reported after the last buffer is filled is a separate question. See the next chapter for the conditions for submitting a request and completing it after buffer completion.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`521177161a76`](https://github.com/TTolsun/libcamera-sdd/commit/521177161a76949e85a76ddebe0694db7545ae4f)

Automated checks only. Human review pending.
