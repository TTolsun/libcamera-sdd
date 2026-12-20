# libcamera SDD · Whole document

7 pages

- **Analyzed source commit**: `9b18b4427c28a51ceb895f92847adc5f60cfbdfd`
- **Source site**: [https://ttolsun.github.io/libcamera-sdd/en/](https://ttolsun.github.io/libcamera-sdd/en/)

This file combines every page of the site into one copy. Code and documents changed after it was made are not included, so check the analyzed source commit. Automated checks such as citation checks are not human review approval. Each page ends with its generation and review record.

## Contents

1. Introduction

   1. [libcamera at a Glance](#doc-1)
2. For Vendor

   1. [Device search and acquisition branching](#doc-2)
3. For Developer

   1. [Stream candidate selection and per-pipeline stream limit](#doc-3)
   2. [Boundary between link activation and format negotiation](#doc-4)
   3. [Responsibility split between stream config, plane range, and completion state](#doc-5)
   4. [Request queue and completion order boundary](#doc-6)
   5. [Per-request buffer ownership and post-completion delivery boundary](#doc-7)

<a id="doc-1"></a>

Introduction

# libcamera at a Glance

Current edition · Human review pending

Suppose the same app uses a USB camera on a laptop and an image sensor connected to a board. What the app wants is a single preview video stream. But on the board, the sensor's output format must be set, and the link leading to the video processing unit must also be opened. If the app handles this entire process directly, the app changes every time the device changes.

libcamera is an open-source library that handles Linux camera devices through a common API. The app states the purpose of the video it wants, and a per-device pipeline handler turns that purpose into actual hardware configuration. Thanks to this, the app can open the camera and request configuration in the same sequence. Which resolution and output combinations are possible depends on the device.

### Product teams

Check device support and simultaneous output requirements.

[Review adoption criteria →](#d1-section-3)

### New developers

Follow a preview request through the code.

[Trace your first preview →](#d1-section-4)

## Overall Architecture

The Camera that the app sees does not necessarily match one-to-one with a single device on the board. Even when a sensor and an image signal processor (ISP) are separate, the app may see them as one camera. The entity that groups them together and registers them with the app is the PipelineHandler.

Arrows indicate the direction in which control is requested. They do not represent the path that video data travels or the order of function calls. The IPA on the right is the image processing algorithm module used depending on the pipeline.

```mermaid
flowchart TB
  A["Camera App"] --> C["Common API<br/>CameraManager · Camera"]
  G["GStreamer App"] --> S["libcamerasrc"]
  S --> C
  C --> P["PipelineHandler<br/>Per-Device Selection and Configuration"]
  P <-->|Statistics and Control Values| I["IPA<br/>Image Processing Algorithms"]
  P --> V["Media Controller · V4L2<br/>Link and Format Configuration"]
  V --> K["Linux Kernel Driver<br/>Sensor · ISP · Capture Device"]
```

**App and common API.** CameraManager provides the list of available cameras. After the app selects one, Camera becomes the point of contact for configuration and capture. The GStreamer app puts libcamerasrc into the pipeline to access this API.

**Per-device implementation.** PipelineHandler finds supported devices and registers cameras. In the configuration stage, it determines which outputs can be enabled together and applies settings to the device. In pipelines that use an IPA, the work of deciding control values such as exposure based on statistics is shared with the algorithm module.

**Kernel boundary.** The Media Controller is used to determine which devices are connected and to manage the links. Video formats and other parameters are set through the V4L2 interface. Even when a link is open, the formats expected by each side may mismatch. See [Format Propagation](#doc-4) for why the two conditions are checked separately.

## Core Operation Flow

When the app requests a preview, it first checks whether the desired output is possible. If the size or format changed during validation, the app decides whether to accept the adjusted values. Errors can also occur in the step that applies the configuration.

```mermaid
flowchart TB
  A["Camera acquired successfully"] --> B["Create default Viewfinder configuration"]
  B -->|Return configuration| C["Specify desired size, then validate"]
  C -->|Invalid| D["Review requirements again"]
  C -->|Adjusted| E["Check changed size and format"]
  E -->|Not acceptable| D
  E -->|Accept| F["Call configure"]
  C -->|Valid| F
  F -->|Success| G["Move to buffer preparation stage"]
  F -->|Failure| H["Check return value and device settings"]
```

## <a id="d1-section-3"></a>Customer Adoption Review

For example, if a product needs preview and recording at the same time, it is not enough that each feature is supported separately. The two outputs must be **requested together as one configuration**. Splitting the review into the three steps below makes clear which team checks what.

| Review Item | Result to Verify | Related Chapters |
| --- | --- | --- |
| Device support | Camera is registered on the target board and the app can open it | [Device Discovery](#doc-2) · Registration and Lifecycle |
| Simultaneous outputs | When two streams are requested, do the count, size, and pixel format match product requirements | [Stream Limits](#doc-3) · Sensor Configuration |
| App integration | When the output conditions change at runtime in GStreamer, does the desired video continue to be delivered | Renegotiation · [Links and Formats](#doc-4) |

Using the common API lets device-specific configuration code stay outside the app. When deciding on product adoption, also record the configuration returned by the board and the actual output together. The source analysis covered up to this point alone cannot guarantee frame rate, image quality, or support on a specific board.

## <a id="d1-section-4"></a>First Run for New Developers

Suppose the app requested a preview size of 1920 × 1080. The first values to check in the debugger are the size right after the request and the size after validation is complete.

1. Start CameraManager and check the camera list. If the list is empty, look in [Device Discovery and Acquisition](#doc-2) and Factory and Handler Lifecycle for the conditions under which a device is selected and registered. If the camera is disconnected and plugged back in, see External Cameras and Buffer Ownership.
2. Acquire the camera and create a default configuration with the Viewfinder role. Specify the desired size and call validate(). See [Stream Candidates and Limits](#doc-3) to learn how stream candidates are narrowed down.
3. If the result is Adjusted, re-read the changed values. For example, if the size was adjusted to 1280 × 720, the app must decide whether to accept that size. If Invalid, change the request combination. Compare against actual device settings in Sensor and Stream Configuration.
4. If the configuration is acceptable, check the return value of configure(). If it fails, trace links and formats separately in [Link and Format Negotiation](#doc-4). If GStreamer proposed new conditions during runtime, GStreamer Renegotiation is the starting point.

### Code Entry Points

The same word 'acquire' targets different things depending on who calls it. While searching for a device, the handler securing a MediaDevice and the app obtaining the usage right for an already registered Camera are different stages.

| Observed Symptom | First File and Function to Open | What to Check Next |
| --- | --- | --- |
| Camera is not in the list | src/libcamera/camera_manager.cpp · CameraManager::start | Start from Factory and Registration and trace back to [Device Discovery](#doc-2). |
| Listed but cannot be opened | src/libcamera/camera.cpp · Camera::acquire | Distinguish between the app's acquisition result and the failure in [Device Acquisition](#doc-2). |
| Output size changes | src/libcamera/camera.cpp · Camera::generateConfiguration, Camera::configure | Compare [Stream Candidates](#doc-3) and Sensor Configuration. |
| Resolution change rejected at runtime | src/gstreamer/gstlibcamerasrc.cpp · libcamerasrc | In GStreamer Renegotiation, distinguish the step that asks whether the change is allowed from the step that applies the change. |

## Scope of This Edition

This design document covers 23 chapters, from device discovery to the end of capture, based on source 9b18b4427c28. When using multiple outputs together, start with [Stream Candidates and Limits](#doc-3); when requests pile up, start with [Queues and Completion Order](#doc-6); when buffers are not returned, start with [Per-Request Ownership](#doc-7).

The basis for the reading guide is Documentation/libcamera_architecture.rst and Documentation/guides/application-developer.rst in source 9b18b4427c28.

This edition includes the introduction and 6 of 23 chapters in English. The remaining translations are under review.

<a id="doc-2"></a>

For Vendor

# Device search and acquisition branching

Current edition · Human review pending

## Search that skips devices in use

Even if two devices meet the same condition, the first device is not checked at all when it is in use. The result then depends on whether a usable candidate behind it passes the condition.

```mermaid
flowchart TB
  v1["Iterate device list"]
  v2["Check in-use status"]
  v3["Skip"]
  v4["Check conditions"]
  v5["Return first match"]
  v6["List exhausted nullptr"]
  v1 -->|"Check each device"| v2
  v2 -->|"Skip if in use"| v3
  v3 -->|"Move to next device"| v1
  v2 -->|"Send if not in use"| v4
  v4 -->|"Return on match"| v5
  v4 -->|"Go to next on mismatch"| v1
  v1 -->|"Return when reaching end"| v6
```

Search walks the device list in order, skips in-use devices without a match check, and returns the first matching device. It does not acquire the device at this point. So if a candidate follows the first in-use device, that candidate's match decides the result. If that candidate also fails, the search checks the next candidate or ends with nullptr. This inference is limited to the search code in the excerpt. The implementation that determines in-use status must be verified separately.

## Check order and empty entity conditions

Match checks run in this order: driver name, exact entity name, then regex. If there are no entity conditions, only the driver name is checked.

```mermaid
flowchart TB
  v1["Compare driver"]
  v2["Check exact name"]
  v3["Check regex"]
  v4["Device matches"]
  v5["Device does not match"]
  v1 -->|"Reject if names differ"| v5
  v1 -->|"Pass if same"| v2
  v2 -->|"Reject if no match with node"| v5
  v2 -->|"Pass if all conditions met"| v3
  v3 -->|"Reject if there is no valid <br/>match or the match is <br/>duplicated"| v5
  v3 -->|"Pass if all conditions met"| v4
```

For the exact-name condition, an entity whose device node is empty is skipped even if its name matches. The condition is satisfied when another entity with the same name has a node. Only when all name conditions are satisfied does the check move to the regex. If there are no entity conditions at all, both loops are empty, so a matching driver name alone is a match. However, search filters out devices in use before this step.

## Position of a match without a node in regex

If a regex match without a node comes first, it is skipped and a later valid match passes. But if an entity with a matching name appears after a valid match, it is a mismatch even if it has no node.

```mermaid
flowchart TB
  v1["Check entity name"]
  v2["Duplicate match, mismatch"]
  v3["Skip match without node"]
  v4["Record valid match"]
  v5["Confirm end of loop"]
  v6["Device matches"]
  v7["Device does not match"]
  v1 -->|"Reject when name matches <br/>and record exists"| v2
  v1 -->|"Skip when name matches, no <br/>record exists, and node is <br/>empty"| v3
  v1 -->|"Record when name matches, <br/>no record exists, and node <br/>exists"| v4
  v3 -->|"Move to next entity"| v1
  v4 -->|"Move to next entity"| v1
  v1 -->|"Pass after all entities are <br/>checked"| v5
  v5 -->|"Pass if a record exists"| v6
  v5 -->|"Reject if no record exists"| v7
```

For example, if entities partly matching the name come as no-node then with-node, the device matches. If the order is with-node then no-node, the duplicate check runs before the node check on the second entity, logs an error, and the device does not match. Having only a match without a node also makes the device a mismatch, and two valid matches also make it a mismatch. The exact-name condition has no such duplicate check, so the rules of the two conditions differ. This result is one reason search moves on to the next candidate.

## nullptr, acquisition failure, and release

Whether search returns nullptr or acquisition fails, the caller gets the same nullptr. A device acquired successfully is released not by the caller but when the handler is destroyed.

```mermaid
flowchart TB
  v1["Call search"]
  v2["No match nullptr"]
  v3["Attempt acquisition"]
  v4["Acquisition fails nullptr"]
  v5["Store then return"]
  v6["Release on handler <br/>destruction"]
  v1 -->|"Return if no match"| v2
  v1 -->|"Pass if matching device <br/>received"| v3
  v3 -->|"Return if false"| v4
  v3 -->|"Pass if true"| v5
  v5 -->|"Call release on destruction"| v6
```

On acquisition failure, the code returns nullptr right away without searching for another candidate. When the caller receives nullptr, the return value does not show whether there was no match or acquisition failed. Failure handling and cleanup are left to the caller's match implementation. A successfully acquired device goes into the handler's list, and the document states that the caller does not release it directly. A device that the caller acquires directly after calling only search is not in this list, so the caller must release it. Cleanup on a failure path where only some devices were acquired is not confirmed from the excerpt.

## Connecting the handler interface to search implementation

The handler knows the enumerator and condition classes only through pointers and references. The actual search connects through the search call inside acquireMediaDevice.

```mermaid
flowchart TB
  v1["Camera manager"]
  v2["Handler match"]
  v3["acquireMediaDevice"]
  v4["DeviceEnumerator::search"]
  v5["DeviceMatch::match"]
  v6["MediaDevice::acquire"]
  v1 -->|"Call passing enumerator"| v2
  v2 -->|"Can call with condition"| v3
  v3 -->|"Pass condition"| v4
  v4 -->|"Call for each available <br/>device"| v5
  v3 -->|"Call when matching device <br/>received"| v6
```

The header declares forward declarations of the two classes, a pure virtual match, and acquireMediaDevice, and the implementation file calls search. According to the document, when there are several instances of the same pipeline, match is called again for each instance to find remaining devices. However, the iteration code in the camera manager and the match implementations in derived handlers are not in the excerpt, so this call linkage remains a documentation description and must be verified in the actual code.

## Test coverage and the camera acquisition boundary

The test only checks the acquire and release state of MediaDevice. Search's in-use skipping and camera acquisition are outside this test.

```mermaid
flowchart TB
  v1["First acquire succeeds"]
  v2["Acquire fails before release"]
  v3["release"]
  v4["Acquire succeeds again"]
  v5["Final release"]
  v1 -->|"Then attempt"| v2
  v2 -->|"Call after failure"| v3
  v3 -->|"Then attempt"| v4
  v4 -->|"Call last"| v5
```

This sequence only shows that a device acquired once cannot be acquired again before release, and can be acquired again after release. Search results, regex rules, and release on handler destruction are not in the test setup. Camera::acquire locks the device held through PipelineHandler::acquire in a separate layer, and returns -EBUSY on failure. Next, open the busy, acquire, and lock implementations in MediaDevice and check whether these states are the same.

<a id="doc-3"></a>

For Developer

# Stream candidate selection and per-pipeline stream limit

Current edition · Human review pending

## Role candidate selection and trial order

If the role is omitted and there are no stream options, cam tries the Viewfinder candidate first. If it is accepted, Raw is not tried. If there is at least one option, the candidate list is fixed to one candidate, and the Raw fallback disappears.

```mermaid
flowchart TB
  v1["No stream options"]
  v2["Stream options present"]
  v3["Try Viewfinder candidate"]
  v4["Try Raw candidate"]
  v5["Accept candidate"]
  v6["Return after failure message"]
  v1 -->|"try first"| v3
  v3 -->|"non-null, count matches"| v5
  v3 -->|"acceptance not met"| v4
  v4 -->|"non-null, count matches"| v5
  v4 -->|"Raw also not met"| v6
  v2 -->|"whole list is one candidate"| v5
  v2 -->|"that candidate not met"| v6
```

With no options, the candidate list holds a one-entry Viewfinder list and a one-entry Raw list, in that order. Since each candidate has only one role, this path requests only a single stream.

A candidate is accepted immediately if its setting is not null and its item count equals the number of candidate roles. This condition does not include the validate result. If Viewfinder meets the condition, Raw is not tried. If you change the order, Raw is accepted first. However, changing the order only changes the role of the single stream and does not affect the format of multiple streams.

Multiple streams are possible only when stream options exist and the candidate list is fixed to one candidate. In that case, each item's role is read, and items without a role key are filled with Viewfinder. Even with several items, the whole list is one candidate. Specifying only the resolution does not add a Raw fallback. If that candidate does not meet the condition, it is not reduced to a single stream and retried.

An unknown role name becomes an error during option parsing, so it never reaches this filling path. If all candidates fail, the constructor prints the default stream configuration failure message and returns. I did not confirm how the caller handles a session without configuration.

This section covers only candidate acceptance. Pre-validation after acceptance and the effect of strict-formats are explained in sections 2 and 4. Customers or new engineers who need Raw should not expect Raw to be selected without options. They must specify role raw directly.

## Pre-validation and re-validation in the configure call

cam pre-validation accepts Adjusted only when strict-formats is absent. However, the configure call that applies the settings calls validate again internally. If the result is not Valid, it returns -EINVAL even for Adjusted.

```mermaid
flowchart TB
  v1["Pre-validation"]
  v2["Settings confirmed"]
  v3["Constructor returns"]
  v4["Re-validate in configure <br/>call"]
  v5["Return -EINVAL"]
  v6["Handler configure"]
  v7["Switch to Configured"]
  v1 -->|"Valid or adjustment allowed"| v2
  v1 -->|"Invalid or strict"| v3
  v2 -->|"configure call"| v4
  v4 -->|"if not Valid"| v5
  v4 -->|"if Valid"| v6
  v6 -->|"all Streams connected"| v7
```

Pre-validation decides in the cam session constructor whether to confirm the settings. Valid proceeds as is. Adjusted prints a message and returns if strict-formats is present; if it is absent, it prints only an adjustment message and proceeds. Invalid prints a message and returns, and on return the session's settings remain empty.

However, if the handler's generateConfiguration already adjusted the settings with validate at the end, cam pre-validation can report Valid. In that case, strict-formats may not necessarily detect that adjustment.

A separate configure call applies the settings to the camera. This call opens only in the Acquired or Configured state, and if the access check fails, it returns that error as is. If the check passes, it clears all Stream connections, calls validate again, and returns -EINVAL if the result is not Valid. This re-validation has no strict branch, so Adjusted also yields the same error.

Because validate fixes settings in place, I infer that settings already fixed by pre-validation usually become Valid at re-validation, but I did not confirm this for every handler. If re-validation passes, handler configure is called and failure values are passed through as is. The switch to Configured occurs only after all checks. If you consider adopting this, run a request that yields Adjusted with strict-formats present and absent to compare.

## rkisp1 path limit and Raw mixing

In rkisp1, if the item count exceeds the path count, validate truncates the items and marks the result Adjusted. After that, the handling of the remaining items depends on whether the first stream is Raw.

```mermaid
flowchart TB
  v1["Item count exceeds path <br/>count"]
  v2["Truncate to path count, <br/>Adjusted"]
  v3["Determine first stream type"]
  v4["Keep only one Raw, Adjusted"]
  v5["Delete Raw items, Adjusted"]
  v6["Try path"]
  v1 -->|"truncate if exceeded"| v2
  v1 -->|"within limit"| v3
  v2 -->|"after truncation"| v3
  v3 -->|"first Raw, two or more"| v4
  v3 -->|"first not Raw, Raw present"| v5
  v3 -->|"proceed without state change"| v6
  v4 -->|"try path with remaining <br/>items"| v6
  v5 -->|"try path with remaining <br/>items"| v6
```

The path limit is 2 if a self path exists, otherwise 1. If the application adds items and exceeds the limit, validate truncates to the path count and marks the result Adjusted. Truncation happens first, so if YUV, YUV, Raw is requested with path count 2, Raw disappears through truncation.

After truncation, the type of the first stream is the fork. If the first stream is Raw and there are two or more items, only one is kept and the state becomes Adjusted. If there is only one item, this step does not change the state. Color space validation may have already set the state to Adjusted before this step, so keeping the state means leaving that value as is.

If the first stream is not Raw, Raw items are removed. The state becomes Adjusted only when items are actually removed; otherwise the state stays the same. Therefore, Raw followed by YUV and YUV followed by Raw give different results.

Customers or new engineers who want to use Raw together must first decide whether Raw goes before or after the other items in the request. The path that returns nullptr when the role list exceeds the limit, bufferCount handling, and path evaluation order are outside this section's scope. The rest of the adjustment attempt and the final Invalid condition could not be confirmed because the excerpt was cut off.

## imx8-isi pipe distribution and output combination

In imx8-isi, the allowed output combinations are determined by validate, which checks the first stream's actual pixel format and the width limit for multiple streams. They are not determined by the number of pipes and cameras. The generation step does not check that result.

```mermaid
flowchart TB
  v1["Width limit and first <br/>format check"]
  v2["All streams to first RAW <br/>format and size"]
  v3["RAW or unsupported to YUYV"]
  v4["Select sensor format and <br/>size"]
  v5["Invalid"]
  v6["First stream RAW path"]
  v7["First stream non-RAW path"]
  v1 -->|"first format is RAW"| v6
  v1 -->|"first format not RAW"| v7
  v6 -->|"RAW code present"| v2
  v7 -->|"YUV code present"| v3
  v2 -->|"validation continues after <br/>adjustment"| v4
  v3 -->|"validation continues after <br/>adjustment"| v4
  v6 -->|"RAW code absent"| v5
  v7 -->|"YUV code absent"| v5
  v4 -->|"no matching sensor size"| v5
```

match returns false if there is no sensor, the pipe is not found, or there are more cameras than pipes. If it passes, it passes the quotient of pipe count divided by sensor count to the ISICameraData constructor. The constructor sets the stream count to the smaller of that quotient and the constant 3. With 8 pipes and 2 cameras, 3 pipes are used per camera and two pipes go unused. With 5 pipes and 2 cameras, 2 pipes are used per camera and one pipe goes unused.

If a role list requests 3 items, the count check rejects it with nullptr for 5 pipes and 2 cameras, and passes it for 8 pipes and 2 cameras. If you add items directly so that the limit is exceeded, validate truncates them by size and marks the result Adjusted.

If you assign 3 streams each to two cameras, the first camera uses pipes 0 to 2 and the second uses pipes 3 to 5. match sets the start position xbarSourceOffset\_ by multiplying the number of cameras already registered by the streams per camera. The input pad connected to the sensor is xbarSinkIndex. The output pad is found by adding the start position and the stream index to xbarFirstSource.

When a request is submitted, queueRequestDevice finds the pipe with pipeFromStream and hands the buffer to the capture node. On completion, there is no need to search pipes in the reverse direction. The handler that receives the bufferReady signal from the capture node finds the request from the buffer, and when the last buffer finishes, it reports request completion.

On the first device acquisition, when the use count is 0, the shares for all cameras are applied at once. The configure call sets the same format on all pipe input pads of this camera, but sets output only on the streams present in the settings.

The combination is determined by the actual format of the first stream, not by the role name. If the first format is RAW, only the first stream is limited to the maximum resolution, and then all streams are matched to that format and size. If it is not RAW, each stream whose format is RAW or is missing from the conversion table is changed to YUYV, and its size is limited. If the first stream is not RAW and the sensor outputs only Bayer, there is no YUV code, so the result is Invalid. Therefore, the second stream of a Viewfinder followed by Raw becomes YUYV only when the first stream was built with a YUV setting. If the sensor outputs only Bayer and the first stream becomes Raw, the second stream also follows that Raw format and size.

Finishing format adjustment does not end validation. After the sensor media bus code is chosen from the first stream's format, the first sensor size that is at least the largest stream size and within the width limit is selected. If no matching size exists, the result is Invalid. The line with this failure condition is cut off in the excerpt, so I relied only on the message and the return. With two or more streams, the sensor resolution width lowered to 2048 or less becomes the maximum resolution used for size limits and sensor size selection. With one stream, this limit does not apply.

The generation step calls validate but does not check the result, so an Invalid setting may be returned. In that case, an adjustment already applied may not be reported again as Adjusted in cam pre-validation, so strict-formats may not necessarily detect it. The actual formats supported by the sensor and conversion table, and whether the stream width actually drops, could not be confirmed because the body is absent. The compatibility test uses at most 2 roles, so it does not guarantee a 3-request case or the width 2048 boundary. Before adoption, request the needed combinations on the target board, including the actual format of the first stream and the width 2048 boundary.

## Distinguishing request count and buffer policy

When the queue count reaches the limit, cam skips only additional queuing, and requests already in the queue continue to complete. captureDone is emitted once, only for the request where the completion count first reaches the limit.

```mermaid
flowchart TB
  v1["Request completion callback"]
  v2["Ignore cancelled request"]
  v3["processRequest"]
  v4["Emit captureDone"]
  v5["Call queueRequest"]
  v6["Skip extra queuing"]
  v7["End arrivals after limit"]
  v1 -->|"cancelled state"| v2
  v1 -->|"other states"| v3
  v3 -->|"completion count reaches <br/>limit"| v4
  v3 -->|"below limit, no sink held"| v5
  v3 -->|"already at or above limit"| v7
  v5 -->|"queue count at or above <br/>limit"| v6
```

If the queue count is at or above the limit, queueRequest queues nothing and returns 0, but it does not end the capture. Therefore, if the limit is less than nbuffers, some requests are not queued, and this is not treated as an error. If the count is below the limit, it is incremented before the handler call result is checked.

Completion is delivered through a callback, not through the return value of the queue call. Cancelled requests and requests that return after the limit is reached are not requeued, and the return value of the requeue is not checked. captureDone is emitted only for the request where the completion count first reaches the limit, and requests that arrive afterward return silently at the start of processRequest. If a sink holds a request, cam does not requeue it; sinkRelease requeues it when the sink returns it.

cam uses the minimum allocated count across streams as nbuffers, creates that many requests, and puts the buffer at the same index from each stream into each request. When request creation returns nullptr because of a state check failure, cam reports only ENOMEM. The buffer count of 4 in rkisp1 and the queue limit of 4 are different configuration values. How the base class applies the limit, and whether the allocated count follows bufferCount, could not be confirmed because the body is absent.

imx8-isi stops at the first queue failure, and no code is visible that returns buffers already queued. lc-compliance uses at most 2 roles per camera, and the reconfiguration test compares only fd counts, so simultaneous completion of two cameras is not guaranteed for either. On the target board, start two sessions at the same time and directly confirm that each session completes as many requests as its request count.

<a id="doc-4"></a>

For Developer

# Boundary between link activation and format negotiation

Current edition · Human review pending

## Separating path selection from format negotiation

Even when all links are connected, the path chosen, the step that fails, and the configuration left behind differ depending on the routing configuration of the intermediate device and the formats at each end of the links.

```mermaid
flowchart TB
  v1["Camera matching time"]
  v2["Path search"]
  v3["Configuration time"]
  v4["Link activation"]
  v5["Format propagation"]
  v1 -->|"calls"| v2
  v2 -->|"passes recorded path"| v4
  v3 -->|"calls"| v4
  v3 -->|"calls"| v5
```

Looking at imx8-isi, path search runs once at camera matching time, only recording the path and leaving links untouched. Link activation and format propagation then run in sequence at configuration time. Path search does not check whether links are enabled; it only consults the device's active routes. Link activation skips links that are already enabled and stops at the first failure. Format propagation only compares the code and size. Had these three responsibilities been combined, selecting candidate paths could change device state, and it would be hard to report a failure to enable a link separately from a format mismatch. This explanation is limited to the path imx8-isi calls; whether the simple handler has the same structure cannot be determined from the visible scope.

## Active routes and candidate paths

If a sink pad has at least one active route, only links from that source pad become candidates; if none exist, all source pads are candidates.

```mermaid
flowchart TB
  v1["Sensor starting point"]
  v2["Intermediate device sink pad"]
  v3["Only active route source pad"]
  v4["All source pads"]
  v5["Next device candidate"]
  v6["Parent recorded first"]
  v7["ENOLINK error"]
  v1 -->|"no sink pad so all are <br/>candidates"| v4
  v2 -->|"active route restricts"| v3
  v2 -->|"no active route or lookup <br/>fails so expand"| v4
  v3 -->|"add link end device"| v5
  v4 -->|"add link end device"| v5
  v5 -->|"keep first discovery"| v6
  v5 -->|"return when no target"| v7
```

Consider a device like a formatter with two source pads. If there is an active route from the sink pad to one source pad, links on the other source pad drop out of the candidates. If there is no active route, both source pads are candidates, and for paths with the same device count, the parent record stays with whichever was discovered first by pad and link order. There are some exceptions. If a route is inactive, it does not block candidates and instead expands to all source pads; the same happens if opening the device or querying the route fails. If the source pad the route points to does not exist, all collected candidates are discarded and it expands to all source pads. Routes are filtered only by sink pad number, not stream number. If all candidates are exhausted and no target is found, it returns ENOLINK without recording a path, and imx8-isi's match skips that sensor.

## Callers and failure handling for link activation

At configuration time, the pipeline handler calls initLinks to enable links; already enabled links are skipped, and if a disabled link fails, it stops right there.

```mermaid
flowchart TB
  v1["Camera matching time"]
  v2["Path search"]
  v3["Configuration time"]
  v4["Link iteration"]
  v5["Check active flag"]
  v6["Skip"]
  v7["Activation request"]
  v8["Update flag"]
  v9["Return error immediately"]
  v10["Configuration aborted"]
  v1 -->|"calls"| v2
  v3 -->|"calls"| v4
  v4 -->|"check each link"| v5
  v5 -->|"skip if already enabled"| v6
  v5 -->|"request if disabled"| v7
  v7 -->|"record on success"| v8
  v7 -->|"stop on failure"| v9
  v9 -->|"configuration function <br/>passes"| v10
  v8 -->|"continues to next link"| v5
  v6 -->|"continues to next link"| v5
```

A link cached as already enabled does not call setEnabled, so it cannot fail. For a disabled link, the flag is updated only after setEnabled succeeds in the kernel request; if it fails, the flag stays unchanged, and initLinks returns that value immediately when it is negative. Links enabled before it are not reverted, links after it are not attempted, and imx8-isi returns the error without reaching sensor format configuration. Since the cache is the decision basis, skipping may be wrong if it diverges from the kernel's actual state. setEnabled treats any nonzero value as an error while initLinks treats only negative values as errors; I did not verify what happens when a positive value is returned.

## Format propagation and color space comparison

Each link compares only code and size, so links differing only in color space pass without error, while a difference in code or size returns -EINVAL.

```mermaid
flowchart TB
  v1["First sensor link"]
  v2["Read source pad format"]
  v3["Set sink pad format"]
  v4["Return ioctl error"]
  v5["Reflect driver-applied <br/>values"]
  v6["Compare code and size"]
  v7["Return EINVAL"]
  v8["Only color space differs"]
  v9["Next link"]
  v1 -->|"request caller format as-is"| v3
  v2 -->|"request format read"| v3
  v3 -->|"return if ioctl fails"| v4
  v3 -->|"overwrite on success"| v5
  v5 -->|"compare result"| v6
  v6 -->|"return if different"| v7
  v8 -->|"passes, not a compared item"| v6
  v6 -->|"continue if same"| v9
  v9 -->|"re-read if not sensor"| v2
```

The first link, whose source is the sensor, requests the caller's format for the sink, and subsequent links read the active format of the source pad and request it. Even when the driver adjusts the size, setFormat succeeds and returns the adjusted value, so in tests large and zero size settings also succeed. Rejection is handled by the caller's code and size comparison. Color space is not part of this comparison, so if code and size match, it returns 0 even if color spaces differ, and the sink does not set the CSC flag. The returned color space is overwritten when the next link reads the source pad format, and the value from the last link remains with the caller, which imx8-isi writes back into the ISI sink pad configuration. Whether a call passing only a pad number is forwarded with stream 0 and the active format cannot be verified because that overload's body is not available. If the driver does not support color space, there is no value to compare.

## State left after an error

The visible code has no rollback, so links and formats applied up to the failure point remain as they are.

```mermaid
flowchart TB
  v1["Link activation failure"]
  v2["Previously enabled link"]
  v3["Format propagation failure"]
  v4["Already applied format"]
  v5["Configuration function <br/>early return"]
  v6["Previous enabledStreams list"]
  v1 -->|"left enabled"| v2
  v1 -->|"passes error"| v5
  v3 -->|"leaves applied values"| v4
  v3 -->|"passes error"| v5
  v5 -->|"not updated so it persists"| v6
```

In format propagation, a stage that fails the code or size comparison already has its sink configuration applied, and earlier stages' settings also remain. imx8-isi clears enabledStreams after format propagation, so if link activation or format propagation fails, the stream list from the previous configuration remains. If the failure happens midway through the stream loop, the list is only partially filled. One can infer that retrying the same configuration would skip already enabled links and resume from the remaining ones, but I did not verify whether callers outside these files recover from this or whether the kernel keeps the active format.

## Scope covered by tests

The provided tests check only link flags and size correction on vimc; path selection and color space comparison are not covered.

The link test observes on vimc whether the flag changes after setEnabled and whether deactivating an immutable link fails, and it is skipped if vimc is absent. The format test checks whether an unrealistic size on Scaler pad 0 is corrected and succeeds. Neither test calls init, initLinks, or configure of MediaPipeline, so candidate changes from active routes, state after a failed enable, and results for links differing only in color space are conclusions from code reading only. The simple handler's link and format configuration has no body, so the same conclusions were not applied. Two things to check directly: change only one route to inactive and compare how the path log differs. After inducing a failure, read the link and format state directly from the device to confirm.

<a id="doc-5"></a>

For Developer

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

<a id="doc-6"></a>

For Developer

# Request queue and completion order boundary

Current edition · Human review pending

## Front request and device queue limit

If the front request is not prepared, later requests stay in the queue even if they finish preparing first. No path through doQueueRequests is confirmed where a request skips ahead to the device.

```mermaid
flowchart TB
  v1["Pending request loop"]
  v2["Device queue at limit"]
  v3["Front request not prepared"]
  v4["break: later requests wait <br/>too"]
  v5["pop then doQueueRequest"]
  v1 -->|"check queue size first"| v2
  v2 -->|"equals limit"| v4
  v2 -->|"has room"| v3
  v3 -->|"prepared#95; false"| v4
  v3 -->|"front is prepared"| v5
```

Each pass of the doQueueRequests loop first checks the device queue limit, then checks only prepared\_ of the front request. If either check trips, it breaks, so request B stays in the queue even after it is prepared, until front request A is prepared. Only when A is prepared does it pop A and pass it to doQueueRequest.

The limit check includes requests that have finished but not yet been notified, as long as they remain in queuedRequests\_. So even if A is prepared, B does not leave while the device queue is full. The value of maxQueuedRequestsDevice\_ for the handler in use is not in this material, so you need to check it directly.

300ms is the preparation time limit passed to prepare, and the timer starts only when there is a fence. So this value has nothing to do with when request completion is notified to the app. Meanwhile, PipelineHandler::stop cancels waiting requests without checking prepared\_ and passes them to doQueueRequest. These requests end as cancellation completions, so they do not skip ahead to the device; details are in section 4.

## Ready signal and reprocessing

The queue condition on the doQueueRequests path is not checked just once. It is rechecked from the start each time a prepared-complete signal fires or a request completes.

```mermaid
flowchart TB
  v1["prepare call"]
  v2["No fence"]
  v3["Waiting on fence"]
  v4["Timeout cancel"]
  v5["prepared signal"]
  v6["Recheck doQueueRequests"]
  v1 -->|"no fence"| v2
  v1 -->|"fence present"| v3
  v2 -->|"send without timer"| v5
  v3 -->|"last notifier cleared"| v5
  v3 -->|"timeout"| v4
  v4 -->|"send after cancel"| v5
  v5 -->|"signal connected"| v6
```

The prepared-complete signal goes out in three cases. With no fence, prepare sends immediately without a timer. With a fence, it clears the timer and sends when the last notifier is cleared. On timeout, it cancels the whole request with cancel and then sends.

300ms is not the deadline for notifying the app of request completion; it is the fence wait limit. After prepare registers all fence notifiers, the timer starts when notifiers remain to wait and the limit is not zero. Even while waiting for an earlier request, this request's fence wait can end. This limit determines when cancellation happens, not when notification happens.

If the timeout cancels a request, bufferCompleted goes out immediately only for the buffers still waiting. But the request status stays Pending until completeRequest is called, so the app's request completion notification is delayed separately. See sections 3 and 4 for when notifications for cancelled requests are sent.

The prepared-complete signal connects to doQueueRequests, which reruns the limit check and the front-request ready check in the same order. If the front request is still not prepared, the later request, which became prepared through cancellation, also stays in the queue. This conclusion applies only to the doQueueRequests path. PipelineHandler::stop is the exception: it cancels waiting requests without checking prepared\_ and passes them to doQueueRequest. Section 4 covers this.

## Separation of buffer completion signal and request completion notice

After both requests enter the device queue, if later request B finishes first, the buffer completion signal goes out right away. But the request completion notice is held until earlier request A finishes, and B keeps counting against the limit.

```mermaid
flowchart TB
  v1["B completeBuffer call"]
  v2["bufferCompleted sent <br/>immediately"]
  v3["B completeRequest call"]
  v4["Front A is Pending"]
  v5["B stays in queue, holds <br/>limit"]
  v6["A done, notify A and B"]
  v1 -->|"buffer signal first"| v2
  v1 -->|"handler completes directly"| v3
  v3 -->|"notify loop starts"| v4
  v4 -->|"stop if Pending"| v5
  v5 -->|"when A completes"| v6
```

Unlike the fence delay in the previous section, this case happens after A and B have already entered the device queue. When the handler calls completeBuffer, the bufferCompleted signal goes out first, and then the buffer is removed from the waiting buffer set. Even if completeBuffer returns true, the request does not end automatically, so the handler must call completeRequest directly for the status to be set to RequestComplete or RequestCancelled.

What holds B's notice is the notify loop in completeRequest. This loop notifies only non-Pending requests, starting from the front of queuedRequests\_, and stops when front request A is Pending. So B stays in the list with its status changed. Since this list size is used for the limit check, B takes a slot while it remains.

When A finishes, A and B are notified in succession, and then doQueueRequests is called. Cancellation and normal completion go out on the same signal, so a subscriber must check the request's status to tell them apart.

Whether the buffer signal of the later request actually reaches the app before the earlier request's notice depends on when the handler calls completeBuffer. This cannot be confirmed from the source. Look in the handler in use for where completeBuffer and completeRequest are each called.

## Same completion path for cancellation and device queue failure

Requests already cancelled and requests whose device queue function failed both gather at the same completeRequest. Their notice waits behind any earlier request that is still Pending.

```mermaid
flowchart TB
  v1["doQueueRequests path"]
  v2["stop path"]
  v3["doQueueRequest enqueue"]
  v4["device queue function fails"]
  v5["completeRequest"]
  v6["hold if front Pending"]
  v1 -->|"front prepared, has room"| v3
  v2 -->|"call directly, no check"| v3
  v3 -->|"cancel flag skips function"| v5
  v3 -->|"no flag, nonzero return"| v4
  v4 -->|"call cancelRequest"| v5
  v5 -->|"notify loop proceeds"| v6
```

On the doQueueRequests path, a cancelled request must first be prepared at the front of the waiting queue and have room in the device queue before it can enter the delivery stage. By contrast, PipelineHandler::stop takes the waiting requests moved out by swap, cancels them after stopDevice, and then calls doQueueRequest directly without checking prepared\_ or maxQueuedRequestsDevice\_.

Regardless of the path, a request enters queuedRequests\_, receives a sequence number, and then checks the cancel flag. So an already cancelled request also consumes a number and ends with completeRequest without calling the device queue function. If there is no flag but the device queue function returns a nonzero value, cancelRequest cancels it and then completes it. At that point, a buffer completion signal goes out first for each waiting buffer.

A device queue failure is not passed back to the caller as a return value. It is observed as the buffer cancel signal and the RequestCancelled status. Because the notice after completion follows the same rules as a normal request, if an earlier request is Pending, the failed request also stays in the queue with its status changed and takes up a limit slot.

A buffer in an error state other than FrameCancelled does not turn the request into a cancellation, so it can end as RequestComplete. For requests notified during stop, check whether status is RequestCancelled.

## State and validity boundary for applying a configuration

Configuration goes to the handler only when the state is allowed and validate returns Valid. Adjusted and Invalid are both rejected with the same error.

```mermaid
flowchart TB
  v1["State check"]
  v2["return negative error"]
  v3["clear Stream then validate"]
  v4["reject with -EINVAL"]
  v5["handler configure"]
  v6["return handler error"]
  v7["rebuild active stream list"]
  v1 -->|"state not allowed"| v2
  v1 -->|"state allowed"| v3
  v3 -->|"not Valid"| v4
  v3 -->|"Valid"| v5
  v5 -->|"handler error"| v6
  v5 -->|"handler success"| v7
```

Camera judges only the state and validity itself and leaves actual stream configuration to the handler. If the state is not Acquired or Configured, it returns the negative error as is; the docs and state tests show this as -EACCES. If allowed, it first clears Stream to nullptr for every StreamConfiguration and then calls validate. If the result is not Valid, it rejects with the same -EINVAL whether the result is Adjusted or Invalid.

The change that clears Stream stays on the configuration object, so it remains in effect even after rejection. By contrast, emptying activeStreams\_ runs after handler success. So when the request is rejected or the handler returns an error, the previous active streams are kept. A handler error is returned as received.

After the handler succeeds, the active stream list is refilled and the Stream connection is checked. Whether the code runs after a Fatal log when the connection is empty is not confirmed, so the return value is not asserted. Other side effects that validate leaves on the configuration object, and the internals of the rkisp1 handler, are also not confirmed by the material.

Check whether configure in the handler in use connects a Stream to every StreamConfiguration.

## Check order for request creation and submission

A request can be created in Configured or Running, but submission is possible only in Running. Submission checks proceed in order: state, ownership, then request contents.

```mermaid
flowchart TB
  v1["Running check"]
  v2["Ownership check"]
  v3["Request content check"]
  v4["Handler queue after patch"]
  v5["Reject return"]
  v1 -->|"if Running"| v2
  v1 -->|"else state error"| v5
  v2 -->|"same camera"| v3
  v2 -->|"different gives -EXDEV"| v5
  v3 -->|"all pass"| v4
  v3 -->|"content problem -EINVAL"| v5
```

createRequest returns nullptr if the state is not Configured or Running, and registers the created request with the handler. For submission, if the state is not Running it fails at the first check with a state error. The state test shows that submitting a Request created directly in the Configured state gets -EACCES. Because it does not reach the ownership check, whether a request from another camera is involved does not show at this stage.

In Running, a request made by another camera is rejected with -EXDEV. Then requests that are not Pending, requests that do not use the camera's control info, requests with no buffer, and requests holding a buffer that is not an active stream are all rejected with -EINVAL.

If all checks pass, patchControlList fills in the controls. A control is added only when AnalogueGainMode or ExposureTimeMode is present in the camera controlInfo and the request does not yet have it. Then PipelineHandler::queueRequest is called with the Queued type. The subsequent code is cut off in the excerpt, so the return value is not confirmed.

addBuffer returns -EINVAL if stream is null, and -EEXIST if the buffer still has a fence or the same stream is duplicated. The body of reuse is not in the material. When submission is rejected, check the return code to see which check triggered it.

## cam request creation, submission limits, and discarding cancelled requests

cam returns a creation step failure immediately, checks the capture limit just before submission, merges control values only when a script exists, and discards cancelled requests without output.

```mermaid
flowchart TB
  v1["queueRequest wrapper"]
  v2["return 0 at limit"]
  v3["merge script controls"]
  v4["count up then submit"]
  v5["requestComplete"]
  v6["discard cancelled request"]
  v7["processRequest schedule"]
  v1 -->|"capture limit reached"| v2
  v1 -->|"script present"| v3
  v1 -->|"no script"| v4
  v3 -->|"after merge"| v4
  v4 -->|"completion signal"| v5
  v5 -->|"RequestCancelled"| v6
  v5 -->|"other states"| v7
```

cam allocates buffers for each stream, reduces nbuffers to the minimum of the allocated counts, and puts the i-th buffer of every stream into the i-th request. Allocation failure and request creation failure return -ENOMEM. Buffer add failure returns the error as received. If it returns mid-loop, requests already created remain in requests\_.

The submit wrapper returns 0 without error when the capture limit is reached. So if the capture limit is smaller than the number of submissions in the start loop, the remaining requests are silently not submitted. This is not an error. Check in the options in use which is smaller, the capture limit or the buffer count.

Below the limit, control values for that frame are merged with OverwriteExisting only when a script exists. Without one, the counter is incremented and the request is submitted immediately with no merge. The counter increments regardless of submission success. If submission fails in the start loop, it stops the camera and sink and returns the error.

Cancelled requests are discarded with no output, no count, and no resubmission. The rest print an info line in processRequest, and if the metadata option is on, print control names and values line by line. When the sink holds a request, requeue is false, so processRequest does not resubmit. sinkRelease later calls queueRequest after reuse.

When the limit is reached, it emits captureDone and does not resubmit. Any request arriving after that returns without output. The resubmission path does not check the return value. The capture test looks at the same flow with a single vimc stream and does not check completion order or device queue failure.

<a id="doc-7"></a>

For Developer

# Per-request buffer ownership and post-completion delivery boundary

Current edition · Human review pending

## Separating registration rejection from completion handling

addBuffer returns a negative value without changing the request if any of its three checks fails, but the Android and GStreamer callers do not read the return value and proceed to the next step, so the outcome for a rejected buffer diverges at completion handling.

```mermaid
flowchart TB
  v1["addBuffer call"]
  v2["Rejected, returns negative"]
  v3["Caller ignores return value"]
  v4["Direct, succeeds without <br/>map lookup"]
  v5["Internal and Mapped, source <br/>not found gives Error"]
  v1 -->|"any of three checks fails"| v2
  v2 -->|"does not read return value"| v3
  v3 -->|"Direct stream"| v4
  v3 -->|"post-processing stream"| v5
```

Before changing the map and the pending list, addBuffer checks three things in order. If the stream is null, it returns -EINVAL. If the buffer still has a previous fence attached, it returns -EEXIST. If the same stream already holds a buffer, it returns -EEXIST again. The two -EEXIST cases cannot be told apart by the return value alone, so you must check the state before the call to find the cause.

Each caller handles duplicate registration differently. Mapped avoids duplicates up front using requestedStreams, but Direct and Internal have no duplicate check before registration, so if the same stream comes in twice, the second call is rejected as is. Since all three callers ignore the return value, the rejection is recorded nowhere and processing continues to the next step.

A rejected Direct buffer never enters the request map, yet the completion callback marks it Success without a map lookup and changes it to Error only when the whole request is not RequestComplete. So an unfilled buffer can go out as OK. If the customer consumes this result as a normal frame, a blank screen is shown as is.

Internal and Mapped buffers become Error if post-processing cannot find the source buffer. However, if a buffer was registered earlier on the same stream, that buffer may be found as the source and no Error occurs. Therefore, do not conclude that no rejection happened just because no Error appeared.

First, confirm that the three callers really do not read the return value. Then log the addBuffer return value and check whether negative values actually occur.

## Request descriptor lifetime and queuing order

Android creates a descriptor per request, binding the libcamera request and the Direct frame buffer together. If it fails before queuing, it returns without a result. A descriptor that has been queued is removed only after the result callback returns.

```mermaid
flowchart TB
  v1["After descriptor creation"]
  v2["Return, no result"]
  v3["Flushing descriptor"]
  v4["Enqueue and queueRequest"]
  v5["Send results from queue <br/>front"]
  v1 -->|"buffer creation fails"| v2
  v1 -->|"control conversion fails"| v2
  v1 -->|"camera start fails"| v2
  v1 -->|"state is Flushing"| v3
  v1 -->|"any other state"| v4
  v3 -->|"after earlier descriptor <br/>completes"| v5
  v4 -->|"after completion callback"| v5
```

The processing function ends with -EINVAL if validation fails. If validation passes, it creates the descriptor and fills a StreamBuffer for each stream. If creating the Direct frame buffer fails and frameBuffer is null, it returns -ENOMEM. If control conversion fails, it returns that value. If the camera start fails, it also returns that value.

All three failures occur before the descriptor is queued, so the local descriptor disappears along with the function, and no capture result is sent at all. If the Direct frame buffer cannot be created, the local variable acquireFence closes the fence. If control conversion or camera start fails, the fence that was successfully registered has already been handed over to the buffer. To tell these two cases apart, check who owned the fence just before the failure.

If the state is Flushing, the descriptor is queued, goes through abort and complete, returns 0, and is not sent to libcamera. This path does send results, but sendCaptureResults stops when the front descriptor is pending, so results are delayed if an earlier incomplete descriptor exists.

In any other state, the descriptor is queued, queueRequest is called, and 0 is returned without reading its return value. This call does not wait for capture completion, so a 0 return does not mean the capture succeeded.

Result sending takes descriptors from the front of the queue and calls the process_capture_result callback. After the callback returns, the local variable goes out of scope, releasing the descriptor and the Direct frame buffer together. If the front descriptor is pending, later descriptors are not sent even when they complete, so first check when the front descriptor completes.

## Direct fence return responsibility and failure paths

If the Direct buffer cannot be created, the request stops without sending any result. On the other hand, if the buffer is created but only its registration is rejected, the caller does not check the error, so a result may still arrive. First check the frame buffer creation result and the addBuffer return value separately.

```mermaid
flowchart TB
  v1["Move Direct acquire fence"]
  v2["Return without result <br/>callback"]
  v3["Registration succeeds, <br/>fence attached"]
  v4["Flushing result fence is -1"]
  v5["Signaled, libcamera closes <br/>it"]
  v6["Wait expires, fence remains"]
  v7["Callback restores to <br/>buffer.fence"]
  v8["Caller continues, result <br/>possible"]
  v1 -->|"buffer creation fails"| v2
  v1 -->|"registration rejected"| v8
  v1 -->|"registration succeeds"| v3
  v3 -->|"state is Flushing"| v4
  v3 -->|"fence signaled"| v5
  v3 -->|"wait expires"| v6
  v6 -->|"if cancel reaches callback"| v7
```

The Direct acquire fence is first moved from buffer.fence into a local variable and passed to addBuffer wrapped in a Fence wrapper. Therefore, who closes it and who returns it afterward depends on the path. If frame buffer creation fails and returns -ENOMEM, the local fence is closed by the UniqueFD destructor via reset. This path sends no result, so the release fence value does not exist at all.

A release fence of -1 does not prove that registration failed. The same value appears when there was never a fence to begin with, or when libcamera closed it after a normal signal. When the result is sent even though addBuffer was rejected, the fence is closed in the local wrapper and not restored to buffer.fence. In Flushing results, the fence was moved at registration, so buffer.fence is empty. Flushing results are delayed by queue order if an earlier incomplete descriptor exists.

If Flushing, it sends an abort result without queuing. The excerpt only shows the abortRequest call, so we can only say that no step returning the attached fence is visible. Whether the fence closes when the frame buffer is destroyed also could not be confirmed, because the FrameBuffer definition is not available.

If not Flushing, libcamera waits on all fences before queuing. A signaled fence is closed through releaseFence, so there is nothing to reclaim. An invalid acquire fence is not attached, so there is nothing to wait for. If no other buffer is waiting for a signal, the request is queued immediately.

When the wait expires, timeout clears the notification target and cancels the request without closing the fence, so unsignaled buffers keep their fences. Whether the cancellation reaches the Android completion callback is an inference, since the cancellation body is not available. If it does, the callback restores the fence received as releaseFence for each Direct buffer back into buffer.fence, and abortRequest changes all buffers to Error. So the remaining fences are not left unreturned. They are passed on as the release fence.

Result sending puts -1 in the acquire fence slot and buffer.fence in the release fence slot. Because the descriptor state is Error, partial_result is not set. How the framework uses this fence is outside the code, so first check in the source that contains the cancellation body whether the completion callback is reached.

## Error branches and completion conditions in Internal and Mapped post-processing

Internal and Mapped buffers enter post-processing only when the request completes normally. The fence and pool return results differ depending on whether the Error comes from a missing source, a fence wait failure, or a destination creation failure.

```mermaid
flowchart TB
  v1["Normal completion callback"]
  v2["No source, Error, fence kept"]
  v3["Wait on fence"]
  v4["Wait fails, Error, fence <br/>kept"]
  v5["Create destination buffer"]
  v6["Creation fails, Error, <br/>fence cleared"]
  v7["Worker queue, complete when <br/>empty"]
  v1 -->|"source buffer not found"| v2
  v1 -->|"source found"| v3
  v3 -->|"timeout or error bits"| v4
  v3 -->|"wait succeeds"| v5
  v5 -->|"destination invalid"| v6
  v5 -->|"queuing succeeds"| v7
```

For Internal and Mapped, libcamera does not wait on the fences, so the completion callback handles each item directly. If the request state is not RequestComplete, this whole step is skipped and ends with abort. In that case, the acquire fences of both streams stay in buffer.fence and go out as the release fence, and no call returning the Internal pool buffer is visible.

On normal completion, each item first looks up its source buffer in the request map. If it is not found, the item is marked Error and removed. This branch does not call process, so it does not wait on the fence, buffer.fence goes out unchanged as the release fence, and there is no pool return call.

If the source is found and the fence is valid, it waits up to 300ms per poll call. A timeout returns -ETIME, and POLLERR or POLLNVAL returns -EINVAL, in which case the fence stays in buffer.fence. Success is judged only by the absence of the two error bits, so POLLIN is not checked directly. Because the 300ms restarts on each EINTR or EAGAIN retry, the total wait can be longer.

If the wait succeeds, the fence is cleared with reset and then the destination buffer is created. If the destination is invalid, it returns -EINVAL with the fence already cleared, so the release fence is -1. The pool return is only visible on a process failure. The caller, upon receiving the error, marks the buffer as Error, removes the item, and returns the internal buffer to the pool.

Marking an Error sends an error notification and also changes the overall descriptor state to Error. The queuing loop runs under the mutex, and the completion slot runs only outside it. So if all items are removed by synchronous failure, the completion callback completes the request directly. Otherwise, the request completes when the worker's completion or Error notifications remove items until the queue becomes empty.

When flushed, the worker notifies Error for the items left in the queue, but the destructor path has no such notification, and this applies only when items remain. For items that hit Error, check the release fence value in logs at each of the three locations: missing source, wait failure, and destination creation failure.

## Initialization error conditions and opening the device

The -EINVAL that the initialize body produces directly occurs in two places: when the location property is missing and facing is -1, and when the rotation property is missing and rotation is -1. The final return value is determined by capabilities\_.initialize.

```mermaid
flowchart TB
  v1["No location property, <br/>config present"]
  v2["facing is -1, so -EINVAL"]
  v3["No rotation property, <br/>config present"]
  v4["rotation is -1, so -EINVAL"]
  v5["Location and rotation <br/>settled"]
  v6["capabilities#95; return value"]
  v1 -->|"facing is -1"| v2
  v1 -->|"facing is valid"| v3
  v3 -->|"rotation is -1"| v4
  v3 -->|"rotation is valid"| v5
  v5 -->|"final call"| v6
```

The first -EINVAL occurs when the libcamera location property is missing, configuration data is present, and its facing value is -1. The second occurs when the rotation property is missing, configuration data is present, and the rotation value is -1. Location and rotation are checked independently, so one can be valid while the other still fails.

If there is neither a property nor configuration, the location is set to External and the rotation to 0, and this is not an error. When the property exists, the rotation is converted to clockwise by taking 360 minus rotation, modulo 360. Only for external cameras, if the configured facing is not -1, the configured value takes precedence over the property, and if the two differ, only a warning is logged.

Finally, it returns the return value of capabilities\_.initialize as is. The conditions under which that function produces -EINVAL or other errors could not be confirmed because its body is not available.

The constructor connects the request completion signal to requestComplete, sets the location to front, the rotation to 0, and the manufacturer and model to defaults, and returns silently if the property file cannot be opened. If acquire fails, open logs it and returns that value as is without filling camera3Device\_. No check is visible that requires initialize to be called before open.

When adding a new camera, first check that the configuration file contains both facing and rotation.

## Cookie detachment and GstBuffer reference release

The GstBuffer reference is stored in the FrameBuffer's cookie by attach, and passes to the caller exactly once, at the moment detach clears the cookie to 0. If the wrapper is destroyed before detaching, only buffers registered in the request map with a remaining cookie are released.

```mermaid
flowchart TB
  v1["attach, record cookie"]
  v2["detach, clear cookie to 0"]
  v3["Caller passes to push"]
  v4["Wrapper destroyed, cookie <br/>remains"]
  v5["Destructor unrefs"]
  v6["Rejected buffer, release <br/>path not visible"]
  v1 -->|"detach is called"| v2
  v2 -->|"reference passes once"| v3
  v1 -->|"destroyed before detach"| v4
  v4 -->|"in map with cookie"| v5
  v1 -->|"addBuffer rejects"| v6
```

attach records the GstBuffer address in the cookie regardless of the addBuffer result. detach uses the pad's stream to find the request map entry. If none exists, it returns nullptr. If one exists, it reads the cookie, clears it to 0, and returns it, so the reference passes to the caller only once. The caller, processRequest, passes that buffer or its copy to gst_pad_push, and by convention push takes the reference. If copying fails, it unrefs directly.

If the wrapper is destroyed before detaching, the destructor walks the request map and unrefs only the buffers whose cookie remains. Such destruction happens in three cases: when a cancelled request arrives at the completion callback, when queuing is abandoned due to pool acquisition failure, and when processRequest returns -EPIPE. In the last case, buffers on the pads other than those already detached are released. On normal termination, all registered pads are detached, so there is nothing to release.

Even if some pad's addBuffer is rejected, queuing continues, so buffers on the other registered pads can still be detached normally. However, a rejected FrameBuffer is not in the request map, so even if its cookie remains, it is not visible to the destructor's walk, and no path releasing that reference is present in the provided scope.

If detach is called twice on the same stream, the second call returns nullptr. Since the pad definition is not available, it could not be confirmed whether two pads can share one stream. processRequest passes the detach result to the next call without a null check, so the behavior when nullptr arrives could not be confirmed either. The path back to the pool depends on the GStreamer pool contract.

To check whether the GstBuffer reference of a rejected pad leaks, reproduce a situation where rejection actually occurs.

## Cleanup on GStreamer request creation and pool acquisition failure

If pool acquisition fails for one pad, the request is not queued and ends with -ENOBUFS, and the wrapper's destruction releases only the registered buffers from the pads before it. This differs from addBuffer rejection, which does not block queuing.

```mermaid
flowchart TB
  v1["Acquire pool per pad"]
  v2["Acquire fails, ENOBUFS"]
  v3["Release only earlier pads#39; <br/>registered buffers"]
  v4["addBuffer rejected"]
  v5["Queuing continues, rejected <br/>pad cleanup not visible"]
  v6["Register in queuedRequests#95;"]
  v1 -->|"no buffer or preparation <br/>fails"| v2
  v2 -->|"wrapper destroyed"| v3
  v1 -->|"registration rejected"| v4
  v4 -->|"return value not read"| v5
  v5 -->|"after all pads pass"| v6
```

The GStreamer source has an always-present src pad and src\_%u pads created on request. The body of the request pad creation function is not provided, so its failure handling could not be confirmed. queueRequest returns -ENOMEM if it cannot create the request.

Each pad takes a buffer from the pool. If no buffer is obtained or preparation fails, the result is GST_FLOW_ERROR. If preparation fails, the taken buffer is returned to the queue and the same error is returned, without emitting the buffer-notify signal. The caller does not distinguish the two causes and returns -ENOBUFS. As the local wrapper disappears, only the buffers attached to earlier pads that are registered in the request map with a remaining cookie are released.

Controls are applied right before queuing, after all buffers are obtained, so they are not consumed in this failure. Because it returns before queuing, no completion result for that request is produced either. How the caller recovers from the returned error is not in the provided scope.

addBuffer rejection behaves differently. Because the return value is not read, queuing continues, and the other registered pads can be detached normally after completion. For the rejected pad, the cookie remains and no cleanup path is visible.

It could not be confirmed whether this rejection actually occurs. The fact that no fence argument is passed does not prove that rejection of residual fences on pool buffers is impossible. If all pads succeed, the request is queued to libcamera and the wrapper is put into queuedRequests\_ without reading the return value. To confirm whether addBuffer rejection actually happens, check the return value logs.

## Scope verified by the multi-stream test

The multi-stream test connects two pads and tries playback, judging only whether linking, starting, and event handling succeed. It does not verify buffer ownership or failure paths.

```mermaid
flowchart TB
  v1["Link two pads"]
  v2["TestFail"]
  v3["Start and handle events"]
  v4["TestPass"]
  v1 -->|"link is not OK"| v2
  v1 -->|"all links OK"| v3
  v3 -->|"start or handling fails"| v2
  v3 -->|"both TestPass"| v4
```

run connects the static src pad and the request pad src\_%u to the sink pads of two groups, each made of a queue and a fakesink. If any link is not OK, it returns TestFail. Even if all links are OK, if the start or event handling result is not TestPass, it is also TestFail. It passes only when both are TestPass.

There is no explicit check for whether the request pad is null. If it is null, gst_pad_link may fail to return OK and the test may fail, but this has not been confirmed by running it. The order in which the base class calls init and run, the skip conditions, the wait time, the ERROR and EOS judgments, and the meaning of constructor argument 2 are all in the base class, so they could not be confirmed.

The observed values of this test do not include the addBuffer return value, cookie cleanup, pool acquisition failure, or fence handling, and no test covering the Android path was provided. Therefore, passing this test does not guarantee that those paths are correct.

To verify directly, first check whether the addBuffer call site and the attachBuffer call site in processCaptureRequest ignore the return value. Then log the return values and check whether negative values appear.
