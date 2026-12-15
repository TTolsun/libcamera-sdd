# Why does the device need preparation when capture buffers already exist?

Review copy

## Memory allocation and device preparation are separate

Even after cam allocates capture buffers, the device must separately prepare to receive them.

```mermaid
flowchart TB
  v1["cam frame buffers"]
  v2["Device import preparation"]
  v3["Capture queue"]
  v1 -->|"Supplies buffers later"| v3
  v2 -->|"Prepares buffer management"| v3
```

It is easy to assume that allocating buffers also prepares the device, but cam allocates per-stream buffers and attaches them to requests before starting the camera, and the device prepares for import later. Import preparation itself does not allocate frame memory. Treating these as one responsibility cannot explain a state where memory is available but the device is not yet ready to receive it. Some applications provide buffers externally, so cam's allocation order does not apply in every case.

## The count passed to an active path

When the main path is active, the pipeline passes its stream's bufferCount to the path, which prepares to import that same number of buffers.

```mermaid
flowchart TB
  v1["Active main stream"]
  v2["Start main path"]
  v3["Import preparation"]
  v4["Inactive main path"]
  v5["Skip start call"]
  v6["Existing, active self stream"]
  v7["Start self path"]
  v1 -->|"Passes bufferCount"| v2
  v2 -->|"Passes the same count"| v3
  v4 -->|"Skips start"| v5
  v6 -->|"Passes its own bufferCount"| v7
  v7 -->|"Prepares using its own count"| v3
```

The self path also passes its stream's count only if the path exists and is active. Sensor size and RAW format support are separate conditions that narrow configuration candidates earlier; the full process by which those results are applied to the final stream configuration and device is not established here. When the dewarper is used, separately allocated ISP internal main path buffers use the minimum buffer count, so the passed count does not apply to all internal buffers.

## Import preparation and start

importBuffers requests the supplied count from the driver using DMABUF and, on success, creates a cache of the same size for index mapping.

```mermaid
flowchart TB
  v1["Import request"]
  v2["Cache creation"]
  v3["Import failure"]
  v4["Streaming start attempt"]
  v5["Running state"]
  v6["Preparation cleanup"]
  v1 -->|"Creates the cache if the <br/>driver request succeeds"| v2
  v1 -->|"Returns if a cache exists <br/>or the request fails"| v3
  v2 -->|"Attempts to start after <br/>preparation succeeds"| v4
  v4 -->|"Sets the state if start <br/>succeeds"| v5
  v4 -->|"Calls cleanup if start fails"| v6
```

If import fails, streaming does not start; if start fails, the prepared resources are released. Starting an already running path returns -EBUSY. When a cache already exists, the import implementation returns -EINVAL, unlike the -EBUSY stated in the comment. This scope does not establish how the requested count maps to actual driver resources or whether this path's success leads to the entire camera starting.

## When does a buffer return?

Once an actual buffer is queued to the capture device, the device can fill it with data and return it.

```mermaid
flowchart TB
  v1["Actual buffer"]
  v2["Queue buffer"]
  v3["Capture device"]
  v4["Return attempt"]
  v5["Returned buffer"]
  v6["No buffer"]
  v7["bufferReady"]
  v1 -->|"Supplies a buffer"| v2
  v2 -->|"Passes the index and file <br/>descriptor if conditions <br/>are met"| v3
  v3 -->|"Can return a filled buffer"| v4
  v4 -->|"Can return a buffer"| v5
  v4 -->|"Can return null"| v6
  v5 -->|"Emits a notification"| v7
```

queueBuffer obtains an index from the cache and passes the DMABUF file descriptor, but cannot queue the buffer if stopping is in progress, the cache is missing, or the plane count and contiguity conditions are not met. If dequeueBuffer returns null, bufferReady is not emitted. A buffer notification alone does not establish that the request is complete.

## Stopping and what to check next

A running path attempts to stop streaming, then releases buffer management resources.

```mermaid
flowchart TB
  v1["Running path"]
  v2["Stop attempt"]
  v3["Buffer management cleanup"]
  v4["Clear running state"]
  v5["Path not running"]
  v6["Immediate return"]
  v1 -->|"Attempts to stop"| v2
  v2 -->|"Calls cleanup regardless of <br/>success"| v3
  v3 -->|"Clears the state after <br/>cleanup"| v4
  v5 -->|"Returns without action when <br/>stop is called"| v6
```

Resource cleanup is called even if streamOff fails, so this flow alone cannot guarantee that streaming stopped successfully. When request completion is reported after the last buffer is filled is a separate question. In the next chapter, examine the conditions for submitting a request and for completing it after buffer completion.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
