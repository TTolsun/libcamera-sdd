# Design book · Whole document

24 pages

- **Analyzed source commit**: `9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

This file combines every page of the site into one copy. Code and documents changed after it was made are not included, so check the analyzed source commit. Automated checks such as citation checks are not human review approval. Each page ends with its generation and review record.

## Contents

1. Design book

   1. [libcamera design from device discovery to capture completion](#doc-1)
   2. [Can the search find another device when the first is in use?](#doc-2)
   3. [Why is the camera missing from the list when one sensor succeeds?](#doc-3)
   4. [Why can opening a camera or requesting buffers fail after it appears?](#doc-4)
   5. [Why a viewfinder request can produce Raw or two streams can disappear](#doc-5)
   6. [Why does one stream disappear when I request RAW and processed images together?](#doc-6)
   7. [Why requests can be rejected after a restart even when adjusted caps are accepted](#doc-7)
   8. [Why configuration fails at an intermediate pad after finding a path](#doc-8)
   9. [Why can't you immediately determine the valid frame range after changing the format and size?](#doc-9)
   10. [Why can't I queue a buffer I've prepared?](#doc-10)
   11. [Why doesn't the request wait on the new fence even though it was passed in?](#doc-11)
   12. [Why is there no completion notification when a later request finishes first?](#doc-12)
   13. [Can a request complete if frame generation fails?](#doc-13)
   14. [Can a request pass validation after configuration fails?](#doc-14)
   15. [Why can restarting succeed after a failed start?](#doc-15)
   16. [Requesting version 1 may return no IPA proxy](#doc-16)
   17. [Which sensor values are used when the request is 7 but the statistics are 9?](#doc-17)
   18. [Why does the manual frame value differ after copying a completed exposure value?](#doc-18)
   19. [Why hasn't request 10's control been applied to frame 9 yet?](#doc-19)
   20. [Can a request be missing a buffer even after all buffers are acquired?](#doc-20)
   21. [Why isn't the same request queued again after capture completes?](#doc-21)
   22. [Does the request complete if two streams write to the same file and one plane write fails?](#doc-22)
   23. [After stopping, have the JPEG request's result and buffers all been returned?](#doc-23)
   24. [When is a sample's memory freed after the pipeline is shut down?](#doc-24)

<a id="doc-1"></a>

Design book

# libcamera design from device discovery to capture completion

Review copy

Examines conditional behavior and failure boundaries across the common interface, provider-specific implementations, callers, and tests.

## Contents

1. [Can the search find another device when the first is in use?](#doc-2)
2. [Why is the camera missing from the list when one sensor succeeds?](#doc-3)
3. [Why can opening a camera or requesting buffers fail after it appears?](#doc-4)
4. [Why a viewfinder request can produce Raw or two streams can disappear](#doc-5)
5. [Why does one stream disappear when I request RAW and processed images together?](#doc-6)
6. [Why requests can be rejected after a restart even when adjusted caps are accepted](#doc-7)
7. [Why configuration fails at an intermediate pad after finding a path](#doc-8)
8. [Why can't you immediately determine the valid frame range after changing the format and size?](#doc-9)
9. [Why can't I queue a buffer I've prepared?](#doc-10)
10. [Why doesn't the request wait on the new fence even though it was passed in?](#doc-11)
11. [Why is there no completion notification when a later request finishes first?](#doc-12)
12. [Can a request complete if frame generation fails?](#doc-13)
13. [Can a request pass validation after configuration fails?](#doc-14)
14. [Why can restarting succeed after a failed start?](#doc-15)
15. [Requesting version 1 may return no IPA proxy](#doc-16)
16. [Which sensor values are used when the request is 7 but the statistics are 9?](#doc-17)
17. [Why does the manual frame value differ after copying a completed exposure value?](#doc-18)
18. [Why hasn't request 10's control been applied to frame 9 yet?](#doc-19)
19. [Can a request be missing a buffer even after all buffers are acquired?](#doc-20)
20. [Why isn't the same request queued again after capture completes?](#doc-21)
21. [Does the request complete if two streams write to the same file and one plane write fails?](#doc-22)
22. [After stopping, have the JPEG request's result and buffers all been returned?](#doc-23)
23. [When is a sample's memory freed after the pipeline is shut down?](#doc-24)

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-2"></a>

Design book

# Can the search find another device when the first is in use?

Review copy

## What happens after the first device is found to be in use?

Even if the first device is in use, the search continues to check available candidates that follow.

```mermaid
flowchart TB
  v1["First candidate"]
  v2["Usage check"]
  v3["Next candidate"]
  v4["Condition check"]
  v5["Search result"]
  v6["Candidates exhausted"]
  v1 -->|"Check"| v2
  v2 -->|"Skip if in use"| v3
  v2 -->|"Check if available"| v4
  v3 -->|"Check usage"| v2
  v3 -->|"Stop if none remain"| v6
  v4 -->|"Return if matched"| v5
  v4 -->|"Continue if unmatched"| v3
```

You might expect the search to fail if the first likely match is busy, but it checks usage first and also examines later candidates. If all later candidates are in use or fail the conditions, the result is nullptr. Finding a candidate alone does not complete acquisition.

## How is a candidate's graph evaluated?

The driver must match exactly, and each specified entity condition must have a usable node.

```mermaid
flowchart TB
  v1["Candidate device"]
  v2["Driver check"]
  v3["Exact name check"]
  v4["Regex check"]
  v5["Conditions passed"]
  v6["Conditions failed"]
  v1 -->|"Check"| v2
  v2 -->|"Proceed if matched"| v3
  v2 -->|"Reject if different"| v6
  v3 -->|"Proceed if all found"| v4
  v3 -->|"Reject if any are missing"| v6
  v4 -->|"Accept if all pass"| v5
  v4 -->|"Reject if any fail"| v6
```

For each exact name condition, the search looks for at least one entity with that name and a nonempty node. Regex matching uses partial matches. Matches without nodes are skipped until a valid match is found; any subsequent entity whose name matches causes failure, even if its node is empty. If there are no entity conditions, it checks only the driver.

## Can a found candidate be used immediately?

No. A separate acquisition must succeed after the search before the handler retains the device.

```mermaid
flowchart TB
  v1["Search call"]
  v2["Search result check"]
  v3["Acquisition attempt"]
  v4["Device retained"]
  v5["Failure returned"]
  v6["Handler destruction"]
  v7["Device release"]
  v1 -->|"Pass the result"| v2
  v2 -->|"Attempt if a candidate <br/>exists"| v3
  v2 -->|"Return if no candidate <br/>exists"| v5
  v3 -->|"Retain on success"| v4
  v3 -->|"Return on failure"| v5
  v4 -->|"Retain until destruction"| v6
  v6 -->|"Release"| v7
```

If acquisition fails, for example because the state changed after the search, this helper does not search for later candidates again in the same call. A caller that searches directly is responsible for acquisition and release, while a device obtained through the helper is released when the handler is destroyed. The provided test expects the first acquisition of one device to succeed, a duplicate acquisition to fail, and reacquisition after release to succeed; it does not show results for multiple candidates.

## How do subsequent pipeline matching and camera access connect?

A handler can pass the enumerator and conditions to the search, while camera access goes through a separate state check and locking.

```mermaid
flowchart TB
  v1["Handler match entry"]
  v2["Acquisition helper"]
  v3["Enumerator search"]
  v4["Camera acquisition entry"]
  v5["Camera state check"]
  v6["Handler locking and <br/>acquisition"]
  v7["Camera release"]
  v8["Final unlock"]
  v1 -->|"May use in implementation"| v2
  v2 -->|"Pass conditions"| v3
  v4 -->|"Check state"| v5
  v5 -->|"Call synchronously if <br/>allowed"| v6
  v6 -->|"Release after success"| v7
  v7 -->|"Unlock on last release"| v8
```

The documentation says matching is attempted again with a new handler instance after a successful match, but the provided scope contains neither the implementation of that call nor a concrete handler's use of the helper. Access fails if the camera state does not allow it or if locking or camera-specific acquisition fails. Unlocking when the last camera is released is distinct from releasing the media device itself. When modifying an actual pipeline, check the handler's failure cleanup and paths for subsequent calls.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-3"></a>

Design book

# Why is the camera missing from the list when one sensor succeeds?

Review copy

## Which kinds of success should we distinguish first?

Even if the creation path for a sensor succeeds, a new camera is not added to the list if the same ID already exists.

```mermaid
flowchart TB
  v1["Per-sensor creation"]
  v2["Registration request"]
  v3["Duplicate ID check"]
  v4["New camera added"]
  v5["Duplicate rejected"]
  v6["Match result"]
  v1 -->|"Requests registration if <br/>preparation succeeds"| v2
  v2 -->|"Passes the request to the <br/>manager"| v3
  v3 -->|"Adds the camera if there is <br/>no duplicate"| v4
  v3 -->|"Rejects the camera if the <br/>ID is a duplicate"| v5
  v2 -->|"Contributes 0 after <br/>registration returns"| v6
```

For example, if two sensors produce the same ID, the first camera may be added, but the later registration request is rejected. Because the registration request does not return whether it was rejected, a sensor's creation function returning 0 must be distinguished from a new entry appearing in the manager's list.

## Which factories are tried, and when?

Initial matching starts only if enumeration succeeds. If a preference list exists, only known factories on that list are tried, in order.

```mermaid
flowchart TB
  v1["Enumeration"]
  v2["Enumeration failure"]
  v3["Preference list check"]
  v4["List name lookup"]
  v5["All registered factories"]
  v6["Selected factory"]
  v7["New handler matching"]
  v8["Next new handler"]
  v9["Factory loop ends"]
  v1 -->|"Exits on failure"| v2
  v1 -->|"Checks the list on success"| v3
  v3 -->|"Looks up names if a list <br/>exists"| v4
  v3 -->|"Selects all factories if no <br/>list exists"| v5
  v4 -->|"Selects known names"| v6
  v5 -->|"Selects each factory"| v6
  v6 -->|"Creates a handler and <br/>matches it"| v7
  v7 -->|"Creates another handler if <br/>true"| v8
  v8 -->|"Matches the new instance"| v7
  v7 -->|"Ends if false"| v9
```

An empty list or a list containing only unknown names causes no factories to be tried; neither falls back to the full list. A factory creates a handler of its type using a manager pointer, and the manager repeats with a new instance whenever matching returns true. Later device-added signals also trigger the same selection process, but initial matching runs directly without waiting for a signal.

## Which devices reach the sensor check?

RkISP1 must acquire an available device with the specified driver and five required entities before proceeding to the sensor check.

```mermaid
flowchart TB
  v1["Enumerated devices"]
  v2["Availability check"]
  v3["Driver and entity check"]
  v4["Device acquisition"]
  v5["Revision and initialization"]
  v6["Sensor check"]
  v7["Early failure"]
  v1 -->|"Searches devices"| v2
  v2 -->|"Checks the device if it is <br/>not busy"| v3
  v3 -->|"Attempts acquisition if it <br/>matches"| v4
  v4 -->|"Checks the revision if <br/>acquisition succeeds"| v5
  v5 -->|"Proceeds if subsequent <br/>preparation succeeds"| v6
  v2 -->|"Fails if no device matches"| v7
  v3 -->|"Fails if no device matches"| v7
  v4 -->|"Returns on acquisition <br/>failure"| v7
```

The required names are rkisp1_isp, rkisp1_resizer_mainpath, rkisp1_mainpath, rkisp1_stats, and rkisp1_params; each requires a nonempty device node. The search skips devices already in use, and acquisition can still fail after a device is found. The revision 0 check and subsequent initialization are visible, but the relevant branch bodies are omitted, so the outcomes of a revision failure and the specific handling of the main path and self path cannot be determined here.

## What determines whether matching repeats when there are multiple sensors?

If creation for any sensor returns 0, RkISP1 matching returns true even if the manager rejects every registration, and the manager tries again with a new handler.

```mermaid
flowchart TB
  v1["Per-sensor preparation"]
  v2["Preparation error"]
  v3["Registration request"]
  v4["Duplicate ID check"]
  v5["Creation result 0"]
  v6["Per-sensor result <br/>aggregation"]
  v7["Match true"]
  v8["Match false"]
  v9["New handler"]
  v10["Device usage check"]
  v11["Device search"]
  v1 -->|"Returns on preparation error"| v2
  v1 -->|"Requests registration after <br/>preparation"| v3
  v3 -->|"Passes the request to the <br/>manager"| v4
  v4 -->|"Returns regardless of <br/>duplicate rejection"| v5
  v2 -->|"Passes the failure result"| v6
  v5 -->|"Passes the success result"| v6
  v6 -->|"Returns true if any result <br/>is 0"| v7
  v6 -->|"Returns false if there are <br/>no sensors or all results <br/>are nonzero"| v8
  v7 -->|"Manager creates a new <br/>handler"| v9
  v9 -->|"Checks device usage during <br/>search"| v10
  v10 -->|"Checks the pattern if the <br/>device is not in use"| v11
```

Even if preparation fails for some sensors, matching returns true if another sensor returns 0. For example, even if every registration is rejected because of duplicate IDs, the registration call does not return that result to the creation function. On retry, a device in use is excluded from the search, but if the previous handler was destroyed and returned the device, the same device may be found and acquired again. A search match and successful acquisition are separate conditions, and no upper bound on iterations is visible when matching keeps returning true.

## Who holds the handler and device if registration is rejected?

During matching, the manager's local shared pointer holds the handler, and any registered camera also holds a strong reference to it.

```mermaid
flowchart TB
  v1["Manager#39;s local reference"]
  v2["Handler"]
  v3["Camera"]
  v4["Handler#39;s weak reference"]
  v5["Manager#39;s list"]
  v6["Acquired device"]
  v7["Handler destruction"]
  v8["Device return"]
  v1 -->|"Holds the handler during <br/>the matching iteration"| v2
  v3 -->|"Holds a strong reference"| v2
  v2 -->|"Holds a weak reference to <br/>the camera"| v4
  v4 -->|"Points to the camera"| v3
  v5 -->|"Holds the camera after <br/>successful registration"| v3
  v2 -->|"Acquires and holds the <br/>device"| v6
  v2 -->|"Is destroyed when all <br/>strong references disappear"| v7
  v7 -->|"Returns the acquired device"| v8
  v8 -->|"Releases the device from use"| v6
```

If all cameras are rejected as duplicates, the manager's list holds no new cameras, and the handler's camera references are weak. Even if matching returns true, the local shared pointer goes away at the end of that iteration, so if there are no other strong references and the rejected cameras are also destroyed, the handler is destroyed and returns the device. A camera may be deleted immediately or later depending on the thread that drops the last reference, so the return time cannot be fixed uniformly. The duplicate ID test checks that the list contains one entry with the same ID for request counts of 1 and 3, but no execution results are provided. Next, check deletion timing and whether the same device is reacquired in a real environment.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-4"></a>

Design book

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

<a id="doc-5"></a>

Design book

# Why a viewfinder request can produce Raw or two streams can disappear

Review copy

## Why can a viewfinder candidate contain Raw?

In a session where roles are omitted, ISI can put a Raw configuration in the first candidate even when a viewfinder is expected.

```mermaid
flowchart TB
  v1["Session without stream <br/>options"]
  v2["Viewfinder candidate in <br/>current order"]
  v3["Raw candidate if reordered"]
  v4["ISI candidate generation <br/>and validation"]
  v5["First candidate existence <br/>and count check"]
  v6["Next candidate generation <br/>and validation"]
  v7["Next candidate existence <br/>and count check"]
  v8["Selected configuration"]
  v9["Option application and <br/>validation"]
  v10["Exit on failure"]
  v1 -->|"Try first in the current <br/>order"| v2
  v1 -->|"Try first if reordered"| v3
  v2 -->|"Generate and validate in ISI"| v4
  v3 -->|"Generate and validate in ISI"| v4
  v4 -->|"Pass the result without <br/>checking validation status"| v5
  v5 -->|"Select if the candidate <br/>exists and has one entry"| v8
  v5 -->|"Try the next role if the <br/>candidate is absent or the <br/>count differs"| v6
  v6 -->|"Check whether the generated <br/>result exists and count its <br/>entries"| v7
  v7 -->|"Select if the candidate <br/>exists and has one entry"| v8
  v7 -->|"Exit if the candidate is <br/>absent or the count differs"| v10
  v8 -->|"Apply options and validate"| v9
  v9 -->|"Exit if application fails <br/>or validation is rejected"| v10
```

If there are no stream option entries and ISI fails to generate a processed format for the viewfinder but succeeds in generating Raw, the session selects the first candidate with the correct entry count and does not try a separate Raw candidate. ISI validates the candidate before returning it but does not check the status; if validation changes the entry count, the session's count check may yield a different result. If the candidate order is changed to try Raw first, the session selects the Raw candidate when it exists and has one entry, and tries the viewfinder if it is absent or has a different count. It exits if neither candidate meets the conditions. If stream option entries exist and only their roles are omitted, each entry has the viewfinder role, so this fallback is not used. After selection, the session exits if applying options fails or validation returns Invalid. It accepts Adjusted in normal mode but exits under strict-formats, without retrying another candidate.

## When are two roles rejected in rkisp1?

Without a self path, a request for two roles fails the limit check before the main path is assigned.

```mermaid
flowchart TB
  v1["Role request"]
  v2["Path count limit check"]
  v3["Limit exceeded"]
  v4["Role processing and default <br/>path"]
  v5["Raw failure with multiple <br/>roles"]
  v6["Post-generation validation"]
  v7["Empty and sensor <br/>configuration checks"]
  v8["Validation failure"]
  v9["Entry count and Raw <br/>adjustment"]
  v10["Per-path validation"]
  v1 -->|"Check the limit"| v2
  v2 -->|"Reject if the limit is <br/>exceeded"| v3
  v2 -->|"Process roles if within the <br/>limit"| v4
  v4 -->|"Reject Raw when processing <br/>multiple roles"| v5
  v4 -->|"Validate after generating <br/>all configurations"| v6
  v6 -->|"Check before reducing <br/>entries"| v7
  v7 -->|"Return if the configuration <br/>is empty or the sensor <br/>request is invalid"| v8
  v7 -->|"Adjust entries if the <br/>checks pass"| v9
  v9 -->|"Find paths for remaining <br/>entries"| v10
  v10 -->|"Return if all paths reject <br/>the entries"| v8
```

With a self path, the limit is two, but multiple roles including Raw fail when Raw is processed. If Raw comes later, default configurations for earlier roles may already have been generated. Default generation prefers the main path and does not check the return value of the final validation. Validation rejects an empty configuration and checks that the requested sensor configuration is valid and its bit depth is 8, 10, or 12 before reducing entries. If the first format is Raw, it keeps only one entry; otherwise, it removes Raw entries. It then tries main and self in that order without allowing adjustments, and if those fail, tries them again in the same order with adjustments allowed. When using a dewarper, however, internal path adjustments may be allowed even on the first attempt. If the first of two entries fits both paths, it evaluates the second entry first; if all paths reject an entry, the result is Invalid.

## Is an accepted configuration applied immediately?

The camera clears Stream associations and revalidates the configuration just before applying it, so an earlier validation acceptance does not guarantee success.

```mermaid
flowchart TB
  v1["Session validation passed"]
  v2["Camera state check"]
  v3["Association reset and <br/>revalidation"]
  v4["Validation failure"]
  v5["Handler configuration"]
  v6["Handler error"]
  v7["Stream check"]
  v8["Active configuration"]
  v1 -->|"Request application"| v2
  v2 -->|"Proceed if the state permits"| v3
  v2 -->|"Return if the state is wrong"| v4
  v3 -->|"Return if the result is not <br/>Valid"| v4
  v3 -->|"Call the handler if Valid"| v5
  v5 -->|"Return the error unchanged"| v6
  v5 -->|"Check on success"| v7
  v7 -->|"Return if a Stream is <br/>missing"| v4
  v7 -->|"Register if all Streams are <br/>present"| v8
```

If revalidation returns Adjusted or Invalid, the camera returns EINVAL; if the handler fails, its return value is passed through unchanged. Even if the handler succeeds, a missing Stream clears the active list and returns EINVAL. State or connection errors can occur before revalidation.

## How are stream counts and formats determined for two cameras?

ISI divides the number of pipes by the number of discovered sensors to set a per-camera stream limit, and also limits width when two or more streams remain.

```mermaid
flowchart TB
  v1["Discovered sensors and pipes"]
  v2["Per-camera share"]
  v3["Role count check"]
  v4["Generation request failure"]
  v5["Existing configuration <br/>entry count check"]
  v6["Excess entry reduction"]
  v7["Remaining entry count check"]
  v8["Multi-stream width limit"]
  v9["First entry format check"]
  v10["Input format and entry <br/>validation"]
  v11["Sensor size selection"]
  v12["Validation result"]
  v1 -->|"Divide using integer <br/>division"| v2
  v2 -->|"Use as the role limit"| v3
  v3 -->|"Reject if the role count <br/>exceeds the limit"| v4
  v3 -->|"Validate the generated <br/>configuration if within the <br/>limit"| v5
  v2 -->|"Apply the limit to existing <br/>configurations too"| v5
  v5 -->|"Reduce entries if they <br/>exceed the limit"| v6
  v5 -->|"Check the count if it does <br/>not exceed the limit"| v7
  v6 -->|"Check the count after <br/>reduction"| v7
  v7 -->|"Limit width if two or more <br/>remain"| v8
  v7 -->|"Use sensor resolution as <br/>the limit if one remains"| v9
  v8 -->|"Check the first format <br/>after limiting width"| v9
  v9 -->|"Validate according to Raw <br/>or processed format"| v10
  v10 -->|"Return Invalid if no <br/>compatible input exists"| v12
  v10 -->|"Select a size if format <br/>validation succeeds"| v11
  v11 -->|"Return Invalid if selection <br/>fails; otherwise return the <br/>validation status"| v12
```

With 5 pipes and 2 sensors, the per-camera limit is 2, with one pipe left over; with 8 pipes and 2 sensors, the per-camera limit is 4. With a limit of 2, a generation request for 3 roles fails, but 3 existing entries are reduced to 2 and yield Adjusted only if the remaining checks also pass. With two entries remaining, the maximum width is the smaller of the sensor width and 2048; if no suitable sensor size fits within that limit, the result is Invalid. This multi-stream width limit does not apply when only one entry remains. If the first entry is Raw, all entries are set to the same Raw format and size. If it is a processed format, ISI finds a compatible input and then adjusts Raw or unsupported entries to YUYV. If no compatible input is found, it returns Invalid before adjustment.

## Why consider input routing and output configuration separately?

ISI sets a shared input format on all of a camera's pipes and applies individual output settings only to active streams.

```mermaid
flowchart TB
  v1["Sensor inputs and assigned <br/>outputs"]
  v2["Per-camera route entries"]
  v3["Link reset during <br/>configuration"]
  v4["Sensor format propagation"]
  v5["All pipe input pads"]
  v6["Active streams and pipe <br/>selection"]
  v7["Input pad compose"]
  v8["Pipe source pad"]
  v9["Corresponding capture device"]
  v10["Error return"]
  v1 -->|"Create active entries in <br/>match"| v2
  v2 -->|"Reset links during separate <br/>configuration"| v3
  v3 -->|"Set and propagate the <br/>sensor format on success"| v4
  v3 -->|"Return on failure"| v10
  v4 -->|"Configure all input pads on <br/>success"| v5
  v4 -->|"Return on failure"| v10
  v5 -->|"Select a pipe for each <br/>active stream on success"| v6
  v5 -->|"Return on failure"| v10
  v6 -->|"Set compose to match the <br/>size"| v7
  v7 -->|"Set the output format on <br/>success"| v8
  v7 -->|"Return on failure"| v10
  v8 -->|"Set the capture format on <br/>success"| v9
  v8 -->|"Return on failure"| v10
  v9 -->|"Return if configuration <br/>fails"| v10
```

match creates active route entries from each sensor input to its assigned output. A separate configuration step resets links, propagates the sensor format, and configures every pipe input pad for that camera. A comment explains that output links are immutable, so unused pipes are also part of the media pipeline and their input pads are needed for link validation during streaming. For each active stream, ISI configures the corresponding pipe's input compose, source pad format, and capture device format in sequence, returning on an error at any step. Treating input and output as one setting cannot explain why an unused pipe's input is configured while its output is not. The provided implementation does not establish when routes are actually applied during initial acquisition.

## Does queueing buffers mean both cameras will complete?

Successful queueing does not mean completion, and the supplied material contains no test observing both cameras complete concurrently.

```mermaid
flowchart TB
  v1["Active configuration"]
  v2["Buffer export check"]
  v3["Actual allocation per stream"]
  v4["Minimum number of requests"]
  v5["Camera start"]
  v6["Limit check"]
  v7["Queue request check"]
  v8["Asynchronous pipeline <br/>handoff"]
  v9["Buffer completion callback"]
  v10["Request completion"]
  v11["Event loop processing"]
  v1 -->|"Check state and ownership"| v2
  v2 -->|"Export if checks pass"| v3
  v3 -->|"Create requests up to the <br/>minimum count"| v4
  v4 -->|"Attach buffers and start"| v5
  v5 -->|"Check requests on success"| v6
  v6 -->|"Forward if below the limit"| v7
  v7 -->|"Queue if checks pass"| v8
  v8 -->|"Receive a callback on <br/>completion"| v9
  v9 -->|"Complete when all buffers <br/>are deemed complete"| v10
  v10 -->|"Defer processing if not <br/>cancelled"| v11
```

The session allocates buffers for each stream, creates as many requests as the smallest actual allocation count, and attaches one buffer from each stream to each request. Camera checks that it is Configured and that the stream belongs to it and is active before forwarding buffer export; it checks the running state, request, and buffers when queueing a request. When the limit is reached, the session returns success without queueing the request, and it does not immediately requeue a completed request held by the sink. In deployment, check the allocator's rules for duplicate and external buffer lifetimes and the application of shared routing, then start both cameras together and directly verify completion of new requests and each buffer.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-6"></a>

Design book

# Why does one stream disappear when I request RAW and processed images together?

Review copy

## What survives a mixed request?

When RAW and processed images are requested together, RkISP1 may drop one depending on the first stream's type. If it actually reduces or removes streams, the validation status becomes Adjusted.

```mermaid
flowchart TB
  v1["Requested configuration"]
  v2["Empty configuration check"]
  v3["Explicit configuration check"]
  v4["Explicit depth check"]
  v5["Path count limit"]
  v6["First stream type"]
  v7["One RAW stream"]
  v8["Processed streams only"]
  v9["Mark Adjusted"]
  v10["Invalid"]
  v1 -->|"Check configuration"| v2
  v2 -->|"Return if empty"| v10
  v2 -->|"If nonempty, validate color <br/>spaces and check"| v3
  v3 -->|"Return if the explicit <br/>configuration is invalid"| v10
  v3 -->|"Check depth if explicitly <br/>configured"| v4
  v3 -->|"Limit the count if no <br/>explicit configuration <br/>exists"| v5
  v4 -->|"Return if depth is not 8, <br/>10, or 12 bits"| v10
  v4 -->|"Limit the count if depth is <br/>allowed"| v5
  v5 -->|"Mark Adjusted if the stream <br/>count decreases"| v9
  v5 -->|"Check the type after <br/>limiting the count"| v6
  v6 -->|"Keep only one if RAW"| v7
  v6 -->|"Remove remaining RAW <br/>streams if processed"| v8
  v7 -->|"Mark Adjusted if later <br/>streams were removed"| v9
  v8 -->|"Mark Adjusted if RAW <br/>streams were removed"| v9
```

Empty configurations and invalid explicit configurations are rejected before the count is limited, and an explicit depth must be 8, 10, or 12 bits. With one path, the stream count is first reduced to one; with two paths, it is reduced to at most two. If the first stream is RAW, all later streams are removed. If the first stream is processed, only remaining RAW streams are removed, so two processed streams continue through validation when two paths are available. Even if reducing or removing streams sets the status to Adjusted, a later path validation failure makes the final result Invalid.

## Which paths do the remaining streams use?

RkISP1 first tries to assign the remaining streams without adjustment, then retries with adjustments allowed if that fails.

```mermaid
flowchart TB
  v1["Remaining streams"]
  v2["Two-stream check"]
  v3["First stream copy check"]
  v4["Validate second stream first"]
  v5["Validate in original order"]
  v6["Path trial without <br/>adjustment"]
  v7["Retry with adjustment"]
  v8["Path assignment and size <br/>accumulation"]
  v9["Final sensor query"]
  v10["Invalid"]
  v1 -->|"Check the count"| v2
  v2 -->|"Check if there are two"| v3
  v2 -->|"Keep the order if there is <br/>one"| v5
  v3 -->|"Reverse the order if Valid <br/>on every available path"| v4
  v3 -->|"Keep the order unless Valid <br/>on every path"| v5
  v4 -->|"Try available paths"| v6
  v5 -->|"Try available paths"| v6
  v6 -->|"Assign on success"| v8
  v6 -->|"Retry on failure"| v7
  v7 -->|"Assign on success"| v8
  v7 -->|"Return if all fail"| v10
  v8 -->|"Query after assigning all <br/>streams"| v9
```

With two streams, the second is validated first only if a copy of the first is Valid on every available path; otherwise, the original order is preserved. When using a dewarper, an Adjusted result from the path itself does not reject the attempt without adjustment, but dewarper output adjustments and the minimum buffer count are checked separately. Sensor-side sizes from successful paths are accumulated and the final sensor format is queried again. If the returned format's size is null, it is replaced with the sensor resolution. This final result is not checked again against the explicit depth and size, and replacing the size alone does not guarantee that the code is valid.

## What difference does an explicit sensor configuration make?

With an explicit configuration, RkISP1 checks the depth of each path's RAW candidate and the size returned by the sensor. The search may stop early at the requested processed image format and miss a candidate.

```mermaid
flowchart TB
  v1["Configuration present"]
  v2["Iterate formats with <br/>explicit configuration"]
  v3["Matching-depth RAW <br/>candidate check"]
  v4["Explicit sensor output size <br/>check"]
  v5["Returned sensor size <br/>comparison"]
  v6["Format selection without <br/>configuration"]
  v7["Size validation without <br/>configuration"]
  v8["Path and device trial"]
  v9["Retry another path"]
  v10["Final sensor query"]
  v11["Raspberry Pi candidate check"]
  v12["Invalid"]
  v1 -->|"Iterate if RkISP1 has a <br/>configuration"| v2
  v2 -->|"Check after reaching the <br/>requested format or <br/>finishing iteration"| v3
  v3 -->|"Reject the path if no <br/>candidate exists"| v9
  v3 -->|"Check size if a candidate <br/>exists"| v4
  v4 -->|"Reject a processed path if <br/>the explicit sensor output <br/>size exceeds the limit"| v9
  v4 -->|"Query for a RAW path or a <br/>processed path within the <br/>limit"| v5
  v5 -->|"Reject if the returned size <br/>differs from the explicit <br/>size"| v9
  v5 -->|"Continue validation if <br/>sizes match"| v8
  v1 -->|"Select a format if RkISP1 <br/>has no configuration"| v6
  v6 -->|"May replace unsupported RAW <br/>with a RAW candidate or <br/>NV12 if none exists"| v7
  v7 -->|"Adjust size and test"| v8
  v8 -->|"Retry if validation or <br/>testing fails"| v9
  v9 -->|"Return if all available <br/>paths fail"| v12
  v9 -->|"If configured and another <br/>path exists, restart with <br/>that path#39;s formats"| v2
  v9 -->|"If unconfigured and another <br/>path exists, restart with <br/>that path#39;s formats"| v6
  v8 -->|"Query after assigning all <br/>streams"| v10
  v1 -->|"Select a candidate for <br/>Raspberry Pi"| v11
  v11 -->|"Return if explicit depth or <br/>size differs or subsequent <br/>validation fails"| v12
```

In a mixed request with a processed stream first, a sensor RAW candidate is still needed after the RAW stream is removed. During format iteration, sensor support and explicit depth checks apply only to RAW, so iteration also stops when it encounters the requested processed format. If no RAW candidate with the right depth has been found by then, that path is rejected even if a suitable candidate appears later; the result is Invalid if all other available paths also fail. With an explicit configuration, a supported requested RAW format may be retained; otherwise, it is replaced with a matching-depth RAW candidate found during iteration. A RAW path queries the sensor size using the selected stream's code. A processed path is rejected before the query if the explicit sensor output size exceeds the sensor resolution limit; otherwise, it queries using the candidate RAW code. If the returned size differs from the explicit size or subsequent validation fails, another available path can be tried from the beginning. After all streams are assigned, the final sensor format is queried again but is not rechecked against the explicit depth and size. Without an explicit configuration, unsupported RAW may be replaced with another RAW format, or with NV12 if no candidate exists, and the RAW size is adjusted to the size returned by the sensor. A processed image's size need not match the sensor output size, but it must pass size checks and device testing. Raspberry Pi classifies RAW and processed streams separately and sorts them by size. With an explicit configuration, the selected candidate must match both depth and size. Without one, it selects a candidate by score based on the depth and size of the largest RAW stream, or the default RAW depth and the size of the largest processed image. An exact match is therefore not guaranteed, and subsequent platform validation and device testing must also pass.

## Does passing a trial guarantee successful application?

A trial refines a candidate configuration; applying it can fail separately.

```mermaid
flowchart TB
  v1["RkISP1 trial"]
  v2["Save trial results"]
  v3["Start actual configuration"]
  v4["RkISP1 link setup"]
  v5["RkISP1 sensor application"]
  v6["Pipe and ISP setup"]
  v7["RkISP1 video application"]
  v8["Raspberry Pi initialization"]
  v9["Raspberry Pi sensor <br/>application"]
  v10["Platform configuration"]
  v11["IPA configuration"]
  v12["Return error"]
  v1 -->|"Save stride and size"| v2
  v2 -->|"Start actual configuration <br/>separately after the trial"| v3
  v3 -->|"Set up links for RkISP1"| v4
  v4 -->|"Apply the sensor <br/>configuration on success"| v5
  v5 -->|"Set up the pipe, ISP, and <br/>related components if <br/>nonnegative"| v6
  v6 -->|"Apply the video device <br/>configuration on success"| v7
  v7 -->|"Return if device <br/>application fails or <br/>returned size or fourcc <br/>differs"| v12
  v3 -->|"Clean up state for <br/>Raspberry Pi"| v8
  v8 -->|"Apply the sensor <br/>configuration after <br/>clearing buffers and <br/>external flags"| v9
  v9 -->|"Configure the platform if <br/>zero"| v10
  v10 -->|"Configure IPA on success"| v11
  v4 -->|"Return on failure"| v12
  v5 -->|"Return if negative"| v12
  v6 -->|"Return if pipe, ISP, or <br/>related setup fails"| v12
  v9 -->|"Return if nonzero"| v12
  v10 -->|"Return on failure"| v12
  v11 -->|"Return on failure"| v12
```

The RkISP1 trial saves the returned plane's stride and frameSize but does not compare the size and fourcc returned by the trial. Actual video application propagates errors and returns EINVAL if the returned size or fourcc differs. Raspberry Pi releases buffers and clears external flags, then configures the sensor, platform, and IPA in that order, stopping if the sensor returns a nonzero value. RkISP1 sets up links first and stops if the sensor returns a negative value; subsequent pipe and ISP setup can also fail independently.

## When does Raspberry Pi's adjustment status change?

If the orientation or RAW Bayer order changes, or platform validation returns Adjusted, the overall status becomes Adjusted. If a subsequent device trial fails, it returns Invalid.

```mermaid
flowchart TB
  v1["Orientation validation"]
  v2["Sensor candidate check"]
  v3["RAW order adjustment"]
  v4["Platform validation"]
  v5["Device trial"]
  v6["Apply trial results"]
  v7["Invalid"]
  v8["Final status"]
  v1 -->|"Reflect orientation changes <br/>in status and check the <br/>candidate"| v2
  v2 -->|"Return if explicit depth or <br/>size differs"| v7
  v2 -->|"Check the transformed order <br/>if the check passes"| v3
  v3 -->|"Mark Adjusted if the RAW <br/>format changes, then <br/>validate"| v4
  v4 -->|"Return if Invalid"| v7
  v4 -->|"Reflect Adjusted in status <br/>and test; also test if Valid"| v5
  v5 -->|"Return on failure"| v7
  v5 -->|"Apply results on success"| v6
  v6 -->|"Return status"| v8
```

The status becomes Adjusted if the sensor's computed orientation differs from the request or the RAW pixel format changes to match the transformed Bayer order. If platform validation returns Invalid, it returns before the device trial; if Adjusted, it updates the status and then runs the trial. After the trial, if updateStreamConfig reflects a change to the pixel format, size, or color space, the status becomes Adjusted, and the first plane's stride and frameSize are also saved. Earlier color space normalization does not mark the status Adjusted solely for filling unspecified values or converting a shared YUV color space assigned to an RGB stream to an RGB color space.

## How do sensors apply an explicit configuration?

Raw and Legacy sensors find an exact output size among codes with the requested depth, then apply the format.

```mermaid
flowchart TB
  v1["Explicit sensor <br/>configuration"]
  v2["Validity check"]
  v3["Search codes by depth"]
  v4["Search for exact size"]
  v5["Apply format"]
  v6["Return output format"]
  v7["Return error"]
  v1 -->|"Check validity"| v2
  v2 -->|"Return if invalid"| v7
  v2 -->|"Search if valid"| v3
  v3 -->|"Return if no code exists"| v7
  v3 -->|"Search if a code exists"| v4
  v4 -->|"Return if no size exists"| v7
  v4 -->|"Apply if matched"| v5
  v5 -->|"Return on failure"| v7
  v5 -->|"Record the returned format <br/>on success if a pointer is <br/>provided"| v6
```

If multiple codes match the exact size, a later code may overwrite an earlier one. If setFormat fails, it returns an error; on success, it records the applied format if an output pointer is provided, but does not recheck that format's size against the request. Both implementations still omit actual size calculations using cropping and subsampling. The provided sensor test checks that a 1024x768 request returns SBGGR10 and 4096x2160, but does not show an execution result or application of an explicit configuration.

## What should you check directly in the format list?

Even if sensor codes and path formats are listed, check whether usable sizes remain for each code.

```mermaid
flowchart TB
  v1["Path format enumeration"]
  v2["Fixed formats and existing <br/>limits"]
  v3["Filter known formats"]
  v4["Per-code size filter"]
  v5["Highest-depth default format"]
  v6["Empty sizes for code"]
  v7["All-code size filter"]
  v8["Empty combined list"]
  v9["Check actual device"]
  v1 -->|"Use if enumeration is empty"| v2
  v1 -->|"Filter if enumeration has <br/>results"| v3
  v3 -->|"Filter sizes when <br/>generating RAW"| v4
  v4 -->|"Leave the list empty if all <br/>sizes for the code are <br/>filtered out"| v6
  v4 -->|"Choose the highest bit <br/>depth as default"| v5
  v6 -->|"May select the format even <br/>if its size list is empty"| v5
  v3 -->|"Collect and filter sizes <br/>across all sensor codes"| v7
  v7 -->|"Leave the list empty if all <br/>sizes are filtered out"| v8
  v8 -->|"Check the boundary for the <br/>last-element reference"| v9
  v5 -->|"Check per-code sizes and <br/>application"| v9
  v2 -->|"Check fallback formats and <br/>application"| v9
```

If enumeration is empty, RkISP1 uses a fixed format list and existing resolution limits. Otherwise, it filters known formats and sizes for each sensor code and selects the RAW format with the highest bit depth as the default. A format may be selected as the default even if all sizes for its code were filtered out. Separately, if the combined and filtered sizes from all sensor codes are empty, the size filter references the last element, so a safe fallback has not been established. Check per-code sizes and actual application results on the target device, and consult the relevant enumeration implementation and kernel documentation for older kernels' resizer fallback values and removal conditions.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-7"></a>

Design book

# Why requests can be rejected after a restart even when adjusted caps are accepted

Review copy

## Why can the same configuration produce different results?

Even if the adjusted configuration becomes valid, camera configuration and acceptance by the peer pad must be checked separately.

```mermaid
flowchart TB
  v1["Peer caps"]
  v2["Initial configuration <br/>validation"]
  v3["Camera revalidation"]
  v4["New caps acceptance"]
  v1 -->|"Choose the configuration"| v2
  v2 -->|"Pass the same object if <br/>Valid or Adjusted"| v3
  v3 -->|"Continue checking if <br/>configuration succeeds"| v4
```

Suppose the configuration uses the size offered by the peer, but the first validation adjusts a value. Whether the camera can actually apply that configuration and whether the peer accepts the resulting caps are separate questions. Combining them into one check cannot explain a case where the camera considers the configuration valid but the peer rejects the new caps.

## What passes from initial validation to configuration revalidation?

If the first validation returns Invalid, stop. If it returns Adjusted or Valid, pass the same configuration object to the camera.

```mermaid
flowchart TB
  v1["Initial validation"]
  v2["Invalid: stop"]
  v3["Adjusted configuration"]
  v4["Valid configuration"]
  v5["Configuration access check"]
  v6["Stream disconnection"]
  v7["Revalidation"]
  v8["Revalidation failure"]
  v9["Pipeline configuration"]
  v10["Configuration success"]
  v1 -->|"Stop if Invalid"| v2
  v1 -->|"Pass it on if Adjusted"| v3
  v1 -->|"Pass it on if Valid"| v4
  v3 -->|"Request configuration"| v5
  v4 -->|"Request configuration"| v5
  v5 -->|"Clear connections if access <br/>is allowed"| v6
  v6 -->|"Revalidate the configuration"| v7
  v7 -->|"Return EINVAL if not Valid"| v8
  v7 -->|"Delegate if Valid"| v9
  v9 -->|"Check for success and <br/>stream connections"| v10
```

If the access check fails, the function returns before clearing existing connections. If revalidation returns Adjusted again, configuration ends with EINVAL; a pipeline configuration failure is returned unchanged. Even if the pipeline succeeds, a missing stream connection clears the active list and causes failure. The color space validation documentation advises carefully checking adjusted color spaces, but the supplied material does not enumerate every adjustment possible during general validation.

## When is the peer asked to accept new caps?

The peer is queried for acceptance of new caps only when the first validation returns Adjusted; the caps event can fail even when it returns Valid.

```mermaid
flowchart TB
  v1["Configuration success"]
  v2["Initial validation result"]
  v3["Adjusted caps acceptance <br/>query"]
  v4["Acceptance rejected"]
  v5["Caps event"]
  v6["Event failure"]
  v7["Negotiation continues"]
  v1 -->|"Check the initial result"| v2
  v2 -->|"Query if Adjusted"| v3
  v3 -->|"Stop if rejected"| v4
  v3 -->|"Send the event if accepted"| v5
  v2 -->|"Send the event if Valid"| v5
  v5 -->|"Stop if sending fails"| v6
  v5 -->|"Continue if sending succeeds"| v7
```

After successful configuration, new caps are created from the configuration and the frame rate is added. If the configuration was adjusted and the peer rejects the new caps in response to the query, negotiation fails before the event. If it was not adjusted, the event is sent without a separate acceptance query. Even if the event succeeds, allocator or pool creation can fail later.

## When does the camera stop if different caps arrive during operation?

If the response for a pad requesting renegotiation is empty or its first caps structure differs, the camera is stopped, the completed list is cleared, and renegotiation begins.

```mermaid
flowchart TB
  v1["Task entry"]
  v2["EOS check"]
  v3["Pad renegotiation check"]
  v4["Peer caps query"]
  v5["Empty response or different <br/>first structure"]
  v6["Same first structure"]
  v7["Camera stop"]
  v8["Clear completed list"]
  v9["Renegotiation"]
  v1 -->|"Pause first, then check"| v2
  v2 -->|"Check if there is no EOS"| v3
  v3 -->|"Query pads requesting <br/>renegotiation"| v4
  v4 -->|"Classify as empty or <br/>different"| v5
  v4 -->|"Classify as nonempty and <br/>matching"| v6
  v6 -->|"Check remaining pads"| v3
  v5 -->|"Call stop"| v7
  v7 -->|"Clear the list after stop <br/>returns"| v8
  v8 -->|"Renegotiate"| v9
```

If the first structure matches, that pad alone does not trigger reconfiguration, and the other pads are checked. If EOS is present, it is forwarded to the pads and the function returns before this check. The stop return value is not checked, and the list cleared is the completed list. A normal camera stop synchronously completes cancellation of pending requests, but cleanup cannot be assumed for every failure of this call.

## Does queueing also stop if renegotiation or restart fails?

A renegotiation failure during operation requests that the task stop, but the current call does not return and continues attempting to start the camera and process requests.

```mermaid
flowchart TB
  v1["Renegotiation result"]
  v2["Negotiation failure"]
  v3["Stop request"]
  v4["Camera start"]
  v5["Request creation"]
  v6["Buffer acquisition"]
  v7["Camera queueing"]
  v8["Wrapper retained"]
  v9["Request processing stops"]
  v1 -->|"Report an error on failure"| v2
  v2 -->|"Request task stop"| v3
  v3 -->|"Attempt to start without <br/>returning"| v4
  v1 -->|"Attempt to start on success <br/>too"| v4
  v4 -->|"Create a request without <br/>checking the return value"| v5
  v5 -->|"Acquire buffers if creation <br/>succeeds"| v6
  v5 -->|"Stop if creation fails"| v9
  v6 -->|"Call queueing after <br/>acquiring all buffers"| v7
  v6 -->|"Return if acquisition fails"| v9
  v7 -->|"Retain the wrapper without <br/>checking the return value"| v8
```

If start fails, Camera does not transition to Running, and a later Camera queueing call may be rejected by the state check. The GStreamer side does not check that return value, however; it retains the wrapper and returns success, which does not mean the request was accepted or completed. By contrast, negotiation or start failure on initial entry returns immediately after requesting that the task stop. If there are insufficient buffers, the function returns without queueing the request wrapper. A normal completion callback moves the wrapper to the completed list and resumes the task.

## What has been verified?

The supplied tests check file counts for repeated configuration and the basic execution path of a two-stream pipeline.

The camera test makes up to 10 attempts with the same default configuration and compares file counts, but does not check each attempt's return value in the loop. The 100ms timer runs only if earlier steps succeed and execution reaches event processing. The two-stream test also does not check dynamic caps changes or restart failures. Next, check the adjusted configuration, the peer's acceptance of new caps, and the restart and queueing return values separately on the actual target pipeline.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-8"></a>

Design book

# Why configuration fails at an intermediate pad after finding a path

Review copy

## Does finding a path complete configuration?

Even after finding a path from the sensor to the crossbar switch, you must configure the intermediate links and pad formats separately.

```mermaid
flowchart TB
  v1["Sensor"]
  v2["Path search"]
  v3["Selected path"]
  v4["Link activation"]
  v5["Pad format configuration"]
  v1 -->|"Provides the starting point"| v2
  v2 -->|"Records the path if found"| v3
  v3 -->|"Uses it in separate <br/>configuration"| v4
  v4 -->|"Proceeds through sensor <br/>configuration after success"| v5
```

The search records a path without checking whether its links are currently active. Treating search and activation as a single responsibility cannot explain finding a path with inactive links and then failing to activate them.

## Which source pads become candidates?

If active routes connected to an intermediate entity's entry sink have valid source pads, only those pads become candidates.

```mermaid
flowchart TB
  v1["Intermediate sink reached"]
  v2["Active route lookup"]
  v3["Valid results found"]
  v4["Matching source pads"]
  v5["Empty result"]
  v6["All source pads"]
  v7["Downstream link search"]
  v1 -->|"Queries active routes"| v2
  v2 -->|"Checks the results"| v3
  v3 -->|"Restricts candidates if <br/>found"| v4
  v2 -->|"Checks for an empty result"| v5
  v5 -->|"Selects all if empty"| v6
  v4 -->|"Searches for connections"| v7
  v6 -->|"Searches for connections"| v7
```

The search treats the result as empty and examines all source pads not only when there are no active routes, but also when it cannot open the device or read routes, or when a route's source pad is invalid. The starting point has no entry sink, so it uses the same fallback. The search returns an error if it cannot find the target.

## Who enables the selected links, and how are failures handled?

The ISI configuration caller requests activation of the path's links, skipping those already enabled and enabling the rest.

```mermaid
flowchart TB
  v1["Path links"]
  v2["Active state check"]
  v3["Already active"]
  v4["Inactive link"]
  v5["Activation request"]
  v6["Next link"]
  v7["Return error"]
  v1 -->|"Checks the state"| v2
  v2 -->|"Branches if active"| v3
  v3 -->|"Proceeds without a request"| v6
  v2 -->|"Branches if inactive"| v4
  v4 -->|"Requests activation"| v5
  v5 -->|"Proceeds on success"| v6
  v5 -->|"Returns a negative error"| v7
```

If the request fails, the link object returns the error without updating its flags, and the loop does not undo links enabled earlier. The provided scope does not show whether cleanup occurs elsewhere afterward.

## What happens if an intermediate sink's format differs?

Even if sink configuration succeeds, a returned code or size that differs from the preceding source causes an error. A difference in color space alone passes this comparison.

```mermaid
flowchart TB
  v1["Source format"]
  v2["Sink format request"]
  v3["Configuration result check"]
  v4["Return configuration error"]
  v5["Code and size comparison"]
  v6["Mismatch error"]
  v7["Next link after match"]
  v8["Read intermediate source"]
  v1 -->|"Copies the format and <br/>requests it"| v2
  v2 -->|"Checks the result"| v3
  v3 -->|"Returns a negative result"| v4
  v3 -->|"Compares on success"| v5
  v5 -->|"Returns an error on mismatch"| v6
  v5 -->|"Proceeds on match"| v7
  v7 -->|"Reads the next source"| v8
```

After the sensor, the code rereads each intermediate entity's source pad format, so it does not assume that the preceding sink format is identical to the next source format. On success, the configuration accessor updates its argument with the format returned by the driver. However, the provided material lacks the relevant overload declaration and body, so it cannot confirm whether a pad-number call is converted to stream 0 and the active format.

## What should you check after an error?

The visible error paths do not restore previously configured links and formats, so check the actual device state before retrying.

In particular, if sink configuration succeeds but the subsequent code or size comparison fails, no action to undo that configuration is visible. The provided VIMC test checks link flags and adjusted sizes, but it does not verify the state after this failure or differences in color space. Check whether recovery occurs on your device and in higher-level error handling.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-9"></a>

Design book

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

<a id="doc-10"></a>

Design book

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

<a id="doc-11"></a>

Design book

# Why doesn't the request wait on the new fence even though it was passed in?

Review copy

## What does the request wait for if registration is rejected?

Even if a new fence is passed in, the request does not wait on it if registration is rejected.

```mermaid
flowchart TB
  v1["Buffer registration attempt"]
  v2["Null stream check"]
  v3["Remaining fence check"]
  v4["Duplicate stream check"]
  v5["Registration succeeded"]
  v6["Registration rejected"]
  v1 -->|"Begin checking"| v2
  v2 -->|"Reject if null"| v6
  v2 -->|"Continue checking if <br/>non-null"| v3
  v3 -->|"Reject if a fence remains"| v6
  v3 -->|"Continue checking if no <br/>fence remains"| v4
  v4 -->|"Reject if duplicate"| v6
  v4 -->|"Register if not duplicate"| v5
```

If the stream is null, registration returns -EINVAL before checking for an existing fence or a duplicate stream. Otherwise, it first checks for a remaining fence on the buffer, then checks for a duplicate stream if no fence remains. Either condition returns -EEXIST. On rejection, the buffer map and completion waiting set remain unchanged, and the new fence is not moved. Whether preparation waits on an existing fence depends on whether the buffer is in this request's completion waiting set. If the checks pass, registration returns 0 and adds the buffer to the map and completion waiting set. If the same buffer is already in the set, a new element is not guaranteed. The caller must keep the registered buffer valid until the request completion callback.

## When does ownership of the new fence transfer?

Even after successful registration, the buffer takes ownership of the new fence only if it exists and is valid.

```mermaid
flowchart TB
  v1["Successful registration"]
  v2["New fence check"]
  v3["Buffer owns fence"]
  v4["No move"]
  v1 -->|"Check the fence"| v2
  v2 -->|"Move if present and valid"| v3
  v2 -->|"Do not move if invalid or <br/>absent"| v4
```

An invalid fence object is not moved, and an absent fence provides no object to move. The new fence is not moved on failure either, but a temporary object may reach the end of its lifetime after the call. The documentation says the request is applied to the hardware after all valid fences have signaled, and the library releases completed fences.

## Does capture finish when the fence signals?

When the last awaited fence signals, request preparation is complete, but that does not mean the buffer is complete.

```mermaid
flowchart TB
  v1["Start preparation"]
  v2["Pending buffer check"]
  v3["Fence notifier check"]
  v4["Immediate ready signal"]
  v5["Wait for fence notification"]
  v6["Handle fence signal"]
  v7["Remaining notifier check"]
  v8["Ready after last signal"]
  v9["Wait for buffer completion"]
  v1 -->|"Find fences"| v2
  v2 -->|"Create a notifier for each <br/>fence"| v3
  v3 -->|"Signal immediately if no <br/>notifiers exist"| v4
  v3 -->|"Wait if notifiers exist"| v5
  v5 -->|"Handle the notification"| v6
  v6 -->|"Remove the fence and <br/>notifier"| v7
  v7 -->|"Wait if notifiers remain"| v5
  v7 -->|"Remove the timer and signal <br/>if none remain"| v8
  v8 -->|"Distinguish readiness from <br/>buffer completion"| v9
  v4 -->|"Distinguish readiness from <br/>buffer completion"| v9
```

Even if a buffer whose new fence registration was rejected has an existing fence, preparation waits on that fence only if the buffer is already in this request's completion waiting set. If the buffer is not in the set, preparation does not wait on its existing fence. Preparation checks buffers in the set for fences and creates notifiers. If there are no notifiers, it marks the request ready and signals immediately. When a fence notification arrives, it removes the corresponding fence and notifier, then returns if other notifiers remain. When the last notifier is removed, it removes the timer, marks the request ready, and signals. This does not clear the completion waiting set, so treating readiness and buffer completion as the same state cannot account for a ready request whose buffer has not yet completed.

## What happens if no signal arrives?

A timeout of 0 waits without a timer. When a configured timeout expires, the request cancels the remaining buffers and signals readiness.

```mermaid
flowchart TB
  v1["Wait for fence notification"]
  v2["Timeout check"]
  v3["Wait without timer"]
  v4["Start timer"]
  v5["Expiration callback"]
  v6["Assert notifiers remain"]
  v7["Remove notifiers"]
  v8["Cancel request"]
  v9["Ready signal"]
  v10["Unsignaled fences remain on <br/>buffers"]
  v11["Caller retrieves fences"]
  v1 -->|"Check the timeout"| v2
  v2 -->|"Wait if 0"| v3
  v2 -->|"Start timer if nonzero"| v4
  v4 -->|"Call on expiration"| v5
  v5 -->|"Assert notifiers remain"| v6
  v6 -->|"Remove notifiers"| v7
  v7 -->|"Cancel the request"| v8
  v8 -->|"Mark ready and signal"| v9
  v8 -->|"Leave fences in place"| v10
  v10 -->|"Caller retrieves fences <br/>separately"| v11
```

Cancellation marks pending buffers canceled and signals completion for each, then clears the waiting set and timer. It leaves unsignaled fences on the buffers. The caller must retrieve those fences separately with releaseFence. A ready signal also occurs when preparation fails, and the cancellation function itself does not set the request's final status. Fences that have already signaled and been removed cannot be retrieved.

## What should you check before reusing a buffer?

The caller must retrieve remaining fences with releaseFence, handle them appropriately, and then register the buffer again.

```mermaid
flowchart TB
  v1["Canceled buffer"]
  v2["Retrieve remaining fence"]
  v3["Default request reuse"]
  v4["Buffer reregistration check"]
  v5["Registration succeeded"]
  v6["Registration failed"]
  v7["Camera queueing"]
  v1 -->|"Caller retrieves the fence"| v2
  v2 -->|"Handle the fence, then reset"| v3
  v3 -->|"Register again"| v4
  v4 -->|"Return success if checks <br/>pass"| v5
  v4 -->|"Return failure if another <br/>condition fails"| v6
  v5 -->|"May request queueing <br/>afterward"| v7
```

The caller is responsible for handling the retrieved fence and its file descriptor. Retrieval alone does not guarantee completion of external work. Default reuse clears the existing buffer map, but reregistration still checks the stream and remaining fences, returning 0 on success or a negative error on failure. Follow the documented condition not to use ReuseBuffers when using fences. The provided implementation alone does not establish the return conditions for camera queueing. A separate cam wrapper returns 0 without actually queueing when the capture limit is reached.

## Does a passing test verify both paths?

The provided test is written to verify the cancellation and signaling paths, but the excerpt alone cannot confirm that it passed or that both paths executed.

```mermaid
flowchart TB
  v1["Start test"]
  v2["Verify unsignaled request"]
  v3["Verify signaled request"]
  v4["Check final result"]
  v1 -->|"Expect cancellation and <br/>fence retrieval"| v2
  v1 -->|"Expect a signal at 10ms and <br/>normal completion"| v3
  v2 -->|"Reflect verification <br/>failures"| v4
  v3 -->|"Reflect failures from <br/>checks that ran"| v4
```

The test uses at least two buffers and two eventfds. It is configured to check cancellation status and retrieval of the same valid FD for the unsignaled request, and normal completion and absence of a fence for the signaled request. However, the final return does not check a minimum completion count, and the callback does not check the return values of reregistration or requeueing. Therefore, a passing test does not prove that the signaled request was verified. When checking directly, record completion of both requests and each return value.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-12"></a>

Design book

# Why is there no completion notification when a later request finishes first?

Review copy

## When do completion and notification differ?

Even if a later request sent to the device finishes first, its completion notification waits while an earlier request is Pending.

```mermaid
flowchart TB
  v1["Earlier request sent to <br/>device"]
  v2["Later request sent to device"]
  v3["Later request completes"]
  v4["Check status at front of <br/>list"]
  v5["Send completion <br/>notification for completed <br/>request"]
  v6["Stop at first Pending <br/>request"]
  v1 -->|"Check at front of list"| v4
  v2 -->|"May finish first"| v3
  v3 -->|"Check after completion"| v4
  v4 -->|"Remove and notify if not <br/>Pending"| v5
  v5 -->|"Check next request at front"| v4
  v4 -->|"Stop if Pending"| v6
```

Once the earlier request also completes, completion notifications are sent in order for requests that are not Pending, starting at the front of the list and stopping at the next Pending request. Treating the preparation queue and completion list as having the same responsibility cannot explain why notifications remain ordered when device processing completes out of order.

## What is checked before accepting requests?

A configuration is applied only if the state permits it and the configuration is fully valid. Submission requires a running camera and a valid request.

```mermaid
flowchart TB
  v1["Configuration state check"]
  v2["Configuration validation"]
  v3["Handler applies <br/>configuration"]
  v4["Check stream connections"]
  v5["Check submission state and <br/>request"]
  v6["Request submission"]
  v1 -->|"Proceed if allowed"| v2
  v2 -->|"Proceed if Valid"| v3
  v3 -->|"Check on success"| v4
  v4 -->|"Check after connection"| v5
  v5 -->|"Allow if checks pass"| v6
```

If configuration validation returns Adjusted or Invalid, the configuration is not applied. Handler errors are also returned unchanged. If a stream connection is missing after success, the active list is cleared and an error is returned. Submission is also documented to check camera ownership, Pending status and the control list, and to reject requests without buffers. Buffers must remain valid until the completion callback, and fences left after a timeout must be recovered before reuse.

## When does cam skip submission?

cam skips submission because of the capture limit only when the limit is nonzero and the submission count has reached it.

```mermaid
flowchart TB
  v1["Prepare request"]
  v2["Check submission limit"]
  v3["Return on reaching limit"]
  v4["Check for script"]
  v5["Merge controls"]
  v6["Increment submission count"]
  v7["Submit to Camera"]
  v1 -->|"Proceed"| v2
  v2 -->|"Return if nonzero limit <br/>reached"| v3
  v2 -->|"Otherwise check"| v4
  v4 -->|"Merge if present"| v5
  v4 -->|"Increment if absent"| v6
  v5 -->|"Increment after merging"| v6
  v6 -->|"Submit after incrementing"| v7
```

cam attaches buffers with the same index from each stream to each request and returns failures from request creation or buffer addition. If a script exists, cam merges its controls for the current count with overwrite enabled immediately before submission. It increments the count and submits even without a script. The count increases before the submission result is received. The handler must configure the device so those controls apply to the frames in the request buffers, but the specific implementation is not shown here.

## What if the front request is slow to become ready?

Queue processing stops if the request at the front is not ready or the device limit is reached, even if a later request is ready.

```mermaid
flowchart TB
  v1["Enqueue request"]
  v2["Check fences"]
  v3["Immediate ready signal"]
  v4["Wait for fences"]
  v5["Cancel on timeout"]
  v6["Asynchronous ready signal"]
  v7["Reprocess queue"]
  v8["Check device limit"]
  v9["Check readiness at front"]
  v10["Stop processing"]
  v11["Remove ready request"]
  v12["Device submission path"]
  v1 -->|"Start preparation"| v2
  v2 -->|"Signal if no fences"| v3
  v2 -->|"Wait if fences exist"| v4
  v4 -->|"Cancel on timeout"| v5
  v4 -->|"Signal readiness when all <br/>fences signal"| v6
  v5 -->|"Signal readiness after <br/>cancellation"| v6
  v3 -->|"Invoke"| v7
  v6 -->|"Invoke"| v7
  v7 -->|"Check first"| v8
  v8 -->|"Stop if list size equals <br/>maximum"| v10
  v8 -->|"Check if size differs from <br/>maximum"| v9
  v9 -->|"Stop if not ready"| v10
  v9 -->|"Remove if ready"| v11
  v11 -->|"Process after removal"| v12
  v12 -->|"Check again if requests <br/>remain queued"| v8
```

The handler queues the request and starts preparation with a 300ms timeout. It sends a ready signal when all fences signal, or cancels the request and then signals on timeout. Ready signals and request completion trigger reprocessing. A ready request at the front is removed from the queue before being passed to the device submission path. Thus, while an earlier request remains at the front of the preparation queue, a later request cannot bypass it for device submission.

## Which signal comes first if device submission fails?

If device submission fails, each remaining buffer is canceled and its buffer completion signal is sent before the request is completed. However, request completion notification waits if an earlier request is Pending.

```mermaid
flowchart TB
  v1["Register before device <br/>submission"]
  v2["Check cancellation"]
  v3["Device submission"]
  v4["Submission failure"]
  v5["Cancel and signal remaining <br/>buffers"]
  v6["Explicit request completion"]
  v7["Check front of completion <br/>list"]
  v8["Notify in order"]
  v9["Stop at first Pending <br/>request"]
  v1 -->|"Check after registration"| v2
  v2 -->|"Complete if already canceled"| v6
  v2 -->|"Submit if not canceled"| v3
  v3 -->|"Fail if nonzero"| v4
  v4 -->|"Cancel remaining buffers"| v5
  v5 -->|"Complete after signaling"| v6
  v6 -->|"Check list"| v7
  v7 -->|"Remove and notify if not <br/>Pending"| v8
  v8 -->|"Check next request at front"| v7
  v7 -->|"Stop if Pending"| v9
```

An already canceled request is completed without submission to the device. Normal buffer completion sends a signal, updates tracking and returns whether it was the last buffer, but does not automatically complete the request. The handler must therefore complete it explicitly after any necessary work. Request status is determined by an internal cancellation flag. Completion of a canceled buffer can set the flag, and the request cancellation path also sets it even if no buffers remain. The handler must not access the request after the completion call returns.

## What should the application check?

cam does not process canceled requests and defers processing of other requests to the event loop.

If the capture limit has already been reached when processing begins, further processing is also skipped. A single-stream test was written to count normally completed requests and successful buffers and check that the counts match, but no execution results were provided. Next, check how the handler in use writes metadata and cam’s output handling, which was omitted here.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-13"></a>

Design book

# Can a request complete if frame generation fails?

Review copy

## Can a failed frame still complete a request?

A buffer whose frame generation failed still emits a completion signal, which can lead to request completion.

```mermaid
flowchart TB
  v1["Frame generation result"]
  v2["Error buffer"]
  v3["Successful buffer"]
  v4["Buffer completion signal"]
  v5["All buffers complete check"]
  v6["Request completion"]
  v7["Incomplete buffer under <br/>common contract"]
  v8["Submission queue head check"]
  v9["Pending head"]
  v10["Non-Pending head"]
  v11["No incomplete buffers check"]
  v12["Request notification"]
  v1 -->|"Mark as error if nonzero"| v2
  v1 -->|"Keep as successful if zero"| v3
  v2 -->|"Emit completion signal"| v4
  v3 -->|"Emit completion signal"| v4
  v4 -->|"Check completion"| v5
  v5 -->|"Proceed if all are complete"| v6
  v5 -->|"Skip the completion call if <br/>any buffers remain <br/>incomplete under the common <br/>contract"| v7
  v6 -->|"Check after completing the <br/>request"| v8
  v8 -->|"Stop notifications if <br/>Pending"| v9
  v8 -->|"Select if not Pending"| v10
  v10 -->|"Verify that no buffers <br/>remain incomplete"| v11
  v11 -->|"Remove and notify after <br/>verification"| v12
```

Although a generation failure might seem to prevent request completion, the virtual camera marks the buffer as an error and still emits a completion signal. Treating buffer and request completion as one operation cannot explain why request completion is handled separately after the error buffer is reported. The current virtual implementation supports only one stream, and the incomplete buffer branch in the diagram represents a general condition of the common completion contract. Even after a request is marked complete, notifications stop if the head of the submission queue is Pending; otherwise, an ASSERT verifies that the head has no incomplete buffers.

## When is a virtual request processed?

Virtual queue registration records a target time, schedules processing, and returns without waiting for completion.

```mermaid
flowchart TB
  v1["Common queue"]
  v2["Limit and readiness check"]
  v3["Device queue registration"]
  v4["Target time recording"]
  v5["Processing scheduling"]
  v6["Target time wait"]
  v7["Buffer pair copy"]
  v8["Frame processing"]
  v9["Registration deferred"]
  v1 -->|"Check the head"| v2
  v2 -->|"Stop if the limit is <br/>reached or the head is not <br/>ready"| v9
  v2 -->|"Remove and pass on the head <br/>if possible"| v3
  v3 -->|"Record in the virtual <br/>implementation"| v4
  v4 -->|"Schedule through the queue"| v5
  v5 -->|"Wait in the scheduled task"| v6
  v6 -->|"Copy after waiting"| v7
  v7 -->|"Process the copied pairs"| v8
```

The common path removes the ready head from the queue before placing it in the device queue to handle reentrancy. The virtual implementation records the later of the current time and the previous target plus the frame period as SensorTimestamp, records FrameDuration, and then schedules work. The work waits until the target time, then copies the stream configuration and buffer pointer pairs. It avoids continuing to traverse the original buffer map because the application may already manage the request when the last buffer signal returns.

## Does generation failure change the completion condition?

The virtual callback decides whether to call completeRequest based on the return value of completeBuffer, not the generation result.

```mermaid
flowchart TB
  v1["Image conversion"]
  v2["Generation result check"]
  v3["FrameError marking"]
  v4["Buffer completion signal"]
  v5["completeBuffer call"]
  v6["All buffers complete check"]
  v7["completeRequest call"]
  v8["Completion call skipped <br/>under common contract"]
  v1 -->|"Pass the return value"| v2
  v2 -->|"Mark as error if nonzero"| v3
  v2 -->|"Emit the signal if zero"| v4
  v3 -->|"Emit the signal even on <br/>error"| v4
  v4 -->|"Call from the callback"| v5
  v5 -->|"Return the tracking result"| v6
  v6 -->|"Call if true"| v7
  v6 -->|"Skip if false"| v8
```

The image generator returns -1 for unsupported formats and passes through conversion errors for supported formats. Virtual processing marks a nonzero result as FrameError but still emits a completion signal. Common completion handling first reports the buffer to the application, then returns whether all buffers are complete. If the return value is true, the virtual callback calls completeRequest; if false, it does not. Because the current virtual implementation supports only one stream, the false branch with other buffers remaining represents a general condition of the common contract.

## What happens when a UVC buffer is missing or ready?

UVC passes registration errors to common cancellation and does not check the completion return value in the buffer-ready callback.

```mermaid
flowchart TB
  v1["UVC queue entry"]
  v2["Stream buffer check"]
  v3["Missing buffer error"]
  v4["Control processing"]
  v5["Control result check"]
  v6["Device buffer registration"]
  v7["Registration result check"]
  v8["Registration success"]
  v9["Common cancellation"]
  v10["UVC buffer-ready callback"]
  v11["Timestamp recording and <br/>buffer completion"]
  v12["Request completion call"]
  v1 -->|"Find the buffer"| v2
  v2 -->|"Return an error if missing"| v3
  v3 -->|"Cancel in the common caller"| v9
  v2 -->|"Process controls if present"| v4
  v4 -->|"Pass the result"| v5
  v5 -->|"Return the error and cancel <br/>if negative"| v9
  v5 -->|"Register if nonnegative"| v6
  v6 -->|"Pass the result"| v7
  v7 -->|"Return the error and cancel <br/>if negative"| v9
  v7 -->|"Return 0 if nonnegative"| v8
  v8 -->|"Invoke the callback when <br/>the buffer-ready signal <br/>arrives"| v10
  v10 -->|"Record the buffer timestamp <br/>and complete the buffer"| v11
  v11 -->|"Call without checking the <br/>return value"| v12
  v9 -->|"Call after cancellation"| v12
```

If the target stream buffer is missing, UVC returns -ENOENT. If control processing or device buffer registration returns a negative value, it returns that error. The common caller cancels and completes the request for any nonzero device registration result. Return values from individual control conversions are not checked, and the UVC caller does not treat a positive control-setting return value as an error. When the separate ready callback arrives, it copies the buffer timestamp to SensorTimestamp and unconditionally calls completeRequest after completeBuffer.

## When does the completion call notify the application?

After marking the request complete, completeRequest sends notifications according to the state of the head of the submission-order queue.

```mermaid
flowchart TB
  v1["Request completion call"]
  v2["Request completion"]
  v3["Queue head check"]
  v4["Pending head"]
  v5["Non-Pending head"]
  v6["No incomplete buffers ASSERT"]
  v7["Queue removal and <br/>notification"]
  v8["Pending request reprocessing"]
  v1 -->|"Complete the request"| v2
  v2 -->|"Check the head"| v3
  v3 -->|"Stop returning requests if <br/>Pending"| v4
  v3 -->|"Select if not Pending"| v5
  v5 -->|"Verify buffer state"| v6
  v6 -->|"Return the request after <br/>verification"| v7
  v7 -->|"Check the next head"| v3
  v4 -->|"Reprocess pending requests"| v8
  v3 -->|"Reprocess when the queue is <br/>empty"| v8
```

If the head is Pending, the code stops returning requests. Otherwise, it uses ASSERT to verify that the head has no incomplete buffers, then removes it from the queue and notifies the application. Thus, even if a later request is marked complete first, it may not be reported immediately while an earlier request is Pending. Incomplete buffers must not be treated as a normal separate waiting condition. The handler must not access the request after the call returns, and the common code then retries registration of pending requests.

## What can the test verify?

The provided test checks successful counts and reuse for a single stream, but does not show execution results for either failure path.

The test counts successful buffers and completed requests in vimc, and reuses requests with their buffers. The target is twice the number of allocated buffers; the test passes if it receives at least that many and the two counts match. The expected value printed in the failure log is twice the actual threshold. Next, run the test in the relevant environment and reproduce virtual generation failure and UVC registration error separately to check the completion signals and request states.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-14"></a>

Design book

# Can a request pass validation after configuration fails?

Review copy

## What does the state after failure prove?

If a new stream entry and the previous configuration both remain after configuration fails, a subsequent request may pass the existence check.

```mermaid
flowchart TB
  v1["Configuration attempt"]
  v2["Existing streams cleared"]
  v3["Resulting state"]
  v4["New entry and previous <br/>configuration"]
  v5["Empty list"]
  v6["Existence check passed"]
  v7["Request rejected"]
  v1 -->|"Clears streams while <br/>stopping"| v2
  v2 -->|"May leave different states"| v3
  v3 -->|"Assume both remain"| v4
  v3 -->|"May leave the list empty"| v5
  v4 -->|"Passes if both exist"| v6
  v5 -->|"Rejects at the existence <br/>check"| v7
```

A configuration failure might seem certain to cause request rejection, but this check only looks for a stream list and a configuration. A configuration attempt first clears the existing stream list, and the stop handling shown does not clear the previous configuration. However, the provided code does not establish an actual path that leaves both a new entry and the previous configuration after failure, so passing the check is a conditional inference.

## What does Android check first?

Android checks the request, the output buffer array, the stream list and configuration, and then each buffer. If validation fails, processCaptureRequest returns -EINVAL.

```mermaid
flowchart TB
  v1["Request check"]
  v2["Output buffer check"]
  v3["List and configuration check"]
  v4["Handle and count check"]
  v5["Stream membership check"]
  v6["Descriptor creation"]
  v7["Return -EINVAL"]
  v1 -->|"Checks output buffers if <br/>the request is not null"| v2
  v1 -->|"Returns if the request is <br/>null"| v7
  v2 -->|"Checks the list and <br/>configuration if the count <br/>is greater than 0 and the <br/>array exists"| v3
  v2 -->|"Returns if the count is 0 <br/>or the array is missing"| v7
  v3 -->|"Checks handles and counts <br/>if the list and <br/>configuration exist"| v4
  v3 -->|"Returns if the list is <br/>empty or the configuration <br/>is missing"| v7
  v4 -->|"Checks stream membership if <br/>the handle and counts are <br/>valid"| v5
  v4 -->|"Returns if the handle or <br/>counts are invalid"| v7
  v5 -->|"Creates the descriptor if <br/>all buffers belong to <br/>listed streams"| v6
  v5 -->|"Returns if a stream is <br/>missing or does not belong"| v7
```

Each buffer must have a buffer pointer and a handle, and the file descriptor count may range from 0 to 1024. The integer count is also checked, but its exact bounds cannot be determined from the excerpt. Even if the stream pointer is not null, priv must match the address of an element in the current list. After validation, cloning request settings into the descriptor is separate from camera configuration; the excerpt does not establish whether previous settings are retained incrementally.

## Does passing validation always lead to capture?

No. Depending on control processing and device state, the code returns an error, completes the request with an error, or attempts to start.

```mermaid
flowchart TB
  v1["Control processing"]
  v2["Return control error"]
  v3["State check"]
  v4["Complete with error during <br/>flush"]
  v5["Return success"]
  v6["Attempt start while stopped"]
  v7["Other states"]
  v1 -->|"Returns on failure"| v2
  v1 -->|"Checks state on success"| v3
  v3 -->|"Handles the request during <br/>flush"| v4
  v4 -->|"Returns after completion"| v5
  v3 -->|"Attempts to start if stopped"| v6
  v3 -->|"Branches for other states"| v7
```

During a flush, the code marks the request and all buffers as errors, completes them, and returns 0 to the caller. When stopped, it clears the previous settings history and attempts to start, but the excerpt does not show the subsequent return or queueing. Meanwhile, flush returns immediately if the camera is not running; if it is running, flush changes the state to stopped without checking the camera stop result.

## Does another V4L2 file become the owner immediately?

Opening a subsequent file and becoming the proxy owner are separate steps; ownership and the result of applying a format must also be checked separately.

```mermaid
flowchart TB
  v1["Open subsequent file"]
  v2["File registration"]
  v3["Initially no owner"]
  v4["Ownership acquisition rules"]
  v5["Restrictions on other files"]
  v6["QUERYBUF exception"]
  v7["Format validation"]
  v8["Format application"]
  v9["Application error"]
  v1 -->|"Increments the reference <br/>count and registers the file"| v2
  v2 -->|"Does not assign an owner <br/>through registration alone"| v3
  v3 -->|"Comment describes <br/>acquisition conditions"| v4
  v4 -->|"Comment restricts non-owner <br/>files"| v5
  v5 -->|"Comment makes queries an <br/>exception"| v6
  v4 -->|"Distinguishes ownership <br/>from validation"| v7
  v7 -->|"Distinguishes validation <br/>from application"| v8
  v8 -->|"Returns an error on failure"| v9
```

According to the comment, there is initially no owner; the first file to call REQBUFS with a positive count or S_FMT becomes the owner. Other files are restricted from buffer operations other than QUERYBUF, as well as from setting the format and starting or stopping the stream. The excerpt does not establish the actual acquisition, per-operation checks, retry, or recovery paths after failure. Separate format validation does not apply the configuration. Camera format application rejects an Invalid configuration with -EINVAL and attempts to apply an Adjusted configuration, passing through the negative error unchanged if camera\_-\>configure fails.

## How do ownership and actual stream state differ?

Check a file's operation permissions separately from the camera's start and queue state.

```mermaid
flowchart TB
  v1["Add buffer"]
  v2["Running state check"]
  v3["Pending request"]
  v4["Immediate queueing"]
  v5["Start state check"]
  v6["Camera start"]
  v7["Queue pending requests"]
  v8["Return error"]
  v9["Completion callback"]
  v10["Return on canceled request"]
  v11["Save completion and reuse"]
  v12["Return 0 without requeueing"]
  v1 -->|"Checks state on success"| v2
  v1 -->|"Returns ENOMEM on failure"| v8
  v2 -->|"Stores the request if not <br/>running"| v3
  v2 -->|"Attempts to queue if running"| v4
  v3 -->|"Checks state when start is <br/>called"| v5
  v5 -->|"Attempts to start if not <br/>running"| v6
  v5 -->|"Returns without requeueing <br/>pending requests if already <br/>running"| v12
  v6 -->|"Attempts to queue after a <br/>successful start"| v7
  v6 -->|"Returns on failure"| v8
  v7 -->|"Returns if queueing fails"| v8
  v4 -->|"Returns if queueing fails"| v8
  v4 -->|"Receives a callback on <br/>completion"| v9
  v7 -->|"Receives a callback on <br/>completion"| v9
  v9 -->|"Returns if canceled"| v10
  v9 -->|"Processes the request if <br/>not canceled"| v11
```

If queueing a pending request fails after a successful start, the running state is already set and the code does not reach the point where it clears the pending list. Calling start again returns 0 because the camera is already running, but does not requeue the requests left pending. EACCES from start, queue, or stop is converted to EBUSY, and a failed stop also leaves the running state set. A canceled completion callback does not save metadata or reuse the request as a normal completion does.

## What error does the caller see, and what should it check?

The proxy ioctl converts an internal negative error into errno and a return value of -1, so distinguish these from the internal return value.

```mermaid
flowchart TB
  v1["Convert ioctl request number"]
  v2["Write argument check"]
  v3["Support check"]
  v4["Read argument check"]
  v5["Handler execution"]
  v6["Negative error"]
  v7["Set errno and return -1"]
  v8["Nonnegative result"]
  v1 -->|"Checks after narrowing"| v2
  v2 -->|"Checks support if <br/>validation passes"| v3
  v3 -->|"Checks the read argument if <br/>supported"| v4
  v4 -->|"Runs the handler if <br/>validation passes"| v5
  v2 -->|"Sets errno to EFAULT and <br/>returns -1 if the write <br/>argument is missing"| v7
  v3 -->|"Sets errno to ENOTTY and <br/>returns -1 if unsupported"| v7
  v4 -->|"Sets errno to EFAULT and <br/>returns -1 if the read <br/>argument is missing"| v7
  v5 -->|"May return a negative value"| v6
  v6 -->|"Converts to a positive error"| v7
  v5 -->|"Passes through nonnegative <br/>results"| v8
```

For example, if EACCES is converted internally to EBUSY, the proxy sets errno to EBUSY and returns -1. The state machine test checks return values by state using a vimc sensor and a VideoRecording configuration, but the provided material contains no execution results and does not test Android reconfiguration failure or V4L2 ownership across multiple files. Next, inspect the format setting and ownership checks in the path you use and compare the actual return values.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-15"></a>

Design book

# Why can restarting succeed after a failed start?

Review copy

## What remains after a failed start?

If an error occurs after only some requests are submitted during startup, the running flag remains set. A restart can then return success without submitting the remaining requests.

```mermaid
flowchart TB
  v1["Start request"]
  v2["Running flag check"]
  v3["Immediate success"]
  v4["Camera start"]
  v5["Start failure"]
  v6["Running flag set"]
  v7["Pending request submission"]
  v8["Partial submission failure"]
  v9["Pending list retained"]
  v10["All submissions succeed"]
  v11["Pending list cleared"]
  v12["Restart request"]
  v1 -->|"Check the flag"| v2
  v2 -->|"Return if set"| v3
  v2 -->|"Start if clear"| v4
  v4 -->|"Return on failure"| v5
  v4 -->|"Set the flag on success"| v6
  v6 -->|"Submit pending requests"| v7
  v7 -->|"Return if submission fails <br/>partway"| v8
  v8 -->|"Keep the list"| v9
  v7 -->|"Complete if all succeed"| v10
  v10 -->|"Clear the list"| v11
  v9 -->|"Allow a restart"| v12
  v12 -->|"Check the flag"| v2
```

Previously submitted requests are not rolled back, and even successfully submitted requests remain on the pending list. This submission failure path does not itself change the request pool or available count, but a separate, non-canceled completion callback can increase the available count. If the camera itself fails to start, the function returns before setting the running flag. It clears the list only when all submissions succeed.

## Who owns the pending requests?

The request pool owns the requests; the pre-start pending list stores only pointers to them.

```mermaid
flowchart TB
  v1["Request pool check"]
  v2["Range error"]
  v3["Allocated buffer access"]
  v4["Buffer attachment check"]
  v5["Attachment failure"]
  v6["Running state check"]
  v7["Pending list storage"]
  v8["Control merge"]
  v9["Camera queue check"]
  v10["Queue call scheduled"]
  v11["Queue error"]
  v1 -->|"Return if out of range"| v2
  v1 -->|"Access if in range"| v3
  v3 -->|"Attach the buffer"| v4
  v4 -->|"Return on failure"| v5
  v4 -->|"Check on success"| v6
  v6 -->|"Store if not yet running"| v7
  v6 -->|"Merge if running"| v8
  v8 -->|"Request queueing"| v9
  v9 -->|"Schedule if the check passes"| v10
  v9 -->|"Return if the check fails"| v11
```

The code first checks the request pool bounds, but it does not separately check the size of the allocated buffer array accessed with the same index. Buffer attachment failure becomes ENOMEM, and EACCES from queueing while running becomes EBUSY. Successful queueing does not mean the code waits for capture to complete.

## Is the list restored if stopping fails?

Stopping while running first clears the pending list. If the camera fails to stop, the function returns without restoring the list and leaves the running flag set.

```mermaid
flowchart TB
  v1["Running flag check"]
  v2["Pre-start pool reuse"]
  v3["Pending list cleared"]
  v4["Camera stop"]
  v5["Stop failure return"]
  v6["Running flag cleared"]
  v7["Waiter notification"]
  v1 -->|"Reuse if clear"| v2
  v1 -->|"Clear the list if set"| v3
  v3 -->|"Call stop"| v4
  v4 -->|"Return on failure"| v5
  v4 -->|"Clear the flag on success"| v6
  v6 -->|"Wake waiters"| v7
```

The failure path for stopping while running does not itself directly change the request pool or available count, but a separate, non-canceled completion callback can increase the available count. If the running flag is already clear, the code reuses the requests in the pool but leaves the pending list intact. The proxy clears its own buffer flags even if the stop call fails. Requests not yet submitted to the camera cannot be assumed to be canceled by stopping it.

## Does a buffer become available if notification fails?

For a non-canceled completion, the code records the completion, reuses the request, and increments the available count even if event notification fails.

```mermaid
flowchart TB
  v1["Completion status check"]
  v2["Immediate return on <br/>cancellation"]
  v3["Completion record"]
  v4["Event notification"]
  v5["Notification failure log"]
  v6["Default request reuse"]
  v7["Available count increment"]
  v8["Waiter notification"]
  v1 -->|"Return if canceled"| v2
  v1 -->|"Record if not canceled"| v3
  v3 -->|"Write the event"| v4
  v4 -->|"Log if the write size <br/>differs"| v5
  v5 -->|"Continue to reuse"| v6
  v4 -->|"Reuse if the write size <br/>matches"| v6
  v6 -->|"Increment the count"| v7
  v7 -->|"Wake waiters"| v8
```

The completion callback does not directly change the pending list. Default reuse clears the request's buffer attachments, so they must be attached again on the next submission. Retrieving the completion list clears only the records; the available count is consumed separately. A wait decrements the count if the system is running when it wakes, while a non-blocking check decrements it whenever it is at least 1, regardless of the running state.

## What has been verified about buffer counts and reuse?

The excerpts do not establish a contract requiring the request count to equal the allocated buffer count, so check how the caller keeps the two counts aligned.

```mermaid
flowchart TB
  v1["Request count argument"]
  v2["Request pool"]
  v3["Pending pointers"]
  v4["Completion records"]
  v5["List retrieval"]
  v6["Pending list cleared"]
  v7["Request pool cleared"]
  v8["Allocated buffers freed"]
  v9["Allocator"]
  v10["Allocated buffers"]
  v1 -->|"Create the specified number <br/>of requests"| v2
  v2 -->|"Store pointers to requests"| v3
  v2 -->|"Record non-canceled <br/>completions"| v4
  v4 -->|"Copy and clear the records"| v5
  v3 -->|"Clear before freeing"| v6
  v6 -->|"Then clear the pool"| v7
  v7 -->|"Then free the buffers"| v8
  v9 -->|"Allocate buffers"| v10
  v10 -->|"Free the buffers"| v8
```

A request pool bounds check is not the same as checking the allocated buffer array size. Treating them as one responsibility can obscure the conditions for accessing both with the same index. A separate capture test creates one request per allocated buffer, retains the buffer on completion, and requeues the request. It checks for at least twice as many completions as buffers and checks that the completion count matches the successful buffer count. No execution results or verification of partial V4L2 failures were provided. Next, check the actual caller's buffer count contract and cleanup path after failure. The provided material also does not establish a direct connection between Android descriptors and this path.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-16"></a>

Design book

# Requesting version 1 may return no IPA proxy

Review copy

## What happens when a proxy request fails?

If a version 1 request returns no proxy, camera initialization ends early.

```mermaid
flowchart TB
  v1["Version 1 request"]
  v2["No proxy"]
  v3["Return not found error"]
  v4["Proxy obtained"]
  v5["Sensor information and <br/>initialization"]
  v1 -->|"Branch on failure"| v2
  v2 -->|"Return error"| v3
  v1 -->|"Branch on success"| v4
  v4 -->|"Continue initialization"| v5
```

The caller requests a range with both bounds set to 1 and returns -ENOENT if there is no result. Even if a result is returned, sensor information lookup or subsequent initialization can fail separately. The intermediate implementation connecting this call to the manager and the module name are not provided, so the following branches are examined at the manager's independent entry point.

## Which candidate does the manager select?

The manager selects the first candidate with an exact name match and a pipeline version within the range.

```mermaid
flowchart TB
  v1["Manager lookup request"]
  v2["Candidate with valid <br/>information"]
  v3["Name and version check"]
  v4["Matching candidate"]
  v5["Lookup failure"]
  v6["Signature check"]
  v1 -->|"Pass criteria"| v3
  v2 -->|"Provide candidate"| v3
  v3 -->|"Select first match"| v4
  v3 -->|"Return failure if no match"| v5
  v4 -->|"Proceed to check"| v6
```

Both version bounds are inclusive, so a request from 1 to 1 permits only pipeline version 1. The API version of the module information format is checked separately, and module information can be valid even without a signature file. No code selects the latest version among candidates; the first match in the list is used.

## How does the signature affect selection?

The manager creates Threaded if the signature check returns true and Isolated if it returns false.

```mermaid
flowchart TB
  v1["Selected module"]
  v2["Signature check"]
  v3["Create Threaded"]
  v4["Create Isolated"]
  v5["Proxy validity check"]
  v6["Return proxy"]
  v7["Log error and return null"]
  v1 -->|"Check signature"| v2
  v2 -->|"Select if true"| v3
  v2 -->|"Select if false"| v4
  v3 -->|"Check after creation"| v5
  v4 -->|"Check after creation"| v5
  v5 -->|"Return if valid"| v6
  v5 -->|"Return if invalid"| v7
```

The check also returns false when isolation is forced, file opening or mapping fails, or the build lacks public key support. If the created proxy is invalid, the manager logs an error, the local owner destroys the proxy, and no retry with another type occurs. The documentation describes an isolated process and IPC, but the concrete creation implementation is absent, so this excerpt alone cannot confirm actual execution.

## How do proxy and module lifetimes differ?

The caller owns a successfully created proxy, while the manager owns the module.

```mermaid
flowchart TB
  v1["Manager"]
  v2["Module"]
  v3["Proxy"]
  v4["Caller"]
  v5["Common interface"]
  v1 -->|"Owns"| v2
  v3 -->|"References by pointer"| v2
  v1 -->|"Transfers proxy ownership"| v4
  v4 -->|"Owns"| v3
  v3 -->|"Inherits"| v5
```

The proxy's raw pointer does not extend the module's lifetime, so the actual destruction order must be checked. The common base has a virtual destructor. In a separate module creation path, the C entry point returns an interface pointer, and the creation function returns null if the module is invalid or not loaded. There is no evidence that the manager directly calls this path.

## Is a valid proxy already running?

Validity and operational state are separate; immediately after construction, the base fields indicate invalid and stopped.

```mermaid
flowchart TB
  v1["Base construction"]
  v2["Validity flag"]
  v3["Operational state"]
  v4["Concrete implementation"]
  v1 -->|"Initialize to false"| v2
  v1 -->|"Initialize to stopped"| v3
  v4 -->|"Must set on success"| v2
  v4 -->|"Requires transition <br/>implementation check"| v3
```

According to the comments, while stopped, the proxy can finish existing events without accepting new work; while running, it can queue asynchronous work. The provided material omits the concrete proxy's flag setting, state transitions, and callback implementation, so it does not establish whether other combinations are possible or how state checks are enforced.

## Where are configuration files and workers found?

Tuning files and worker executables are located using different paths and checks.

```mermaid
flowchart TB
  v1["Configuration file request"]
  v2["Check module-specific <br/>environment variable"]
  v3["Return environment variable <br/>value"]
  v4["Search configuration path"]
  v5["Check for source path"]
  v6["Search source path"]
  v7["Search installation path"]
  v8["Check fallback name"]
  v9["Repeat full search with <br/>fallback name"]
  v10["Return empty string"]
  v11["Return found path"]
  v1 -->|"Check variable"| v2
  v2 -->|"Return if value is nonempty"| v3
  v2 -->|"Search if value is absent <br/>or empty"| v4
  v4 -->|"Return if a regular file is <br/>found"| v11
  v4 -->|"Check if not found"| v5
  v5 -->|"Search if source path exists"| v6
  v5 -->|"Search if source path does <br/>not exist"| v7
  v6 -->|"Return if a regular file is <br/>found"| v11
  v7 -->|"Return if a regular file is <br/>found"| v11
  v6 -->|"Check if not found"| v8
  v7 -->|"Check if not found"| v8
  v8 -->|"Search again if fallback <br/>name is nonempty"| v9
  v8 -->|"Return if fallback name is <br/>empty"| v10
  v9 -->|"Return if found"| v11
  v9 -->|"Return if not found"| v10
```

For a tuning file, a nonempty module-specific environment variable value is returned without checking whether it is a regular file. If that value is absent and the requested name is not found, the full search is repeated only if the fallback name is nonempty. If the source path exists, the installation configuration path is not searched. For the worker, the configured executable path is checked first, followed by the build path if it exists or the installation path otherwise; execute permission is required. Finding a path alone does not confirm process execution or an IPC connection. To determine whether rkisp1 selects the requested sensor-name file or the fallback file, check the paths in the relevant environment. The provided VIMC test does not fail when it prints an information mismatch, so it cannot be treated as verification of actual selection behavior.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-17"></a>

Design book

# Which sensor values are used when the request is 7 but the statistics are 9?

Review copy

## Why are there two numbers for the same capture?

Even if the request is 7, when a non-cancelled statistics buffer has sequence number 9, the code uses frame 7's state and looks up control history using 9.

```mermaid
flowchart TB
  v1["Request frame 7"]
  v2["Frame state"]
  v3["Returned statistics buffer"]
  v4["Statistics sequence 9"]
  v5["Control history lookup"]
  v6["Next request number check"]
  v7["Next number 10"]
  v1 -->|"Identifies"| v2
  v2 -->|"Connects"| v3
  v3 -->|"Provides the sequence <br/>number if not cancelled"| v4
  v4 -->|"Uses for lookup"| v5
  v4 -->|"Compares with the next <br/>number"| v6
  v6 -->|"Updates if the next number <br/>is 9 or less"| v7
```

Treating the two numbers as one cannot explain how the code retains frame 7's state while looking up control history for sequence 9. Statistics follow this path if they are not cancelled, even if they have another error status. If frame\_ for the next request is 9 or less, it is updated to 10; if it is already greater than 9, it is left unchanged. No guarantee was found that the image buffer sequence matches the statistics sequence.

## What changes with RAW?

Non-RAW processing waits for statistics after computing parameters, while RAW processing looks up control history using a non-cancelled image.

```mermaid
flowchart TB
  v1["Request creation"]
  v2["Non-RAW buffer check"]
  v3["Parameter calculation"]
  v4["Parameter queue check"]
  v5["Statistics and image queue"]
  v6["RAW image queue"]
  v7["Non-cancelled statistics"]
  v8["Non-cancelled RAW image"]
  v9["IPA frame processing"]
  v1 -->|"Checks for non-RAW"| v2
  v2 -->|"Requests calculation if <br/>parameter and statistics <br/>buffers are available"| v3
  v3 -->|"Attempts to queue in the <br/>completion callback"| v4
  v4 -->|"Proceeds on success"| v5
  v5 -->|"Returns statistics without <br/>cancellation"| v7
  v7 -->|"Passes the frame number and <br/>statistics cookie"| v9
  v1 -->|"Proceeds for RAW"| v6
  v6 -->|"Returns the image without <br/>cancellation"| v8
  v8 -->|"Passes the frame number and <br/>identifier 0"| v9
```

For non-RAW, request creation fails if parameter or statistics buffers are unavailable. If the parameter calculation completion callback cannot find the frame information or parameter queueing fails, it does not reach the statistics and image queue stage; it does not check the return values of subsequent queue calls. Non-cancelled statistics pass controls looked up by statistics sequence and the statistics cookie, while a non-cancelled RAW image uses the image sequence for lookup and passes identifier 0; the IPA statistics pointer is null. Error statuses other than cancellation also follow this path. Algorithms that do not support RAW are disabled, and even if the IPA sends metadata after issuing sensor controls, that does not mean queueing or actual application succeeded.

## Does cancellation complete the request immediately?

The cancellation path also attempts completion, but the request completes only when all completion conditions are met.

```mermaid
flowchart TB
  v1["Cancelled statistics"]
  v2["Statistics metadata complete"]
  v3["Image return"]
  v4["Image status check"]
  v5["RAW metadata complete"]
  v6["Dewarper usage check"]
  v7["Image buffer completion"]
  v8["Dewarper queue check"]
  v9["Main output buffer <br/>cancellation and completion"]
  v10["Request completion check"]
  v11["Request completion"]
  v12["Wait for dewarper return"]
  v1 -->|"Marks complete"| v2
  v2 -->|"Attempts completion"| v10
  v3 -->|"Checks status"| v4
  v4 -->|"Marks complete if RAW is <br/>cancelled"| v5
  v5 -->|"Checks whether the dewarper <br/>is in use"| v6
  v4 -->|"Checks dewarper usage if <br/>not cancelled or if <br/>cancelled non-RAW"| v6
  v6 -->|"Completes if the dewarper <br/>is not in use"| v7
  v7 -->|"Attempts completion"| v10
  v6 -->|"Proceeds if the dewarper is <br/>in use and the image is <br/>cancelled"| v9
  v6 -->|"Attempts to queue if the <br/>dewarper is in use and the <br/>image is not cancelled"| v8
  v8 -->|"Proceeds if queueing fails"| v9
  v8 -->|"Waits for return if <br/>queueing succeeds"| v12
  v12 -->|"Attempts completion in the <br/>return callback"| v10
  v9 -->|"Attempts completion"| v10
  v10 -->|"Completes when all <br/>conditions are met"| v11
```

For cancelled statistics, the code marks metadata processing complete and attempts request completion without looking up control history or processing statistics in the IPA. A cancelled RAW image also marks metadata processing complete, but a cancelled non-RAW image does not. If the dewarper is not used, the code completes the image buffer and attempts request completion. If the dewarper is used and the image is cancelled or queueing fails, it cancels and completes the request's main output buffer and attempts request completion without waiting for a return. Non-cancelled images include those with other error statuses; if dewarper queueing succeeds, the code waits for the return. Completion waits if request buffers remain incomplete, metadata remains unprocessed, or non-RAW parameters have not yet returned. If the callback cannot find frame information for the buffer, it returns without attempting completion.

## What is read when the delay exceeds the sequence number?

For lookup, the code subtracts the maximum delay from the buffer sequence number, converts the result to int, and compares it with 0; writes use a separate index.

```mermaid
flowchart TB
  v1["Common delayed controls"]
  v2["Buffer sequence number"]
  v3["Lookup index comparison"]
  v4["History lookup"]
  v5["writeCount"]
  v6["Delay difference subtraction"]
  v7["Write index comparison"]
  v8["Write entry check"]
  v9["Separate priority write"]
  v10["Batch write of remaining <br/>controls"]
  v11["Exclude from write"]
  v1 -->|"Uses for lookup"| v2
  v2 -->|"Subtracts the maximum delay <br/>as unsigned, converts to <br/>int, and compares with 0"| v3
  v3 -->|"Selects an index"| v4
  v1 -->|"Uses for writing"| v5
  v5 -->|"Subtracts the difference <br/>between maximum delay and <br/>control delay"| v6
  v6 -->|"Converts to int and <br/>compares with 0"| v7
  v7 -->|"Checks updated on the <br/>selected entry"| v8
  v8 -->|"Writes if updated and <br/>priority"| v9
  v8 -->|"Collects if updated and <br/>non-priority"| v10
  v8 -->|"Excludes if not updated"| v11
```

Subtracting a maximum delay of 2 from sequence 1 first wraps the unsigned value; on implementations where conversion to int produces a negative value, the code reads history entry 0. For writes, it separately compares the result of subtracting the difference between the maximum delay and each control's delay from writeCount. Controls that take effect immediately can also be registered with delay 0 and handled together. Updated priority controls are written separately first, and the rest are written as a batch. Giving VBLANK priority is used to avoid rejecting an EXPOSURE valid in the new range because of the old range, but it is not enforced on every device. The code clears the updated flag without checking write results, so successful application must be verified separately. Each control has 16 history slots, old values can be overwritten, and there is no request count limit check. The test code compares expected history for vivid delays 0, 1, and 2, one initial-value slot, and 15 prior requests, but it does not show execution results or actual sensor application.

## How does RPi align the same controls?

RPi merges stored immediate controls into the current delivery list when they become due according to delayContext.

```mermaid
flowchart TB
  v1["RPi pipeline"]
  v2["Request controls"]
  v3["Delayed controls"]
  v4["Stored immediate controls"]
  v5["delayContext check"]
  v6["Controls to deliver"]
  v7["RPi delayed controls"]
  v8["History lookup"]
  v9["Control list and cookie"]
  v10["Incomplete request cleanup"]
  v11["Cancel and complete <br/>unreturned buffers"]
  v12["Request completion"]
  v1 -->|"Classifies"| v2
  v2 -->|"Identifies controls to delay"| v3
  v2 -->|"Stores the rest with their <br/>sequence number"| v4
  v3 -->|"Adds to the current list"| v6
  v4 -->|"Checks when due"| v5
  v5 -->|"Merges with overwrite when <br/>due"| v6
  v1 -->|"Applies at frame start"| v7
  v7 -->|"Provides lookup"| v8
  v8 -->|"Returns values at the same <br/>index"| v9
  v1 -->|"Provides a cleanup path"| v10
  v10 -->|"Processes remaining buffers <br/>if any"| v11
  v11 -->|"Completes after processing"| v12
  v10 -->|"Completes even if no <br/>buffers remain"| v12
```

Controls to be delayed go into the current delivery list, and the rest are stored with the request sequence number. When a stored sequence number is less than or equal to delayContext, the immediate controls are merged with overwrite. Front-end frame start is connected to delayed control application, and push failures are logged, but the provided pipeline excerpt does not establish a path that directly calls the history lookup. The lookup function itself returns a control list and a cookie from the same index. If immediate sensor controls contain both VBLANK and EXPOSURE, the code writes VBLANK separately first, then writes the entire list; if only one is present, it does not perform the preliminary write. Neither write is checked for success here. The excerpt alone does not establish request completion conditions in the normal processing path, but cleanup of incomplete requests cancels and completes unreturned buffers before completing the request.

## What should be checked in other IPAs?

IPU3 buffer handling and RkISP1 IPA loading must each be checked within their respective implementations.

```mermaid
flowchart TB
  v1["IPU3 parameter buffer ID"]
  v2["Mapping check"]
  v3["Return for missing ID"]
  v4["Initialize use flags"]
  v5["Algorithm preparation"]
  v1 -->|"Checks"| v2
  v2 -->|"Returns if missing"| v3
  v2 -->|"Initializes if present"| v4
  v4 -->|"Prepares"| v5
```

When IPU3 receives an unmapped parameter or statistics buffer ID, the corresponding function returns without signaling completion. For a parameter buffer, it initializes the entire use structure, then lets algorithms set the flags they need. RkISP1 requests IPA version 1 and propagates creation or initialization failures. To verify actual sensor application, check device write results and the frame-start connection. To determine when buffers are returned, also check the caller's buffer lifetime contract.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-18"></a>

Design book

# Why does the manual frame value differ after copying a completed exposure value?

Review copy

## Do the completed value and the next request refer to the same point in time?

Copying a completed frame's value into a manual request does not mean the same value was applied to a later frame.

```mermaid
flowchart TB
  v1["Completed frame value"]
  v2["Manual request"]
  v3["Transition preparation"]
  v4["Sensor application check"]
  v1 -->|"Copies as an explicit value"| v2
  v2 -->|"Determines per-frame values"| v3
  v3 -->|"Checks the applied result"| v4
```

For example, even if the completed value from N is specified in the manual request for N+3 and the device delay is assumed to be 2 frames, this material alone cannot establish the actual value at N+5. If the value is omitted, the common code copies the automatic value available when the transition frame is prepared, which may differ from the completed value at N. The delay test fragment compares control values but shows neither the device delay nor the execution result for this case.

## What changes when statistics are missing?

When empty input reaches common processing, it still handles frame length and completion metadata without calculating new automatic values.

```mermaid
flowchart TB
  v1["Platform statistics check"]
  v2["Mali statistics missing"]
  v3["Common processing input"]
  v4["Valid input"]
  v5["Empty input"]
  v6["Automatic state update"]
  v7["Completed frame context"]
  v8["Frame length processing"]
  v9["Completion metadata"]
  v1 -->|"Returns immediately if the <br/>pointer is missing on Mali"| v2
  v1 -->|"Passes input when common <br/>processing is reached"| v3
  v3 -->|"Uses valid statistics"| v4
  v3 -->|"Uses empty input if <br/>statistics are invalid"| v5
  v4 -->|"Uses input for automatic <br/>calculation"| v6
  v4 -->|"Processes after calculation"| v8
  v5 -->|"Processes without automatic <br/>calculation"| v8
  v7 -->|"Provides context for frame <br/>length calculation"| v8
  v8 -->|"Records metadata after <br/>processing"| v9
  v7 -->|"Provides per-frame values"| v9
```

Mali-C55 returns immediately if the statistics pointer is missing, but calls common processing with empty input if the parsed statistics are invalid. RkISP1 passes empty input if statistics are missing or either the exposure mean or histogram is missing. Automatic state updated from valid input contains values for later frames, while completion metadata comes from the context of the completed frame. Combining these responsibilities would obscure the distinction between the current result and the next calculated values.

## How does IPU3 pass brightness information?

IPU3 passes the green mean histogram and per-AWB-cell RGB values as separate inputs.

```mermaid
flowchart TB
  v1["Raw AWB cells"]
  v2["Green mean histogram"]
  v3["RGB cells"]
  v4["Candidate gain and channel <br/>limits"]
  v5["Selected AWB and Rec. 601"]
  v6["Common AGC"]
  v1 -->|"Integer-averages and <br/>accumulates the two greens"| v2
  v1 -->|"Stores RGB means"| v3
  v3 -->|"Clamps each channel to 255"| v4
  v4 -->|"Weights and normalizes"| v5
  v5 -->|"Provides a luminance <br/>estimate"| v6
  v2 -->|"Passes the histogram"| v6
```

The two green means in each cell are integer-averaged and added to the histogram. Luminance estimation applies candidate gain to each cell's RGB values, clamps each channel to 255, applies the selected automatic or manual AWB gains and Rec. 601 to the sums, and divides by the grid size and 255. Sensor exposure and gain are also passed, but null statistics are unsafe when cells are present, and whether an upstream caller can pass null and the buffer bounds have not been verified.

## Do Mali-C55 bins directly represent luminance?

Mali-C55 first decodes compressed color bins, then averages the greens and creates luminance bins.

```mermaid
flowchart TB
  v1["Collection configuration"]
  v2["Bayer plane selection"]
  v3["Compressed 16-bit bins"]
  v4["Decoded 32-bit bins"]
  v5["Integer green average"]
  v6["Rec. 601 integer bins"]
  v7["Validity check"]
  v8["Common AGC"]
  v1 -->|"Determines the plane layout"| v2
  v2 -->|"Selects bins by color"| v3
  v3 -->|"Decodes the bins"| v4
  v4 -->|"Averages the two greens"| v5
  v5 -->|"Calculates luminance with <br/>red and blue"| v6
  v6 -->|"Checks statistics validity"| v7
  v7 -->|"Passes input if valid"| v8
  v7 -->|"Passes empty input if <br/>invalid"| v8
```

The current configuration collects every third pixel horizontally and every pixel vertically, separating the four Bayer planes. It maps planes according to the Bayer order; different skip or offset values may change this mapping and channel population, and configuration fails for unsupported orders. For valid statistics, the estimate based on each color's full-quantile mean runs when the common mean luminance implementation calls the accessor. Collection settings and a weight of 1 for every zone are populated only for frame 0.

## What changes when manual values are omitted or specified?

If a value is omitted during a switch from automatic to manual, the automatic value at preparation time is copied. If it is omitted for an item already in manual mode, the existing manual value at request processing time is used.

```mermaid
flowchart TB
  v1["Individual mode and value <br/>request"]
  v2["Automatic allowed check"]
  v3["Automatic-to-manual <br/>transition check"]
  v4["Transition value check"]
  v5["Automatic value copy at <br/>preparation"]
  v6["Shared manual state"]
  v7["Current manual mode check"]
  v8["Explicit value check"]
  v9["Frame context at request <br/>processing"]
  v10["Prepared frame context"]
  v11["Completion metadata"]
  v1 -->|"Checks whether automatic <br/>mode is allowed"| v2
  v2 -->|"Checks for a transition if <br/>automatic mode is allowed"| v3
  v3 -->|"Checks the value on an <br/>automatic-to-manual <br/>transition"| v4
  v4 -->|"Copies at preparation if <br/>the value is omitted"| v5
  v5 -->|"Stores the automatic value"| v6
  v5 -->|"Copies the automatic value <br/>to the frame"| v10
  v2 -->|"Checks the current mode <br/>regardless of whether <br/>automatic mode is allowed"| v7
  v7 -->|"Checks for an explicit <br/>value in manual mode"| v8
  v8 -->|"Stores the value if present <br/>and retains it otherwise"| v6
  v6 -->|"Applies the manual value <br/>during request processing"| v9
  v9 -->|"Prepares the frame"| v10
  v10 -->|"Records per-frame values"| v11
```

Exposure and gain transitions are evaluated independently, and manual values are not stored for items in Auto mode. An explicit manual gain is stored directly in manual state. An explicit manual exposure is converted to a line count and stored, then clamped when placed in the frame during request processing. If automatic mode is not allowed and operation starts in manual mode, omitted items use their initial manual values. If a value is omitted during a transition, preparation copies the automatic value at that time directly into shared manual state and the transition frame. If a later manual request is processed from the queue before this copy, it may capture the existing manual value at that time in its own frame context, so results can depend on processing order. Whether completion metadata matches the values actually applied by the sensor must be checked separately, and AeEnable precedence and AeState cannot be determined from this code alone.

## What should you check when changing metering modes?

RkISP1 builds common AGC input from per-frame metering weights and two types of statistics, and estimates luminance when the common implementation calls the accessor.

```mermaid
flowchart TB
  v1["Metering configuration"]
  v2["Name and count check"]
  v3["Default matrix"]
  v4["Valid mode list"]
  v5["Per-frame mode"]
  v6["Weight lookup"]
  v7["Two-statistics check"]
  v8["Accessor and histogram"]
  v9["Common AGC"]
  v10["Luminance estimate"]
  v11["Empty common input"]
  v12["Automatic mode allowance"]
  v1 -->|"Checks names and counts"| v2
  v2 -->|"Creates a default if no <br/>valid modes exist"| v3
  v2 -->|"Stores valid modes"| v4
  v3 -->|"Provides the default mode"| v4
  v4 -->|"Provides modes for requests"| v5
  v5 -->|"Looks up weights during <br/>configuration or valid <br/>statistics processing"| v6
  v6 -->|"Provides weights if lookup <br/>succeeds and statistics are <br/>valid"| v8
  v5 -->|"Checks completed frame <br/>statistics"| v7
  v7 -->|"Builds input if both <br/>statistics are present"| v8
  v7 -->|"Passes empty input if <br/>either statistic is missing"| v11
  v8 -->|"Passes the accessor and <br/>histogram"| v9
  v11 -->|"Processes without automatic <br/>calculation"| v9
  v12 -->|"Forbids statistics input if <br/>automatic mode is not <br/>allowed"| v9
  v9 -->|"Estimates luminance when <br/>the mean luminance <br/>implementation calls the <br/>accessor"| v10
```

Unknown names and entries with incorrect weight counts are skipped. A matrix with all weights set to 1 is created only if no valid modes remain. The requested mode is not checked against the list in advance, so looking up its weights with at while populating the configuration or processing valid statistics may throw an exception if the mode is absent. When both statistics are present, the code passes an accessor containing cell means and weights, the histogram, sensor exposure and gain, quantization gain if applied, and active WDR constraints. When the mean luminance implementation calls the accessor, it applies candidate gain to cell means, clamps them to 255, and calculates a weighted mean. Checking the number of weights alone does not guarantee a nonzero sum. Automatic mode is not allowed for RAW, so statistics must not be supplied to common processing; doing so triggers the automatic-allowed assertion. How the upstream path ensures this has not been verified. An RGB combined histogram loses spatial information and must not be interpreted as an exact reconstruction of luminance.

## What should you check next on the device?

Match requests and completion metadata by frame number, and separately verify when sensor controls take effect.

```mermaid
flowchart TB
  v1["Request modes and values"]
  v2["Sensor control code"]
  v3["Completed frame metadata"]
  v4["Device delay comparison"]
  v1 -->|"Checks sensor conversion"| v2
  v2 -->|"Records when controls take <br/>effect"| v4
  v3 -->|"Compares per-frame results"| v4
  v1 -->|"Compares individual modes <br/>and values"| v3
```

Gain codes and multipliers are converted using the sensor helper's model, and quantization may cause the requested and actual multipliers to differ. The supplied RPi code shows only automatic switching for all channels and the passing of fixed values for valid channels, so neither the meaning of 0 nor the difference from Android AE lock can be determined. Next, record requests, sensor controls, and completed frames together on the device, and compare individual modes, exposure, gain, and delay.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-19"></a>

Design book

# Why hasn't request 10's control been applied to frame 9 yet?

Review copy

## Why wait after sending a control?

Once preceding entries have been processed and request 10's immediate control is reached, it waits if the delay threshold is 9 and is merged if the threshold is 10 or higher.

```mermaid
flowchart TB
  v1["Immediate control queue"]
  v2["Front entry sequence check"]
  v3["Merge and remove eligible <br/>entry"]
  v4["Retain entry above threshold"]
  v5["Stop checking later entries"]
  v1 -->|"Check the front entry first"| v2
  v2 -->|"Process if its sequence is <br/>at or below the threshold"| v3
  v3 -->|"Check again if entries <br/>remain"| v2
  v2 -->|"Retain it if its sequence <br/>exceeds the threshold"| v4
  v4 -->|"Do not check later entries"| v5
```

Delayed controls are copied to a separate processing list, while immediate controls remain in the queue. If the front entry's sequence is at or below the threshold, it is merged into the list and removed from the queue. If the same control already exists, the later merged value overwrites it. An entry above the threshold stops the scan, so it may not reach request 10. The original request list remains unchanged, and when the conditions for preparation are met, VC4 passes the processing list as an argument to IPA preparation.

## Do controls cause algorithm processing to be skipped?

Algorithm processing is not skipped if the current processing list contains controls or delayed metadata indicates request controls.

```mermaid
flowchart TB
  v1["IPA preparation"]
  v2["Current and delayed control <br/>check"]
  v3["Continue processing"]
  v4["Remaining skip conditions"]
  v5["Merge previous metadata"]
  v1 -->|"Check control state"| v2
  v2 -->|"Continue processing if <br/>either contains controls"| v3
  v2 -->|"Check remaining conditions <br/>if neither contains controls"| v4
  v4 -->|"Merge if all conditions are <br/>met"| v5
  v4 -->|"Continue processing if any <br/>condition is not met"| v3
```

Even if neither contains controls, processing is skipped only if there is a previous execution time, the initial period with an invalid frame count has passed, the elapsed time is less than 90 percent of the minimum frame duration, and HDR has not changed. In that case, previous metadata is copied and merged, and statistics algorithm processing is deferred, but AGC preparation is still called.

## Does preparation stop if the statistics buffer is missing?

If inline statistics cannot find a buffer to process, only the internal statistics call returns early; the preparation caller continues.

```mermaid
flowchart TB
  v1["Inline IPA preparation"]
  v2["Statistics processing check"]
  v3["Statistics buffer lookup"]
  v4["Return on lookup failure"]
  v5["Process buffer on lookup <br/>success"]
  v6["Current AGC state check"]
  v7["AGC processing and delayed <br/>control signal"]
  v8["Statistics complete signal"]
  v9["Resume preparation"]
  v10["Inline metadata report"]
  v11["Preparation complete signal"]
  v1 -->|"Check in the statistics call"| v2
  v2 -->|"Look up the buffer if <br/>processing is needed"| v3
  v3 -->|"Return if no buffer is found"| v4
  v3 -->|"Process the buffer if found"| v5
  v5 -->|"Check after processing"| v6
  v2 -->|"Check AGC state if <br/>processing is not needed"| v6
  v6 -->|"Run if state is present"| v7
  v7 -->|"Then emit the signal"| v8
  v6 -->|"Emit the signal even if <br/>state is absent"| v8
  v4 -->|"Return to the caller"| v9
  v8 -->|"Return to the caller"| v9
  v9 -->|"Report after conditional <br/>preparation"| v10
  v10 -->|"Then emit the signal"| v11
```

If processing is needed but the lookup fails, subsequent AGC processing and the statistics complete signal are skipped. On the non-inline path, metadata reporting in that function is also skipped. If the lookup succeeds or processing is unnecessary, AGC processing and the delayed control signal run only when the current metadata contains agc.status; the statistics complete signal is emitted even without it. After an early return, the inline caller continues conditional preparation and separate metadata reporting. The report signal's callback merges metadata into the front request in progress, while a separate statistics complete callback sets the IPA completion state. The supplied excerpts do not establish that inline statistics and VC4 are used together.

## Does the request finish when a buffer returns?

The request buffer is completed only if it matches the corresponding stream buffer of the front request. Request completion is checked and invoked separately.

```mermaid
flowchart TB
  v1["Returned stream buffer"]
  v2["Front request buffer <br/>comparison"]
  v3["Request buffer completion"]
  v4["Return to stream for reuse"]
  v5["Enter IPA complete state"]
  v6["Pending buffer check"]
  v7["IPA state check"]
  v8["Explicit request completion"]
  v9["Pipeline retry"]
  v10["Idle state check"]
  v1 -->|"Compare buffers"| v2
  v2 -->|"Complete if they match"| v3
  v2 -->|"Return for reuse if they <br/>differ or no request exists"| v4
  v5 -->|"Invoke the completion check"| v6
  v6 -->|"Check IPA state if no <br/>buffers are pending"| v7
  v7 -->|"Complete the request if IPA <br/>is complete"| v8
  v6 -->|"Retry after the check"| v9
  v8 -->|"Switch to Idle, then retry"| v9
  v9 -->|"Check before starting"| v10
  v3 -->|"Update the pending buffer <br/>state"| v6
```

Buffer completion notifies the application and updates internal tracking, but does not automatically complete the request merely because it is the last buffer. The normal check looks for pending buffers first, then checks IPA completion. Even when waiting for a buffer in the IPA complete state, the retry function is called, but the pipeline does not start because the state is not yet Idle. Without the complete internal tracking implementation, exactly-once completion cannot be established for every path.

## What is returned on timeout?

A timeout cleans up remaining requests and still-attached buffers instead of waiting for the normal completion conditions.

```mermaid
flowchart TB
  v1["Timeout"]
  v2["Enter error state and stop <br/>streams"]
  v3["Remaining request check"]
  v4["Buffer attachment check"]
  v5["Cancel and complete <br/>attached buffer"]
  v6["Skip detached buffer"]
  v7["Buffer checks complete"]
  v8["Explicit request completion"]
  v1 -->|"Enter error state and stop <br/>streams"| v2
  v2 -->|"Start cleanup"| v3
  v3 -->|"Check if the request has <br/>buffers to inspect"| v4
  v3 -->|"Proceed if no buffers <br/>remain to inspect"| v7
  v4 -->|"Process if attached"| v5
  v4 -->|"Skip if detached"| v6
  v5 -->|"Check the next buffer if <br/>any remain"| v4
  v6 -->|"Check the next buffer if <br/>any remain"| v4
  v5 -->|"Proceed after checking all <br/>buffers"| v7
  v6 -->|"Proceed after checking all <br/>buffers"| v7
  v7 -->|"Complete the request"| v8
  v8 -->|"Check the next request if <br/>one remains"| v3
```

After entering the error state and stopping the platform and streams, the code examines each request's buffers. It cancels and completes only buffers that still have a request pointer, so already detached buffers are not completed again during cleanup. After checking all buffers, it explicitly completes the request without waiting for IPA completion.

## What has been verified?

The supplied capture test compares the counts of successful buffers and requests, but does not verify this RPi exception path.

The test reuses one buffer per request on a single vimc stream and checks that the number of successful buffers equals the number of completed requests. No execution results were provided. Next, check control sequence boundaries, missing statistics buffers, and signals emitted on timeout on the actual target platform.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-20"></a>

Design book

# Can a request be missing a buffer even after all buffers are acquired?

Review copy

## When do buffers from the two pads enter the request?

Even if buffers are acquired from both pads, a buffer may be missing from the request if registration fails.

```mermaid
flowchart TB
  v1["Acquire from pad pool"]
  v2["Acquisition failure"]
  v3["Registration check"]
  v4["Registration success"]
  v5["Registration failure"]
  v6["Submission attempt"]
  v1 -->|"Return early on failure"| v2
  v1 -->|"Check on success"| v3
  v3 -->|"Register if the check passes"| v4
  v3 -->|"Do not register if rejected"| v5
  v4 -->|"Acquire from the next pad <br/>if one remains"| v1
  v5 -->|"Acquire from the next pad <br/>if one remains"| v1
  v4 -->|"Proceed when acquisition is <br/>complete for all pads"| v6
  v5 -->|"Proceed when acquisition is <br/>complete for all pads"| v6
```

If acquisition from the second pad's pool fails, the wrapper is destroyed and nothing is submitted. The destructor cleans up only buffers registered in the request map, so if registration of the earlier buffer failed, subsequent cleanup of its reference is not confirmed. Even after successful acquisition, registration is rejected if the stream is null, the buffer has a remaining fence, or the stream is a duplicate. Treating acquisition and registration as the same success cannot explain this distinction. The caller checks neither registration nor submission return values, so attempting submission after all acquisitions and returning 0 does not mean the camera accepted or completed the request.

## Who cleans up a buffer that failed registration?

The wrapper's detach operation and destructor cleanup apply to buffers registered in the request map.

```mermaid
flowchart TB
  v1["New buffer registration <br/>attempt"]
  v2["Existing buffer in map"]
  v3["Rejected new buffer"]
  v4["New buffer cookie"]
  v5["Detach by stream"]
  v6["Detached buffer cookie"]
  v7["Wrapper destruction"]
  v8["Undetached cookie"]
  v1 -->|"Keep the existing entry if <br/>the stream is a duplicate"| v2
  v1 -->|"Reject the new buffer if <br/>the stream is a duplicate"| v3
  v3 -->|"Set the cookie even after <br/>rejection"| v4
  v2 -->|"Find the buffer by its <br/>stream"| v5
  v5 -->|"Read and clear the found <br/>buffer#39;s cookie"| v6
  v2 -->|"Clean up the buffer if it <br/>is not detached"| v7
  v7 -->|"Release and clear the <br/>remaining reference"| v8
```

Detach returns null if the stream is absent from the map, but if a new buffer was rejected for a duplicate stream, it can read and clear the previously registered buffer's cookie. The new buffer also gets a cookie regardless of registration success, so its reference may remain outside the map. The provided scope does not establish how it is reclaimed outside the wrapper destructor's traversal. The completion handler uses the detach result without checking it, so normal delivery of a missing buffer cannot be assumed.

## What happens when a Direct fence remains?

Request preparation completes immediately only if no fence notifications remain after all pending buffers are checked. Getting a fence back is separate from a successful capture.

```mermaid
flowchart TB
  v1["Pending buffer traversal"]
  v2["Per-buffer fence check"]
  v3["Fence notification creation"]
  v4["Traversal completion and <br/>notification check"]
  v5["Ready notification"]
  v6["Timeout check"]
  v7["Fence signal wait"]
  v8["Signaled fence retrieval"]
  v9["Timeout cancellation"]
  v10["Direct completion callback"]
  v11["Request status check"]
  v12["Result delivery"]
  v1 -->|"Check a pending buffer if <br/>one exists"| v2
  v1 -->|"Check notifications if no <br/>buffers are pending"| v4
  v2 -->|"Create a notification if a <br/>fence exists"| v3
  v2 -->|"Check the next buffer if <br/>there is no fence and <br/>another buffer exists"| v2
  v3 -->|"Check the next buffer if <br/>one exists"| v2
  v2 -->|"Check notifications if <br/>there is no fence and this <br/>is the last buffer"| v4
  v3 -->|"Check notifications if this <br/>is the last buffer"| v4
  v4 -->|"Notify immediately if no <br/>notifications remain"| v5
  v4 -->|"Check the timeout if <br/>notifications remain"| v6
  v6 -->|"Create a timer and wait if <br/>the timeout is nonzero"| v7
  v6 -->|"Wait without a timer if the <br/>timeout is 0"| v7
  v7 -->|"Retrieve and close the <br/>fence when it signals"| v8
  v8 -->|"Wait if other notifications <br/>remain"| v7
  v8 -->|"Notify when all <br/>notifications are gone"| v5
  v7 -->|"Cancel when the timer <br/>expires"| v9
  v9 -->|"Clear notifications and <br/>notify"| v5
  v5 -->|"Restore remaining fences <br/>when the completion <br/>callback arrives"| v10
  v10 -->|"Check the status after <br/>restoration"| v11
  v11 -->|"Report an error and <br/>complete all buffers with <br/>error status if the request <br/>is not complete"| v12
  v11 -->|"Perform any required <br/>post-processing and deliver <br/>the result if complete"| v12
```

Android stores Direct frame buffers created from dmabuf in the request descriptor and transfers a valid acquire fence to the buffer only when registration succeeds. It does not check the registration return value, and the provided scope does not establish what happens to the supplied fence on failure. Even if one buffer has no fence, it waits if notifications for other buffers remain. It retrieves and closes signaled fences but does not retrieve remaining fences when canceling on timeout. The subsequent Direct completion callback retrieves remaining fences, restores them to the descriptor, and checks the request status. If the status is not RequestComplete, it reports an error and completes all buffers with error status. Result delivery transfers ownership of the descriptor's fence as the release fence and sets the acquire fence to -1, so a returned fence does not mean buffer processing succeeded. A fence that has already signaled may leave nothing to restore. A remaining fence must be retrieved from a buffer before it is registered again, and the buffer reuse flag must not be used when using fences.

## How do post-processing and completion delivery differ?

Android post-processing reaches the worker only after destination preparation succeeds, while GStreamer cancellation ends in the completion callback.

```mermaid
flowchart TB
  v1["Android post-processing <br/>entry"]
  v2["Destination fence check"]
  v3["Fence wait"]
  v4["Destination buffer <br/>preparation"]
  v5["Worker queue"]
  v6["Synchronous error"]
  v7["GStreamer completion <br/>callback"]
  v8["Canceled wrapper cleanup"]
  v9["Completion queue processing"]
  v10["Copy or delivery error"]
  v1 -->|"Check the destination fence"| v2
  v2 -->|"Wait if valid"| v3
  v2 -->|"Prepare the buffer if no <br/>fence exists"| v4
  v3 -->|"Prepare the buffer if the <br/>wait succeeds"| v4
  v3 -->|"Return on failure"| v6
  v4 -->|"Queue the work on success"| v5
  v4 -->|"Return on failure"| v6
  v7 -->|"Clean up and exit if <br/>canceled"| v8
  v7 -->|"Proceed if not canceled"| v9
  v9 -->|"Return if copying or <br/>another operation fails"| v10
```

Internal and Mapped wait for a valid destination fence, or prepare the destination buffer immediately if there is no fence. If the wait or preparation fails, they do not queue the work; successful work is processed on a separate thread. Android delivers descriptors whose required processing is complete to the result callback in queue order. On cancellation, GStreamer cleans up the wrapper and ends the callback. In separate completion processing, it stops the task with -EPIPE if acquiring a buffer for copying or copying fails.

## Which behavior has been confirmed?

For the two-stream test to pass, pad linking and the pipeline start request must not fail, and no error or EOS may occur during the following 2 seconds.

The test connects the default pad and the request pad each to a queue and fakesink, then requests a transition to PLAYING. The request must not return an immediate failure, and the test is skipped if no camera supports two streams. The provided material includes no test execution results, buffer count verification, or results from injecting registration and fence failures. Next, check the relevant implementation and failure injection tests to determine how buffers outside the map and queues are actually cleaned up when registration or submission fails.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-21"></a>

Design book

# Why isn't the same request queued again after capture completes?

Review copy

## When do completion and reuse diverge?

After capture completes, results may be consumed and the request resubmitted at different times.

```mermaid
flowchart TB
  v1["Allocator"]
  v2["Request and stream map"]
  v3["Buffer completion"]
  v4["Completion callback"]
  v5["Event loop"]
  v6["Cancelled request"]
  v1 -->|"Provides buffers"| v2
  v2 -->|"Tracks pending buffers"| v3
  v3 -->|"Allows request completion <br/>after all buffers complete"| v4
  v4 -->|"Defers processing unless <br/>cancelled"| v5
  v4 -->|"Returns if cancelled"| v6
```

The session allocator owns the buffers, and the request points to a buffer for each stream. As each buffer completes, it leaves the pending set and its link to the request is cleared, but the request's map remains. Treating request completion and result consumption as one step cannot account for cancelled requests or requests whose processing is deferred to the event loop.

## What happens when the sink holds a request?

If the sink chooses asynchronous processing, the session counts the completion but does not immediately reuse the request.

```mermaid
flowchart TB
  v1["Event loop entry"]
  v2["Capture limit check"]
  v3["Early return"]
  v4["Result and sink processing"]
  v5["Completion count increment"]
  v6["Completion signal"]
  v7["Normal reuse"]
  v8["Processing completion and <br/>release callback"]
  v9["Queue limit check"]
  v10["stop during processing"]
  v11["Synchronous request release"]
  v1 -->|"Enters"| v2
  v2 -->|"Returns if a nonzero limit <br/>is already reached"| v3
  v2 -->|"Consumes results if there <br/>is no limit or it has not <br/>been reached"| v4
  v4 -->|"Increments after output"| v5
  v5 -->|"Signals and returns if this <br/>completion reaches a <br/>nonzero limit"| v6
  v5 -->|"Reuses if there is no limit <br/>or it has not been reached, <br/>and the sink is absent or <br/>returns true"| v7
  v4 -->|"Signals and calls the <br/>callback when processing of <br/>a request held after <br/>returning false finishes"| v8
  v8 -->|"Resets and checks the <br/>request"| v9
  v7 -->|"Resets and checks the <br/>request"| v9
  v4 -->|"stop may be called while <br/>the request is held after <br/>returning false, before <br/>processing completes"| v10
  v10 -->|"Requires the sink to <br/>release the request <br/>synchronously"| v11
```

The sink receives the entire request. For synchronous processing, it must return true and not access the request afterward. For asynchronous processing, it returns false, temporarily holds the request, and emits requestProcessed when processing finishes. If stop is called first, it must release the request synchronously. After calling the sink, the session prints information and optional metadata and increments the count. If this completion reaches the limit, it emits the completion signal and returns before normal reuse, regardless of whether the sink holds the request. A later release callback does not recheck the completion count, but it does pass through a separate queue limit check.

## Why isn't a reused request submitted?

Even after the request is reset, the camera queue call is skipped if the queue count limit has been reached.

```mermaid
flowchart TB
  v1["Normal reuse or reuse after <br/>release"]
  v2["Reset retaining buffers"]
  v3["Queue limit check"]
  v4["Skipped submission"]
  v5["Script control merge"]
  v6["Queue count increment"]
  v7["Camera queue call"]
  v1 -->|"Resets the request"| v2
  v2 -->|"Calls the queue function"| v3
  v3 -->|"Returns 0 if a nonzero <br/>limit is reached"| v4
  v3 -->|"Optionally merges controls <br/>if there is no limit or it <br/>has not been reached"| v5
  v5 -->|"Increments after merging"| v6
  v6 -->|"Submits and returns the <br/>result"| v7
```

A reset that retains buffers reconnects the buffers to the request through its map and adds the buffers to the pending set, and clears input controls and request result metadata. If the limit is 0 or has not been reached, it merges controls for the current queue count with overwrite if a script exists, then increments the count and submits the request. The count remains incremented even if submission fails, neither reuse path checks the return value, and the 0 returned when the limit is reached does not mean a submission occurred.

## What must change when using fences?

For buffers that use fences, perform a default reset instead of a reset that retains buffers, then register the buffers and any required fences again.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["Saved streams and buffers"]
  v3["Default reset"]
  v4["Existing fence check"]
  v5["Fence retrieval"]
  v6["Buffer registration"]
  v7["Next submission"]
  v1 -->|"Saves streams and buffers"| v2
  v2 -->|"Clears the map"| v3
  v3 -->|"Checks before registration"| v4
  v4 -->|"Retrieves a fence left <br/>after fence processing <br/>failed"| v5
  v5 -->|"Registers the buffer with <br/>any required fence"| v6
  v4 -->|"Registers the buffer if no <br/>fence remains"| v6
  v6 -->|"Submits the request"| v7
```

A fence prevents hardware from using a buffer until it signals successfully, and a reset that retains buffers does not reuse fences. A default reset clears the request map, so the application must first save the streams and buffers. If a fence remains on a buffer because fence processing failed, the application must retrieve it before registering the buffer again. The test checks cancellation and retrieval of an expired fence and does not requeue that request. In other completion cases, it checks that the fence has already been released before requeuing.

## What should you check next?

Passing a single-stream capture test does not guarantee the entire reuse path.

The capture test checks that the number of successful buffers equals the number of completed requests and that the completion count is at least twice the number of allocated buffers, but it does not verify successful requeuing. Actual sink write failures and release timing, as well as fence timeouts and binding constraints, are outside the provided implementation, so check the relevant implementations and tests next.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-22"></a>

Design book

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

<a id="doc-23"></a>

Design book

# After stopping, have the JPEG request's result and buffers all been returned?

Review copy

## What does stopping complete?

Stopping a JPEG request waiting for preparation may seem to return its result and buffers immediately, but post-processing and result delivery may still be pending.

```mermaid
flowchart TB
  v1["Android flush state check"]
  v2["Return without changes"]
  v3["Flushing state"]
  v4["Camera state and access <br/>check"]
  v5["Early camera return"]
  v6["Detach pending requests"]
  v7["Device stop"]
  v8["Cancel and complete <br/>detached requests"]
  v9["Stopped state"]
  v10["Separate shutdown cleanup"]
  v1 -->|"Return if not Running"| v2
  v1 -->|"Change state if Running"| v3
  v3 -->|"Request camera stop"| v4
  v4 -->|"Return if not running or <br/>access fails"| v5
  v4 -->|"Detach if running and <br/>access is allowed"| v6
  v6 -->|"Then stop the device"| v7
  v7 -->|"Cancel and complete after <br/>it returns"| v8
  v8 -->|"Change state after camera <br/>stop returns"| v9
  v5 -->|"Change state after camera <br/>stop returns"| v9
  v9 -->|"Handle cleanup in separate <br/>shutdown"| v10
```

If the state is not Running, flush returns immediately without changing it. Otherwise, it changes the state to Flushing, calls camera stop, and changes the state to Stopped regardless of the return value. On the normal path, when the camera is running and access is allowed, it first detaches pending requests so they cannot be resubmitted if completion handling reenters during device stop. After device stop returns, it cancels and completes the detached requests. The pipeline stop contract requires all pending requests to be canceled and completed with an error, and the code asserts that both the device and pending queues are empty after device stop and pending request cancellation. Requests already in the device may complete during device stop, but device-specific implementations have not been verified, and this contract does not imply that Android post-processing or result delivery has finished. Pipeline stop is not called if the camera is not running or the access check fails. The flush path shown does not call stream flush; a separate shutdown cleans up descriptors and streams without checking the camera stop return value.

## What changes depending on whether the 300ms timeout or stop happens first?

If the preparation timeout occurs before a normal stop, cancellation of waiting buffers starts first. If normal stop detaches pending requests first, cancellation and completion occur after device stop returns.

```mermaid
flowchart TB
  v1["Request preparation"]
  v2["Fence wait"]
  v3["Normal fence signal"]
  v4["Preparation timeout"]
  v5["Normal stop detaches <br/>pending requests"]
  v6["Prepared signal"]
  v7["Submission turn check"]
  v8["Canceled request completion"]
  v9["Normal request submission"]
  v1 -->|"Wait if there are fences to <br/>wait for"| v2
  v1 -->|"Signal immediately if there <br/>are no fences to wait for"| v6
  v2 -->|"Reclaim the signaled fence <br/>and remove its notifier"| v3
  v3 -->|"Continue waiting if fences <br/>remain"| v2
  v3 -->|"Disarm the timer and signal <br/>if this is the last fence"| v6
  v2 -->|"Cancel buffers and clean up <br/>if timeout occurs first"| v4
  v4 -->|"Signal prepared after <br/>cancellation"| v6
  v2 -->|"Normal stop may detach <br/>pending requests first"| v5
  v5 -->|"Cancel and complete after <br/>device stop returns"| v8
  v6 -->|"Check the submission turn <br/>in the pending queue"| v7
  v7 -->|"Assign a sequence number <br/>and complete if the request <br/>is canceled"| v8
  v7 -->|"Submit if the request is <br/>not canceled"| v9
```

Request preparation waits on acquire fences for Direct buffers. If the 300ms timeout occurs first, it removes notifiers for unsignaled fences, cancels each waiting buffer and signals buffer completion, then marks the request canceled, cleans up the wait list, notifiers, and timer, and signals prepared. The order among buffers is unspecified. On a normal signal, it reclaims the fence with releaseFence and removes its notifier; for the last fence, it disarms the timer and signals prepared. A prepared request still waits if the device queue is at its limit or the front request is not prepared. When a canceled request reaches its turn, it leaves the pending queue, temporarily enters the device queue, receives a sequence number, and completes without device submission; its completion signal may wait for earlier unfinished requests. A normal submission failure also cancels and completes the request, and buffer completion alone does not automatically complete it. Separately, a valid destination fence for an Internal or Mapped output is waited on when post-processing starts for a successful request. Each wait call has a 300ms limit, but retries for interrupted system calls and similar conditions mean the total can exceed 300ms; failure produces a synchronous post-processing error. A remaining Direct fence may be restored to buffer.fence in the Android completion callback and passed as a release fence during result delivery, but the full ownership path from timeout to restoration cannot be verified without the implementation of releaseFence.

## How do cancellation and post-processing failure differ?

A canceled request is reported as a whole-request error; if post-processing fails after a successful capture, the affected output buffer and descriptor are reported as errors.

```mermaid
flowchart TB
  v1["Request completion callback"]
  v2["Direct fence check"]
  v3["Request status check"]
  v4["Whole-request error <br/>completion"]
  v5["Successful request source <br/>check"]
  v6["Destination fence check"]
  v7["Start post-processing"]
  v8["Buffer error cleanup"]
  v9["Ordered result delivery"]
  v1 -->|"Check for a remaining fence"| v2
  v2 -->|"Restore the fence if <br/>present, then check the <br/>request"| v3
  v3 -->|"Complete all buffers with <br/>errors if the request fails"| v4
  v4 -->|"Wait for earlier results, <br/>then deliver"| v9
  v3 -->|"Check the source if the <br/>request succeeds"| v5
  v5 -->|"Mark the buffer as an error <br/>if the source is missing"| v8
  v5 -->|"Check the destination fence <br/>if the source exists"| v6
  v6 -->|"Proceed if no valid fence <br/>exists or the wait succeeds"| v7
  v6 -->|"Clean up with a synchronous <br/>error if the fence wait <br/>fails"| v8
  v7 -->|"Clean up with an error if <br/>post-processing fails to <br/>start or complete"| v8
  v7 -->|"Wait for delivery if <br/>post-processing succeeds <br/>and no entries remain"| v9
  v8 -->|"Wait for delivery if no <br/>entries remain"| v9
```

The completion callback restores any remaining Direct buffer fence to buffer.fence before checking the request status. If the request fails, it reports ERROR_REQUEST, marks all buffers as errors, and completes the descriptor without waiting for the post-processing pending map. For a successful request, if the source is missing or post-processing fails to start, it reports ERROR_BUFFER and marks the affected buffer and descriptor as errors. A valid destination fence for an Internal or Mapped output is waited on separately at the start of post-processing; a successful wait releases it, while failure returns a synchronous error. No internal buffer return call is visible in the missing-source branch, but on synchronous processing failure the pending entry is removed and any internal buffer is returned. Starting post-processing and manipulating the pending map use streamsProcessMutex\_, but asynchronous completion sets status and returns the internal buffer before taking the lock. When the last pending entry is removed, the descriptor completes and the result waits for earlier results. Result delivery passes any remaining buffer.fence to the framework as a release fence. The implementation of releaseFence is not provided, so the fence's full ownership path from timeout to restoration cannot be verified.

## What do results and settings reflect?

Result metadata combines some request settings with fixed values and capture metadata.

```mermaid
flowchart TB
  v1["Request preparation"]
  v2["Flush state check"]
  v3["Whole-request error"]
  v4["Stopped state check"]
  v5["Restart check"]
  v6["Restart error return"]
  v7["Descriptor queue and camera <br/>submission"]
  v8["Possible submission <br/>rejection"]
  v9["Ordered results"]
  v1 -->|"Check after preparation <br/>succeeds"| v2
  v2 -->|"Complete with an error if <br/>flushing"| v3
  v3 -->|"Wait for earlier results"| v9
  v2 -->|"Check if not flushing"| v4
  v4 -->|"Restart if stopped"| v5
  v5 -->|"Return an error if restart <br/>fails"| v6
  v5 -->|"Queue and submit if restart <br/>succeeds"| v7
  v4 -->|"Queue and submit if not <br/>stopped"| v7
  v7 -->|"Do not check the return <br/>value even if submission is <br/>rejected"| v8
  v7 -->|"Wait for earlier results <br/>when the descriptor <br/>completes"| v9
  v8 -->|"Delivery is uncertain <br/>because the descriptor may <br/>not complete"| v9
```

When settings are supplied, the last settings are updated, and the result includes some request settings, capture values, and fixed values. If metadata creation returns null, it reports ERROR_RESULT and continues buffer processing with an empty pack. An existing but invalid object does not take the ERROR_RESULT branch triggered by this null check. Only requests that pass validation and the preceding buffer and control preparation are completed with a whole-request error during flush; failure to restart after stopping returns an error. During normal submission, the descriptor is queued and the camera submission return value is not checked, so a rejected submission may leave the descriptor incomplete.

## Does insufficient JPEG space guarantee a buffer error?

The provided encoder alone does not establish that insufficient output space is reported as an Android buffer error.

```mermaid
flowchart TB
  v1["Output plane"]
  v2["JPEG compression"]
  v3["Insufficient space"]
  v4["Reallocation possible"]
  v5["Successful compression"]
  v6["Output size return"]
  v7["Post-processing error <br/>detection"]
  v1 -->|"Pass the plane"| v2
  v2 -->|"Space may run out"| v3
  v3 -->|"Reallocation may occur"| v4
  v4 -->|"Compression may complete <br/>successfully"| v5
  v2 -->|"Compression may complete <br/>successfully"| v5
  v5 -->|"Return the size"| v6
  v6 -->|"Error detection has not <br/>been verified"| v7
```

The encoder passes the entire first plane and documents the risk of reallocation when space runs out rather than preventing it. Preservation of blob space, the lifetime of reallocated memory, integer conversion of the returned size, and the post-processor's error detection have not been verified. The buffer error path described earlier applies only if the post-processor actually reports an error status.

## Do other submitters follow the same order?

GStreamer uses a separate wrapper queue, and this excerpt alone does not guarantee safety on submission failure or synchronous callbacks.

```mermaid
flowchart TB
  v1["Request submission and <br/>wrapper storage"]
  v2["Completion callback"]
  v3["Pop submitted wrapper"]
  v4["Match and cancellation check"]
  v5["Completion queue insertion"]
  v6["Task resume"]
  v7["Completion queue remaining <br/>check"]
  v8["Request processing"]
  v9["Processing result"]
  v1 -->|"May receive a completion <br/>callback"| v2
  v2 -->|"Pop under lock without <br/>checking for an empty queue"| v3
  v3 -->|"Check after releasing the <br/>lock"| v4
  v4 -->|"Enqueue if the request <br/>matches and is not canceled"| v5
  v5 -->|"Resume the task"| v6
  v5 -->|"Check in the processing <br/>function"| v7
  v7 -->|"Process if a request exists"| v8
  v7 -->|"Return ENOBUFS if initially <br/>empty"| v9
  v8 -->|"Return the processing result"| v9
  v8 -->|"May resume if requests <br/>remain and processing <br/>succeeds"| v6
```

Submission occurs under a lock, but its return value is not checked, so a failure may leave only the wrapper behind. The completion callback pops the front wrapper from the submission queue without checking whether it is empty, releases the lock, and checks for a matching request and cancellation. If the request does not match or was canceled, it skips insertion into the completion queue and task resumption. The processing function may return ENOBUFS if the completion queue is initially empty or after processing the last request when no other error occurred; failure to acquire or copy a buffer returns EPIPE. Safety involving synchronous callbacks, requests from other submitters, and the overall lock order requires separate verification.

## What should be checked before shutdown?

Even though code waits for the worker to exit, it does not establish that buffers and descriptors outlive all post-processing.

```mermaid
flowchart TB
  v1["Separate stream flush"]
  v2["Pending work error <br/>notification"]
  v3["Android shutdown"]
  v4["Descriptor cleanup"]
  v5["Stream destructor body"]
  v6["Allocated buffer cleanup"]
  v7["Allocator cleanup"]
  v8["Worker exit wait"]
  v1 -->|"Request asynchronous <br/>notification if a <br/>post-processor exists"| v2
  v3 -->|"Clean up after camera stop"| v4
  v4 -->|"Then delete streams"| v5
  v5 -->|"Clean up buffers first"| v6
  v6 -->|"Then release the allocator"| v7
  v7 -->|"Wait in the worker <br/>destructor after the <br/>destructor body"| v8
  v1 -->|"Distinguish from separate <br/>shutdown"| v3
```

When a post-processor exists, stream flush requests asynchronous notification of error completion for pending work. The worker destructor waits for exit but does not necessarily process the queue. Android shutdown deletes descriptors before streams without checking the camera stop return value, and the stream destructor body deletes allocated buffers before releasing the allocator. A virtual camera test is written to submit one buffer with the VideoRecording configuration, delete the allocator after stopping, and check return values for each state, but no execution results or canceled buffer status are provided. Verify device-specific stopping, post-processing callback lifetimes, and JPEG output boundaries directly.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-24"></a>

Design book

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
