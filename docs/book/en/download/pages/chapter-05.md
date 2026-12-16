# Frame Buffers and Capture Device Import Preparation

Review copy

## Separating Frame Memory from Device Preparation

Even when cam has frame buffers ready for capture, the capture device may not yet be ready to receive them.

```mermaid
flowchart TB
  v1["cam frame buffers"]
  v2["Device import preparation"]
  v3["Capture queue"]
  v1 -->|"Provides buffers later"| v3
  v2 -->|"Prepares to manage incoming <br/>buffers"| v3
```

Before starting the camera, cam allocates per-stream buffers and attaches them to requests; the device later prepares to import buffers. This preparation does not allocate frame memory, so the memory may already exist before the device is ready to receive it. Some applications provide buffers externally, so cam's allocation order does not apply in every case.

## Minimum and User-Defined Stream Buffer Counts

In older versions of rkisp1, validation always changed bufferCount to 4, even when a user specified more frame buffers for allocation by FrameBufferAllocator.

Validation was changed to ensure a minimum of 4 buffers while preserving larger user-specified counts.

```mermaid
flowchart TB
  v1["Specified bufferCount"]
  v2["Old validation"]
  v3["Changed validation"]
  v4["Set to 4"]
  v5["Preserve larger count"]
  v6["Adjust to minimum of 4"]
  v1 -->|"Uses old validation"| v2
  v2 -->|"Always overwrites"| v4
  v1 -->|"Uses changed validation"| v3
  v3 -->|"Preserves counts above 4"| v5
  v3 -->|"Marks adjusted if below 4"| v6
  v3 -->|"Preserves a count of 4"| v4
```

The changed validation adjusts values below 4 to 4 and marks the configuration as adjusted, while preserving values of 4 or higher. Each active path now prepares imports using its stream's bufferCount, but cam determines the number of requests to create from the smallest number of buffers allocated to any stream.

## Passing Buffer Counts to Active Paths

When starting an active main path, the pipeline passes its stream's bufferCount, and the path uses that count to prepare imports. The diagram below shows the conditions under which the main and self paths each pass a count.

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

If the main path is inactive, the start call is skipped. The self path passes its own stream's bufferCount and prepares using that count only if the path exists and is active.

The count passed does not represent the count of every internal buffer. When using the dewarper, the minimum buffer count is used for the separately allocated ISP internal main path buffers. Sensor size and RAW format support are separate conditions that narrow the configuration candidates earlier; the full process by which the result is applied to the final stream configuration and device is not established here.

## DMABUF Import and Streaming Startup

importBuffers requests the specified count from the driver using DMABUF and, on success, creates a cache of the same size for index mapping.

```mermaid
flowchart TB
  v1["Import request"]
  v2["Cache creation"]
  v3["Import failure"]
  v4["Streaming start attempt"]
  v5["Running state"]
  v6["Release prepared resources"]
  v1 -->|"Creates cache if the driver <br/>request succeeds"| v2
  v1 -->|"Returns failure if a cache <br/>exists or the request fails"| v3
  v2 -->|"Attempts to start after <br/>preparation succeeds"| v4
  v4 -->|"Sets running state if start <br/>succeeds"| v5
  v4 -->|"Releases resources if start <br/>fails"| v6
```

If import fails, no attempt is made to start streaming. If start fails after a successful import, the prepared resources are released; the path is set to running only if start succeeds.

Starting an already running path returns -EBUSY. When a cache already exists, the import implementation returns -EINVAL, although the comment says -EBUSY. This scope does not establish how the requested count translates to actual driver resources or whether this path's success leads to the entire camera starting.

## Buffer Queueing and Return Notifications

Once import preparation is complete, actual buffers can be queued to the capture device, which can fill and return them.

```mermaid
flowchart TB
  v1["Actual buffer"]
  v2["Queue buffer"]
  v3["Capture device"]
  v4["Return attempt"]
  v5["Returned buffer"]
  v6["No buffer"]
  v7["bufferReady"]
  v1 -->|"Provides a buffer"| v2
  v2 -->|"Passes index and file <br/>descriptor if conditions <br/>are met"| v3
  v3 -->|"Can return a filled buffer"| v4
  v4 -->|"Can return a buffer"| v5
  v4 -->|"Can return null"| v6
  v5 -->|"Emits a notification"| v7
```

queueBuffer obtains an index from the cache and passes the DMABUF file descriptor. It cannot queue the buffer if stopping is in progress, the cache is missing, or the plane count and contiguity conditions are not met.

When dequeueBuffer returns a buffer, a bufferReady notification is emitted; when it returns null, no notification is emitted. A notification that a buffer was returned does not by itself establish that the entire request is complete.

## Stopping a Path and Releasing Buffer Management

When stopping a running path, the code attempts to stop streaming and then releases buffer management resources.

```mermaid
flowchart TB
  v1["Running path"]
  v2["Stop attempt"]
  v3["Release buffer management"]
  v4["Clear running state"]
  v5["Non-running path"]
  v6["Return immediately"]
  v1 -->|"Attempts to stop"| v2
  v2 -->|"Calls release regardless of <br/>success"| v3
  v3 -->|"Clears running state after <br/>calling release"| v4
  v5 -->|"Returns without action on <br/>stop"| v6
```

For a running path, resource release is called even if streamOff fails, and the running state is cleared afterward. This flow alone therefore cannot guarantee that streaming stopped successfully. A path that is not running returns without further action.

When request completion is reported after the last buffer is filled must be verified separately. The next chapter examines request submission and the conditions for request completion after buffer completion.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`521177161a76`](https://github.com/TTolsun/libcamera-sdd/commit/521177161a76949e85a76ddebe0694db7545ae4f)

Automated checks only. Human review pending.
