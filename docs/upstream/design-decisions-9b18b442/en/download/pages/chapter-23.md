# When is a sample's memory freed after the pipeline is shut down?

Review copy

## Does a NULL request immediately free the sample?

A NULL request might seem to free the sample immediately, but if this test obtains a sample, it retains it after the request.

```mermaid
flowchart TB
  v1["Link and start succeed"]
  v2["Wait up to 5 seconds"]
  v3["Sample acquired"]
  v4["Sample retained and NULL <br/>requested"]
  v5["Return success"]
  v6["No sample"]
  v7["Request NULL"]
  v8["Return failure"]
  v9["Run cleanup"]
  v1 -->|"Wait on success"| v2
  v2 -->|"Branch if acquired"| v3
  v3 -->|"Request while retaining <br/>sample"| v4
  v4 -->|"Return after request"| v5
  v2 -->|"Branch if not acquired"| v6
  v6 -->|"Request NULL"| v7
  v7 -->|"Return after request"| v8
  v5 -->|"Release sample if cleanup <br/>runs later"| v9
  v8 -->|"Clean up pointers if <br/>cleanup runs later"| v9
```

After linking and starting successfully, the test waits up to 5 seconds for a sample. If it gets one, it retains the sample, requests NULL, and returns success; otherwise, it requests NULL and returns failure. In both cases, it does not check the state-setting return value, and when cleanup runs, it cleans up the sample pointer and then the appsink. If linking or starting fails, the test does not reach the wait or NULL request. A test comment says the transition to NULL synchronously releases source resources, and separately shown source stop handling cleans up the camera and requests, the pad's pool and stream, and the source's allocator reference. The excerpts do not establish the actual call path from the NULL request to that stop handling or the ownership of the sample's internal buffer.

## Does returning a buffer also return every plane?

Reusing a GstBuffer object and returning frame planes are separate responsibilities, so returning the buffer object alone does not establish that every plane has been returned.

```mermaid
flowchart TB
  v1["Buffer pool"]
  v2["GstBuffer"]
  v3["Plane memory"]
  v4["Shared wrapper"]
  v5["Allocator pool"]
  v6["Allocator reference"]
  v1 -->|"Stores objects"| v2
  v2 -->|"Contains during preparation"| v3
  v3 -->|"Each points to the same <br/>wrapper"| v4
  v5 -->|"Stores returned wrappers"| v4
  v3 -->|"Each retains a reference <br/>during preparation"| v6
```

The allocator creates memory for each frame plane and records the same wrapper in each memory object's qdata. Planes may share the same dmabuf or occupy different memory regions. During preparation, it increments the wrapper's outstanding count for each plane, attaches the memory to the buffer, and adds an allocator reference for each plane. The buffer pool's reset removes memory and pools only the buffer object, so treating these responsibilities as one cannot account for planes that have not yet been returned. If the buffer queue is empty, it returns an error. If preparation fails after a buffer is dequeued because the stream pool or wrapper is missing, it returns the buffer to the queue and returns an error. These relationships alone do not establish how the sample retained by the test references its internal buffer or when each plane is returned after the sample is released.

## What changes if planes are released in a different order?

If each plane reaches the normal callback once and the final lookup succeeds, the wrapper returns to the allocator pool only on the last plane, regardless of return order.

```mermaid
flowchart TB
  v1["Plane dispose callback"]
  v2["Decrement outstanding count"]
  v3["Planes remain"]
  v4["Last plane"]
  v5["Stream pool lookup"]
  v6["Pool found"]
  v7["Wrapper returned to queue"]
  v8["No pool"]
  v9["Early TRUE return"]
  v10["Release allocator reference"]
  v11["Return FALSE"]
  v1 -->|"Restore reference and <br/>decrement under lock"| v2
  v2 -->|"Branch if planes remain"| v3
  v2 -->|"Branch if none remain"| v4
  v4 -->|"Look up pool"| v5
  v5 -->|"Branch if found"| v6
  v6 -->|"Enqueue wrapper"| v7
  v5 -->|"Branch if not found"| v8
  v8 -->|"Return immediately"| v9
  v3 -->|"Continue without enqueueing"| v10
  v7 -->|"Continue"| v10
  v10 -->|"Return after release"| v11
```

Under a lock, the callback restores the memory reference and decrements the outstanding count. If planes remain, it does not enqueue the wrapper; if it finds the pool on the last plane, it enqueues the wrapper. Both normal paths release the allocator reference for that plane and return FALSE, retaining the memory. If the pool is not found on the last plane, the callback returns TRUE early, skipping the queue return and subsequent allocator reference release. The excerpts do not establish the final state of the memory and wrapper after this exception.

## When are the wrapper and allocator cleaned up?

When allocator pool cleanup runs, it deletes queued wrappers. When allocator finalize runs, it deletes the frame buffer allocator and then the camera manager reference.

```mermaid
flowchart TB
  v1["Allocator dispose"]
  v2["Allocator pool cleanup"]
  v3["Queued wrapper"]
  v4["Outstanding count warning <br/>check"]
  v5["Delete wrapper"]
  v6["Release plane memory <br/>references"]
  v7["Allocator finalize"]
  v8["Delete frame buffer <br/>allocator"]
  v9["Delete shared manager <br/>reference"]
  v1 -->|"Release pool if present"| v2
  v2 -->|"Dequeue wrapper"| v3
  v3 -->|"Check outstanding count"| v4
  v4 -->|"Delete regardless of warning"| v5
  v5 -->|"Clear dispose and restore <br/>allocator reference before <br/>release"| v6
  v1 -->|"Run separately at end of <br/>lifetime"| v7
  v7 -->|"Delete first"| v8
  v8 -->|"Delete next"| v9
```

Pool cleanup checks whether each dequeued wrapper's outstanding count is zero and warns if it is not, but the warning does not prevent deletion. The wrapper destructor clears each memory object's dispose, restores its allocator reference, and releases the memory reference. This behavior is shown when the cleanup function runs and the wrapper is in the queue; the excerpts do not establish when reclamation completes on the path where the pool is missing on the last plane.

## What can the test establish?

The test sets up a path that releases the sample late, but it does not directly check plane order or reference counts.

A comment says the test catches crashes caused by use after free during cleanup, but the provided material includes no actual test results or detection tool configuration. Next, trace the GStreamer calls from the NULL request to source shutdown, check the sample's buffer ownership, and review test logs and tool settings. Also reproduce different plane return orders and a failed final pool lookup separately to check remaining references and reclamation results.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
