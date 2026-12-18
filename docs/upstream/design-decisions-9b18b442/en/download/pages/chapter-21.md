# Does the request complete if two streams write to the same file and one plane write fails?

Review copy

## Why does the request remain complete if a file write fails?

Even if a plane write fails, the status of the already completed request does not change, and the file sink returns synchronous completion.

```mermaid
flowchart TB
  v1["Camera completion <br/>notification"]
  v2["Cancellation check"]
  v3["Event loop processing"]
  v4["Existing capture limit check"]
  v5["File output attempt"]
  v6["Write error"]
  v7["Synchronous completion <br/>return"]
  v1 -->|"Passes notification"| v2
  v2 -->|"Schedules if not cancelled"| v3
  v3 -->|"Checks limit"| v4
  v4 -->|"Attempts output if below <br/>limit"| v5
  v5 -->|"Logs failure"| v6
  v6 -->|"Returns regardless of <br/>output result"| v7
  v5 -->|"Returns on success too"| v7
```

If two streams with the same name and sequence write to the same file and one plane write fails, the request might appear to fail too. But the camera reports completion first, and the event loop checks the existing capture limit before outputting a request that was not cancelled. A write error is logged and stops the plane loop for that buffer, but it does not change the request status or propagate failure to the later reuse decision. Successful file output and synchronous sink completion are separate outcomes.

## How is the filename determined for matching names?

Only the first # is replaced by the stream name and buffer sequence, so matching names and sequences collide.

```mermaid
flowchart TB
  v1["First #35; in pattern"]
  v2["Name and sequence"]
  v3["Remaining #35; characters"]
  v4["Binary file"]
  v5["Truncate on open"]
  v1 -->|"Replaces"| v2
  v1 -->|"Leaves unchanged"| v3
  v2 -->|"Creates filename"| v4
  v3 -->|"Remains in filename"| v4
  v4 -->|"Applies on open"| v5
```

For example, if two buffers have the same name and sequence 7, the pattern out-## produces out-name-000007# for both. In the binary path, a later successful open of the same file truncates its existing contents. Different sequences produce different filenames, and names generated directly by the session include the stream index.

## What changes if the substitution character is omitted?

If a binary pattern has no substitution character, each output appends to the same file.

```mermaid
flowchart TB
  v1["Pattern without <br/>substitution character"]
  v2["Same file"]
  v3["Open in append mode"]
  v4["Plane write"]
  v1 -->|"Specifies"| v2
  v2 -->|"Opens in append mode"| v3
  v3 -->|"Attempts write on success"| v4
```

In this case, the stream name and sequence do not appear in the filename. Even in append mode, a failed write can leave partial data. This opening rule does not apply to DNG or PPM.

## How far does processing continue after a plane write fails?

The remaining planes of the current buffer are skipped and the file is closed, but output for the next stream is still attempted.

```mermaid
flowchart TB
  v1["Plane size comparison"]
  v2["Limited length"]
  v3["Single write"]
  v4["Expected length"]
  v5["Next plane"]
  v6["Error or short write"]
  v7["File close"]
  v8["Next stream"]
  v1 -->|"Selects smaller value"| v2
  v2 -->|"Requests write"| v3
  v3 -->|"Returns matching length"| v4
  v4 -->|"Continues if planes remain"| v5
  v5 -->|"Compares sizes"| v1
  v4 -->|"Closes after last plane"| v7
  v3 -->|"Fails or returns a shorter <br/>length"| v6
  v6 -->|"Stops loop and closes file"| v7
  v7 -->|"Outputs next stream if <br/>present"| v8
```

For each plane, the code writes the smaller of bytesused and the mapping size once, logging a warning if bytesused exceeds the mapping size. A negative return or short write stops the loop without retry or rollback, so previously written data may remain. The mapping size used in the comparison is converted to unsigned int. If opening the file fails, plane writes never begin.

## When is the request reused?

After the file sink completes synchronous processing, the session reuses the request and attempts to queue it if the capture limit has not been reached.

```mermaid
flowchart TB
  v1["Completion notification"]
  v2["Cancellation check"]
  v3["Event loop processing"]
  v4["Existing limit check"]
  v5["Sink processing"]
  v6["New limit check"]
  v7["Request reuse"]
  v8["Queue limit check"]
  v9["Completion signal"]
  v10["Sink completion callback"]
  v11["Return before output"]
  v1 -->|"Receives notification"| v2
  v2 -->|"Schedules if not cancelled"| v3
  v2 -->|"Returns if cancelled"| v11
  v3 -->|"Checks limit"| v4
  v4 -->|"Returns if already reached"| v11
  v4 -->|"Processes if below limit"| v5
  v5 -->|"Checks after receiving <br/>processing result"| v6
  v6 -->|"Signals if limit reached"| v9
  v6 -->|"Reuses if below limit and <br/>synchronously complete"| v7
  v5 -->|"Signals when asynchronous <br/>sink completes"| v10
  v10 -->|"Reuses regardless of limit"| v7
  v7 -->|"Requests queueing"| v8
```

Cancelled requests and requests for which the limit was already reached before processing return before output. A file write failure does not change the sink's true return, but if this processing reaches the limit, the session signals completion and returns immediately. If another sink returns false, the request is not immediately reused; that sink's completion callback may reuse the request and attempt to queue it regardless of whether the limit has been reached. On either path, a separate queue limit check can prevent actual queueing, and the caller does not check the queue function's return value. The common contract states that an asynchronous sink must release requests synchronously when stopped.

## Where do output preparation and format-specific inputs diverge?

After adding a buffer, the session requests a read-only mapping, and the file sink passes format-specific inputs to the writer.

```mermaid
flowchart TB
  v1["Buffer addition"]
  v2["Mapping request"]
  v3["Read-only Image"]
  v4["Format selection"]
  v5["DNG inputs"]
  v6["PPM inputs"]
  v7["Binary inputs"]
  v1 -->|"Requests mapping on success"| v2
  v2 -->|"Creates and stores Image"| v3
  v3 -->|"Uses for output"| v4
  v4 -->|"Passes inputs for DNG"| v5
  v4 -->|"Passes inputs for PPM"| v6
  v4 -->|"Passes inputs for other <br/>formats"| v7
```

The DNG writer receives the camera, stream configuration, request metadata, buffer, and first plane pointer. The PPM writer receives the stream configuration and first plane span. Negative results from both writers are logged but not propagated to the request result. Mapping creation is checked only by asserting that it is not null and does not return a recoverable error; if adding the buffer fails, mapping is not attempted.

## Who checks for setup failures?

The session checks for failure to set a nonempty file pattern and for a negative result from sink configuration.

```mermaid
flowchart TB
  v1["File option check"]
  v2["Pattern setup"]
  v3["Setup result check"]
  v4["Sink configuration"]
  v5["Configuration result check"]
  v1 -->|"Sets pattern if nonempty"| v2
  v2 -->|"Returns result"| v3
  v3 -->|"Configures on success"| v4
  v4 -->|"Returns result"| v5
  v1 -->|"Configures with defaults if <br/>empty"| v4
```

Setting a DNG pattern without TIFF support returns an error and stops session startup. The file sink passes through a negative result from common configuration, but the provided common configuration implementation returns 0.

## What should be checked in the separate mapping implementation?

The provided separate mapping implementation checks plane ranges and releases successful mappings on destruction.

```mermaid
flowchart TB
  v1["Plane range check"]
  v2["Shared mapping"]
  v3["Mapping failure error"]
  v4["Successful mapping"]
  v5["Release on destruction"]
  v1 -->|"Attempts if range is valid"| v2
  v2 -->|"Logs failure"| v3
  v2 -->|"Stores on success"| v4
  v4 -->|"Destructor releases mapping"| v5
```

An out-of-range plane takes the Fatal logging path, and an mmap failure records a negative error. The source does not say whether this implementation is called during the Image creation described earlier, so no connection is assumed. Next, inspect Image creation and data access to determine the actual contracts for mapping failure and plane size.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
