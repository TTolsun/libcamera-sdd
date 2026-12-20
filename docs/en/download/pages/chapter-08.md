# Responsibility split between stream config, plane range, and completion state

Current edition · Human review pending

## Separating config struct from buffer allocation

Changing resolution or pixel format does not let you read the buffer memory range from the config struct. Config holds the requested values, and the range belongs to the separately created buffer.

```mermaid
flowchart TB
  v1["Stream config"]
  v2["Allocator"]
  v3["Camera export"]
  v4["Buffer list"]
  v5["Plane descriptor"]
  v1 -->|"Selects target stream"| v2
  v2 -->|"Delegates creation"| v3
  v3 -->|"Fills buffers"| v4
  v4 -->|"Holds planes"| v5
```

The config struct has pixel format, size, stride, frameSize, and buffer count, but no per-plane fd, offset, or length. Plane info is static information specified when buffers are created, and the docs say the plane count depends on pixel format. If the allocator finds a list already exists for the same stream, it leaves the existing entry untouched and returns -EBUSY. For a new stream, it delegates creation to the camera. If the delegated call returns a negative value, it deletes the entry it just created. On success, it returns the allocation count. So to re-allocate with the same allocator after changing format or size and reconfiguring, you must free the previous list first. If the list remains, -EBUSY is returned. Per the docs, allocation is allowed only after configure and while the camera is stopped, but the allocate body does not check this state directly. The rules that decide size and plane layout are inside the delegated call, and that body is not in the provided scope, so the effect of a format change on offset and length needs further confirmation. The allocator owns the buffers, so the caller must make sure not to erase buffers that queued, incomplete requests still use. The free function does not check whether buffers are in use.

## Invalid offset assertion and contiguity flag

If plane offsets are not filled in, an assertion fires during buffer creation. If offsets are not contiguous, the buffer is still created but only marked as non-contiguous.

```mermaid
flowchart TB
  v1["Plane iteration"]
  v2["Invalid offset assert"]
  v3["Compare cumulative offset"]
  v4["Compare fd"]
  v5["Compare inode"]
  v6["Mark non-contiguous"]
  v7["Accumulate length"]
  v8["Keep contiguous mark"]
  v9["Assert fails"]
  v1 -->|"Check each plane"| v2
  v2 -->|"If default invalid value"| v9
  v2 -->|"If valid"| v3
  v3 -->|"If different, stop iteration"| v6
  v3 -->|"If same"| v4
  v4 -->|"If same fd as first plane"| v7
  v4 -->|"If different fd"| v5
  v5 -->|"If inode differs"| v6
  v5 -->|"If inode matches"| v7
  v7 -->|"Move to next plane"| v1
  v1 -->|"If all planes pass"| v8
```

The default offset value is an invalid marker, so planes that were not initialized are subject to the assertion during iteration. However, whether the assert macro behaves this way, and whether it does so in release builds too, cannot be confirmed from the provided scope. Iteration stops at the first non-contiguous plane, so later planes are not checked in this constructor. To be contiguous, the first offset must be 0, and each offset must equal the cumulative sum of the preceding length. If fds differ but inodes match, planes are treated as the same dmabuf. Non-contiguous is not an error but just a flag value, and even a single plane with a non-zero offset is marked non-contiguous. The rule that planes must not overlap is in the docs, but the constructor does not check overlap separately. The function that reads inode returns 0 if fd is invalid. Per the code, if fstat fails, it logs Fatal and then returns 0. Whether execution continues after the Fatal log cannot be confirmed in this scope, so the outcome in this case remains unconfirmed. How the side that uses the contiguity flag behaves also cannot be confirmed in this scope.

## Metadata validity range set by completion status

Just because a buffer completed does not mean all its metadata can be trusted. Which fields are safe to read depends on status.

```mermaid
flowchart TB
  v1["Buffer completed"]
  v2["Success"]
  v3["Error"]
  v4["Cancelled"]
  v5["Startup stage"]
  v6["All fields valid"]
  v7["Only sequence and timestamp <br/>valid"]
  v8["Only status valid"]
  v9["Consumption not recommended"]
  v1 -->|"If status is FrameSuccess"| v2
  v1 -->|"If status is FrameError"| v3
  v1 -->|"If status is FrameCancelled"| v4
  v1 -->|"If status is FrameStartup"| v5
  v2 -->|"Trust fields"| v6
  v3 -->|"Other fields may be invalid"| v7
  v4 -->|"Other fields invalid"| v8
  v5 -->|"Fields valid but <br/>consumption not advised"| v9
```

The per-plane bytesused array is created with one entry per buffer plane, and it represents occupied bytes including line padding. For uncompressed formats it is the same every frame but may be smaller than buffer size. For compressed formats it can vary per frame. The docs use buffer size as the comparison target. The provided scope has no code that enforces upper bounds of per-plane length and bytesused, so bytesused being less than or equal to length is only an expectation. In error status, only sequence and timestamp can be trusted, and bytesused may be invalid. In cancelled status, you must not use any field other than status. Startup-stage frames carry a recommendation not to consume them, even if their fields are valid, due to quality. These values are valid only from the completion notification until the buffer is reused for a new request or deleted, so they must be read before reuse.

## Test and cam verification scope and limits

The provided tests compare only the number of successful frames under default settings. cam prints bytesused without checking buffer status.

```mermaid
flowchart TB
  v1["Request completion callback"]
  v2["Early return for cancelled <br/>request"]
  v3["Defer processing"]
  v4["Check limit"]
  v5["Early return"]
  v6["Print metadata"]
  v7["Signal exit"]
  v8["Reuse request"]
  v1 -->|"If request is cancelled"| v2
  v1 -->|"Otherwise defer to event <br/>loop"| v3
  v3 -->|"Start processing"| v4
  v4 -->|"If limit already reached"| v5
  v4 -->|"If below limit"| v6
  v6 -->|"If limit reached this time, <br/>signal then return"| v7
  v6 -->|"If limit not reached and <br/>sink does not hold it"| v8
```

The capture and buffer_import tests use the default VideoRecording config as is, so they do not check offset or bytesused when format and size change. These tests only check whether the FrameSuccess buffer count equals the RequestComplete request count. So if a request completes but a buffer in it is an error frame, the test can fail. cam skips cancelled requests but does not check buffer status within completed requests, and it prints bytesused. So values for error frames may be invalid. The order of reusing requests after reading them ties into the metadata validity window. If a sink holds a request, reuse happens in the release callback after the sink finishes processing. cam behavior depends on the config validation result. If Adjusted and --strict-formats is absent, it prints Camera configuration adjusted and proceeds with the adjusted config. If the option is present, it prints a rejection message, does not save the configuration, and the constructor returns. If Invalid, it aborts the same way regardless of the option. Also, if allocate is called per stream during the start stage and any call returns a negative value, it returns -ENOMEM regardless of the original error, whether -EBUSY or -EINVAL. Two things to check directly: first, read the point in the camera export implementation where format and size change into plane length. Second, find whether the completion path has code that compares bytesused with length.
