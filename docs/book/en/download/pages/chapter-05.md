# Why does the device still need preparation when capture buffers already exist?

Review copy

## Memory allocation and device preparation are separate

Even after cam has allocated capture buffers, the device must separately prepare to accept them.

```mermaid
flowchart TB
  v1["cam frame buffers"]
  v2["Device import preparation"]
  v3["Capture queue"]
  v1 -->|"Provides buffers later"| v3
  v2 -->|"Prepares to manage incoming <br/>buffers"| v3
```

It is easy to assume that allocating buffers also prepares the device, but cam allocates buffers for each stream and attaches them to requests before starting the camera, while the device prepares for import later. Import preparation itself does not allocate frame memory. Treating these as one responsibility cannot explain a state where memory is already allocated but the device is not yet ready to accept it. Some applications provide buffers externally, so cam's allocation sequence does not apply in every case.

## The count passed to an active path

When the main path is active, the pipeline passes the stream's bufferCount to the path, which prepares to import that many buffers.

```mermaid
flowchart TB
  v1["Active main stream"]
  v2["Main path start"]
  v3["Import preparation"]
  v4["Inactive main path"]
  v5["Start call skipped"]
  v6["Existing, active self stream"]
  v7["self path start"]
  v1 -->|"Passes bufferCount"| v2
  v2 -->|"Passes the same count"| v3
  v4 -->|"Skips start"| v5
  v6 -->|"Passes its own bufferCount"| v7
  v7 -->|"Prepares using its own count"| v3
```

The self path likewise passes its stream's count only if the path exists and is active. Sensor size and RAW format support are separate conditions that narrow the configuration candidates earlier; the full process by which those results affect the final stream configuration and device is not established here. When the dewarper is used, separately allocated ISP internal main path buffers use the minimum buffer count, so the passed count does not represent every internal buffer count.

## Why the buffer count is not overwritten with 4

Previously, rkisp1 unconditionally changed bufferCount to 4 when validating a stream configuration. A larger count specified by the user was not preserved, even if they intended to allocate that many frame buffers with FrameBufferAllocator.

To address this, validation was changed to preserve larger user-specified counts while maintaining a minimum of 4. In that change, a count below 4 was adjusted to 4 and the configuration marked adjusted. Currently, active paths prepare imports using each stream's bufferCount.

```mermaid
flowchart TB
  v1["Specified bufferCount"]
  v2["Previous validation"]
  v3["Revised validation"]
  v4["Set to 4"]
  v5["Preserve larger count"]
  v6["Adjust to at least 4"]
  v1 -->|"Uses previous validation"| v2
  v2 -->|"Always overwrites"| v4
  v1 -->|"Uses revised validation"| v3
  v3 -->|"Preserves counts above 4"| v5
  v3 -->|"Marks adjusted below 4"| v6
  v3 -->|"Keeps 4 unchanged"| v4
```

A stream's buffer count does not determine the scale of every operation. Currently, cam creates requests based on the smallest number of buffers allocated to any stream.

## Preparing imports and starting

importBuffers requests the supplied count from the driver using DMABUF and, on success, creates a cache of the same size for associating buffers with indices.

```mermaid
flowchart TB
  v1["Import request"]
  v2["Cache creation"]
  v3["Import failure"]
  v4["Streaming start attempt"]
  v5["Running state"]
  v6["Release preparation <br/>resources"]
  v1 -->|"Creates cache if the driver <br/>request succeeds"| v2
  v1 -->|"Returns failure if a cache <br/>exists or the request fails"| v3
  v2 -->|"Attempts to start after <br/>preparation succeeds"| v4
  v4 -->|"Sets running state if start <br/>succeeds"| v5
  v4 -->|"Calls cleanup if start fails"| v6
```

If import fails, streaming does not start; if starting fails, the prepared resources are released. Starting an already running path returns -EBUSY. When a cache already exists, the import implementation returns -EINVAL, unlike the -EBUSY stated in the comment. This scope does not establish how the requested count maps to actual driver resources or whether success on this path leads to the entire camera starting.

## When do buffers return?

When an actual buffer is queued to the capture device, the device can fill it with data and return it.

```mermaid
flowchart TB
  v1["Actual buffer"]
  v2["Queue buffer"]
  v3["Capture device"]
  v4["Dequeue attempt"]
  v5["Returned buffer"]
  v6["No buffer"]
  v7["bufferReady"]
  v1 -->|"Provides a buffer"| v2
  v2 -->|"Passes an index and file <br/>descriptor if conditions <br/>are met"| v3
  v3 -->|"Can return a filled buffer"| v4
  v4 -->|"Can return a buffer"| v5
  v4 -->|"Can return null"| v6
  v5 -->|"Emits a notification"| v7
```

queueBuffer obtains an index from the cache and passes DMABUF file descriptors, but cannot queue the buffer if stopping is in progress, the cache is absent, or plane count and contiguity requirements are not met. If dequeueBuffer returns null, bufferReady is not emitted. A buffer notification alone does not establish that the request has completed.

## Stopping and what to check next

A running path attempts to stop streaming, then releases buffer management resources.

```mermaid
flowchart TB
  v1["Running path"]
  v2["Stop attempt"]
  v3["Release buffer management"]
  v4["Clear running state"]
  v5["Path not running"]
  v6["Immediate return"]
  v1 -->|"Attempts to stop streaming"| v2
  v2 -->|"Calls cleanup regardless of <br/>success"| v3
  v3 -->|"Clears running state after <br/>cleanup"| v4
  v5 -->|"Returns without action when <br/>stop is called"| v6
```

Resource cleanup is called even if streamOff fails, so this flow alone cannot guarantee that streaming stopped successfully. When request completion is reported after the last buffer is filled is a separate question. The next chapter examines the conditions for submitting a request and for completing it after buffer completion.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`521177161a76`](https://github.com/TTolsun/libcamera-sdd/commit/521177161a76949e85a76ddebe0694db7545ae4f)

Automated checks only. Human review pending.
