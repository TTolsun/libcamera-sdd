# Why can opening a camera or requesting buffers fail after it appears?

Review copy

## Why can opening fail after receiving a camera appearance notification?

Even after receiving a camera appearance notification, opening can fail while acquiring the device after checking the callback and ID.

```mermaid
flowchart TB
  v1["Device registration"]
  v2["Callback presence check"]
  v3["Immediate PRESENT"]
  v4["Registration without <br/>notification"]
  v5["Callback setup"]
  v6["PRESENT for current <br/>external devices"]
  v7["Separate open request"]
  v8["Callback and ID check"]
  v9["Return ENODEV"]
  v10["Camera acquisition"]
  v11["Return acquisition error"]
  v12["Open succeeds"]
  v1 -->|"Check"| v2
  v2 -->|"Notify if present"| v3
  v2 -->|"Skip notification if absent"| v4
  v4 -->|"Allow later setup"| v5
  v5 -->|"Notify current external <br/>devices"| v6
  v3 -->|"Allow a later open request"| v7
  v6 -->|"Allow a later open request"| v7
  v7 -->|"Check"| v8
  v8 -->|"Return if the callback is <br/>absent or the ID is invalid"| v9
  v8 -->|"Attempt if both are valid"| v10
  v10 -->|"Return on failure"| v11
  v10 -->|"Proceed on success"| v12
```

Both internal and external devices successfully added after callback setup immediately send PRESENT, but callback setup only reannounces currently registered external devices. Removing a registered external device calls NOT_PRESENT without checking for a callback, so removal before callback registration cannot be guaranteed safe. Internal device removal does not send this notification, and handling removal of an open device remains incomplete.

## Which cameras are registered as external devices?

A new camera's location property and configuration determine whether it is external, but a returning camera reuses its previous ID.

```mermaid
flowchart TB
  v1["Camera discovery"]
  v2["Existing ID check"]
  v3["Existing ID classification"]
  v4["New location check"]
  v5["External candidate"]
  v6["Configured facing check"]
  v7["Internal candidate"]
  v8["Initialization check"]
  v9["Registration"]
  v10["Registration stopped"]
  v1 -->|"Check"| v2
  v2 -->|"Reuse if present"| v3
  v2 -->|"Check if absent"| v4
  v4 -->|"Classify if location is <br/>external"| v5
  v4 -->|"Otherwise classify as <br/>internal"| v7
  v5 -->|"Check"| v6
  v6 -->|"Reclassify if specified"| v7
  v6 -->|"Proceed as external if <br/>absent"| v8
  v7 -->|"Proceed if required <br/>configuration exists"| v8
  v7 -->|"Stop if required <br/>configuration is missing"| v10
  v3 -->|"Proceed if requirements are <br/>met"| v8
  v3 -->|"Stop if required <br/>configuration is missing"| v10
  v8 -->|"Register on success"| v9
  v8 -->|"Stop on failure"| v10
```

A new external candidate is reclassified as internal if configured as front or back, but an existing ID does not undergo this reclassification. Internal devices require a configuration file and entry, and initialization must succeed before registration. If the file opens but parsing fails, manager initialization fails. If the file cannot be opened, the existence flag is not set, so the same conclusion cannot be drawn.

## What is checked first when two files request buffers?

When two files have different priorities, REQBUFS checks type and memory first, then priority, and then whether another file owns the device.

```mermaid
flowchart TB
  v1["REQBUFS"]
  v2["Type and memory check"]
  v3["EINVAL"]
  v4["Priority check"]
  v5["Owner check"]
  v6["EBUSY"]
  v7["Count-based handling"]
  v1 -->|"Check"| v2
  v2 -->|"Return if invalid"| v3
  v2 -->|"Check if valid"| v4
  v4 -->|"Check if priority is highest"| v5
  v4 -->|"Return if priority is lower"| v6
  v5 -->|"Return if another file owns <br/>it"| v6
  v5 -->|"Proceed if unowned or owned <br/>by the caller"| v7
```

A lower-priority file receives EBUSY before the check for ownership by another file. Even with sufficient priority, it receives EBUSY if another file owns the device. Direct acquisition when there is no owner binds the calling file's event fd and records that file as the owner. Acquisition succeeds if the same file already owns it and fails if another file owns it. A comment says the first nonzero REQBUFS or S_FMT acquires ownership and that QUERYBUF is an exception allowed for other files, but the later part of REQBUFS is omitted, so actual acquisition and failure handling cannot be verified. S_FMT checks for acquisition errors after the type and priority checks, but the visible path does not release ownership if format validation or configuration fails after acquisition.

## Does changing the buffer count change ownership?

A count 0 request releases buffers and attempts to release the calling file's ownership only when there are no mappings and the stream is not running.

```mermaid
flowchart TB
  v1["Prior checks passed"]
  v2["Requested count check"]
  v3["Mapping and running state <br/>check"]
  v4["Return EBUSY"]
  v5["Buffer release and <br/>ownership release"]
  v6["Existing buffer check"]
  v7["Existing buffer release"]
  v8["Configuration check"]
  v9["Return EINVAL"]
  v10["Adjusted count and <br/>allocation"]
  v11["Subsequent handling omitted"]
  v1 -->|"Branch"| v2
  v2 -->|"Check if count is 0"| v3
  v3 -->|"Return if mappings remain <br/>or the stream is running"| v4
  v3 -->|"Proceed if neither is <br/>present"| v5
  v2 -->|"Check if count is nonzero"| v6
  v6 -->|"Release if present"| v7
  v6 -->|"Attempt configuration if <br/>absent"| v8
  v7 -->|"Then attempt configuration"| v8
  v8 -->|"Return on failure"| v9
  v8 -->|"Apply the adjusted count <br/>and allocate on success"| v10
  v10 -->|"Omit subsequent handling <br/>from the excerpt"| v11
```

If another file owns the device, the earlier check returns EBUSY even for a count of 0. On reaching the release path, the binding and owner are cleared if the calling file owns the device; if there is no owner, it remains unowned. A nonzero request first releases any existing buffers, so they may already be gone if configuration fails. The excerpt ends before cleanup after allocation failure and the actual acquisition result, so neither can be determined.

## Are queued requests passed to the camera immediately?

Lower-level queue handling stores requests before the stream starts and passes them to the camera immediately while it is running.

```mermaid
flowchart TB
  v1["Lower-level queue request"]
  v2["Index check"]
  v3["Return EINVAL"]
  v4["Buffer addition check"]
  v5["Return ENOMEM"]
  v6["Running state check"]
  v7["Store in pending list"]
  v8["Queue immediately"]
  v9["Start new stream"]
  v10["Start failure"]
  v11["Set running state"]
  v12["Queue pending requests"]
  v1 -->|"Check"| v2
  v2 -->|"Return if out of range"| v3
  v2 -->|"Add if in range"| v4
  v4 -->|"Return on failure"| v5
  v4 -->|"Check on success"| v6
  v6 -->|"Store before the stream <br/>starts"| v7
  v6 -->|"Pass through while running"| v8
  v7 -->|"Allow a later start"| v9
  v9 -->|"Return if the lower-level <br/>start fails"| v10
  v9 -->|"Set the running state if <br/>the lower-level start <br/>succeeds"| v11
  v11 -->|"Then pass requests in order"| v12
```

Lower-level handling returns EINVAL for an index outside the request pool and maps a buffer addition failure to ENOMEM. When queuing immediately while running, it maps EACCES to EBUSY. A start request for an already running stream returns success. If passing pending requests fails during a new start, the running state has already been set and the pending list is not cleared. The omitted implementation leaves the order of the upstream duplicate index, ownership, type and memory checks, and the prepared and queued flags on failure, unknown.

## What should you verify directly?

Do not assume that passing the hotplug signal test also verifies notifications and file ownership.

The provided test removes and reconnects a UVC device that meets the required conditions and waits up to 1000ms for each signal, but it does not show actual execution results or evidence that Android notifications and V4L2 ownership were verified. Next, inspect REQBUFS after allocation and the complete QBUF and PREPARE_BUF implementations to check acquisition failure handling and flag changes.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
