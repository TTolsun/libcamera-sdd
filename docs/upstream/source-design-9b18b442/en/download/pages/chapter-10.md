# Why isn't my capture request in the camera queue yet?

Review copy

## Does storing a request trigger capture immediately?

A request can wait even after buffer submission succeeds if the camera is not yet running.

```mermaid
flowchart TB
  v1["Android descriptor"]
  v2["Android request information"]
  v3["V4L2 buffer submission"]
  v4["V4L2 pending list"]
  v1 -->|"stores"| v2
  v3 -->|"adds on success before <br/>startup"| v4
```

A developer who submits a buffer before startup may expect a successful return to mean it entered the camera queue, but the V4L2 implementation puts the request on a pending list. Android has a separate descriptor declaration for request information, and the supplied material does not show a direct call between the two paths.

## What does the Android descriptor contain?

The descriptor is declared to hold a request's buffers and metadata and track post-processing targets separately.

```mermaid
flowchart TB
  v1["Request descriptor"]
  v2["Stream buffer"]
  v3["Fence and buffer references"]
  v4["Post-processing target map"]
  v5["Post-processing mutex"]
  v1 -->|"contains"| v2
  v2 -->|"has"| v3
  v1 -->|"has"| v4
  v5 -->|"is declared to protect"| v4
```

A stream buffer includes fences, a buffer handle pointer, an owned frame buffer and post-processing targets. A separate flag indicates completion. Combining post-processing tracking and request completion into one state would make it difficult to represent which streams still need post-processing. The declarations alone do not reveal when fences are waited on or buffers are returned.

## How far does buffer submission proceed before startup?

After a buffer is added at a valid index, the request pointer goes on the pending list if the camera is not running.

```mermaid
flowchart TB
  v1["qbuf entry"]
  v2["Request pool index check"]
  v3["Return EINVAL"]
  v4["Add buffer"]
  v5["Return ENOMEM"]
  v6["Running state check"]
  v7["Add to pending list"]
  v8["Merge controls"]
  v9["Queue to camera"]
  v10["Return queue error"]
  v11["Return success"]
  v1 -->|"checks"| v2
  v2 -->|"returns if out of range"| v3
  v2 -->|"proceeds if valid"| v4
  v4 -->|"returns on failure"| v5
  v4 -->|"checks on success"| v6
  v6 -->|"adds if not running"| v7
  v7 -->|"returns after adding"| v11
  v6 -->|"merges if running"| v8
  v8 -->|"attempts after merging"| v9
  v9 -->|"returns on failure"| v10
  v9 -->|"returns on success"| v11
```

The request pool owns the requests, and the pending list holds their pointers. If the camera is running instead, the implementation merges controls into the request and immediately attempts to queue it, translating an EACCES failure to EBUSY. The index is checked against the request pool; the allocated buffer array size is not separately checked at this point.

## Are all pending requests submitted at startup?

When the initial start succeeds, pending requests are submitted in order, but the list remains intact if submission fails partway through.

```mermaid
flowchart TB
  v1["streamOn entry"]
  v2["Running state check"]
  v3["Return already running"]
  v4["Start camera"]
  v5["Return start error"]
  v6["Clear controls and mark <br/>running"]
  v7["Queue pending requests"]
  v8["Return queue error"]
  v9["Clear pending list"]
  v10["Return start success"]
  v1 -->|"checks"| v2
  v2 -->|"returns if running"| v3
  v2 -->|"starts if not running"| v4
  v4 -->|"returns on failure"| v5
  v4 -->|"updates on success"| v6
  v6 -->|"attempts for each pending <br/>request"| v7
  v7 -->|"returns if any fail"| v8
  v7 -->|"clears if all succeed"| v9
  v9 -->|"returns after clearing"| v10
```

If submitting a pending request fails, earlier requests may already be queued, but the running flag remains true and the list is not cleared. Calling start again in this state returns immediately at the running check, so that call does not retry the remaining list. The stop path while running clears the list first, but leaves the running flag unchanged if stopping fails.

## Who cleans up completed requests and buffers?

For a completion that was not canceled, the callback records metadata and reuses the request; buffers are freed through a separate path.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["Cancellation check"]
  v3["Return for canceled request"]
  v4["Save completion metadata"]
  v5["Attempt event notification"]
  v6["Reuse request and notify <br/>availability"]
  v7["Query completed list"]
  v8["Copy and clear list"]
  v9["Call freeBuffers"]
  v10["Clear pending list and pool"]
  v11["Request allocator buffer <br/>release"]
  v1 -->|"checks"| v2
  v2 -->|"returns if canceled"| v3
  v2 -->|"saves if not canceled"| v4
  v4 -->|"attempts after saving"| v5
  v5 -->|"proceeds regardless of <br/>success"| v6
  v7 -->|"copies and clears"| v8
  v9 -->|"clears"| v10
  v10 -->|"requests release after <br/>clearing"| v11
```

Even if event notification fails, the callback logs the error and continues to reuse the request and increment the available count. Canceled requests skip that processing. Querying the completed list copies only metadata and clears the list; a separate buffer release path clears the request pool and then asks the allocator to free the buffers. Next, check the caller and allocator contracts for how the buffer counts relate to one another and what recovery procedure applies after a failure.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
