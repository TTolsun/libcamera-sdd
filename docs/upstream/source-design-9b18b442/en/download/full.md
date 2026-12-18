# Design book · Whole document

14 pages

- **Analyzed source commit**: `9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

This file combines every page of the site into one copy. Code and documents changed after it was made are not included, so check the analyzed source commit. Automated checks such as citation checks are not human review approval. Each page ends with its generation and review record.

## Contents

1. Design book

   1. [From Camera Device to Frame Result](#doc-1)
   2. [Why is no camera created after a device is found?](#doc-2)
   3. [Why requesting two streams can leave one stream or cause configuration to fail](#doc-3)
   4. [Why can negotiation fail after a configuration is adjusted?](#doc-4)
   5. [The connection succeeded, but do the color spaces match?](#doc-5)
   6. [Why are there still no buffers after preparing the capture device?](#doc-6)
   7. [Why isn't the request queued again as soon as capture finishes?](#doc-7)
   8. [Why a buffer cannot be added to a new request after completion when a fence remains](#doc-8)
   9. [Why are pending requests canceled after the device stops?](#doc-9)
   10. [Why isn't an external camera reported as soon as it's detected?](#doc-10)
   11. [Why isn't my capture request in the camera queue yet?](#doc-11)
   12. [Why don't I get a proxy for a module with a valid signature?](#doc-12)
   13. [Why not look up controls by request sequence when statistics arrive?](#doc-13)
   14. [Why is the request still incomplete after the buffers return?](#doc-14)

<a id="doc-1"></a>

Design book

# From Camera Device to Frame Result

Review copy

How can we prepare the next capture while the component receiving the capture result holds on to the request?

## Contents

1. [Why is no camera created after a device is found?](#doc-2)
2. [Why requesting two streams can leave one stream or cause configuration to fail](#doc-3)
3. [Why can negotiation fail after a configuration is adjusted?](#doc-4)
4. [The connection succeeded, but do the color spaces match?](#doc-5)
5. [Why are there still no buffers after preparing the capture device?](#doc-6)
6. [Why isn't the request queued again as soon as capture finishes?](#doc-7)
7. [Why a buffer cannot be added to a new request after completion when a fence remains](#doc-8)
8. [Why are pending requests canceled after the device stops?](#doc-9)
9. [Why isn't an external camera reported as soon as it's detected?](#doc-10)
10. [Why isn't my capture request in the camera queue yet?](#doc-11)
11. [Why don't I get a proxy for a module with a valid signature?](#doc-12)
12. [Why not look up controls by request sequence when statistics arrive?](#doc-13)
13. [Why is the request still incomplete after the buffers return?](#doc-14)

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-2"></a>

Design book

# Why is no camera created after a device is found?

Review copy

## What remains after finding a device?

A camera may not be registered even if a media device is found.

```mermaid
flowchart TB
  v1["Device criteria"]
  v2["Enumerator search"]
  v3["Handler decision"]
  v4["Camera registration"]
  v1 -->|"specifies"| v2
  v3 -->|"constructs"| v1
  v2 -->|"distinguishes search <br/>results from the decision"| v3
  v3 -->|"performs conditionally"| v4
```

The enumerator provides an interface for finding devices, while the pipeline handler decides whether its implementation can create a camera. Treating these responsibilities as one makes it hard to explain cases where a device is acquired but registration fails because sensor path identification or initialization fails. The provided declarations alone do not show whether the handler's device acquisition directly calls the search.

## When does RkISP1 fail or register a camera?

RkISP1 returns success only after acquiring a device, completing preparation, and registering a camera for at least one sensor.

```mermaid
flowchart TB
  v1["RkISP1 criteria"]
  v2["Device acquisition"]
  v3["Acquisition result"]
  v4["Revision check"]
  v5["Secondary path check"]
  v6["Required node and main path <br/>preparation"]
  v7["Secondary path <br/>initialization"]
  v8["Per-sensor creation"]
  v9["Registration status"]
  v10["Return failure"]
  v11["Return success"]
  v1 -->|"passes"| v2
  v2 -->|"returns"| v3
  v3 -->|"returns if no device was <br/>acquired"| v10
  v3 -->|"checks if a device was <br/>acquired"| v4
  v4 -->|"returns if the revision is 0"| v10
  v4 -->|"checks if the revision is <br/>nonzero"| v5
  v5 -->|"records whether it exists, <br/>then prepares"| v6
  v6 -->|"returns if preparation fails"| v10
  v6 -->|"initializes if preparation <br/>succeeds and the secondary <br/>path exists"| v7
  v6 -->|"proceeds if preparation <br/>succeeds and the secondary <br/>path is absent"| v8
  v7 -->|"returns if initialization <br/>fails"| v10
  v7 -->|"proceeds if initialization <br/>succeeds"| v8
  v8 -->|"collects results"| v9
  v9 -->|"returns if a camera is <br/>registered"| v11
  v9 -->|"returns if no camera is <br/>registered"| v10
```

The handler requests a device using driver and five entity criteria, then records whether the secondary path exists immediately after checking the revision. After preparing the required nodes and main path, it skips secondary path initialization if the path is absent, but fails immediately if initialization fails when the path exists. If creation fails for one sensor, it continues trying the others. If all attempts fail or there are no sensors, it fails even if it acquired a device.

## What does the registered factory create?

RkISP1 registration defines a static factory object that creates the corresponding handler type.

```mermaid
flowchart TB
  v1["RkISP1 registration"]
  v2["Type-specific factory"]
  v3["createInstance"]
  v4["RkISP1 handler"]
  v1 -->|"defines"| v2
  v2 -->|"implements"| v3
  v3 -->|"creates"| v4
```

The type-specific creation implementation creates one handler object using the manager pointer it receives. The provided declarations and implementation alone do not reveal who selects the factory, how many times it is called, or when the device is checked after creation. Next, examine the factory caller and device acquisition implementation to trace the scope of creation and who returns the resources.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-3"></a>

Design book

# Why requesting two streams can leave one stream or cause configuration to fail

Review copy

## Why isn't a two-stream request applied as requested?

Even if you request two streams and a 10-bit sensor configuration, only one stream remains when there is one path, and sensor configuration may fail later.

```mermaid
flowchart TB
  v1["Two-stream request"]
  v2["Empty list check"]
  v3["Sensor configuration <br/>presence check"]
  v4["Configuration validity and <br/>bit depth check"]
  v5["Return Invalid"]
  v6["Adjustment to path count"]
  v7["Subsequent configuration <br/>and link initialization"]
  v8["Configuration presence check"]
  v9["Direct format application"]
  v10["Explicit configuration <br/>application"]
  v11["CameraSensorRaw support <br/>check"]
  v12["Return configuration error"]
  v1 -->|"Check"| v2
  v2 -->|"Return if empty"| v5
  v2 -->|"Proceed if not empty"| v3
  v3 -->|"Check if a configuration <br/>exists"| v4
  v3 -->|"Proceed if no configuration <br/>exists"| v6
  v4 -->|"Return if invalid or the <br/>bit depth is not allowed"| v5
  v4 -->|"Proceed if both checks pass"| v6
  v6 -->|"Can be applied separately <br/>after validation passes"| v7
  v7 -->|"If link initialization <br/>succeeds, check for a <br/>configuration"| v8
  v8 -->|"Call if no configuration <br/>exists"| v9
  v8 -->|"Call if a configuration <br/>exists"| v10
  v10 -->|"If the sensor is <br/>CameraSensorRaw, check <br/>support"| v11
  v11 -->|"Return if the bit depth or <br/>output size is unsupported"| v12
```

An empty stream configuration is Invalid. If an explicit sensor configuration is present, it must pass both basic validity checks and the 8, 10, or 12-bit restriction before proceeding to the stream count limit. Trimming excess streams sets the status at this stage to Adjusted. For example, if the first stream is a processed image stream and a valid 10-bit configuration is requested, RkISP1 with one path trims the second stream. During a separate application step later, configuration may fail if the sensor is CameraSensorRaw and does not support a code for that bit depth or the exact output size.

## Do two paths preserve both streams?

With two paths, the count limit alone does not reduce two streams, but the first stream's type and path compatibility still matter.

```mermaid
flowchart TB
  v1["Stream count limit passed"]
  v2["First stream type check"]
  v3["Keep one RAW stream"]
  v4["Remove remaining RAW streams"]
  v5["Remaining stream count check"]
  v6["First stream compatibility <br/>check on both paths"]
  v7["Evaluate the second stream <br/>first"]
  v8["Evaluate in original order"]
  v1 -->|"Proceed"| v2
  v2 -->|"Reduce to one if the first <br/>stream is RAW"| v3
  v2 -->|"Remove remaining RAW <br/>streams if the first stream <br/>is a processed image stream"| v4
  v4 -->|"Proceed"| v5
  v5 -->|"Check if two remain"| v6
  v6 -->|"Change the order if valid <br/>on both without changes"| v7
  v6 -->|"Keep the order if either <br/>requires changes or is <br/>invalid"| v8
```

If the first stream is RAW, only one stream remains. If it is a processed image stream, the remaining RAW entries are removed. If two processed image streams remain and the first is valid on both paths without changes, evaluation starts with the second stream. Path checks use copies of the configuration, and the supplied excerpt alone does not establish the final path assignment or validation result.

## What does the sensor check again after validation?

If the sensor is CameraSensorRaw, it rechecks the supported bit depth and exact output size when applying an explicit configuration.

```mermaid
flowchart TB
  v1["RkISP1 link initialization"]
  v2["Sensor configuration <br/>presence check"]
  v3["Explicit configuration <br/>application"]
  v4["Direct format application"]
  v5["Sensor return value check"]
  v6["Internal pipeline <br/>configuration"]
  v7["Return error"]
  v1 -->|"Proceed on success"| v2
  v1 -->|"Return on failure"| v7
  v2 -->|"Call if a configuration <br/>exists"| v3
  v2 -->|"Call if no configuration <br/>exists"| v4
  v3 -->|"Pass the result"| v5
  v4 -->|"Pass the result"| v5
  v5 -->|"Proceed if nonnegative"| v6
  v5 -->|"Return if negative"| v7
```

CameraSensorRaw validates the configuration, finds a code with the matching bit depth and an exact output size, and then applies the format. Applying the format itself can fail even if a supported code and size exist. On success, if an output pointer is provided, it returns the format actually applied. Size selection currently considers only the output size. Treating path compatibility and sensor support as one check cannot explain cases where a path is compatible but the sensor lacks the requested size. Check other sensor implementations for their configuration requirements.

## Do other pipelines apply configuration in the same order?

Raspberry Pi configuration starts separately and cleans up buffers and external stream state before configuring the sensor.

```mermaid
flowchart TB
  v1["Raspberry Pi configuration <br/>start"]
  v2["Buffer and flag cleanup"]
  v3["Sensor configuration <br/>presence check"]
  v4["Explicit configuration <br/>application"]
  v5["Direct format application"]
  v6["Sensor return value check"]
  v7["Platform configuration and <br/>result check"]
  v8["IPA configuration"]
  v9["Return error"]
  v1 -->|"Clean up"| v2
  v2 -->|"Proceed"| v3
  v3 -->|"Call if a configuration <br/>exists"| v4
  v3 -->|"Call if no configuration <br/>exists"| v5
  v4 -->|"Pass the return value"| v6
  v5 -->|"Pass the return value"| v6
  v6 -->|"Proceed if zero"| v7
  v6 -->|"Return if nonzero"| v9
  v7 -->|"Proceed on success"| v8
  v7 -->|"Return on failure"| v9
```

Even if sensor configuration fails, buffer release and flag initialization have already run. IPA configuration proceeds only if both sensor configuration and platform configuration succeed, and this implementation checks for a nonzero return value from the sensor call. RkISP1 treats only negative values from that call as errors. To predict the result on an actual device, check the sensor implementation and whether it supports the requested bit depth and output size.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-4"></a>

Design book

# Why can negotiation fail after a configuration is adjusted?

Review copy

## Can an adjusted configuration be used immediately?

Even after a configuration is adjusted, it must pass camera configuration and peer pad acceptance separately.

```mermaid
flowchart TB
  v1["Requested configuration"]
  v2["Adjusted configuration"]
  v3["Camera configuration check"]
  v4["Peer pad check"]
  v1 -->|"Adjust through validation"| v2
  v2 -->|"Pass to configuration"| v3
  v3 -->|"Check acceptance after <br/>successful configuration"| v4
```

Suppose validation adjusts a stream configuration created from the peer's constraints. The caller continues with the modified configuration, but whether the camera can configure it and whether the peer can accept the result are separate questions.

## What does the camera check again?

The camera revalidates immediately before configuration and proceeds to pipeline configuration only if the result is Valid.

```mermaid
flowchart TB
  v1["Initial validation"]
  v2["Negotiation failure"]
  v3["Camera state check"]
  v4["Stream association reset"]
  v5["Pre-configuration <br/>revalidation"]
  v6["Pipeline configuration"]
  v7["Configuration error"]
  v1 -->|"Return if Invalid"| v2
  v1 -->|"Configure if Valid or <br/>Adjusted"| v3
  v3 -->|"Return if access is denied"| v7
  v3 -->|"Proceed if access is allowed"| v4
  v4 -->|"Revalidate the configuration"| v5
  v5 -->|"Return if not Valid"| v7
  v5 -->|"Call if Valid"| v6
  v6 -->|"Return on failure"| v7
```

If initial validation returns Adjusted, the caller emits a notification and passes the adjusted configuration object unchanged to the configure function. After allowing state access, the function clears existing stream associations and revalidates, so it returns an error even if the second result is Adjusted. A Valid revalidation result does not guarantee that pipeline configuration will succeed.

## When does the peer pad accept the adjustment?

If initial validation returns Adjusted and camera configuration succeeds, the peer pad is queried for acceptance of the new caps.

```mermaid
flowchart TB
  v1["Camera configuration result"]
  v2["Negotiation failure"]
  v3["New caps creation"]
  v4["Initial validation result"]
  v5["Peer acceptance query"]
  v6["Caps event dispatch"]
  v7["Next pad or allocation"]
  v1 -->|"Return if configuration <br/>fails"| v2
  v1 -->|"Create if configuration <br/>succeeds"| v3
  v3 -->|"Check the initial <br/>validation result"| v4
  v4 -->|"Query if Adjusted"| v5
  v4 -->|"Send if not adjusted"| v6
  v5 -->|"Return if rejected"| v2
  v5 -->|"Send if accepted"| v6
  v6 -->|"Return if sending fails"| v2
  v6 -->|"Proceed if sending succeeds"| v7
```

Even if the adjusted configuration passes revalidation, negotiation fails if the peer rejects the new caps. If initial validation did not adjust the configuration, the explicit acceptance query is skipped, but the result of the caps event sent to each pad is still checked. Treating camera configuration and peer acceptance as a single success check cannot explain this distinction.

## When does renegotiation occur during operation?

Even when reconfiguration is requested, this path renegotiates only if the peer's response to the current caps has changed.

```mermaid
flowchart TB
  v1["Task re-entry"]
  v2["Pending EOS check"]
  v3["EOS send and return"]
  v4["Reconfiguration flag check"]
  v5["Peer caps check"]
  v6["Stop and clear request list"]
  v7["Renegotiation"]
  v8["Task stop request"]
  v9["Camera start call"]
  v10["Request queuing path"]
  v1 -->|"Check"| v2
  v2 -->|"Send if EOS is pending"| v3
  v2 -->|"Check if no EOS is pending"| v4
  v4 -->|"Query if the flag is set"| v5
  v4 -->|"Proceed if reconfiguration <br/>is unnecessary"| v10
  v5 -->|"Proceed if empty or the <br/>first structure differs"| v6
  v5 -->|"Proceed if no check finds a <br/>change"| v10
  v6 -->|"Negotiate"| v7
  v7 -->|"Request stop on failure"| v8
  v7 -->|"Call start on success"| v9
  v8 -->|"Then call start"| v9
  v9 -->|"Proceed without checking <br/>the return value"| v10
```

If the peer's response is empty or the first caps structure differs, the camera is stopped, the completed request list is cleared, and negotiation runs again. Even if negotiation fails, the code shown requests that the task stop, then calls camera start without checking its return value. When working with this path, check the adjustment result, peer acceptance, camera start result, and subsequent request queuing result separately.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-5"></a>

Design book

# The connection succeeded, but do the color spaces match?

Review copy

## What must match?

The two connected pads must have the same code and dimensions, but this check alone cannot establish that their color spaces match.

```mermaid
flowchart TB
  v1["Source format"]
  v2["Sink configuration result"]
  v3["Code and dimensions <br/>comparison"]
  v4["Mismatch error"]
  v5["Next link after match"]
  v1 -->|"Pass to configuration"| v2
  v2 -->|"Compare on success"| v3
  v3 -->|"Return on mismatch"| v4
  v3 -->|"Continue on match"| v5
```

For example, if sink configuration succeeds and only the color space changes while the code and dimensions remain unchanged, this explicit comparison passes. However, if configuration itself fails, an error is returned before the comparison, so a configuration with a different color space is not always accepted.

## Does finding a path enable its links?

Path discovery and link activation are separate responsibilities, and a successful search alone does not trigger activation.

```mermaid
flowchart TB
  v1["Path discovery"]
  v2["Target found"]
  v3["Stored path"]
  v4["Target not found"]
  v5["Separate activation call"]
  v6["Link status check"]
  v7["Activation request"]
  v8["Next link"]
  v9["Activation error"]
  v1 -->|"Continue if found"| v2
  v2 -->|"Store the path"| v3
  v1 -->|"Return if not found"| v4
  v3 -->|"Can be called separately <br/>later"| v5
  v5 -->|"Check status"| v6
  v6 -->|"Request activation if <br/>disabled"| v7
  v6 -->|"Continue if enabled"| v8
  v7 -->|"Continue on success"| v8
  v7 -->|"Return on failure"| v9
```

The search follows source pads obtained from active routes; if the result is empty, it considers all source pads as candidates. Treating these two responsibilities as one makes it difficult to explain why already enabled links are not enabled again and why a failure to enable a disabled link is returned immediately.

## What is compared after an intermediate entity?

For each link, the sink is checked against the format of the immediately preceding source, so a new source format is read after an intermediate entity.

```mermaid
flowchart TB
  v1["Sensor source check"]
  v2["Caller-provided format"]
  v3["Open intermediate source"]
  v4["Read source format"]
  v5["Copy source format"]
  v6["Open and configure sink"]
  v7["Code and dimensions <br/>comparison"]
  v8["Next link"]
  v9["Return error"]
  v1 -->|"Use if sensor"| v2
  v1 -->|"Open if not sensor"| v3
  v3 -->|"Read on success"| v4
  v3 -->|"Return on open failure"| v9
  v4 -->|"Copy on success"| v5
  v4 -->|"Return on failure"| v9
  v2 -->|"Copy as reference"| v5
  v5 -->|"Set on sink"| v6
  v6 -->|"Compare on success"| v7
  v6 -->|"Return on open or <br/>configuration failure"| v9
  v7 -->|"Continue on match"| v8
  v7 -->|"Return on mismatch"| v9
```

Even if an intermediate entity's input and output formats differ, this function's comparison can pass if the code and dimensions match at both ends of each link. When requested by pad number, the declared forwarding code uses stream 0 and the active format, but the actual format accessor's internal behavior is not established here.

## What should you check after an error?

Configuration stops immediately on error, so the caller must check the return value and consider any state already applied.

The provided function contains no code to roll back previously configured links, and it is unclear what state the device and format values retain when a lower-level call fails. When configuring an actual path, check the return value and each link's code and dimensions, and separately verify color space consistency if required.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-6"></a>

Design book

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

<a id="doc-7"></a>

Design book

# Why isn't the request queued again as soon as capture finishes?

Review copy

## When are completed results processed?

A request might seem ready for immediate reuse after capture, but even a result that was not canceled must be processed in the event loop before the session decides whether to reuse it.

```mermaid
flowchart TB
  v1["Completion notification"]
  v2["Cancellation check"]
  v3["Return on cancellation"]
  v4["Event loop processing"]
  v5["Existing processing limit <br/>check"]
  v6["Return at limit"]
  v7["Per-stream results and sink"]
  v1 -->|"Checks cancellation"| v2
  v2 -->|"Returns if canceled"| v3
  v2 -->|"Schedules processing if not <br/>canceled"| v4
  v4 -->|"Starts processing and <br/>checks the limit"| v5
  v5 -->|"Returns if a nonzero limit <br/>has already been reached"| v6
  v5 -->|"Processes if the limit is 0 <br/>or has not been reached"| v7
```

When saving multiple streams to files, the session reads information from each buffer and passes the request to the file sink. The file sink attempts to write each stream but returns true even after logging a failure, so its return value alone does not establish that saving succeeded.

## What happens if the sink retains the request?

If the sink indicates that it retains the request, the session does not reuse it immediately. When the sink signals its release, a separate callback attempts to reuse it.

```mermaid
flowchart TB
  v1["Result processing"]
  v2["Sink return value"]
  v3["Processing count increment <br/>and limit check"]
  v4["Completion signal and return"]
  v5["Return if retained"]
  v6["Immediate reuse"]
  v7["Sink release signal"]
  v8["Release callback reuse with <br/>buffers retained"]
  v1 -->|"Checks the sink if present"| v2
  v2 -->|"Records the return value <br/>and checks the limit"| v3
  v1 -->|"Checks the limit if there <br/>is no sink"| v3
  v3 -->|"Signals completion if a <br/>nonzero limit is reached"| v4
  v3 -->|"Returns if the limit is not <br/>reached and the sink <br/>retains the request"| v5
  v3 -->|"Reuses the request if the <br/>limit is not reached and <br/>the sink does not retain it"| v6
  v2 -->|"May signal release <br/>separately, depending on <br/>the sink implementation"| v7
  v7 -->|"Calls the callback"| v8
```

The file sink returns true even when it logs a write failure, so the session attempts immediate reuse if this result does not reach the processing limit. If another sink returns false, reset may be deferred while it retains the existing result, but whether and when it sends a release signal depends on its implementation. A processing limit of 0 imposes no count limit. If this result reaches a nonzero limit, the session signals completion and returns regardless of the sink's return value. Even after that, if the sink sends a release signal, the separate callback always calls reuse with buffers retained without checking the processing count; the queue function's separate limit check still applies.

## Does reuse always trigger another capture?

A reset request is not passed to the camera if the nonzero queue count limit has been reached.

```mermaid
flowchart TB
  v1["Immediate reuse path"]
  v2["Release callback path"]
  v3["Reset with buffers retained"]
  v4["Queue count check"]
  v5["Return success at limit"]
  v6["Control merge and count <br/>increment"]
  v7["Camera queue call"]
  v1 -->|"Resets the request"| v3
  v2 -->|"Resets the request"| v3
  v3 -->|"Attempts to queue"| v4
  v4 -->|"Returns if a nonzero limit <br/>is reached"| v5
  v4 -->|"Continues if the limit is 0 <br/>or has not been reached"| v6
  v6 -->|"Passes the request to the <br/>camera"| v7
```

Reset clears the previous input controls and request result metadata even when buffers are retained, so consume any needed results first. A limit of 0 imposes no queue count limit, but when a nonzero limit is reached, the function returns 0 without calling the camera. Otherwise, it merges controls if a script is present, increments the count, and calls the camera. The count is not rolled back if the camera call fails, and neither reuse path checks the return value.

## What changes when using fences or Python?

When using fences, avoid reuse with buffers retained, and separately check the path for preparing the request again and its synchronization conditions.

```mermaid
flowchart TB
  v1["C++ reuse choice"]
  v2["Default reuse"]
  v3["Clear buffer map"]
  v4["Retain buffers choice"]
  v5["Fence usage restriction"]
  v6["Separate request preparation"]
  v7["Fence check"]
  v8["Immediate preparation <br/>complete"]
  v9["Fence signal wait"]
  v10["Preparation complete after <br/>signals"]
  v11["Timeout cancellation"]
  v12["Preparation complete after <br/>cancellation"]
  v1 -->|"Selects the default"| v2
  v2 -->|"Clears associations"| v3
  v1 -->|"Selects buffer retention"| v4
  v4 -->|"Restricts use with fences"| v5
  v5 -->|"Distinguishes this from <br/>separate preparation"| v6
  v6 -->|"Checks for fences"| v7
  v7 -->|"Signals completion if there <br/>are no fences"| v8
  v7 -->|"Waits if fences are present"| v9
  v9 -->|"Signals completion when all <br/>fences signal"| v10
  v9 -->|"Cancels when a nonzero <br/>timeout expires"| v11
  v11 -->|"Signals completion after <br/>cancellation"| v12
```

The documentation says not to use ReuseBuffers with fences because fences are not reused. The session's release callback always uses this flag, so using fences requires considering a separate path that adds buffers and fences again instead of using this path as is. During preparation, completion is signaled immediately if there are no fences; otherwise, it waits for them to signal. A timeout of 0 creates no timer. When a nonzero timeout expires, it cancels and then signals preparation complete. The Python binding does not expose a fence argument and only calls reuse with buffers retained, so check how your API handles fences and returns after cancellation.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-8"></a>

Design book

# Why a buffer cannot be added to a new request after completion when a fence remains

Review copy

## Why is a completed buffer rejected?

If a fence remains on a buffer after a fence wait fails, the buffer cannot be added to a new request.

```mermaid
flowchart TB
  v1["Buffer after wait failure"]
  v2["Remaining fence check"]
  v3["Registration rejected"]
  v4["Caller retrieves fence"]
  v5["Registration retry"]
  v1 -->|"Check during registration"| v2
  v2 -->|"Reject if a fence remains"| v3
  v3 -->|"Retrieve before reuse"| v4
  v4 -->|"Retry after retrieval"| v5
```

It is easy to expect that a completed buffer can be reused immediately, but a buffer with an unsignaled fence is rejected. When the caller retrieves the fence, ownership passes to the caller. A retry must also pass stream validity and duplicate checks to succeed.

## What is transferred during registration?

On successful registration, the request adds the buffer to the set awaiting completion and transfers ownership of a valid new fence to the buffer.

```mermaid
flowchart TB
  v1["Registration attempt"]
  v2["Stream check"]
  v3["Existing fence check"]
  v4["Duplicate stream check"]
  v5["Error return"]
  v6["Buffer registration"]
  v7["New fence check"]
  v8["Fence ownership transfer"]
  v9["Success without fence <br/>transfer"]
  v1 -->|"Check the stream"| v2
  v2 -->|"Return if null"| v5
  v2 -->|"Check if valid"| v3
  v3 -->|"Return if a fence exists"| v5
  v3 -->|"Check if no fence exists"| v4
  v4 -->|"Return if duplicate"| v5
  v4 -->|"Register if not duplicate"| v6
  v6 -->|"Check the new fence"| v7
  v7 -->|"Transfer if present and <br/>valid"| v8
  v7 -->|"Do not transfer ownership <br/>if absent or invalid"| v9
```

A null stream returns -EINVAL; a remaining fence or duplicate stream returns -EEXIST. On failure, ownership of the supplied new fence remains with the caller. Even on success, ownership is not transferred if the new fence is absent or invalid. The caller must keep the buffer valid until the request completion callback.

## What changes when a fence signals or times out?

Processing a signal removes its fence and notification, but the caller must retrieve any fences left after a timeout.

```mermaid
flowchart TB
  v1["Request preparation"]
  v2["Per-fence notification setup"]
  v3["Notification check"]
  v4["Immediately ready"]
  v5["Asynchronous wait"]
  v6["Fence signal handling"]
  v7["Remaining notification check"]
  v8["Ready on final signal"]
  v9["Timeout handling"]
  v10["Ready after cancellation"]
  v1 -->|"Inspect pending buffers"| v2
  v2 -->|"Check notifications"| v3
  v3 -->|"Notify immediately if none <br/>exist"| v4
  v3 -->|"Wait if any exist"| v5
  v5 -->|"Handle the signal"| v6
  v6 -->|"Remove the fence and <br/>notification"| v7
  v7 -->|"Keep waiting if any remain"| v5
  v7 -->|"Remove the timer and notify <br/>if none remain"| v8
  v5 -->|"Handle timer expiry"| v9
  v9 -->|"Clear notifications and <br/>cancel"| v10
```

If there are no fences during preparation, readiness is reported immediately. If fences exist, the request waits for notifications and starts a timer only when the timeout is nonzero. The final signal also removes the timer. On timeout, the request clears the remaining notifications, cancels the request, and reports readiness.

## Is a buffer complete when its fence is gone?

Processing a fence signal alone cannot determine whether a buffer is complete.

```mermaid
flowchart TB
  v1["Buffer awaiting completion"]
  v2["Fence notification set"]
  v3["Signal handling"]
  v4["Notification removal"]
  v5["Buffer completion check"]
  v6["Request completion callback"]
  v1 -->|"Create a notification if a <br/>fence exists"| v2
  v2 -->|"Handle when activated"| v3
  v3 -->|"Remove the corresponding <br/>entry"| v4
  v1 -->|"Wait separately for <br/>completion"| v5
  v1 -->|"Caller retains buffer until <br/>callback"| v6
```

Treating the two waits as one cannot explain how a buffer without a fence can still be awaiting completion. The tests check cancellation and retrieval of an unsignaled fence and the absence of fences on a signaled request, but they do not provide execution results. When implementing reuse, handle retrieved fences appropriately and check the return values from registration and queuing directly.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-9"></a>

Design book

# Why are pending requests canceled after the device stops?

Review copy

## What finishes first during a stop?

Pending requests are separated before the device stops and canceled from the front of the queue after the device stop call returns.

```mermaid
flowchart TB
  v1["Earlier request in device <br/>queue"]
  v2["Separated pending requests"]
  v3["Device stop returns"]
  v4["Pending request cancellation"]
  v5["Ordered return"]
  v1 -->|"Takes precedence in return <br/>order"| v5
  v2 -->|"Are canceled from the front"| v4
  v3 -->|"Starts after stop returns"| v4
  v4 -->|"Requests completion"| v5
```

For example, if an earlier request is in the device queue and the next request is waiting to be ready, the stop moves the latter to a separate queue so completion handling during the stop cannot send it back to the device. Pending requests are canceled only after the device stop call returns. If the earlier request is still pending, the completed later request also waits to be returned. The device-specific stop implementation cannot be determined here.

## Why do canceled requests need sequence numbers?

The stop path briefly adds canceled requests to the device queue and assigns them sequence numbers before passing them to completion handling.

```mermaid
flowchart TB
  v1["Separated request"]
  v2["Cancellation flag"]
  v3["Queue insertion and <br/>sequence assignment"]
  v4["Cancellation check"]
  v5["Completion handling"]
  v6["Device queueing"]
  v1 -->|"Cancels"| v2
  v2 -->|"Passes on"| v3
  v3 -->|"Checks cancellation"| v4
  v4 -->|"Completes if canceled"| v5
  v4 -->|"Passes on if not canceled"| v6
```

The request in this example is already canceled, so it goes to completion handling without being sent to the device. For a request that is not canceled, the pipeline attempts to queue it to the device and cancels it if the call fails. Completion handling returns requests in order and asserts that no buffers remain incomplete, so treating responsibility for completing buffers and request completion as a single step cannot explain that condition. The pipeline must not access the request after the completion function returns.

## When does the next request normally reach the device?

Normally, the pipeline checks the device queue limit and whether the front request is ready, then removes and processes it. When processing returns, it immediately checks the next pending request.

```mermaid
flowchart TB
  v1["Pending request received"]
  v2["Request preparation"]
  v3["Cancellation on preparation <br/>failure"]
  v4["Ready signal"]
  v5["Pending queue check"]
  v6["Device queue limit check"]
  v7["Front request readiness <br/>check"]
  v8["Removal from pending queue"]
  v9["Request processing"]
  v10["Request completion handling"]
  v11["Loop exit"]
  v1 -->|"Starts preparation"| v2
  v2 -->|"Specifies cancellation on <br/>failure"| v3
  v2 -->|"May signal readiness"| v4
  v4 -->|"Retries processing"| v5
  v5 -->|"Stops if no requests are <br/>pending"| v11
  v5 -->|"Checks limit if requests <br/>are pending"| v6
  v6 -->|"Stops if equal to limit"| v11
  v6 -->|"Checks readiness if not <br/>equal to limit"| v7
  v7 -->|"Stops if not ready"| v11
  v7 -->|"Removes if ready"| v8
  v8 -->|"Processes request"| v9
  v9 -->|"Repeats when processing <br/>returns"| v5
  v9 -->|"May invoke completion <br/>handling"| v10
  v10 -->|"Retries processing"| v5
```

After placing a request in the pending queue, the pipeline starts preparation using a 300 ms value. The documentation states that the request is canceled if preparation fails. If the front request is not ready, processing does not advance even if a later request is ready. A ready request is removed from the queue first to account for reentrancy. Completion handling may reenter during request processing, and once processing returns, the loop checks the next request without waiting for completion. Requests moved aside during a stop follow the cancellation completion path directly instead of this checking path.

## What does Android mark as an error?

In the Android completion path, if the request itself fails, the request and all output buffers in its descriptor are marked as errors.

```mermaid
flowchart TB
  v1["Android completion callback"]
  v2["Request status check"]
  v3["Whole request error"]
  v4["Descriptor completion call"]
  v5["Successful request <br/>post-processing"]
  v6["Individual buffer error"]
  v7["Request received during <br/>flush"]
  v8["Validation and preparation"]
  v9["Flush state check"]
  v1 -->|"Checks status"| v2
  v2 -->|"Reports an error if not <br/>complete"| v3
  v3 -->|"Calls completion handling"| v4
  v2 -->|"Processes if complete"| v5
  v5 -->|"Marks on missing source or <br/>sync failure"| v6
  v7 -->|"Validates and prepares first"| v8
  v8 -->|"Checks state on success"| v9
  v9 -->|"Reports an error if flushing"| v3
```

If fence handling fails for a Direct buffer and a fence remains, the completion callback restores the original acquire fence and marks the buffer successful. If the request is not in the successful completion state, it then reports a request error and marks all buffers as errors. After successful completion, a missing source buffer or failed synchronization post-processing marks only the affected buffer as an error. If metadata generation fails, it reports a result error and continues with empty metadata. In a separate submission path, a request that passes validation and preparation immediately triggers full error handling if a flush is in progress. If the pipeline is stopped and restart fails, the path returns that error. This excerpt alone cannot establish the connection between pipeline stop and the Android callback or the actual buffer return timing. Check the device stop implementation, the completion connection, and the buffer return path.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-10"></a>

Design book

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

<a id="doc-11"></a>

Design book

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

<a id="doc-12"></a>

Design book

# Why don't I get a proxy for a module with a valid signature?

Review copy

## Can the caller use the requested module as soon as it is found?

Even if the requested module is found, the generated proxy must be valid before the caller can use it.

For example, requesting a specific name and versions 1 through 2 does not guarantee a proxy will be returned, even if the signature is valid. The request must first find a module, and the selected proxy must pass validation after it is created.

## When are the name and versions used?

The manager passes the name and minimum and maximum versions to the module lookup and immediately returns null if no module is found.

```mermaid
flowchart TB
  v1["Name and version request"]
  v2["Module lookup"]
  v3["Lookup failed"]
  v4["Return null"]
  v5["Module found"]
  v6["Signature check"]
  v1 -->|"Passes request"| v2
  v2 -->|"Branches if no result"| v3
  v3 -->|"Returns null"| v4
  v2 -->|"Branches if pointer exists"| v5
  v5 -->|"Checks signature"| v6
```

In this example, the name and both version values pass unchanged to the lookup. If no module is found, signature verification and proxy creation do not occur. The provided declarations alone do not establish whether the version range includes either endpoint or how a candidate is selected when multiple candidates exist.

## How do signature and proxy validity affect the result?

The manager creates a Threaded proxy if the signature is valid and an Isolated proxy otherwise. In either case, it returns the generated proxy only if it is valid.

```mermaid
flowchart TB
  v1["Found module"]
  v2["Signature check"]
  v3["Create Threaded"]
  v4["Create Isolated"]
  v5["Proxy validity check"]
  v6["Valid proxy"]
  v7["Transfer ownership to caller"]
  v8["Invalid proxy"]
  v9["Log error and return null"]
  v1 -->|"Checks signature"| v2
  v2 -->|"Creates if valid"| v3
  v2 -->|"Creates if invalid"| v4
  v3 -->|"Checks validity"| v5
  v4 -->|"Checks validity"| v5
  v5 -->|"Branches if valid"| v6
  v6 -->|"Returns proxy"| v7
  v5 -->|"Branches if invalid"| v8
  v8 -->|"Handles failure"| v9
```

In the same example, changing only the signature result to invalid selects Isolated instead, but the proxy must still be valid after creation to be returned. If the selected proxy is invalid, the manager logs an error and returns null without retrying with the other type, and the local unique_ptr is destroyed. Treating these two checks as one cannot explain a valid signature paired with an invalid generated proxy. IPAProxy has an accessor for reading the validity value, but whether a concrete proxy uses it and the conditions under which the value is set must be checked in the separate implementation. In practice, check the relevant module lookup and concrete proxy implementation to determine the version boundaries and validity conditions.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-13"></a>

Design book

# Why not look up controls by request sequence when statistics arrive?

Review copy

## Which sequence number corresponds to the statistics?

It is easy to expect the request sequence number to match, but the sequence number of the frame referenced by the statistics must be checked separately.

```mermaid
flowchart TB
  v1["Request sequence"]
  v2["Queue order"]
  v3["Statistics buffer sequence"]
  v4["Delayed control lookup"]
  v1 -->|"tracks"| v2
  v2 -->|"does not guarantee a match <br/>with"| v3
  v3 -->|"provides the lookup key for"| v4
```

For example, if the request and statistics buffer sequence numbers differ, the expectation that controls are looked up by request sequence number is incorrect. The request sequence number indicates the order in which requests were queued and is not guaranteed to match the image sequence number.

## What is passed when a statistics buffer arrives?

rkisp1 uses the metadata sequence number of a normal statistics buffer to look up delayed controls and passes them to the IPA.

```mermaid
flowchart TB
  v1["Statistics buffer arrival"]
  v2["Frame information check"]
  v3["Return if information <br/>missing"]
  v4["Cancellation check"]
  v5["Handle cancellation and <br/>attempt completion"]
  v6["Buffer sequence lookup"]
  v7["IPA statistics processing"]
  v1 -->|"checks"| v2
  v2 -->|"returns if absent"| v3
  v2 -->|"checks if present"| v4
  v4 -->|"handles if cancelled"| v5
  v4 -->|"looks up if not cancelled"| v6
  v6 -->|"passes the lookup result to"| v7
```

If frame information cannot be found, the function returns immediately. For a cancelled statistics buffer, it marks metadata processing complete and attempts to complete the request. On the normal path, it passes the frame information identifier and statistics buffer cookie along with the lookup result. On the raw image path, it separately looks up the image sequence number and passes 0 in place of the cookie.

## When do lookup and request completion occur?

Applying controls at frame start, looking them up after statistics arrive, and completing the request are separate responsibilities.

```mermaid
flowchart TB
  v1["ISP frame start"]
  v2["Delayed control apply call"]
  v3["Normal statistics buffer <br/>processing"]
  v4["Control lookup and IPA <br/>delivery"]
  v5["Request completion check"]
  v6["Return if conditions unmet"]
  v7["Request completion"]
  v1 -->|"calls on signal"| v2
  v2 -->|"does not establish whether <br/>values are written"| v4
  v3 -->|"looks up and passes controls"| v4
  v4 -->|"does not establish a path <br/>to completion"| v5
  v5 -->|"returns if conditions are <br/>unmet"| v6
  v5 -->|"completes if conditions are <br/>met"| v7
```

The frame start signal is connected to the apply function, but the provided code alone cannot confirm that application succeeds. Request completion checks for outstanding buffers and metadata and, for non-raw requests, also waits for the parameter buffer to be returned. Treating lookup and completion as one event would miss cases where the request must still wait. The caller must keep the buffer valid until the completion callback.

## Do fewer requests guarantee that controls are applied?

The provided scope does not establish whether the history contains 16 entries or how many requests can be retained while still guaranteeing application.

```mermaid
flowchart TB
  v1["Current RPi request"]
  v2["Delayed control list"]
  v3["Immediate control queue"]
  v4["delayContext check"]
  v5["Merge due controls"]
  v6["Retain controls not yet due"]
  v1 -->|"contains delayed controls"| v2
  v1 -->|"queues remaining controls"| v3
  v3 -->|"checks the front entry"| v4
  v4 -->|"merges if due"| v5
  v4 -->|"retains if not yet due"| v6
  v5 -->|"merges into the list"| v2
```

A separate RPi path splits delayed and immediate controls, then merges back only immediate controls that have reached delayContext. This does not prove the size of the rkisp1 history or guarantee that controls are applied. Next, inspect the DelayedControls declaration and implementation directly to determine the relationship between storage capacity, sequence number conversion, overwrite conditions, and request count limits.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.

<a id="doc-14"></a>

Design book

# Why is the request still incomplete after the buffers return?

Review copy

## What is the request waiting for?

Even after all buffers return, the request remains incomplete if the IPA completion state is not ready.

```mermaid
flowchart TB
  v1["Request buffers"]
  v2["Buffer completion"]
  v3["IPA completion state"]
  v4["Request completion"]
  v1 -->|"Waits for completion"| v2
  v2 -->|"Allows completion when no <br/>buffers are pending"| v4
  v3 -->|"Allows completion when ready"| v4
```

For example, the request might seem ready to finish as soon as its last buffer returns, but the normal completion path also checks the state that waits for metadata. Merging controls into the processing list does not replace either condition.

## When are immediate controls merged?

Immediate controls are merged into the processing list when the request sequence number of the item at the front of the queue is less than or equal to the delayed context.

```mermaid
flowchart TB
  v1["Front request controls"]
  v2["Control classification"]
  v3["Delayed control list"]
  v4["Immediate control queue"]
  v5["Front sequence check"]
  v6["Merge and removal"]
  v7["Retained in queue"]
  v1 -->|"Classifies controls"| v2
  v2 -->|"Adds delayed controls"| v3
  v2 -->|"Adds remaining controls"| v4
  v4 -->|"Checks the front item"| v5
  v5 -->|"Merges if the sequence <br/>number is at or below the <br/>delayed context"| v6
  v5 -->|"Stops if the sequence <br/>number is greater"| v7
  v6 -->|"Checks the next front item"| v5
```

If the request sequence number is 10 and the delayed context is 9, the item remains in the queue; if the delayed context is 10, it is eligible for merging. The merge overwrites existing values and leaves the original request list untouched. If the front item is not yet eligible, later items are not inspected, so this does not establish a sorting guarantee for the entire queue.

## How does IPA handle controls and metadata?

IPA applies the request controls it receives and reports metadata according to where statistics are processed.

```mermaid
flowchart TB
  v1["IPA prepare entry"]
  v2["Request control application"]
  v3["Statistics location check"]
  v4["Inline statistics processing"]
  v5["Inline metadata report"]
  v6["Prepare complete signal"]
  v7["Separate statistics entry"]
  v8["Statistics processing <br/>condition check"]
  v9["Statistics buffer check"]
  v10["Early return"]
  v11["Non-inline metadata report"]
  v12["Statistics complete signal"]
  v1 -->|"Applies controls"| v2
  v2 -->|"Checks the location"| v3
  v3 -->|"Calls processing if inline"| v4
  v4 -->|"Reports when the call <br/>returns"| v5
  v5 -->|"Emits the signal"| v6
  v3 -->|"Finishes preparation if <br/>non-inline"| v6
  v7 -->|"Checks the condition"| v8
  v8 -->|"Checks the buffer if <br/>processing is needed"| v9
  v9 -->|"Returns if no buffer is <br/>available"| v10
  v9 -->|"Processes and reports if a <br/>buffer is available"| v11
  v8 -->|"Reports if processing is <br/>unnecessary"| v11
  v11 -->|"Emits the signal"| v12
```

If current or delayed request controls are present, the condition for skipping algorithm processing is not met. Even if an internal call returns early because inline statistics processing cannot find a buffer, the prepare caller continues and reports metadata. The provided scope does not show a call passing the earlier processing list as an IPA argument or a connection that turns the report into a completion state.

## What checks remain after the last buffer?

The normal completion check first verifies that no buffers are pending, then checks the IPA completion state.

```mermaid
flowchart TB
  v1["Stream buffer arrival"]
  v2["Front request match check"]
  v3["Request buffer completion"]
  v4["Return to stream"]
  v5["Completion check entry"]
  v6["Pending buffer check"]
  v7["IPA state check"]
  v8["Request completion and Idle"]
  v9["Still waiting"]
  v10["Pipeline retry"]
  v1 -->|"Checks for a match"| v2
  v2 -->|"Completes the buffer if it <br/>matches"| v3
  v2 -->|"Returns the buffer if it <br/>does not match"| v4
  v5 -->|"Checks pending buffers first"| v6
  v6 -->|"Returns if buffers remain"| v9
  v6 -->|"Checks the state if no <br/>buffers remain"| v7
  v7 -->|"Returns if IPA is incomplete"| v9
  v7 -->|"Completes the request if <br/>IPA is complete"| v8
  v8 -->|"Retries during state <br/>handling"| v10
  v9 -->|"Retries during IPA <br/>completion state handling"| v10
```

If the buffer matches the one assigned to the corresponding stream of the front request, it is completed as a request buffer; otherwise, it is returned to the stream. Within a request, each buffer must be completed exactly once. During IPA completion state handling, the pipeline is retried even if the completion check returns because buffers are pending. The diagram does not claim that buffer arrival directly invokes the completion check.

## Does a timeout wait for the same conditions?

Timeout cleanup cancels and returns buffers attached to remaining requests without waiting for the normal completion conditions.

```mermaid
flowchart TB
  v1["Camera timeout"]
  v2["Device stop"]
  v3["Remaining request check"]
  v4["Buffer attachment check"]
  v5["Attached buffer <br/>cancellation and completion"]
  v6["Request completion and <br/>removal"]
  v1 -->|"Stops the device"| v2
  v2 -->|"Checks remaining requests"| v3
  v3 -->|"Checks buffers"| v4
  v4 -->|"Cancels attached buffers"| v5
  v5 -->|"Completes the request after <br/>buffer cleanup"| v6
  v4 -->|"Completes the request if no <br/>buffers are attached"| v6
  v6 -->|"Checks the next request"| v3
```

Buffers already detached from a request are not completed again. Next, inspect the call in the actual product path that passes processing controls to IPA and the callback that turns metadata reports into a completion state.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
