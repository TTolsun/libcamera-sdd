# Why isn't an external camera reported as soon as it's detected?

Review copy

## When do detection and use diverge?

When an external camera is detected, no notification is sent immediately if a callback has not yet been registered.

A registered external camera becomes eligible for notification when a callback is set later. Receiving a notification and opening the camera are separate operations, and opening the device can fail even when a callback is set.

## What changes when callback registration order changes?

If a callback is already registered, an external camera is reported when added. If the callback is registered later, the existing list is checked for cameras to report.

```mermaid
flowchart TB
  v1["Camera added"]
  v2["Classification and <br/>initialization"]
  v3["Registration failure"]
  v4["List registration"]
  v5["Callback check"]
  v6["Immediate PRESENT"]
  v7["Wait for registration"]
  v8["Callback set"]
  v9["Existing external ID check"]
  v10["External PRESENT"]
  v1 -->|"Check"| v2
  v2 -->|"Return on failure"| v3
  v2 -->|"Register on success"| v4
  v4 -->|"Check callback"| v5
  v5 -->|"Notify if present"| v6
  v5 -->|"Defer notification if absent"| v7
  v7 -->|"Allow later registration"| v8
  v8 -->|"Check list"| v9
  v9 -->|"Notify for external IDs"| v10
```

New cameras are classified by their location property, but a camera reported as external can be reclassified as internal if facing is specified in its configuration entry. Previously seen cameras reuse their stored IDs, and internal cameras are not registered if required configuration is missing or initialization fails. If a callback is present when a camera is added, internal cameras also receive PRESENT notifications, but callback registration reports only external IDs from the existing list. The removal path sends NOT_PRESENT for external IDs without checking for a callback, so a separate contract must be checked to establish whether removal before registration is safe.

## When is a buffer request from another file blocked?

If another file owns the device when a request is made, EBUSY is returned before buffers are allocated.

```mermaid
flowchart TB
  v1["Buffer request start"]
  v2["Type and memory check"]
  v3["Validation error"]
  v4["Priority check"]
  v5["Ownership check"]
  v6["Busy error"]
  v7["Requested count check"]
  v8["Existing buffer release and <br/>setup"]
  v9["Setup or allocation failure"]
  v10["Acquire call after <br/>allocation"]
  v11["Success return"]
  v12["Zero-count release path"]
  v1 -->|"Check"| v2
  v2 -->|"Return if invalid"| v3
  v2 -->|"Check if valid"| v4
  v4 -->|"Return if priority is lower"| v6
  v4 -->|"Check if passed"| v5
  v5 -->|"Return if owned by another <br/>file"| v6
  v5 -->|"Check count if passed"| v7
  v7 -->|"Branch if zero"| v12
  v7 -->|"Proceed if nonzero"| v8
  v8 -->|"Return if setup or <br/>allocation fails"| v9
  v8 -->|"Call if allocation succeeds"| v10
  v10 -->|"Return without checking the <br/>return value"| v11
```

This path is a V4L2 entry point separate from Android notifications. It first checks the capture type, MMAP memory type, and priority, then proceeds if there is no other owner or the requesting file is the owner. A nonzero request can release existing buffers, returns the configured buffer count, and calls acquire after successful allocation. Because this call's return value is not checked, a successful return alone does not establish that ownership was acquired. Format setting propagates a negative result from the same acquire call, but subsequent format validation or configuration can fail independently.

## What changes when the buffer count is set to 0?

Even after the common checks pass, buffers are not released if mappings remain or the camera is running.

```mermaid
flowchart TB
  v1["Zero-count request start"]
  v2["Type and memory check"]
  v3["Validation error"]
  v4["Priority check"]
  v5["Ownership check"]
  v6["Busy error"]
  v7["Mapping check"]
  v8["Running state check"]
  v9["Buffer release"]
  v10["Release call"]
  v11["Success return"]
  v1 -->|"Check"| v2
  v2 -->|"Return if invalid"| v3
  v2 -->|"Check if valid"| v4
  v4 -->|"Return if priority is lower"| v6
  v4 -->|"Check if passed"| v5
  v5 -->|"Return if owned by another <br/>file"| v6
  v5 -->|"Check if passed"| v7
  v7 -->|"Return if mappings remain"| v6
  v7 -->|"Check if no mappings remain"| v8
  v8 -->|"Return if running"| v6
  v8 -->|"Release if not running"| v9
  v9 -->|"Call after releasing buffers"| v10
  v10 -->|"Return after call"| v11
```

The caller must first clear any remaining mappings and stop the camera to reach the release path. If the conditions are met, the proxy releases the buffers and calls the release function, but its implementation is unavailable, so the actual ownership state afterward cannot be verified.

## Can allocated buffers be queued immediately?

Queueing first checks the index and queue state, then checks whether the file owns the device.

```mermaid
flowchart TB
  v1["Queue start"]
  v2["Index and queue state check"]
  v3["Index or state error"]
  v4["File ownership check"]
  v5["Ownership error"]
  v6["Type and memory check"]
  v7["Type error"]
  v8["Lower-level queue call"]
  v9["Lower-level call error"]
  v10["Queue state update"]
  v1 -->|"Check"| v2
  v2 -->|"Return if out of range or <br/>already queued"| v3
  v2 -->|"Check if passed"| v4
  v4 -->|"Return if not owner"| v5
  v4 -->|"Check if owner"| v6
  v6 -->|"Return if invalid"| v7
  v6 -->|"Call if valid"| v8
  v8 -->|"Propagate if negative"| v9
  v8 -->|"Update if nonnegative"| v10
```

An out-of-range index or an already queued buffer returns EINVAL before the ownership check. A file that does not own the device then receives EBUSY. After the type and memory checks pass, the lower-level queue call must return a nonnegative value for the proxy to clear the ready flag and set the queued flag. Next, inspect the acquire and release implementations and per-file ownership state along the actual usage path.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
