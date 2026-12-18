# Why can't you immediately determine the valid frame range after changing the format and size?

Review copy

## Is the configured size the valid data size?

Even after changing the capture size, you cannot determine the size of valid frame data from the storage size alone.

```mermaid
flowchart TB
  v1["Stream configuration"]
  v2["Plane descriptors"]
  v3["Completion status"]
  v4["Frame metadata"]
  v1 -->|"Check the configured <br/>buffer#39;s storage"| v2
  v2 -->|"Distinguish storage <br/>capacity from usage"| v4
  v3 -->|"Determine field validity"| v4
```

The configuration includes the pixel format and size, but you must check the actual buffer's plane descriptors separately. Treating storage capacity and bytes used per frame as the same cannot explain why compressed data usage varies between frames or why uncompressed data can be smaller than the buffer.

## How does a configured stream get buffers?

When the camera is configured and stopped, allocating an active stream lets you inspect the list of successfully allocated buffers.

```mermaid
flowchart TB
  v1["Active stream"]
  v2["Allocation entry check"]
  v3["Duplicate error"]
  v4["Camera export"]
  v5["Failed entry removal"]
  v6["Buffer list"]
  v1 -->|"Request allocation"| v2
  v2 -->|"Return an error if an entry <br/>already exists"| v3
  v2 -->|"Request export for a new <br/>entry"| v4
  v4 -->|"Remove the entry if the <br/>result is negative"| v5
  v4 -->|"Provide buffers on success"| v6
```

The example session aborts if configuration validation reports an invalid configuration or an adjusted configuration with the strict option enabled. At startup, it allocates buffers for each stream and creates as many requests as the smallest buffer count. The allocator is optional, and external buffers may also be used. Applications must not delete buffers used by queued requests that have not yet completed. Allocator buffers become invalid when the corresponding stream is freed or the allocator is destroyed.

## How do you check plane storage ranges and contiguity?

Check each plane's fd, offset, and length in the buffer's planes, and compare both offsets and dmabufs to determine contiguity.

```mermaid
flowchart TB
  v1["Plane selection"]
  v2["Invalid offset check"]
  v3["Assertion failure"]
  v4["Expected offset comparison"]
  v5["dmabuf comparison"]
  v6["Noncontiguous; stop <br/>traversal"]
  v7["Next plane"]
  v8["Contiguous result"]
  v1 -->|"Check the offset"| v2
  v2 -->|"Fail the assertion if the <br/>offset is invalid"| v3
  v2 -->|"Compare if the offset is <br/>valid"| v4
  v4 -->|"Stop and skip later checks <br/>if the first offset is not <br/>0 or a later offset differs <br/>from the sum of preceding <br/>lengths"| v6
  v4 -->|"Compare dmabufs if the <br/>offset matches"| v5
  v5 -->|"Stop and skip later checks <br/>if the dmabuf differs"| v6
  v5 -->|"Continue if the dmabuf <br/>matches and planes remain"| v7
  v7 -->|"Check the next offset"| v2
  v5 -->|"Mark contiguous if the <br/>dmabuf matches and this is <br/>the last plane"| v8
```

The offset is the position from the start of the dmabuf and must be set to an actual value instead of the default invalid value. For example, if the first offset is 0 and its length is 100, the next offset must be 100 and use the same dmabuf for the planes to be considered contiguous. An offset of 120 is noncontiguous even with the same dmabuf. Different fds are treated as the same dmabuf if their inodes match. The constructor asserts that visited planes have valid offsets, but stops when it finds a discontinuity, so it does not guarantee that later planes are checked. It also does not verify that all planes are nonoverlapping. Plane regions must not overlap, but noncontiguous layouts are allowed.

## What can you read for each completion status?

After completion, you must assess the validity of frame data and metadata separately based on the status.

```mermaid
flowchart TB
  v1["Buffer completion"]
  v2["Status check"]
  v3["Success: data and all <br/>fields valid"]
  v4["Error: data invalid, some <br/>fields valid"]
  v5["Cancelled: only status valid"]
  v6["Startup: metadata valid"]
  v7["Reuse or deletion"]
  v1 -->|"Check the status"| v2
  v2 -->|"Identify FrameSuccess"| v3
  v2 -->|"For FrameError, treat <br/>sequence and timestamp as <br/>valid; other fields may be <br/>invalid"| v4
  v2 -->|"Identify FrameCancelled"| v5
  v2 -->|"For FrameStartup, treat <br/>other metadata as valid, <br/>but consuming the image is <br/>not recommended"| v6
  v3 -->|"End the validity period of <br/>dynamic information"| v7
  v4 -->|"End the validity period of <br/>dynamic information"| v7
  v5 -->|"End the validity period of <br/>dynamic information"| v7
  v6 -->|"End the validity period of <br/>dynamic information"| v7
```

With FrameSuccess, the frame data and all metadata are valid. With FrameError, the frame data is invalid; sequence and timestamp are valid, but other fields, including bytesused, may be invalid. With FrameCancelled, the data is invalid and only status is valid. With FrameStartup, capture succeeds and the other metadata is valid, but consuming the image is not recommended because of image quality. Dynamic metadata remains valid from buffer completion until the buffer is reused in a new request or deleted. A valid bytesused includes line padding. It may vary between frames for compressed formats and is constant for uncompressed formats, but may be smaller than the buffer size. This excerpt alone does not establish an inequality between bytesused and length for each plane or whether one is checked.

## What do the tests and reuse paths check?

The completion count tests do not validate plane ranges or metadata by status. The reuse path has separate checks for processing and queue limits.

```mermaid
flowchart TB
  v1["Pre-processing limit check"]
  v2["Return without processing <br/>or signaling"]
  v3["Sink processing and <br/>completion count increment"]
  v4["Post-processing limit check"]
  v5["Completion signal and return"]
  v6["Sink retention check"]
  v7["Immediate reuse"]
  v8["Reuse in sinkRelease"]
  v9["Queue limit check"]
  v10["Return 0 without queueing"]
  v11["Camera queue call"]
  v1 -->|"Return if the limit is <br/>nonzero and the completion <br/>count is at least the limit"| v2
  v1 -->|"Process if the limit is 0 <br/>or has not been reached"| v3
  v3 -->|"Increment the completion <br/>count, then check the limit"| v4
  v4 -->|"Signal completion and <br/>return if the nonzero limit <br/>has been reached"| v5
  v4 -->|"Check sink retention if the <br/>limit is 0 or has not been <br/>reached"| v6
  v6 -->|"Reuse immediately if the <br/>sink does not retain the <br/>request"| v7
  v6 -->|"Reuse retained requests in <br/>sinkRelease"| v8
  v7 -->|"Check before queueing"| v9
  v8 -->|"Check before queueing"| v9
  v9 -->|"Return if the limit is <br/>nonzero and the queue count <br/>is at least the limit"| v10
  v9 -->|"Call the camera queue if <br/>the limit is 0 or the queue <br/>count is below the limit"| v11
```

The two tests count successful buffers and completed requests and reuse completed requests. The target is twice the actual allocated buffer count in the capture test and twice the configured buffer count in the import test. Reaching the target exactly does not by itself exit the loop. No actual execution results are provided, and the requeue return value is not checked. A separate cam session immediately ignores cancelled completed requests and defers the remaining processing to the event loop. If the processing limit is nonzero and has already been reached, it returns without processing or signaling completion. If the limit is reached after processing, it signals completion and returns regardless of whether the sink retains the request. Otherwise, it immediately reuses requests not retained by the sink and reuses retained requests in sinkRelease. If the queue limit is nonzero and the queue count has reached it, the session returns 0 without calling the camera queue. cam prints metadata without checking individual buffer statuses, so on the next capture, check the completion status first, then inspect each plane's descriptor together with its valid bytesused.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
