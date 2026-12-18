# Why are there still no buffers after preparing the capture device?

Review copy

## What must be supplied after preparation?

Even after import preparation succeeds, the caller must supply the actual frame buffers later.

```mermaid
flowchart TB
  v1["Capture device"]
  v2["Notification setup"]
  v3["Disabled notification"]
  v4["Import preparation"]
  v5["Driver buffer management"]
  v6["Caller#39;s frame buffers"]
  v7["Buffer queue"]
  v1 -->|"Prepares separately"| v2
  v2 -->|"Creates"| v3
  v1 -->|"Prepares separately"| v4
  v4 -->|"Requests"| v5
  v1 -->|"Receives"| v7
  v6 -->|"Caller supplies"| v7
```

A request to prepare buffers might seem to allocate memory, but import preparation only requests driver buffer management. After it succeeds, the caller can supply external or previously exported buffers. Combining notification setup and import preparation makes it difficult to explain how a notification can exist before actual buffers are supplied. The provided implementation does not show either entry point calling the other or establish the caller's execution order.

## Which notification should we wait for?

Capture sets up a read notification, and output sets up a write notification; both are initially disabled.

```mermaid
flowchart TB
  v1["Default open"]
  v2["Capability and support <br/>checks"]
  v3["Device direction selection"]
  v4["Open with handle"]
  v5["Duplication and support <br/>check"]
  v6["Specified direction <br/>selection"]
  v7["Read notification"]
  v8["Write notification"]
  v9["Disabled connection"]
  v10["Format initialization"]
  v1 -->|"Checks"| v2
  v2 -->|"Selects on success"| v3
  v4 -->|"Checks"| v5
  v5 -->|"Selects on success"| v6
  v3 -->|"Selects for capture"| v7
  v3 -->|"Selects for output"| v8
  v6 -->|"Selects for capture"| v7
  v6 -->|"Selects for output"| v8
  v7 -->|"Connects"| v9
  v8 -->|"Connects"| v9
  v9 -->|"Initializes"| v10
```

The default open selects a direction from the device capabilities and also handles metadata types. Opening with an existing handle duplicates it and uses the video direction specified by the caller; the code shown does not accept metadata types. A failed check or format initialization returns an error; if format initialization fails, the notification has already been created.

## How is the requested count used?

Import preparation uses the requested count for the driver request and, on success, to create the cache.

```mermaid
flowchart TB
  v1["Import request"]
  v2["Existing cache check"]
  v3["Duplicate error"]
  v4["DMA-BUF type setup"]
  v5["Driver buffer request"]
  v6["Request error return"]
  v7["Requested count cache"]
  v8["Preparation success"]
  v1 -->|"Checks"| v2
  v2 -->|"Returns if cache exists"| v3
  v2 -->|"Sets if no cache exists"| v4
  v4 -->|"Requests"| v5
  v5 -->|"Returns on failure"| v6
  v5 -->|"Creates on success"| v7
  v7 -->|"Completes"| v8
```

If a cache already exists, the implementation returns -EINVAL. This differs from the comment's description of -EBUSY, so check the implementation when interpreting the return value. If the driver request fails, no cache is created, but the memory type has already changed to DMA-BUF. The provided code does not show how many buffers the driver actually allocated.

## What should you check after supplying buffers?

Queue requests are rejected while streaming is being stopped, and the cache and frame buffers must also meet the required conditions.

```mermaid
flowchart TB
  v1["Buffer use"]
  v2["Stopping state check"]
  v3["Queue cache check"]
  v4["Index acquisition"]
  v5["Plane count check"]
  v6["Continuity check"]
  v7["Queue follow-up"]
  v8["Error return"]
  v9["Fatal log"]
  v10["Release cache check"]
  v11["Cache removal"]
  v12["Release result"]
  v1 -->|"Checks on queue request"| v2
  v2 -->|"Rejects if Stopping"| v8
  v2 -->|"Checks otherwise"| v3
  v3 -->|"Logs Fatal if no cache <br/>exists, followed by a <br/>return statement for -ENOENT"| v9
  v3 -->|"Obtains an index if cache <br/>exists"| v4
  v4 -->|"Returns if acquisition fails"| v8
  v4 -->|"Checks after acquisition"| v5
  v5 -->|"Returns the index and fails <br/>if fewer than required"| v8
  v5 -->|"Continues if equal to the <br/>required count"| v7
  v5 -->|"Checks if more than required"| v6
  v6 -->|"Returns the index and fails <br/>if not contiguous"| v8
  v6 -->|"Continues if contiguous"| v7
  v1 -->|"Checks on release request"| v10
  v10 -->|"Returns 0 if no cache exists"| v12
  v10 -->|"Removes cache if present"| v11
  v11 -->|"Requests a count of 0 and <br/>returns success or failure"| v12
```

Stopping is the state while streaming is being stopped. In other states, a missing cache triggers a Fatal log. The code has a return statement for -ENOENT after the log, but it is unclear whether execution actually reaches it. After an index is acquired, fewer planes than required cause failure; if there are more, only contiguous buffers pass this check. Failure at this check returns the acquired index. On release, if there is no cache, the function returns 0 without a driver request. If a cache exists, it is removed before requesting a count of 0, so it is already gone even if the request fails. Check the release result and do not queue again after release. Then examine the additional implementation for notification activation and the normal queue completion path.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
