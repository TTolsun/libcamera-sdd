# libcamera Design Document · Whole document

12 pages

- **Analyzed source commit**: `cc00c9690257ca82f311a62af3a7c5d7056cfe3b`
- **Source site**: [https://ttolsun.github.io/libcamera-sdd/en/](https://ttolsun.github.io/libcamera-sdd/en/)

This file combines every page of the site into one copy. Code and documents changed after it was made are not included, so check the analyzed source commit. Automated checks such as citation checks are not human review approval. Each page ends with its generation and review record.

## Contents

1. Start Here

   1. [How capture requests are processed across cameras](#doc-1)
   2. [Why doesn't the request completion notification arrive when the last buffer is filled?](#doc-2)
2. ForVendor

   1. [Why can the preference list prevent finding a handler for a connected camera?](#doc-3)
   2. [Why try Raw when you expected preview?](#doc-4)
   3. [Why is a different size validated when I request a RAW size?](#doc-5)
3. ForDeveloper

   1. [Why does the device need preparation when capture buffers already exist?](#doc-6)
   2. [Why hasn’t the capture completion notification arrived after the last buffer finished?](#doc-7)
   3. [Why isn't a completed capture request requeued immediately?](#doc-8)
   4. [Why look up sensor control history after the image buffer is ready?](#doc-9)
   5. [Are frames without a histogram still processed for automatic exposure?](#doc-10)
   6. [Why a fence returns after a buffer is added to a request](#doc-11)
   7. [Why Hasn't the Completion Notification Arrived After the Last Buffer Was Filled?](#doc-12)

<a id="doc-1"></a>

Start Here

# How capture requests are processed across cameras

### ForVendor

[Camera Discovery →](#doc-3)

### ForDeveloper

[Buffer Management →](#doc-6)

[Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html) · [Code index](https://ttolsun.github.io/libcamera-sdd/en/component-index.html)

Review copy

If a session has started capture and the last buffer is filled but request completion is not reported immediately, how was the camera selected, and how do frame settings lead to results?

## Contents

1. [Why doesn't the request completion notification arrive when the last buffer is filled?](#doc-2)
2. [Why can the preference list prevent finding a handler for a connected camera?](#doc-3)
3. [Why try Raw when you expected preview?](#doc-4)
4. [Why is a different size validated when I request a RAW size?](#doc-5)
5. [Why does the device need preparation when capture buffers already exist?](#doc-6)
6. [Why hasn’t the capture completion notification arrived after the last buffer finished?](#doc-7)
7. [Why isn't a completed capture request requeued immediately?](#doc-8)
8. [Why look up sensor control history after the image buffer is ready?](#doc-9)
9. [Are frames without a histogram still processed for automatic exposure?](#doc-10)
10. [Why a fence returns after a buffer is added to a request](#doc-11)
11. [Why Hasn't the Completion Notification Arrived After the Last Buffer Was Filled?](#doc-12)

## Architecture overview

Common camera and request interfaces support capture across different camera hardware and environments. Pipelines handle hardware-specific configuration and request processing, while IPA algorithms process statistics to produce controls and metadata.

The arrows show verified relationships. Use the numbers to find their conditions in the table. The diagram alone does not establish execution order.

```mermaid
flowchart TB
  v1["Camera management"]
  v2["Pipeline"]
  v3["Capture session"]
  v4["Common request"]
  v5["Devices and paths"]
  v6["IPA and algorithms"]
  v7["Platform integration"]
  v1 -->|"Creates handlers and <br/>delegates matching, <br/>relation 1"| v2
  v3 -->|"Applies camera <br/>configuration, relation 2"| v2
  v2 -->|"Completes requests, <br/>relation 3"| v4
  v3 -->|"Reuses requests, relation 4"| v4
  v2 -->|"Configures paths, relation 5"| v5
  v2 -->|"Exchanges controls and <br/>statistics, relation 6"| v6
  v7 -->|"Connects buffers to <br/>requests, relation 7"| v4
```

| Number | Relationship | Condition | Behavior |
| --- | --- | --- | --- |
| 1 | Camera management to pipeline | When a preferred pipeline list is specified, names that are found are tried in list order; names that are not found are skipped. | The manager creates handlers using registered factories and delegates matching of enumerated devices to the handlers. |
| 2 | Capture session to pipeline | Buffers can be exported only for active streams, after configuration and before starting or after stopping. | The session generates and applies a configuration from stream roles. The pipeline implements camera-specific configuration and provides buffers for active streams. |
| 3 | Pipeline to common request | The handler must explicitly complete the request even after the last buffer completes. The request must not be accessed after the completion function returns. | The handler reports buffer completion and request completion separately, and request completion notifications are delivered in submission order. |
| 4 | Capture session to common request | If a sink holds a request, it is requeued after release. Once the capture count limit is reached, normal completion handling does not requeue it. | The session reads buffer metadata from completed requests and retains buffers when reusing requests. |
| 5 | Pipeline to devices and paths | This applies when the path is enabled and started. | The rkisp1 pipeline passes the stream's buffer count to the active path, which uses it to prepare V4L2 buffer import. |
| 6 | Pipeline to IPA and algorithms | Non-RAW requests trigger parameter calculation. When a non-cancelled RAW buffer is ready, delayed controls looked up by buffer sequence are passed for statistics processing. | The rkisp1 pipeline passes the frame number and request controls to the IPA, puts the returned sensor controls into delayed controls, and merges metadata into the corresponding request. |
| 7 | Platform integration to common request | This applies when adding the buffer succeeds. Invalid streams and streams that already have a buffer attached, among others, are rejected. | An Android Direct stream attaches a frame buffer managed by the request descriptor to the common request along with the stream, and passes a valid fence to the buffer. |

## Component responsibilities

| Component | Responsibility |
| --- | --- |
| Camera management | Enumerates devices and creates pipeline handlers using registered factories to attempt matching. Retries matching when devices are added. |
| Pipeline | Implements hardware-specific stream configuration and request processing, distinguishing buffer completion from request completion. rkisp1 passes per-frame controls and statistics to the IPA and receives sensor controls and metadata. |
| Capture session | Selects stream roles, applies configuration, and handles completed requests in the cam application. If a sink holds a request, requeuing is deferred until it is released. |
| Devices and paths | Represent media topology and sensor capabilities, and validate formats and sizes against rkisp1 sensor and path constraints. Try or set V4L2 formats and prepare buffer import. |
| IPA and algorithms | The IPA manager locates modules and creates execution proxies based on signature validity. The rkisp1 IPA processes per-frame statistics and state and passes measurements to common automatic exposure processing. |
| Platform integration | Connects Android and GStreamer requests and buffers to common requests and manages platform-specific completion handling. An Android Direct stream passes fences to buffers and returns remaining fences with the result. |
| Common request | Groups capture controls and per-stream frame buffers and provides completion metadata. |

## Questions for further investigation

| Question | Why it needs investigation |
| --- | --- |
| How are rkisp1 non-RAW statistics and delayed sensor controls linked per frame, and when are they applied to the physical sensor? | Calls passing the statistics buffer identifier and delayed controls looked up by buffer sequence to the IPA are visible, but the surrounding branches and implementation that applies controls to the sensor are not sufficiently visible. A TODO also notes that sensor delay must be considered in the frame number used to emit controls. |
| How do Android and GStreamer manage ownership of requests and buffers through completion and return them? | Android Direct buffer and fence association and result return are confirmed, but overall request ownership and internal buffer return remain unclear. For GStreamer, the chain from acquiring the initial buffer reference to passing the completed buffer to the pad also needs verification. |
| How are sensor sizes and formats validated by rkisp1 applied to the final stream configuration and device? | Adding RAW size candidates and selecting the sensor format are confirmed, but calculation of the accumulated sensor size, storage of the validated path configuration, and its subsequent application are omitted. |

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-2"></a>

Start Here

# Why doesn't the request completion notification arrive when the last buffer is filled?

Review copy

## Buffer completion and request completion are different

During capture, the request completion notification may not arrive as soon as the last buffer is filled.

```mermaid
flowchart TB
  v1["Last buffer completion"]
  v2["Handler request completion"]
  v3["Notification to the <br/>application"]
  v1 -->|"does not automatically <br/>complete"| v2
  v2 -->|"Explicit request completion <br/>triggers the notification"| v3
```

It is easy to expect the request to finish automatically when all buffers are complete, but the common camera interface emits the completion signal only when the handler explicitly completes the request. Treating the two completions as the same event cannot explain why the last buffer can be complete while the request remains incomplete.

## Common responsibilities and handler responsibilities

The application uses Camera to manage configurations and requests, while the associated PipelineHandler implements hardware-specific processing.

```mermaid
flowchart TB
  v1["Application"]
  v2["Camera"]
  v3["Associated handler"]
  v4["Hardware-specific <br/>implementation"]
  v1 -->|"uses the common interface"| v2
  v2 -->|"holds the handler"| v3
  v3 -->|"delegates configuration and <br/>device request processing"| v4
```

Camera provides configuration generation and application, request creation and submission, start and stop operations, and completion signals. The handler provides implementation points for configuration generation and application, buffer export, and device request processing, and also handles request registration and common queue processing. This boundary lets applications use the same interface while delegating camera-specific processing to the associated handler.

## When is the rkisp1 configuration applied?

Even a stream configuration generated by rkisp1 is applied by the handler only when validation returns exactly Valid.

```mermaid
flowchart TB
  v1["rkisp1 configuration by role"]
  v2["Configuration validation"]
  v3["Valid"]
  v4["Adjusted or Invalid"]
  v5["Handler configuration <br/>application"]
  v6["Configuration review"]
  v1 -->|"validates"| v2
  v2 -->|"returns Valid when valid"| v3
  v2 -->|"returns Adjusted or Invalid"| v4
  v3 -->|"applies in an allowed state"| v5
  v4 -->|"rejects this application <br/>attempt"| v6
```

The rkisp1 handler generates a configuration on the path selected for the requested roles and configures the sensor and pipeline when applying it. When Camera is in a state that permits configuration, an Adjusted validation result prevents that call from applying the configuration even though the values were adjusted toward a workable configuration. The application must decide whether to accept the adjusted values or try others. Invalid means automatic adjustment is impossible. A handler application error or a missing stream connection after application also prevents successful configuration.

## How is request completion determined?

Even though request creation and submission use the common interface, the handler must explicitly complete the request after the last buffer.

```mermaid
flowchart TB
  v1["Request creation and <br/>registration"]
  v2["Request submission checks"]
  v3["Handler request processing"]
  v4["Last buffer completion"]
  v5["Explicit request completion"]
  v6["Completion signal"]
  v1 -->|"checks on submission"| v2
  v2 -->|"processes valid requests"| v3
  v3 -->|"handles buffer completion"| v4
  v4 -->|"does not automatically <br/>complete the request"| v5
  v5 -->|"notifies on completion"| v6
```

Camera creates requests in the Configured or Running state and registers them with the handler, but registration alone does not submit them to the device. On submission, it checks the Running state, request ownership, buffers, active streams, and other conditions. The handler separates common request processing from hardware-specific device request processing. Even after the last buffer completes, the handler must explicitly complete the request, and a completion signal does not always mean capture succeeded. Next, see how a handler is selected for a connected device.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-3"></a>

ForVendor

# Why can the preference list prevent finding a handler for a connected camera?

Review copy

## A factory can be left out of the attempts even when a device is connected

Even with a camera connected, if the manager cannot find its factory in the preference list, it does not try factories outside the list instead.

```mermaid
flowchart TB
  v1["Device enumeration succeeds"]
  v2["Preference list present"]
  v3["Try found factories only"]
  v4["No preference list"]
  v5["Try all factories"]
  v1 -->|"If a list exists"| v2
  v2 -->|"Limit attempts to list order"| v3
  v1 -->|"If no list exists"| v4
  v4 -->|"Select all registered <br/>factories"| v5
```

You might expect every handler to check a connected device, but when a list exists, the manager looks up names in order, tries only known factories, and skips unknown names. It does not fall back to all factories if the list is empty or none of the names are found. If it cannot create an enumerator or device enumeration fails, this initialization path ends before matching.

## How does a name lead to an implementation?

A factory connects a name used for selection to a concrete handler type to create.

```mermaid
flowchart TB
  v1["Manager"]
  v2["rkisp1 name"]
  v3["rkisp1 factory"]
  v4["rkisp1 handler"]
  v1 -->|"Look up if listed"| v2
  v2 -->|"Select if found"| v3
  v3 -->|"Create"| v4
```

rkisp1 uses a registration macro to connect its name to its handler type, and the manager delegates creation to the factory it finds. If the manager had to know the device requirements directly, the component responsible for selection would need to know the requirements for each new hardware platform. At this boundary, the handler can check its own requirements. This excerpt does not show how factories are added to the list or how name lookup works internally.

## rkisp1 matching and camera registration

When the manager passes an enumerator, the rkisp1 handler checks its device requirements and requests camera registration.

```mermaid
flowchart TB
  v1["Manager"]
  v2["rkisp1 handler"]
  v3["Required device and <br/>initialization"]
  v4["Sensor Camera"]
  v5["Manager camera list"]
  v1 -->|"Pass the enumerator and <br/>request matching"| v2
  v2 -->|"Check requirements"| v3
  v2 -->|"Request registration if <br/>requirements are met and <br/>creation succeeds"| v4
  v4 -->|"Add if the manager does not <br/>reject it for a duplicate ID"| v5
```

After obtaining the required media device and checking the hardware revision and required initialization, rkisp1 returns a successful match if it creates at least one camera from the connected sensors. Matching fails if it cannot obtain the required device, initialization fails, or camera creation fails for every sensor. The manager adds cameras without duplicate IDs to its list and emits cameraAdded, but this excerpt does not show the internal path by which registration requests reach the manager or how failures propagate.

## Successful factories are retried

The manager creates a new handler from a factory after a successful match and tries again. When matching fails, it stops repeating for that factory.

```mermaid
flowchart TB
  v1["Selected factory"]
  v2["New handler match"]
  v3["Retry same factory"]
  v4["Stop for this factory"]
  v5["Device added signal"]
  v1 -->|"Create a handler and try <br/>matching"| v2
  v2 -->|"Continue on success"| v3
  v3 -->|"Repeat with a new instance"| v2
  v2 -->|"Stop on failure"| v4
  v5 -->|"Restart matching after <br/>successful initialization"| v1
```

For example, if the manager finds rkisp1 in the preference list and the first match succeeds, it tries a new instance from the same factory. If the first match fails, it makes no further attempts with that factory. If a device is added after successful initialization, the manager invokes the same matching process again, but this repetition alone does not establish how devices are prevented from being selected again or guarantee termination conditions for every handler. Without a list, the per-factory repetition is the same, but it covers all registered factories.

## What to check next

If the camera you want is missing, first check whether its factory name is in the preference list.

If rkisp1 is among the factories being tried, also check the required device, initialization, and conditions for creating cameras from sensors. The next chapter covers which streams can be requested and prepared on a registered Camera.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-4"></a>

ForVendor

# Why try Raw when you expected preview?

Review copy

## How a session chooses when roles are omitted

You might expect a session with no capture roles specified to try only preview, but it also tries Raw if the first candidate does not meet the selection criteria.

```mermaid
flowchart TB
  v1["No roles specified"]
  v2["Viewfinder candidate"]
  v3["Raw candidate"]
  v4["Candidate selected"]
  v5["No candidate"]
  v1 -->|"Try first"| v2
  v2 -->|"Select if a configuration <br/>exists and the entry count <br/>matches"| v4
  v2 -->|"Try if no configuration <br/>exists or the entry count <br/>differs"| v3
  v3 -->|"Select if a configuration <br/>exists and the entry count <br/>matches"| v4
  v3 -->|"Stop if no configuration <br/>exists or the entry count <br/>differs"| v5
```

The session selects the first candidate with a configuration whose entry count matches the number of requested roles. Once selected, it does not return to the Raw candidate if applying options or preliminary validation fails. If roles are specified, it tries only that combination.

## rkisp1 constraints in the common interface

In rkisp1, explicitly combining Raw with another role causes configuration generation to be rejected, even through the common configuration interface.

```mermaid
flowchart TB
  v1["Specified roles"]
  v2["Raw and another role"]
  v3["Single role or combination <br/>of processed roles"]
  v4["Generation rejected"]
  v5["Default configuration and <br/>validation"]
  v1 -->|"Can specify together"| v2
  v1 -->|"Can specify"| v3
  v2 -->|"Reject"| v4
  v3 -->|"Reject if the path count is <br/>exceeded or generation fails"| v4
  v3 -->|"Validate if generation <br/>succeeds"| v5
```

With one available path, it accepts at most one role; with a self path, it accepts at most two. Without a self path, requesting Raw and another role fails for exceeding the path count before the mixed-role check, and generation can fail even for a single role. Default generation prefers the available main path and validates at the end, but does not check the returned status. Therefore, the generated configuration is not necessarily valid in the end or guaranteed to retain the same path. The combination constraints of other pipelines cannot be determined here.

## Will an adjusted configuration be applied?

Even if the session accepts an adjusted configuration in normal mode, Camera requests handler application only if revalidation returns exactly Valid.

```mermaid
flowchart TB
  v1["Configuration with options <br/>applied"]
  v2["Preliminary validation"]
  v3["Camera state check"]
  v4["Stream association <br/>initialization"]
  v5["Camera revalidation"]
  v6["Handler application"]
  v7["Application succeeded"]
  v8["Stop"]
  v1 -->|"Validate"| v2
  v2 -->|"Request application if <br/>Valid or Adjusted in normal <br/>mode"| v3
  v2 -->|"Stop if Invalid or Adjusted <br/>with strict-formats"| v8
  v3 -->|"Initialize if the state <br/>check passes"| v4
  v3 -->|"Stop if the state check <br/>fails"| v8
  v4 -->|"Revalidate after <br/>initialization"| v5
  v5 -->|"Request application if Valid"| v6
  v5 -->|"Reject if Adjusted or <br/>Invalid"| v8
  v6 -->|"Complete if application and <br/>Stream association checks <br/>succeed"| v7
  v6 -->|"Stop if application fails <br/>or a Stream association is <br/>missing"| v8
```

Adjusted in preliminary validation means the configuration has already changed, so revalidation may return Valid after acceptance in normal mode. With strict-formats, preliminary validation stops on Adjusted or Invalid. After passing the state check, Camera initializes Stream associations and revalidates. If revalidation returns Adjusted or Invalid, the call returns -EINVAL. Even if revalidation returns Valid, an error occurs if handler application fails or a configuration entry lacks a Stream association afterward.

## When and by whom are buffers prepared?

After successfully applying the configuration, cam prepares buffers for each configured stream, attaches them to requests, and starts the camera.

```mermaid
flowchart TB
  v1["Configuration applied"]
  v2["Per-stream allocation"]
  v3["Camera checks"]
  v4["Handler export"]
  v5["Request preparation"]
  v6["Camera start"]
  v7["Preparation stopped"]
  v1 -->|"Create an allocator and <br/>request allocation"| v2
  v2 -->|"Delegate export if <br/>allocation is not a <br/>duplicate"| v3
  v2 -->|"Stop on duplicate allocation"| v7
  v3 -->|"Call the handler if state, <br/>ownership, and active <br/>checks pass"| v4
  v3 -->|"Stop if a check fails"| v7
  v4 -->|"Prepare requests if <br/>allocation succeeds for all <br/>streams"| v5
  v4 -->|"Stop if export fails"| v7
  v5 -->|"Start if request creation <br/>and buffer attachment <br/>succeed"| v6
  v5 -->|"Stop if request creation or <br/>buffer attachment fails"| v7
```

The allocator rejects duplicate allocations, delegates export to Camera, and manages the returned buffers. Camera checks access in the Configured state and whether the stream belongs to the camera and is active, so selecting a stream in the session alone does not permit export. The contract permits export after configuration and before starting, or after stopping. Buffers returned by the handler must be suitable for requests on that stream and support CPU mapping through dmabuf. cam creates as many requests as the minimum actual allocation count and attaches one buffer per stream to each request. Other applications can provide external buffers for some or all streams and must ensure allocator buffers are not deleted while in use.

## Configuration to examine next

After choosing roles and default paths, see the next chapter for how the sensor and paths constrain formats and sizes.

Even when the main path is preferred by default, the same path is not guaranteed to be selected after validation. See how the chosen configuration translates into actual formats and sizes.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-5"></a>

ForVendor

# Why is a different size validated when I request a RAW size?

Review copy

## The requested size can change

If the sensor returns a different size from the requested RAW size, the stream size can change too.

```mermaid
flowchart TB
  v1["RAW request"]
  v2["No explicit sensor <br/>configuration"]
  v3["Explicit sensor <br/>configuration"]
  v4["Constrained request size"]
  v5["Explicit output size"]
  v6["Size returned by sensor <br/>without configuration"]
  v7["Size returned by sensor <br/>with configuration"]
  v8["Constrained to returned size"]
  v9["Invalid"]
  v1 -->|"Branches if there is no <br/>configuration"| v2
  v1 -->|"Branches if there is a <br/>configuration"| v3
  v2 -->|"Uses as the query size"| v4
  v3 -->|"Uses as the query size"| v5
  v4 -->|"Queries with the selected <br/>code"| v6
  v5 -->|"Queries with the selected <br/>code"| v7
  v6 -->|"Uses the returned size"| v8
  v7 -->|"Uses it if it matches the <br/>explicit output size"| v8
  v7 -->|"Returns if it differs from <br/>the explicit output size"| v9
```

The requested size might seem fixed, but the path constrains the stream based on the size returned by the sensor. With an explicit sensor configuration, the result is Invalid if the returned size differs from the specified output size. The provided information does not establish which size the sensor will select.

## What do the media device and sensor provide?

The media device looks up entities and links, while the sensor provides sizes and formats by code and control interfaces.

```mermaid
flowchart TB
  v1["Media device"]
  v2["Entities and links"]
  v3["Sensor factory"]
  v4["Sensor"]
  v5["Formats and controls"]
  v1 -->|"Looks up"| v2
  v3 -->|"Receives an entity for <br/>creation"| v2
  v3 -->|"Requests creation"| v4
  v4 -->|"References the entity"| v2
  v4 -->|"Provides"| v5
```

The sensor factory can receive a media entity and request sensor creation. Treating link discovery and sensor capability queries as one operation can lead to the mistaken assumption that a link alone reveals supported sizes. The declarations examined do not establish the actual topology or sensor selection order.

## Conditions for creating RAW candidates

If sensor resolution filtering completes normally, each size for a matching code that does not exceed the path's maximum width and height becomes a fixed-size RAW candidate.

```mermaid
flowchart TB
  v1["Video format enumeration"]
  v2["Known mappings and path <br/>limits"]
  v3["Defaults for empty <br/>enumeration"]
  v4["Sizes by sensor code"]
  v5["Fixed-size RAW candidates"]
  v6["Default RAW format"]
  v7["No filtered sizes"]
  v8["Normal outcome not <br/>guaranteed"]
  v1 -->|"Collects known mappings if <br/>results exist"| v2
  v1 -->|"Uses defaults if results <br/>are empty"| v3
  v3 -->|"Provides formats and limits"| v2
  v2 -->|"Provides matching RAW <br/>formats and maximum size"| v5
  v4 -->|"Adds matching sizes within <br/>the limits"| v5
  v2 -->|"Selects by the bit count of <br/>matching formats"| v6
  v4 -->|"Provides matching bus codes"| v6
  v4 -->|"Leaves the list empty if <br/>sizes are filtered out for <br/>every code"| v7
  v7 -->|"Accesses the last element <br/>of an empty list"| v8
```

The path enumerates video formats without specifying a sensor bus code and uses predefined formats and resolution limits if the results are empty. It selects the matching format with the highest bit count as the default RAW format, but does not check whether any size within the limits was added for that code. If no sizes remain after filtering across all codes, it accesses the last element of an empty list, so neither normal candidate creation nor an error return is guaranteed. No external condition preventing this was identified.

## Alternatives for unsupported RAW requests

Depending on the conditions, an unsupported RAW request may be replaced with another RAW format or NV12.

```mermaid
flowchart TB
  v1["Unsupported RAW request"]
  v2["No explicit configuration"]
  v3["Explicit configuration"]
  v4["Supported RAW format <br/>available"]
  v5["No supported RAW format"]
  v6["Valid RAW format matching <br/>bit depth"]
  v7["No valid RAW format <br/>matching bit depth"]
  v8["Alternative RAW format"]
  v9["NV12"]
  v10["Invalid"]
  v1 -->|"Branches if there is no <br/>configuration"| v2
  v1 -->|"Branches if there is a <br/>configuration"| v3
  v2 -->|"Branches if a supported RAW <br/>format exists"| v4
  v2 -->|"Branches if no supported <br/>RAW format exists"| v5
  v4 -->|"May substitute a suitable <br/>format"| v8
  v5 -->|"May switch to NV12"| v9
  v3 -->|"Branches if a matching <br/>valid format exists"| v6
  v3 -->|"Branches if no matching <br/>valid format exists"| v7
  v6 -->|"May substitute the format"| v8
  v7 -->|"Returns"| v10
```

Path validation checks the RAW codes supported by the sensor and, if an explicit sensor configuration exists, its bit depth. If it cannot find a valid RAW format matching the explicit configuration, the result is Invalid. Even if it substitutes a format, the result must still pass the subsequent size check and V4L2 test.

## When the sensor returns a different size

RAW path validation uses the size returned by the sensor as both the minimum and maximum stream size.

```mermaid
flowchart TB
  v1["RAW request"]
  v2["No explicit configuration"]
  v3["Explicit configuration"]
  v4["Query with constrained <br/>request"]
  v5["Query with explicit output <br/>size"]
  v6["Returned size without <br/>configuration"]
  v7["Returned size with <br/>configuration"]
  v8["Constrained to returned size"]
  v9["Invalid"]
  v1 -->|"Branches if there is no <br/>configuration"| v2
  v1 -->|"Branches if there is a <br/>configuration"| v3
  v2 -->|"Queries with the selected <br/>code"| v4
  v3 -->|"Queries with the selected <br/>code"| v5
  v4 -->|"Sensor returns size"| v6
  v5 -->|"Sensor returns size"| v7
  v6 -->|"Uses as minimum and maximum"| v8
  v7 -->|"Uses it if it matches the <br/>explicit output size"| v8
  v7 -->|"Returns if it differs from <br/>the explicit output size"| v9
```

Without an explicit configuration, the query uses the constrained stream request size, so the stream can be adjusted to the returned size even if it differs from the original request. With an explicit configuration, the query uses the specified output size and returns Invalid if the result differs. Both cases use the sensor's returned size as the basis, but a mismatch with the explicit output size is handled separately.

## Overall validation combines path results

Overall validation first tries available paths without adjustment, then allows adjustment if needed.

```mermaid
flowchart TB
  v1["Path validation"]
  v2["First attempt without <br/>adjustment"]
  v3["Retry with adjustment <br/>allowed"]
  v4["Selected path configuration"]
  v5["Accumulated validation size"]
  v6["Sensor format query"]
  v7["Sensor resolution fallback"]
  v8["Invalid"]
  v1 -->|"Tries first"| v2
  v2 -->|"Retries if needed"| v3
  v2 -->|"Selects if conditions are <br/>met"| v4
  v3 -->|"Selects if conditions are <br/>met"| v4
  v3 -->|"Returns if all paths fail"| v8
  v4 -->|"Accumulates validation sizes"| v5
  v5 -->|"Uses the code list and main <br/>path maximum size together"| v6
  v6 -->|"Substitutes if the returned <br/>size is null"| v7
```

When using the dewarper, the first attempt does not reject a path solely because its result is Adjusted; it checks the dewarper output and buffer conditions. After copying a successful configuration and connecting the stream, it accumulates path validation sizes and queries the sensor format. The complete chain that ultimately applies the saved sensor format and validated stream configuration to the remaining devices has not been confirmed.

## Do the tested and applied values match?

A V4L2 test does not change the device configuration, and the returned size and format must also be checked after actual application.

```mermaid
flowchart TB
  v1["Path configuration"]
  v2["V4L2 test"]
  v3["Save first plane information"]
  v4["Test failure"]
  v5["Application succeeds"]
  v6["Application fails"]
  v7["Size and fourcc match"]
  v8["Size or fourcc differs"]
  v9["Configuration succeeds"]
  v10["-EINVAL"]
  v1 -->|"Requests a test"| v2
  v2 -->|"Saves stride and frameSize <br/>on success"| v3
  v2 -->|"Returns Invalid on failure"| v4
  v1 -->|"Requests application and <br/>succeeds"| v5
  v1 -->|"Returns an error if <br/>application fails"| v6
  v5 -->|"Branches if returned size <br/>and fourcc match"| v7
  v5 -->|"Branches if returned size <br/>or fourcc differs"| v8
  v7 -->|"Completes configuration"| v9
  v8 -->|"Returns an error"| v10
```

Even if the test returns a different size or fourcc, path validation neither copies those values into the stream configuration nor compares them; it saves the first plane's stride and size. After actual application succeeds, it returns -EINVAL if the returned size or fourcc differs, but it does not compare every plane attribute. When checking the requested RAW size, inspect the returned size and fourcc. The next chapter explains how the active path's buffer count is passed to device preparation.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-6"></a>

ForDeveloper

# Why does the device need preparation when capture buffers already exist?

Review copy

## Memory allocation and device preparation are separate

Even after cam allocates capture buffers, the device must separately prepare to receive them.

```mermaid
flowchart TB
  v1["cam frame buffers"]
  v2["Device import preparation"]
  v3["Capture queue"]
  v1 -->|"Supplies buffers later"| v3
  v2 -->|"Prepares buffer management"| v3
```

It is easy to assume that allocating buffers also prepares the device, but cam allocates per-stream buffers and attaches them to requests before starting the camera, and the device prepares for import later. Import preparation itself does not allocate frame memory. Treating these as one responsibility cannot explain a state where memory is available but the device is not yet ready to receive it. Some applications provide buffers externally, so cam's allocation order does not apply in every case.

## The count passed to an active path

When the main path is active, the pipeline passes its stream's bufferCount to the path, which prepares to import that same number of buffers.

```mermaid
flowchart TB
  v1["Active main stream"]
  v2["Start main path"]
  v3["Import preparation"]
  v4["Inactive main path"]
  v5["Skip start call"]
  v6["Existing, active self stream"]
  v7["Start self path"]
  v1 -->|"Passes bufferCount"| v2
  v2 -->|"Passes the same count"| v3
  v4 -->|"Skips start"| v5
  v6 -->|"Passes its own bufferCount"| v7
  v7 -->|"Prepares using its own count"| v3
```

The self path also passes its stream's count only if the path exists and is active. Sensor size and RAW format support are separate conditions that narrow configuration candidates earlier; the full process by which those results are applied to the final stream configuration and device is not established here. When the dewarper is used, separately allocated ISP internal main path buffers use the minimum buffer count, so the passed count does not apply to all internal buffers.

## Import preparation and start

importBuffers requests the supplied count from the driver using DMABUF and, on success, creates a cache of the same size for index mapping.

```mermaid
flowchart TB
  v1["Import request"]
  v2["Cache creation"]
  v3["Import failure"]
  v4["Streaming start attempt"]
  v5["Running state"]
  v6["Preparation cleanup"]
  v1 -->|"Creates the cache if the <br/>driver request succeeds"| v2
  v1 -->|"Returns if a cache exists <br/>or the request fails"| v3
  v2 -->|"Attempts to start after <br/>preparation succeeds"| v4
  v4 -->|"Sets the state if start <br/>succeeds"| v5
  v4 -->|"Calls cleanup if start fails"| v6
```

If import fails, streaming does not start; if start fails, the prepared resources are released. Starting an already running path returns -EBUSY. When a cache already exists, the import implementation returns -EINVAL, unlike the -EBUSY stated in the comment. This scope does not establish how the requested count maps to actual driver resources or whether this path's success leads to the entire camera starting.

## When does a buffer return?

Once an actual buffer is queued to the capture device, the device can fill it with data and return it.

```mermaid
flowchart TB
  v1["Actual buffer"]
  v2["Queue buffer"]
  v3["Capture device"]
  v4["Return attempt"]
  v5["Returned buffer"]
  v6["No buffer"]
  v7["bufferReady"]
  v1 -->|"Supplies a buffer"| v2
  v2 -->|"Passes the index and file <br/>descriptor if conditions <br/>are met"| v3
  v3 -->|"Can return a filled buffer"| v4
  v4 -->|"Can return a buffer"| v5
  v4 -->|"Can return null"| v6
  v5 -->|"Emits a notification"| v7
```

queueBuffer obtains an index from the cache and passes the DMABUF file descriptor, but cannot queue the buffer if stopping is in progress, the cache is missing, or the plane count and contiguity conditions are not met. If dequeueBuffer returns null, bufferReady is not emitted. A buffer notification alone does not establish that the request is complete.

## Stopping and what to check next

A running path attempts to stop streaming, then releases buffer management resources.

```mermaid
flowchart TB
  v1["Running path"]
  v2["Stop attempt"]
  v3["Buffer management cleanup"]
  v4["Clear running state"]
  v5["Path not running"]
  v6["Immediate return"]
  v1 -->|"Attempts to stop"| v2
  v2 -->|"Calls cleanup regardless of <br/>success"| v3
  v3 -->|"Clears the state after <br/>cleanup"| v4
  v5 -->|"Returns without action when <br/>stop is called"| v6
```

Resource cleanup is called even if streamOff fails, so this flow alone cannot guarantee that streaming stopped successfully. When request completion is reported after the last buffer is filled is a separate question. In the next chapter, examine the conditions for submitting a request and for completing it after buffer completion.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-7"></a>

ForDeveloper

# Why hasn’t the capture completion notification arrived after the last buffer finished?

Review copy

## Why the wait continues after the last buffer

A capture request completion notification may not arrive immediately after the last buffer finishes.

```mermaid
flowchart TB
  v1["Last buffer complete"]
  v2["Handler completes request"]
  v3["Earlier request still <br/>pending"]
  v4["Application notification"]
  v1 -->|"Does not automatically <br/>complete"| v2
  v2 -->|"Notifies in submission order"| v4
  v3 -->|"Defers until earlier <br/>request completes"| v4
```

Once all buffers finish, the request might seem ready to complete immediately, but the handler must separately complete the whole request after finishing any necessary work. Even if that request has been marked complete, the application notification waits if an earlier submitted request has not finished.

## What a request contains

A cam session puts a frame's controls and each stream's buffer into one request.

```mermaid
flowchart TB
  v1["cam request"]
  v2["Control list"]
  v3["Per-stream buffers"]
  v4["Result metadata"]
  v1 -->|"Contains"| v2
  v1 -->|"Associates buffers with <br/>streams"| v3
  v1 -->|"Makes available for lookup"| v4
```

In the multiple-stream example, the session creates as many requests as the smallest number of buffers allocated to any stream, and adds each stream's buffer at the same index to each request. It stops configuration if allocation or buffer addition fails; this does not mean every application must include every stream. It submits requests after the camera starts successfully. If a script is present, it merges controls for the corresponding queue number immediately before submission, overwriting existing values. It does not submit if the capture count limit has already been reached. The handler must configure the device so that the request parameters apply to the frame captured in the provided buffers, but the actual point of application cannot be determined here.

## When is a submitted request passed to the device?

The handler passes the request at the front of the pending queue to the device queue function only when it is ready and the device queue has room.

```mermaid
flowchart TB
  v1["Front request"]
  v2["Not ready"]
  v3["Device queue full"]
  v4["Ready and queue has room"]
  v5["Device queue function"]
  v6["Cancelled request"]
  v1 -->|"Waits until ready"| v2
  v1 -->|"Waits when full"| v3
  v1 -->|"Proceeds when both <br/>conditions are met"| v4
  v4 -->|"Passes if not cancelled"| v5
  v4 -->|"Completes without passing <br/>if already cancelled"| v6
```

For example, when the device queue reaches capacity, the next request stays in the pending queue. Even if room becomes available, a later ready request is not queued ahead of an unready request at the front. A readiness signal or request completion can trigger queue processing again, but both conditions are checked again. If the device queue function fails, the handler cancels and completes the request. The excerpt does not establish every step in preparation or every trigger for reprocessing.

## The boundary between buffer completion and request completion

The handler signals and tracks completion of each buffer, then explicitly completes the whole request separately.

```mermaid
flowchart TB
  v1["Individual buffer complete"]
  v2["Buffer tracking update"]
  v3["Last buffer complete"]
  v4["Additional handler work"]
  v5["Explicit request completion"]
  v1 -->|"Updates after signaling"| v2
  v2 -->|"Checks whether all buffers <br/>are complete"| v3
  v3 -->|"May leave additional work <br/>for the handler"| v4
  v3 -->|"Does not automatically <br/>complete"| v5
  v4 -->|"Calls after finishing work"| v5
```

completeBuffer signals buffer completion, updates the tracking state, and returns whether all buffers are complete. Treating completion of the last buffer and completion of the request as one event would leave no room to explain the work the handler may need to do afterward. The handler explicitly calls completeRequest, and cancelled requests can also be completed. The handler must not access the request after completeRequest returns.

## From completion notification to the next check

Even when a request is marked complete, its notification waits for submission order if an earlier request is still pending.

```mermaid
flowchart TB
  v1["Earlier request pending"]
  v2["Later request marked <br/>complete"]
  v3["Later request notification"]
  v4["cam result output"]
  v1 -->|"Defers until earlier <br/>request completes"| v3
  v2 -->|"Proceeds in submission order"| v3
  v3 -->|"Proceeds when output <br/>conditions are met"| v4
```

If an earlier request is Pending, the notification is held back even if a later request is marked complete first. For a completed request that was not cancelled, the cam session prints each buffer's sequence and the bytes used per plane, and also prints request metadata if the option is enabled. The session returns before this output for cancelled requests or requests processed after the capture count limit has already been reached. After checking the completion notification, see the next chapter to learn when the session can reuse the request for capture after reading the results.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-8"></a>

ForDeveloper

# Why isn't a completed capture request requeued immediately?

Review copy

## Why wait for the buffer after completion?

A completed capture request is not requeued immediately if the sink is still using its buffer.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["Check results"]
  v3["Sink holds request"]
  v4["Awaiting reuse"]
  v1 -->|"Check results if the limit <br/>has not yet been reached"| v2
  v2 -->|"Sink may hold the request"| v3
  v3 -->|"Defer while the sink holds <br/>it"| v4
```

Once the buffer is filled and the request completes, it is easy to expect another capture immediately. But the sink may hold the request even after the session reads the results, so capture completion and buffer availability must be assessed separately. If the capture limit has already been reached when processing starts, the session returns before reading the results.

## What happens when the sink releases the request?

If the sink indicates that it holds the request, the session waits for a release signal before attempting reuse.

```mermaid
flowchart TB
  v1["Completion handling"]
  v2["Sink returns false"]
  v3["Release signal"]
  v4["Attempt reuse"]
  v5["No sink or sink returns true"]
  v6["Attempt reuse on normal path"]
  v1 -->|"Continue if the sink holds <br/>the request"| v2
  v2 -->|"Wait for the subsequent <br/>signal"| v3
  v3 -->|"Trigger release handling"| v4
  v1 -->|"Continue if the sink does <br/>not hold the request"| v5
  v5 -->|"Continue if the capture <br/>limit has not been reached"| v6
```

The session ignores canceled completed requests and defers the remaining processing to the event loop. During processing, it calculates FPS from the first buffer's timestamp, reads each buffer's sequence and bytes used per plane, and prints request metadata if the option is enabled. If the sink's processRequest returns false, normal completion handling does not requeue the request immediately. Instead, sinkRelease attempts reuse when the requestProcessed signal connected at startup arrives. If there is no sink or it returns true, and the capture limit has not been reached, the normal path attempts reuse immediately. Check the sink implementation to determine when it actually emits the signal.

## Capture and submission counts have separate limits

When the capture limit is reached, normal completion handling signals completion and returns. A separate queue limit also applies to submission attempts on the release path.

```mermaid
flowchart TB
  v1["Increment completion count <br/>after sink processing"]
  v2["Capture limit reached"]
  v3["Emit captureDone and return"]
  v4["Reuse after sink release"]
  v5["Check queue limit"]
  v6["Attempt camera submission"]
  v1 -->|"Continue when a nonzero <br/>limit is reached"| v2
  v2 -->|"Signal completion"| v3
  v4 -->|"Check before submission"| v5
  v5 -->|"Allow if the limit is 0 or <br/>has not been reached"| v6
```

Even if the sink holds the request, the session increments the completion count after sink processing and result output. When a nonzero capture limit is reached, it emits captureDone and returns from normal completion handling. If the sink later sends a release signal, sinkRelease attempts reuse and calls the queue function without checking the completed capture count, but it does not submit to the camera if the queue count is at or above the limit. A limit of 0 disables both limit checks. The queue count increments before the camera submission call, so it cannot be assumed to count successful submissions.

## Request results and controls are cleared even when buffers are retained

ReuseBuffers retains existing stream-to-buffer associations while resetting the request state for the next submission.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["ReuseBuffers"]
  v3["Retain existing buffer <br/>associations"]
  v4["Reset controls and result <br/>metadata"]
  v5["Fence path"]
  v6["Default and buffer <br/>reassociation"]
  v1 -->|"Reset for reuse"| v2
  v2 -->|"Retain associations"| v3
  v2 -->|"Clear previous values"| v4
  v5 -->|"Consider reassociating with <br/>the required fences"| v6
```

Treating the request and its buffers as having the same state cannot explain how existing buffers are reused while previous controls and result metadata are cleared. New buffers do not appear in an empty buffer map, and whether the buffers' own frame metadata is cleared has not been verified here. The specification says not to use this flag with fences, so consider resetting with Default and reassociating the buffers with the required fences. If a previous fence remains on a buffer, it must first be retrieved. Controls needed for the next submission must be prepared again. If the session has a script and the queue limit has not been exceeded, it merges the values corresponding to the current queue count. See the IPA exchange in the next chapter to learn how each frame's settings and results are produced.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-9"></a>

ForDeveloper

# Why look up sensor control history after the image buffer is ready?

Review copy

## Work remaining after the buffer is ready

Even after an image buffer is ready, the sensor control values and result metadata for that frame can still be processed.

```mermaid
flowchart TB
  v1["Non-cancelled RAW image"]
  v2["Sensor control history"]
  v3["IPA processing"]
  v4["Request metadata"]
  v1 -->|"Looks up by sequence"| v2
  v2 -->|"Passes retrieved values"| v3
  v3 -->|"Links by frame number"| v4
```

It is easy to assume that all processing is complete once a buffer is filled. But rkisp1 uses the sequence of a non-cancelled RAW image buffer to look up control history and pass it to the IPA, then merges the metadata emitted by the IPA into the corresponding request. This shows why buffer readiness and request completion are distinct events.

## How is the IPA prepared?

The manager finds a module by name and version range, then selects a proxy based on signature validity.

```mermaid
flowchart TB
  v1["Name and version"]
  v2["Matching module"]
  v3["Threaded proxy"]
  v4["Isolated proxy"]
  v5["Creation failure"]
  v1 -->|"Finds a matching module"| v2
  v1 -->|"Returns if no module exists"| v5
  v2 -->|"Creates if the signature is <br/>valid"| v3
  v2 -->|"Creates if the signature is <br/>invalid"| v4
  v3 -->|"Returns if the proxy is <br/>invalid"| v5
  v4 -->|"Returns if the proxy is <br/>invalid"| v5
```

The IPA provides a common interface and a C linkage creation entry point, which the rkisp1 module uses to create its IPA. rkisp1 requests version 1 and connects callbacks for sensor controls, parameter completion, and metadata. Loading fails if creation or initialization fails. The provided scope does not reveal how searching and signature verification work internally, the call chain from the pipeline to the manager, or the actual thread or process boundaries of each proxy.

## Requests follow different paths for RAW and non-RAW

The pipeline passes the frame number and request controls to the IPA, then prepares buffers according to whether the request is RAW.

```mermaid
flowchart TB
  v1["Request and frame number"]
  v2["IPA frame context"]
  v3["Non-RAW parameter <br/>calculation"]
  v4["Non-RAW statistics buffer <br/>queue"]
  v5["Ready non-RAW statistics"]
  v6["RAW image buffer queue"]
  v7["Ready RAW image"]
  v8["Sensor control history"]
  v9["IPA statistics processing"]
  v10["Metadata processing marked <br/>complete"]
  v1 -->|"Passes controls and <br/>allocates context"| v2
  v1 -->|"Requests calculation with a <br/>buffer cookie for non-RAW"| v3
  v3 -->|"Queues after calculation if <br/>parameter queueing succeeds"| v4
  v4 -->|"Statistics buffer becomes <br/>ready"| v5
  v1 -->|"Queues image path buffers <br/>directly for RAW"| v6
  v6 -->|"Image buffer becomes ready"| v7
  v5 -->|"Looks up by sequence if not <br/>cancelled"| v8
  v7 -->|"Looks up by sequence if not <br/>cancelled"| v8
  v8 -->|"Passes retrieved values <br/>with frame number"| v9
  v5 -->|"Passes statistics cookie if <br/>not cancelled"| v9
  v7 -->|"Passes identifier 0 if not <br/>cancelled"| v9
  v5 -->|"Marks complete if cancelled"| v10
  v7 -->|"Marks complete if cancelled"| v10
```

The IPA allocates a frame context for the supplied number. For non-RAW, once parameter calculation finishes, the pipeline queues the parameter buffer first and queues the statistics and image buffers only if that succeeds. When a non-cancelled statistics buffer is ready, the pipeline uses its sequence to look up delayed control history and passes it to processStats along with the corresponding frame number and statistics buffer cookie. For RAW, it queues existing image path buffers directly instead of calculating parameters. When a non-cancelled buffer is ready, it passes the history retrieved using the image sequence along with the frame number and identifier 0. In either case, if the buffer is cancelled, it marks metadata processing complete without calling statistics processing.

## Why are both a frame number and a sequence needed?

The frame number links requests and results, while the device sequence is used to look up sensor control history.

```mermaid
flowchart TB
  v1["Frame number"]
  v2["Request and IPA context"]
  v3["Buffer sequence"]
  v4["Sensor control history"]
  v5["Non-RAW statistics cookie"]
  v6["Mapped statistics buffer"]
  v7["IPA statistics processing"]
  v1 -->|"Links request and result"| v2
  v3 -->|"Looks up history for a <br/>non-cancelled buffer"| v4
  v5 -->|"Identifies the buffer for <br/>non-RAW"| v6
  v4 -->|"Passes retrieved values"| v7
  v6 -->|"Provides statistics for <br/>non-RAW"| v7
  v1 -->|"Specifies the frame to <br/>process"| v7
```

The frame number passed to non-RAW statistics processing comes from the request information found through the buffer. This passed value does not change even when the current frame number is updated to exceed the device sequence. For non-RAW, the IPA accesses the statistics buffer mapped by the cookie. For RAW, it leaves the statistics pointer null, so it does not read a statistics buffer using identifier 0. Treating the frame number and sequence as one value cannot explain both result association and control history lookup when they differ.

## Sensor control and metadata paths

Sensor controls emitted by the IPA go to the delayed control queue, while metadata is merged into the corresponding request.

```mermaid
flowchart TB
  v1["IPA algorithm processing"]
  v2["Sensor control values"]
  v3["Delayed control queue"]
  v4["Result metadata"]
  v5["Corresponding request"]
  v1 -->|"Emits first after processing"| v2
  v2 -->|"Pipeline enqueues"| v3
  v1 -->|"Emits after sensor controls"| v4
  v4 -->|"Finds by frame number and <br/>merges"| v5
```

The IPA records values extracted from the supplied sensor controls in the corresponding frame context and runs the active algorithms. In a RAW configuration, algorithms that do not support RAW are disabled. The pipeline's sensor control callback neither uses the frame argument nor checks the queue insertion result, so the controls cannot be assumed to have been accepted. Treating both outputs as immediately applied would make it difficult to explain how metadata is linked to a request and how controls are written to the sensor according to their individual delays.

## Does a history lookup prove actual sensor application?

Delayed control history returns values stored for a sequence; it does not read the sensor again.

```mermaid
flowchart TB
  v1["Per-sensor control delays"]
  v2["Frame start"]
  v3["Control value writes"]
  v4["Device sequence"]
  v5["Stored history"]
  v6["Actual sensor application"]
  v1 -->|"Determines write timing for <br/>each control"| v3
  v2 -->|"Triggers writes of updated <br/>values"| v3
  v4 -->|"Looks up history accounting <br/>for maximum delay"| v5
  v5 -->|"Requires separate <br/>verification of a match"| v6
  v3 -->|"Affects application <br/>depending on write success <br/>and sensor delay"| v6
```

When the camera is created, delayed controls are configured with per-sensor delays, and writes are connected to frame start. Updated values are written in groups according to the difference between each control's delay and the maximum delay. A prioritized VBLANK is written separately first. Lookup uses the position obtained by subtracting the maximum delay from the sequence, or 0 if the result is negative. The documentation specifies sufficient request queue depth as a condition for application and requires avoiding reads of values that are too old in the 16-slot history. The history can be considered representative of actual applied values only if event delivery and sensor delays match the model and writes succeed. A TODO also remains to account for internal sensor delay in the frame number used when the IPA emits controls.

## Frame state to examine next

In the next chapter, see how the frame state and measurements passed to the IPA are used for automatic exposure processing.

To assess actual sensor application, check frame start event delivery, per-sensor delays, device write results, and sufficient request queue depth together.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-10"></a>

ForDeveloper

# Are frames without a histogram still processed for automatic exposure?

Review copy

## Processing is called even without statistics

Frames without a histogram still undergo automatic exposure processing.

```mermaid
flowchart TB
  v1["Frame statistics"]
  v2["Both statistics present"]
  v3["Missing statistics or <br/>pointer"]
  v4["Common processing with <br/>measurement arguments"]
  v5["Common processing without <br/>optional measurement <br/>arguments"]
  v1 -->|"Applies when both AEC and <br/>histogram statistics are <br/>present"| v2
  v1 -->|"Applies when either <br/>statistic or a pointer is <br/>missing"| v3
  v2 -->|"Passes measurements and <br/>frame sensor values"| v4
  v3 -->|"Calls processing without <br/>optional measurement <br/>arguments"| v5
```

You might expect processing to be skipped when statistics are missing, but rkisp1 calls common processing without optional measurement arguments and records metering mode metadata. When both statistics are present, it constructs inputs from the measurements and frame sensor values. If any RAW stream is present, no statistics buffer is provided and the flag indicating whether automatic operation is allowed is passed as false, but what common processing updates internally in that case has not been verified.

## The roles of common processing and measurement

Common AGC provides the processing interface, and rkisp1 constructs inputs from hardware measurements.

```mermaid
flowchart TB
  v1["Common AGC"]
  v2["rkisp1 measurements"]
  v3["IPU3 measurements"]
  v4["Common processing inputs"]
  v1 -->|"Provides the input interface"| v4
  v2 -->|"Constructs inputs including <br/>the AEC mean and histogram <br/>when both statistics are <br/>present"| v4
  v3 -->|"Constructs inputs from AWB <br/>grid statistics"| v4
```

Common AGC provides configuration, request, preparation, and processing interfaces and state types, while rkisp1 configures measurement windows and weights. Treating these responsibilities as one makes it hard to explain why IPU3, which uses the same interface, constructs inputs from different statistics. This division works when each hardware platform can produce inputs for the interface, but a shared interface does not guarantee identical measurement results.

## Which frame's mode is used?

When both statistics are present, weights are selected using the mode recorded for that frame, even if the currently active metering mode has changed.

```mermaid
flowchart TB
  v1["Session constraints"]
  v2["Current active state"]
  v3["Frame state"]
  v4["Frame metering weights"]
  v5["Common processing"]
  v6["Gain with compression"]
  v7["Gain without compression"]
  v1 -->|"Provides sensor and frame <br/>duration constraints and <br/>whether automatic operation <br/>is allowed"| v5
  v2 -->|"Records the active metering <br/>mode during request <br/>processing"| v3
  v3 -->|"Selects weights using the <br/>recorded mode when both <br/>statistics are present"| v4
  v4 -->|"Includes weights in <br/>measurement inputs when <br/>both statistics are present"| v5
  v3 -->|"Provides frame sensor <br/>exposure when both <br/>statistics are present"| v5
  v3 -->|"Multiplies sensor gain by <br/>frame quantization gain <br/>when compression is enabled"| v6
  v3 -->|"Uses sensor gain when <br/>compression is disabled"| v7
  v6 -->|"Passes the combined gain <br/>when both statistics are <br/>present"| v5
  v7 -->|"Passes sensor gain when <br/>both statistics are present"| v5
  v2 -->|"Provides additional <br/>constraints when both <br/>statistics are present and <br/>WDR is not off"| v5
```

Even if the active mode changes after a metering mode is recorded for a frame, that frame's statistics use the weights for the recorded mode. If the request has no mode, the existing active mode is recorded. The session holds sensor and frame duration constraints and whether automatic operation is allowed, the active state holds current settings, and the frame state holds values for individual frames. This separation supports interpreting measurements when the supplied sensor values match the frame, but additional WDR constraints are selected from the active WDR state at processing time.

## Sensor gain conversion boundary

When a sensor helper is available, it converts the input gain code to a gain and the output gain to a code for sensor control.

```mermaid
flowchart TB
  v1["Input sensor gain code"]
  v2["Frame sensor gain"]
  v3["Output frame gain"]
  v4["Output sensor gain code"]
  v1 -->|"Converts using gain when a <br/>helper is available"| v2
  v1 -->|"Uses the value unchanged in <br/>the common function when no <br/>helper is available"| v2
  v3 -->|"Converts using gainCode <br/>when a helper is available"| v4
  v3 -->|"Converts to uint32#95;t in the <br/>common function when no <br/>helper is available"| v4
```

If sensor helper creation fails, rkisp1 returns -ENODEV during initialization. Conversion without a helper is a fallback path in the common function. Exposure is passed as an integer, and the output control list also includes vertical blanking, but input extraction does not read it. Sensor-specific conversion formulas and round-trip accuracy have not been verified. Check sensor control delays and the application path directly to determine whether values passed to a frame match the values actually applied, then see the next chapter for how buffers and requests are connected in different usage environments.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-11"></a>

ForDeveloper

# Why a fence returns after a buffer is added to a request

Review copy

## Do buffers and fences finish together?

In Android Direct, a remaining fence can return with the result even after a buffer is attached to a request.

```mermaid
flowchart TB
  v1["Android Direct buffer"]
  v2["Common request"]
  v3["Valid acquire fence"]
  v4["Frame buffer"]
  v5["Result release fence"]
  v1 -->|"Creates a frame buffer"| v4
  v2 -->|"References it on successful <br/>addition"| v4
  v3 -->|"Moves to it on successful <br/>addition"| v4
  v4 -->|"Returns any remaining fence"| v5
```

It is easy to assume that adding a buffer makes the request own and handle all associated resources. But the common request references the buffer, so the caller must keep it valid until the completion callback. Even after a valid fence is added successfully, it returns in the result if it remains.

## How does each environment represent requests?

Android uses a request descriptor, while GStreamer uses pads and a request wrapper to connect to the common request.

```mermaid
flowchart TB
  v1["Android device open"]
  v2["Request descriptor"]
  v3["Common request"]
  v4["GStreamer pad"]
  v5["Request wrapper"]
  v1 -->|"Manages request state after <br/>a successful device open"| v2
  v2 -->|"Owns the request"| v3
  v4 -->|"Provides streams and buffers"| v5
  v5 -->|"Owns the request"| v3
```

Android HAL initialization initializes the manager without opening a camera. A separate successful device open returns the camera3 device's common member. The descriptor stores the frame number and per-stream buffer and result state. GStreamer has an always-present src pad and a requestable src\_%u pad, and returns an error if request creation fails. How Android request fields are populated and the GStreamer element's full startup path are not established here.

## Conditions for Direct attachment

Android Direct adds a frame buffer, whose lifetime is managed by the descriptor, to the request along with its stream. If the addition succeeds, it moves a valid acquire fence to the buffer.

```mermaid
flowchart TB
  v1["Android buffer handle"]
  v2["Descriptor#39;s frame buffer"]
  v3["Common request"]
  v4["Valid acquire fence"]
  v5["Rejected addition"]
  v1 -->|"Creates a frame buffer from <br/>dmabuf"| v2
  v3 -->|"References it on successful <br/>addition"| v2
  v4 -->|"Moves to it on successful <br/>addition"| v2
  v3 -->|"Rejects invalid or <br/>duplicate streams and other <br/>cases"| v5
```

The common request attaches one buffer per stream but does not own the buffer. Treating request attachment and descriptor lifetime management as one responsibility therefore fails to explain who keeps the buffer alive until completion. If the fence is invalid, it is not set on the buffer even if the addition succeeds. A null stream, a buffer with an existing fence, or a duplicate stream is rejected, and this Android call site does not check the return value.

## Where does a remaining fence go?

When a Direct request completes, any fence remaining on the frame buffer passes through the descriptor to the result as its release fence.

```mermaid
flowchart TB
  v1["Frame buffer"]
  v2["Descriptor"]
  v3["Result buffer"]
  v4["No remaining fence"]
  v1 -->|"Retrieves and restores any <br/>remaining fence"| v2
  v2 -->|"Transfers ownership of the <br/>remaining fence"| v3
  v1 -->|"Restores nothing if no <br/>fence remains"| v4
```

If valid fences are present, the request is queued to the device after all buffer fences signal; an unsignaled fence causes the request to fail on timeout. The completion path retrieves any remaining fence and sets the result buffer's acquire fence to -1. If no fence remains, there is nothing to restore. Fence handling in Internal and Mapped cannot be determined from this Direct example alone.

## GStreamer detachment and cleanup

GStreamer uses the frame buffer's cookie to find and detach the GstBuffer, while the wrapper cleans up references left in the request map.

```mermaid
flowchart TB
  v1["Pad#39;s GstBuffer"]
  v2["Frame buffer cookie"]
  v3["Common request map"]
  v4["Detached GstBuffer"]
  v5["Wrapper cleanup of <br/>remaining references"]
  v1 -->|"Links via a pointer"| v2
  v3 -->|"Stores the buffer on <br/>successful addition"| v2
  v2 -->|"Finds by stream, clears the <br/>cookie, and returns the <br/>buffer"| v4
  v3 -->|"Cleans up remaining cookies <br/>when the wrapper is <br/>destroyed"| v5
```

If a buffer cannot be obtained from the pad pool, an error is returned without queuing the request. Detachment returns nullptr if the stream has no buffer. When addition succeeds, detachment clears the buffer's cookie, and remaining buffers are unreferenced when the wrapper is destroyed. However, the cookie is set without checking the addition's return value, so cleanup after a failed addition is not established. The initial acquisition of the buffer reference and the buffer's delivery and lifetime after detachment also need verification.

## What to check next

After checking the lifetime and fences of attached buffers, examine how each environment handles completed requests and results.

In particular, check Android's full request and internal buffer return paths and GStreamer's buffer delivery path after detachment to determine how the attachments examined in this chapter lead to completion handling.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-12"></a>

ForDeveloper

# Why Hasn't the Completion Notification Arrived After the Last Buffer Was Filled?

Review copy

## Completed Requests Wait Their Turn

A request completion notification may not arrive immediately, even after the last buffer is filled.

```mermaid
flowchart TB
  v1["Last buffer complete"]
  v2["Explicit request completion"]
  v3["Earlier request pending"]
  v4["Completion notification"]
  v1 -->|"Does not automatically <br/>complete"| v2
  v2 -->|"Notifies in submission order"| v4
  v3 -->|"Delays notification of <br/>later requests while pending"| v4
```

Although all buffers are complete, the handler must explicitly complete the request. A completed request waits for notification if an earlier submitted request is pending; Camera emits the completion signal when its turn comes. Canceled requests can also be notified, so the signal alone does not establish that capture succeeded or that environment-specific post-processing is complete.

## Android Stores Settings and Results Separately

The Android request descriptor stores input settings and result metadata in separate fields.

```mermaid
flowchart TB
  v1["Request descriptor"]
  v2["Input settings"]
  v3["Result metadata"]
  v4["Single-value setEntry"]
  v5["Update existing tag"]
  v6["Add missing tag"]
  v1 -->|"Stores by value"| v2
  v1 -->|"Stores through a separate <br/>unique pointer"| v3
  v2 -->|"Provides metadata operations"| v4
  v3 -->|"Provides metadata operations"| v4
  v4 -->|"Updates if the tag for a <br/>single arithmetic or enum <br/>value exists"| v5
  v4 -->|"Adds if the tag for a <br/>single arithmetic or enum <br/>value is absent"| v6
```

Treating settings and results as one state makes it hard to tell whether a value for the same tag is an input or a result. When setEntry receives a single arithmetic or enum value, it updates an existing tag with updateEntry or adds a missing tag with addEntry. Add and update overloads exist for arrays and containers, but the same automatic branching has not been confirmed. Separate fields alone do not reveal how tags are converted or how results are generated and delivered.

## Scope of Protection for Pending Post-Processing

Android tracks streams requiring post-processing in a map and designates a mutex to protect it.

```mermaid
flowchart TB
  v1["Pending post-processing map"]
  v2["Streams requiring <br/>post-processing"]
  v3["streamsProcessMutex#95;"]
  v1 -->|"Tracks"| v2
  v3 -->|"Is designated to protect"| v1
```

Result metadata represents result information, while the pending map represents streams requiring post-processing. The same protection designation is not attached to settings, result metadata, or completion state. The declaration alone does not establish whether locks are actually acquired or the order of post-processing.

## How Does GStreamer Hand Off Completed Requests?

GStreamer queues a completed request if it matches and has not been canceled, then resumes the streaming task.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["Front wrapper in submission <br/>queue"]
  v3["Match check after unlock"]
  v4["Matched and not canceled"]
  v5["Mismatch or cancellation"]
  v6["Completion queue insertion"]
  v7["Unlock"]
  v8["Task resumption"]
  v1 -->|"Reads metadata and dequeues <br/>the wrapper under lock#95;"| v2
  v2 -->|"Releases the lock and <br/>checks for a match"| v3
  v3 -->|"Proceeds if matched and not <br/>canceled"| v4
  v3 -->|"Does not enqueue if <br/>mismatched or canceled"| v5
  v4 -->|"Enqueues under a separate <br/>lock#95; acquisition"| v6
  v6 -->|"Releases the lock after <br/>insertion"| v7
  v7 -->|"Calls gst#95;task#95;resume after <br/>unlocking"| v8
```

When submitting a request, camera submission and wrapper insertion occur under the same lock\_ acquisition. The callback reads metadata and removes the front wrapper under the lock, then releases the lock and checks whether the requests match. Submission-order notification on the common path supports matching against the front wrapper, but the code does not check the submission return value and accesses the front before checking whether the queue is empty. It therefore does not guarantee a match if submission fails or other submitters are present.

## What the Empty Queue Return Value Means

Even if processRequest returns -ENOBUFS, it may have processed one request during that call.

```mermaid
flowchart TB
  v1["Completion queue check"]
  v2["Queue initially empty"]
  v3["One request dequeued"]
  v4["Pad processing outside lock"]
  v5["Immediate -ENOBUFS"]
  v6["-ENOBUFS after processing"]
  v7["Other return value"]
  v1 -->|"Detects an initially empty <br/>queue"| v2
  v2 -->|"Returns without processing <br/>pads"| v5
  v1 -->|"Dequeues under lock#95; if a <br/>request is available"| v3
  v3 -->|"Releases the lock and <br/>processes"| v4
  v4 -->|"Returns if the queue is <br/>empty immediately after <br/>dequeue and no other error <br/>occurs"| v6
  v4 -->|"Returns according to <br/>conditions if requests <br/>remain or processing fails"| v7
```

If the queue is initially empty, the function returns -ENOBUFS immediately. If it dequeues the last request, it returns the same value after per-pad processing even if no other error occurs. If requests remain in the queue after dequeue and processing succeeds, it can return 0; buffer acquisition or copy failures can lead to -EPIPE. Pad processing takes place outside the lock, consistent with the rule against holding lock\_ when calling other graph elements. When both locks are needed, stream_lock is acquired before lock\_.

## What to Check After Notification

After receiving a completion signal, check the request status and any remaining processing in the relevant environment separately.

The exact notification timing, handler-specific conditions for calling completion, and actual Android post-processing order are not established here. Check the relevant handler's completion call conditions and the Android post-processing implementation. For GStreamer, check whether a callback occurs if submission fails, whether it is synchronous, which threads are involved, and whether other submitters exist.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
