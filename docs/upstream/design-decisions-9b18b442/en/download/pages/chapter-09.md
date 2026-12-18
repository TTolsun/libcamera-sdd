# Why can't I queue a buffer I've prepared?

Review copy

## Why can't a prepared buffer be used immediately?

Even if you already have a buffer, you cannot queue it until the device's buffer management is ready.

```mermaid
flowchart TB
  v1["Application"]
  v2["External buffer"]
  v3["Allocator-created buffer"]
  v4["Device import preparation"]
  v5["Queue submission"]
  v6["Device buffer allocation"]
  v1 -->|"Provides"| v2
  v1 -->|"Owns and manages the <br/>lifetime of"| v3
  v1 -->|"Can prepare separately"| v4
  v2 -->|"Can submit"| v5
  v3 -->|"Can submit"| v5
  v4 -->|"Prepares device buffer <br/>management"| v5
  v6 -->|"Allocates buffers and <br/>prepares device buffer <br/>management"| v5
```

For example, if an application obtains an external buffer and prepares an import, the device does not allocate new frame memory; it receives the actual buffer when it is queued. When an allocator is used, the application owns the buffers and must prevent their deletion by not freeing the stream's buffers or destroying the allocator until queued requests complete. Another path has the device allocate buffers and prepare buffer management itself, so combining buffer acquisition and lifetime responsibility with import preparation obscures this distinction.

## What changes if you start with a different count?

If the path is not running and no cache exists, it requests an import with the supplied count. This path start function has no branch based on 4.

```mermaid
flowchart TB
  v1["Start path"]
  v2["Running state check"]
  v3["Import cache check"]
  v4["DMABUF request"]
  v5["Requested-count cache"]
  v6["Start stream"]
  v7["Running state"]
  v8["Release after start failure"]
  v9["Return error"]
  v1 -->|"Checks"| v2
  v2 -->|"Returns if running"| v9
  v2 -->|"Otherwise checks"| v3
  v3 -->|"Returns if cached"| v9
  v3 -->|"Requests if absent"| v4
  v4 -->|"Returns on failure"| v9
  v4 -->|"Creates on success"| v5
  v5 -->|"Then starts"| v6
  v6 -->|"Sets on success"| v7
  v6 -->|"Attempts release on failure"| v8
  v8 -->|"Returns the original error"| v9
```

Thus, if the conditions are met and you pass 3 or 5 directly to this function, it requests the respective count. How the upper-level configuration determines the count is outside the provided scope. If the path is already running, it returns -EBUSY. Even if it is not running, an existing cache makes the device implementation return -EINVAL, whereas the documentation specifies -EBUSY. If the driver provides fewer buffers, it requests again with a count of 0 and returns -ENOMEM; the memory type remains DMABUF even after a request failure. If stream start fails after a successful import, it attempts release but does not check the result and returns the original error. The cache for a successful import is created using the requested count, and the return value alone does not reveal the actual number obtained.

## What happens to the index if the planes are invalid?

If plane validation or the queue request fails after an index is obtained from the cache, the index is returned to the cache.

```mermaid
flowchart TB
  v1["Queue request"]
  v2["Stopping state check"]
  v3["Cache existence check"]
  v4["Index lookup"]
  v5["Plane check"]
  v6["Driver queue"]
  v7["Return index"]
  v8["Pending list and <br/>notification"]
  v9["Return error"]
  v1 -->|"Checks"| v2
  v2 -->|"Returns if stopping"| v9
  v2 -->|"Otherwise checks"| v3
  v3 -->|"Logs an error if absent"| v9
  v3 -->|"Looks up if present"| v4
  v4 -->|"Returns if lookup fails"| v9
  v4 -->|"Checks on success"| v5
  v5 -->|"Returns index if validation <br/>fails"| v7
  v5 -->|"Requests if validation <br/>passes"| v6
  v6 -->|"Returns index on failure"| v7
  v7 -->|"Returns an error"| v9
  v6 -->|"Records on success"| v8
```

It returns -EINVAL if there are fewer planes than the device format requires, or if there are more planes and they are not contiguous. When combining output planes, a gap before the last plane also causes failure, but this contiguity branch is skipped when the counts match. For DMABUF, it passes the required per-plane fd values or the first fd, depending on the device API, and enables notifications when the first pending buffer is successfully queued with QBUF. If the cache is absent, the code has a -ENOENT return after a Fatal log, but whether execution actually reaches that return depends on the logging behavior.

## When do completion and stop return buffers?

Normal completion returns a known index and sends a notification; a successful stop cancels and notifies any pending buffers.

```mermaid
flowchart TB
  v1["Completion event"]
  v2["Dequeue result check"]
  v3["Return completed index"]
  v4["Completion notification"]
  v5["Stop path"]
  v6["Path running check"]
  v7["Device stop request"]
  v8["Stop result"]
  v9["Cancel and notify pending <br/>buffers"]
  v10["Release buffer management"]
  v11["Path stopped"]
  v12["Early return"]
  v1 -->|"Dequeues and checks"| v2
  v2 -->|"Returns if null"| v12
  v2 -->|"Returns index if buffer is <br/>known"| v3
  v3 -->|"Notifies buffer completion"| v4
  v5 -->|"Checks"| v6
  v6 -->|"Returns if not running"| v12
  v6 -->|"Requests if running"| v7
  v7 -->|"Checks the result"| v8
  v8 -->|"Cancels pending buffers <br/>after a successful ioctl"| v9
  v9 -->|"Then attempts release"| v10
  v8 -->|"Attempts release if no <br/>buffers are pending after <br/>success, or if stop fails <br/>or does nothing"| v10
  v10 -->|"Then sets"| v11
```

A dequeue failure or unexpected index produces no completion notification, but plane count or bytes used errors for a known capture buffer can be reported with an error status. After a successful stop ioctl, the stopping state check blocks attempts to requeue buffers from cancellation callbacks. Even if no buffers are pending, the path attempts release after device stop processing finishes. The path attempts release and marks itself stopped even if the ioctl fails, so this does not establish that the device stopped successfully. If the count 0 release request fails, the cache has already been deleted.

## What should you check next?

In practice, check both the count selected by the upper-level caller and the driver's results for requests and releases.

The supplied tests are written to check allocation of 8 buffers, stream start and stop, and cache behavior for 8 buffers, but no execution results are provided. In particular, the test that checks whether the cache is empty obtains several indices first and returns them later. Next, check the count configured by the upper-level path in use and the request and release results on the actual device.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
