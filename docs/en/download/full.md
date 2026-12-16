# libcamera Design Document · Whole document

12 pages

- **Analyzed source commit**: `cc00c9690257ca82f311a62af3a7c5d7056cfe3b`
- **Source site**: [https://ttolsun.github.io/libcamera-sdd/en/](https://ttolsun.github.io/libcamera-sdd/en/)

This file combines every page of the site into one copy. Code and documents changed after it was made are not included, so check the analyzed source commit. Automated checks such as citation checks are not human review approval. Each page ends with its generation and review record.

## Contents

1. Start Here

   1. [How capture requests are processed across cameras](#doc-1)
   2. [Why is there no request completion notification after the last buffer is filled?](#doc-2)
2. ForVendor

   1. [Why can the preference list prevent a handler from being found when a camera is connected?](#doc-3)
   2. [Why try Raw when you expected a preview?](#doc-4)
   3. [Why is a RAW request validated at a different size?](#doc-5)
3. ForDeveloper

   1. [Why does the device still need preparation when capture buffers already exist?](#doc-6)
   2. [In what order do requests complete after submission to the device?](#doc-7)
   3. [Why isn't a completed capture request immediately requeued?](#doc-8)
   4. [Why look up sensor control history again after the image buffer is ready?](#doc-9)
   5. [Why does brightness flicker when switching from auto exposure to manual?](#doc-10)
   6. [Why a fence can return after a buffer is added to a request](#doc-11)
   7. [How do Android and GStreamer handle completed requests and results?](#doc-12)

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

1. [Why is there no request completion notification after the last buffer is filled?](#doc-2)
2. [Why can the preference list prevent a handler from being found when a camera is connected?](#doc-3)
3. [Why try Raw when you expected a preview?](#doc-4)
4. [Why is a RAW request validated at a different size?](#doc-5)
5. [Why does the device still need preparation when capture buffers already exist?](#doc-6)
6. [In what order do requests complete after submission to the device?](#doc-7)
7. [Why isn't a completed capture request immediately requeued?](#doc-8)
8. [Why look up sensor control history again after the image buffer is ready?](#doc-9)
9. [Why does brightness flicker when switching from auto exposure to manual?](#doc-10)
10. [Why a fence can return after a buffer is added to a request](#doc-11)
11. [How do Android and GStreamer handle completed requests and results?](#doc-12)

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

# Why is there no request completion notification after the last buffer is filled?

Review copy

## Buffer completion and request completion are different

During capture, the request completion notification may not arrive immediately after the last buffer is filled.

```mermaid
flowchart TB
  v1["Last buffer completion"]
  v2["Handler request completion"]
  v3["Application completion <br/>notification"]
  v1 -->|"Does not automatically <br/>complete"| v2
  v2 -->|"Triggers when explicitly <br/>completed"| v3
```

It is easy to expect the request to complete automatically when all buffers are done, but the handler must explicitly complete the request before the common camera interface emits a completion signal. Treating the two completions as the same event cannot explain why the last buffer is done while the request remains incomplete.

## Explicit completion for metadata and completion order

Previously, a request completed automatically when its last buffer finished. As a result, handlers could not delay completion while waiting for all metadata or guarantee that requests completed in queue order.

To address this, handlers were changed to complete requests explicitly, and methods were added to the base class to help complete buffers and requests. Handlers must still call completeRequest() after finishing any necessary work following the last buffer. This gives them an opportunity to wait for metadata and manage completion order, but each handler must perform the necessary work.

```mermaid
flowchart TB
  v1["Last buffer completion"]
  v2["Previous automatic <br/>completion"]
  v3["Opportunity to handle <br/>metadata and ordering"]
  v4["Explicit handler completion"]
  v1 -->|"Completes automatically in <br/>the previous approach"| v2
  v1 -->|"Allows handling before <br/>explicit completion"| v3
  v3 -->|"Completes after necessary <br/>work"| v4
```

Explicit completion does not always mean a delay. When it was introduced, the three existing handlers completed requests as soon as the buffers completed because they did not need more complex processing.

## Common responsibilities and handler responsibilities

The application uses Camera to manage configurations and requests, while the associated PipelineHandler implements hardware-specific processing.

```mermaid
flowchart TB
  v1["Application"]
  v2["Camera"]
  v3["Associated handler"]
  v4["Hardware-specific <br/>implementation"]
  v1 -->|"Uses the common interface"| v2
  v2 -->|"Holds the handler"| v3
  v3 -->|"Delegates configuration and <br/>device request processing"| v4
```

Camera provides configuration generation and application, request creation and submission, start and stop operations, and completion signals. The handler provides implementation points for configuration generation and application, buffer export, and device request processing. It also handles request registration and common queue processing. This boundary lets applications use the same interface while delegating camera-specific processing to the associated handler.

## When is an rkisp1 configuration applied?

A stream configuration generated by rkisp1 is applied by the handler only when validation returns exactly Valid.

```mermaid
flowchart TB
  v1["Role-based rkisp1 <br/>configuration"]
  v2["Configuration validation"]
  v3["Valid"]
  v4["Adjusted or Invalid"]
  v5["Handler configuration <br/>application"]
  v6["Configuration review"]
  v1 -->|"Validates"| v2
  v2 -->|"Returns Valid if valid"| v3
  v2 -->|"Returns Adjusted or Invalid"| v4
  v3 -->|"Applies in an allowed state"| v5
  v4 -->|"Rejects this application <br/>attempt"| v6
```

The rkisp1 handler generates a configuration from paths selected for the requested roles and configures the sensor and pipeline when applying it. When Camera is in a state that allows configuration, a validation result of Adjusted prevents that call from applying the configuration even if the values were changed to feasible ones. The application must decide whether to accept the adjusted values or try others. Invalid means automatic adjustment is not possible. A handler application error or a missing stream association after application also prevents successful configuration.

## How is request completion determined?

Even though the common interface handles request creation and submission, the handler must explicitly complete the request after the last buffer.

```mermaid
flowchart TB
  v1["Request creation and <br/>registration"]
  v2["Request submission checks"]
  v3["Handler request processing"]
  v4["Last buffer completion"]
  v5["Explicit request completion"]
  v6["Completion signal"]
  v1 -->|"Checks on submission"| v2
  v2 -->|"Processes valid requests"| v3
  v3 -->|"Handles buffer completion"| v4
  v4 -->|"Does not automatically <br/>complete the request"| v5
  v5 -->|"Notifies on completion"| v6
```

Camera creates requests in the Configured or Running state and registers them with the handler, but registration alone does not submit them to the device. On submission, it checks that the camera is Running, the request belongs to the camera, and the request’s buffers and active streams meet the submission requirements. The handler separates common request processing from hardware-specific device request processing. Even after the last buffer completes, the handler must explicitly complete the request, and a completion signal does not always mean capture succeeded. Next, see how a handler is selected for a connected device.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`b2c06cf40975`](https://github.com/TTolsun/libcamera-sdd/commit/b2c06cf40975398eb56be74fa3cd5d1b7b13cb50)

Automated checks only. Human review pending.

<a id="doc-3"></a>

ForVendor

# Why can the preference list prevent a handler from being found when a camera is connected?

Review copy

## Connected devices can be excluded from matching

Even with a camera connected, the manager does not try factories outside the preference list if it cannot find the corresponding factory in the list.

```mermaid
flowchart TB
  v1["Device enumeration succeeds"]
  v2["Preference list present"]
  v3["Try found factories only"]
  v4["No preference list"]
  v5["Try all factories"]
  v1 -->|"Follows this path if a list <br/>exists"| v2
  v2 -->|"Limits attempts to list <br/>order"| v3
  v1 -->|"Follows this path if no <br/>list exists"| v4
  v4 -->|"Selects all registered <br/>factories"| v5
```

You might expect every handler to check a connected device, but when a list exists, the manager looks up names in order, tries only known factories, and skips unknown names. It does not fall back to all factories if the list is empty or none of the names are found. If it cannot create an enumerator or device enumeration fails, this initialization path exits before matching.

## How does a name lead to an implementation?

A factory links a selectable name to the concrete handler type it creates.

```mermaid
flowchart TB
  v1["Manager"]
  v2["rkisp1 name"]
  v3["rkisp1 factory"]
  v4["rkisp1 handler"]
  v1 -->|"Looks up the name if listed"| v2
  v2 -->|"Selects the factory if found"| v3
  v3 -->|"Creates the handler"| v4
```

rkisp1 uses a registration macro to link its name to its handler type, and the manager delegates creation to the factory it finds. If the manager had to know device requirements itself, the selection logic would also need to know the requirements for each new piece of hardware. At this boundary, the handler can check its own requirements. The process for adding factories to the list and the internals of name lookup are not shown here.

## rkisp1 matching and camera registration

When the manager passes in the enumerator, the rkisp1 handler checks its device requirements and requests camera registration.

```mermaid
flowchart TB
  v1["Manager"]
  v2["rkisp1 handler"]
  v3["Required devices and <br/>initialization"]
  v4["Sensor Camera"]
  v5["Manager camera list"]
  v1 -->|"Passes the enumerator and <br/>requests matching"| v2
  v2 -->|"Checks requirements"| v3
  v2 -->|"Requests registration if <br/>requirements are met and <br/>creation succeeds"| v4
  v4 -->|"Adds the camera if the <br/>manager does not reject a <br/>duplicate ID"| v5
```

rkisp1 returns a successful match after obtaining the required media devices, checking the hardware revision and required initialization, and successfully creating at least one camera from the connected sensors. Matching fails if it cannot obtain the required devices, initialization fails, or camera creation fails for every sensor. The manager adds cameras without duplicate IDs to its list and emits cameraAdded, but this excerpt does not show the internal path by which registration requests reach the manager or how failures propagate.

## Successful factories are retried

The manager creates a new handler from a factory after a successful match and tries again; a failed match ends the loop for that factory.

```mermaid
flowchart TB
  v1["Selected factory"]
  v2["New handler match"]
  v3["Retry same factory"]
  v4["End factory loop"]
  v5["Device added signal"]
  v1 -->|"Creates a handler and <br/>attempts a match"| v2
  v2 -->|"Continues on success"| v3
  v3 -->|"Repeats with a new instance"| v2
  v2 -->|"Ends the loop on failure"| v4
  v5 -->|"Restarts matching after <br/>successful initialization"| v1
```

For example, if the manager finds rkisp1 in the preference list and the first match succeeds, it tries a new instance from the same factory. If the first match fails, it makes no further attempts with that factory. If a device is added after successful initialization, the manager invokes the same matching process again, but this loop alone does not establish how devices are prevented from being selected again or guarantee the termination conditions for all handlers. Without a list, the per-factory loop is the same, but it covers all registered factories.

## Why the manager's handler reference was removed

Previously, the manager's pipes\_ vector held references to handlers, so a handler could remain alive until manager cleanup even after its cameras disappeared. One report documented that a driver directory remained after a UVC camera was unbound while the manager was running and disappeared only when the manager was stopped.

The pipes\_ vector was removed instead of changing the manager to release its reference when a camera disconnected. Cameras were already registered directly with the manager and held strong references to their respective handlers. The diagram compares the reference relationships before and after the change.

```mermaid
flowchart TB
  v1["Manager before change"]
  v2["Camera before change"]
  v3["Handler before change"]
  v4["Manager after change"]
  v5["Camera after change"]
  v6["Handler after change"]
  v1 -->|"Registers the camera"| v2
  v1 -->|"References the handler <br/>through pipes#95;"| v3
  v2 -->|"Holds a strong reference"| v3
  v1 -->|"Removes pipes#95;"| v4
  v4 -->|"Registers the camera"| v5
  v5 -->|"Holds a strong reference"| v6
```

The current matching function holds the handler it creates in a local shared pointer, and cameras are registered separately with the manager. Historical records indicate that the handler can be destroyed when the last camera is destroyed, but the provided current source alone does not establish whether the driver directory is removed after a UVC unbind.

## What to check next

If the camera you want is not visible, first check whether the preference list contains the corresponding factory name.

If rkisp1 is being tried, also check the required devices, initialization, and conditions for creating cameras from sensors. The next chapter covers which streams can be requested and prepared from a registered Camera.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`e34d3a4f278e`](https://github.com/TTolsun/libcamera-sdd/commit/e34d3a4f278ec8491ce3b710e989fb2083af92f3)

Automated checks only. Human review pending.

<a id="doc-4"></a>

ForVendor

# Why try Raw when you expected a preview?

Review copy

## How a session chooses when roles are omitted

When no capture role is specified, you might expect the session to try only preview, but it also tries Raw if the first candidate does not meet the selection criteria.

```mermaid
flowchart TB
  v1["No role specified"]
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

The session selects the first candidate with an existing configuration whose entry count matches the number of requested roles. Once selected, it does not return to the Raw candidate if option application or pre-validation fails. If roles are specified explicitly, it tries only that combination.

## rkisp1 constraints in the common interface

In rkisp1, explicitly combining Raw with another role causes configuration generation to be rejected, even through the common configuration interface.

```mermaid
flowchart TB
  v1["Specified roles"]
  v2["Raw and another role"]
  v3["Single role or processed <br/>role combination"]
  v4["Generation rejected"]
  v5["Default configuration and <br/>validation"]
  v1 -->|"Can specify together"| v2
  v1 -->|"Can specify"| v3
  v2 -->|"Reject"| v4
  v3 -->|"Reject if the path limit is <br/>exceeded or generation fails"| v4
  v3 -->|"Validate if generation <br/>succeeds"| v5
```

If one path is available, it accepts at most one role; if the self path is available, it accepts at most two. Without a self path, requesting Raw with another role exceeds the path limit before the mixed-role check, and generation can fail even for a single role. Default generation prefers the available main path and validates at the end, but does not check the returned status, so the resulting configuration is not necessarily valid or guaranteed to retain the same path. The combination constraints of other pipelines cannot be determined here.

## Will an adjusted configuration be applied?

Even if the session accepts an adjusted configuration in normal mode, Camera revalidation must return exactly Valid before it requests handler application.

```mermaid
flowchart TB
  v1["Configuration with options <br/>applied"]
  v2["Pre-validation"]
  v3["Camera state check"]
  v4["Stream association reset"]
  v5["Camera revalidation"]
  v6["Handler application"]
  v7["Application succeeded"]
  v8["Stop"]
  v1 -->|"Validate"| v2
  v2 -->|"Request application if <br/>Valid or Adjusted in normal <br/>mode"| v3
  v2 -->|"Stop if Invalid or Adjusted <br/>in strict-formats"| v8
  v3 -->|"Reset if the state check <br/>passes"| v4
  v3 -->|"Stop if the state check <br/>fails"| v8
  v4 -->|"Revalidate after reset"| v5
  v5 -->|"Request application if Valid"| v6
  v5 -->|"Reject if Adjusted or <br/>Invalid"| v8
  v6 -->|"Complete if application and <br/>Stream association checks <br/>succeed"| v7
  v6 -->|"Stop if application fails <br/>or a Stream association is <br/>missing"| v8
```

Adjusted during pre-validation means the configuration has already changed, so revalidation can return Valid after it is accepted in normal mode. In strict-formats, pre-validation stops on Adjusted, and it also stops on Invalid. After passing the state check, Camera resets the Stream associations and revalidates; if revalidation returns Adjusted or Invalid, the call returns -EINVAL. Even if revalidation returns Valid, an error results if handler application fails or a configuration entry lacks a Stream association afterward.

## Choosing adjustments and checking validity at application

The previous check only verified whether the stream configuration was empty, making it difficult to guarantee that a valid configuration reached the pipeline handler if an application modified the defaults. This was a limitation of the previous approach, not a separately documented rejected alternative.

The pipeline handler-backed validate() adjusts invalid configurations and lets the application accept the changes or retry with different parameters. The documented design rationale was to pass a valid configuration to configure() so the handler could rely on its validity.

Some configurations still cannot be adjusted automatically. cam stops on such Invalid configurations, and even if it accepts adjustments in normal mode, Camera::configure() returns -EINVAL if revalidation is not Valid.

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
  v2 -->|"Delegate export if not <br/>already allocated"| v3
  v2 -->|"Stop on duplicate allocation"| v7
  v3 -->|"Call if state, ownership, <br/>and active checks pass"| v4
  v3 -->|"Stop if a check fails"| v7
  v4 -->|"Prepare requests if <br/>allocation succeeds for all <br/>streams"| v5
  v4 -->|"Stop if export fails"| v7
  v5 -->|"Start if request creation <br/>and buffer attachment <br/>succeed"| v6
  v5 -->|"Stop if request creation or <br/>buffer attachment fails"| v7
```

The allocator rejects duplicate allocations, delegates export to Camera, and manages the returned buffers. Camera checks for Configured state access and verifies that the stream belongs to the camera and is active, so selecting a stream in the session alone does not permit export. The contract permits export after configuration and before start, or after stop; buffers returned by the handler must suit requests for that stream and support CPU mapping via dmabuf. cam creates as many requests as the minimum actual allocation count and attaches one buffer per stream to each request. Other applications can supply external buffers for some or all streams and must ensure allocator buffers are not deleted while in use.

## Configuration to examine next

After choosing roles and default paths, see the next chapter for how the sensor and paths constrain formats and sizes.

Even if the main path is preferred by default, the same path is not guaranteed to be selected after validation. See how the selected configuration leads to actual formats and sizes.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`2b1a908b5222`](https://github.com/TTolsun/libcamera-sdd/commit/2b1a908b5222e26317d761a18e91d6ede93b6e16)

Automated checks only. Human review pending.

<a id="doc-5"></a>

ForVendor

# Why is a RAW request validated at a different size?

Review copy

## The requested size can change

If the sensor returns a different size for a RAW request, the stream size can change too.

```mermaid
flowchart TB
  v1["RAW request"]
  v2["No explicit sensor <br/>configuration"]
  v3["Explicit sensor <br/>configuration"]
  v4["Clamped request size"]
  v5["Explicit output size"]
  v6["Sensor size without <br/>configuration"]
  v7["Sensor size with <br/>configuration"]
  v8["Clamp to returned size"]
  v9["Invalid"]
  v1 -->|"Branch if no configuration <br/>exists"| v2
  v1 -->|"Branch if a configuration <br/>exists"| v3
  v2 -->|"Use as the query size"| v4
  v3 -->|"Use as the query size"| v5
  v4 -->|"Query with the selected code"| v6
  v5 -->|"Query with the selected code"| v7
  v6 -->|"Use the returned size"| v8
  v7 -->|"Use if it matches the <br/>explicit output size"| v8
  v7 -->|"Return if it differs from <br/>the explicit output size"| v9
```

The requested size may seem fixed, but the path constrains the stream using the size returned by the sensor. With an explicit sensor configuration, a returned size that differs from the specified output size yields Invalid. The provided scope does not establish which size the sensor will select.

## What do the media device and sensor provide?

The media device queries entities and links, while the sensor provides sizes and formats by code and a control interface.

```mermaid
flowchart TB
  v1["Media device"]
  v2["Entities and links"]
  v3["Sensor factory"]
  v4["Sensor"]
  v5["Formats and controls"]
  v1 -->|"Queries"| v2
  v3 -->|"Receives an entity for <br/>creation"| v2
  v3 -->|"Requests creation"| v4
  v4 -->|"References the entity"| v2
  v4 -->|"Provides"| v5
```

The sensor factory can receive a media entity and request sensor creation. Conflating link discovery with querying sensor capabilities can lead to the mistaken assumption that a link alone reveals supported sizes. The declarations examined do not establish the actual topology or sensor selection order.

## Conditions for creating RAW candidates

If sensor resolution filtering completes normally, each sensor size for a matching code that does not exceed the path's maximum width and height becomes a fixed-size RAW candidate.

```mermaid
flowchart TB
  v1["Video format enumeration"]
  v2["Known mappings and path <br/>limits"]
  v3["Defaults for empty <br/>enumeration"]
  v4["Sensor sizes by code"]
  v5["Fixed-size RAW candidates"]
  v6["Default RAW format"]
  v7["No filtered sizes"]
  v8["Normal result not guaranteed"]
  v1 -->|"Collect known mappings if <br/>results exist"| v2
  v1 -->|"Use if enumeration is empty"| v3
  v3 -->|"Provide formats and limits"| v2
  v2 -->|"Provide matching RAW <br/>formats and maximum size"| v5
  v4 -->|"Add matching sizes within <br/>the limits"| v5
  v2 -->|"Select by matching format <br/>bit count"| v6
  v4 -->|"Provide matching bus codes"| v6
  v4 -->|"Leave empty if sizes are <br/>filtered out for all codes"| v7
  v7 -->|"Access the last element of <br/>an empty list"| v8
```

The path enumerates video formats without specifying a sensor bus code and uses predefined formats and resolution limits if the result is empty. It selects the matching format with the highest bit count as the default RAW format, but does not check whether a size within the limits was added for that code. If filtering leaves no sizes for any code, the code accesses the last element of an empty list, so neither successful candidate generation nor an error return is guaranteed. No external condition preventing this was identified.

## Why fixed resizer limits remain as a fallback

A change that removed fixed limits and relied solely on driver queries caused assertion failures on older kernels and was reverted. According to the record at the time, rkisp1 drivers before Linux 6.4 lacked an ioctl to query limits dynamically. The limits remained zero, leaving the sensor size list empty and causing a subsequent back() call to fail.

To address this, the fixed resizer limits were restored as a fallback while retaining driver queries. Currently, if format enumeration returns no results, the code uses a fixed format list and retains the size limits supplied to the constructor.

The record at the time said it was too early to remove the fixed values because Linux 6.1 was supported until December 2027. The current code still contains a TODO to remove the fixed formats and sizes when long-term support for kernels before 6.4 ends.

## Alternatives for unsupported RAW requests

Depending on the conditions, an unsupported RAW request may be replaced with another RAW format or NV12.

```mermaid
flowchart TB
  v1["Unsupported RAW request"]
  v2["No explicit configuration"]
  v3["Explicit configuration"]
  v4["Supported RAW format <br/>available"]
  v5["No supported RAW format"]
  v6["Valid RAW matching bit depth"]
  v7["No valid RAW matching bit <br/>depth"]
  v8["Alternative RAW format"]
  v9["NV12"]
  v10["Invalid"]
  v1 -->|"Branch if no configuration <br/>exists"| v2
  v1 -->|"Branch if a configuration <br/>exists"| v3
  v2 -->|"Branch if supported RAW <br/>exists"| v4
  v2 -->|"Branch if no supported RAW <br/>exists"| v5
  v4 -->|"May substitute a suitable <br/>format"| v8
  v5 -->|"May switch to NV12"| v9
  v3 -->|"Branch if a matching valid <br/>format exists"| v6
  v3 -->|"Branch if no matching valid <br/>format exists"| v7
  v6 -->|"May substitute"| v8
  v7 -->|"Return"| v10
```

Path validation checks the RAW codes supported by the sensor and, if an explicit sensor configuration exists, its bit depth. If no valid RAW format matching the explicit configuration is found, the result is Invalid. Even a substituted format must pass subsequent size checks and the V4L2 test.

## When the sensor returns a different size

RAW path validation uses the size returned by the sensor as both the minimum and maximum stream size.

```mermaid
flowchart TB
  v1["RAW request"]
  v2["No explicit configuration"]
  v3["Explicit configuration"]
  v4["Query with clamped request"]
  v5["Query with explicit output <br/>size"]
  v6["Returned size without <br/>configuration"]
  v7["Returned size with <br/>configuration"]
  v8["Clamp to returned size"]
  v9["Invalid"]
  v1 -->|"Branch if no configuration <br/>exists"| v2
  v1 -->|"Branch if a configuration <br/>exists"| v3
  v2 -->|"Query with the selected code"| v4
  v3 -->|"Query with the selected code"| v5
  v4 -->|"Sensor returns size"| v6
  v5 -->|"Sensor returns size"| v7
  v6 -->|"Use as minimum and maximum"| v8
  v7 -->|"Use if it matches the <br/>explicit output size"| v8
  v7 -->|"Return if it differs from <br/>the explicit output size"| v9
```

Without an explicit configuration, the query uses the clamped stream request size, so the stream can be adjusted to the returned size even if it differs from the original request. With an explicit configuration, the query uses the specified output size and returns Invalid if the returned size differs. Both cases use the sensor's returned size, but a mismatch with an explicit output size is handled separately.

## Overall configuration validation combines path results

Overall validation first tries available paths without adjustment, then permits adjustment if necessary.

```mermaid
flowchart TB
  v1["Path validation"]
  v2["First attempt without <br/>adjustment"]
  v3["Retry with adjustment"]
  v4["Selected path configuration"]
  v5["Accumulated validation size"]
  v6["Sensor format query"]
  v7["Fallback sensor resolution"]
  v8["Invalid"]
  v1 -->|"Try first"| v2
  v2 -->|"Retry if needed"| v3
  v2 -->|"Select if conditions are met"| v4
  v3 -->|"Select if conditions are met"| v4
  v3 -->|"Return if all paths fail"| v8
  v4 -->|"Accumulate validation sizes"| v5
  v5 -->|"Use the code list and main <br/>path maximum size together"| v6
  v6 -->|"Substitute if the returned <br/>size is null"| v7
```

When using the dewarper, validation does not reject a path solely because it is Adjusted on the first attempt; it checks the dewarper output and buffer conditions. It copies the successful configuration, connects the stream, accumulates path validation sizes, and queries the sensor format. The complete chain applying the stored sensor format and validated stream configuration to the remaining devices has not been confirmed.

## Do the tested and applied values match?

The V4L2 test does not change device settings, and the returned size and format must also be checked after actual application.

```mermaid
flowchart TB
  v1["Path configuration"]
  v2["V4L2 test"]
  v3["Save first plane information"]
  v4["Test failure"]
  v5["Application succeeded"]
  v6["Application failed"]
  v7["Size and fourcc match"]
  v8["Size or fourcc mismatch"]
  v9["Configuration succeeded"]
  v10["-EINVAL"]
  v1 -->|"Request a test"| v2
  v2 -->|"Save stride and frameSize <br/>on success"| v3
  v2 -->|"Return Invalid on failure"| v4
  v1 -->|"Request application and <br/>succeed"| v5
  v1 -->|"Return an error if <br/>application fails"| v6
  v5 -->|"Branch if returned size and <br/>fourcc match"| v7
  v5 -->|"Branch if returned size or <br/>fourcc differs"| v8
  v7 -->|"Complete configuration"| v9
  v8 -->|"Return an error"| v10
```

Even if the test returns a different size or fourcc, path validation saves the first plane's stride and size without copying the returned size or fourcc to the stream configuration or comparing them. After successful application, it returns -EINVAL if the returned size or fourcc differs, but does not compare every plane property. When checking a requested RAW size, inspect the returned size and fourcc, and see the next chapter for how the active path's buffer count is passed to device preparation.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`6e24360d3fc9`](https://github.com/TTolsun/libcamera-sdd/commit/6e24360d3fc91cbeecb4f5cf432cd194bc098618) · [`4c30ed47f656`](https://github.com/TTolsun/libcamera-sdd/commit/4c30ed47f656d67b619470b9091ebf6661b8a778)

Automated checks only. Human review pending.

<a id="doc-6"></a>

ForDeveloper

# Why does the device still need preparation when capture buffers already exist?

Review copy

## Memory allocation and device preparation are separate

Even after cam has allocated capture buffers, the device must separately prepare to accept them.

```mermaid
flowchart TB
  v1["cam frame buffers"]
  v2["Device import preparation"]
  v3["Capture queue"]
  v1 -->|"Provides buffers later"| v3
  v2 -->|"Prepares to manage incoming <br/>buffers"| v3
```

It is easy to assume that allocating buffers also prepares the device, but cam allocates buffers for each stream and attaches them to requests before starting the camera, while the device prepares for import later. Import preparation itself does not allocate frame memory. Treating these as one responsibility cannot explain a state where memory is already allocated but the device is not yet ready to accept it. Some applications provide buffers externally, so cam's allocation sequence does not apply in every case.

## The count passed to an active path

When the main path is active, the pipeline passes the stream's bufferCount to the path, which prepares to import that many buffers.

```mermaid
flowchart TB
  v1["Active main stream"]
  v2["Main path start"]
  v3["Import preparation"]
  v4["Inactive main path"]
  v5["Start call skipped"]
  v6["Existing, active self stream"]
  v7["self path start"]
  v1 -->|"Passes bufferCount"| v2
  v2 -->|"Passes the same count"| v3
  v4 -->|"Skips start"| v5
  v6 -->|"Passes its own bufferCount"| v7
  v7 -->|"Prepares using its own count"| v3
```

The self path likewise passes its stream's count only if the path exists and is active. Sensor size and RAW format support are separate conditions that narrow the configuration candidates earlier; the full process by which those results affect the final stream configuration and device is not established here. When the dewarper is used, separately allocated ISP internal main path buffers use the minimum buffer count, so the passed count does not represent every internal buffer count.

## Why the buffer count is not overwritten with 4

Previously, rkisp1 unconditionally changed bufferCount to 4 when validating a stream configuration. A larger count specified by the user was not preserved, even if they intended to allocate that many frame buffers with FrameBufferAllocator.

To address this, validation was changed to preserve larger user-specified counts while maintaining a minimum of 4. In that change, a count below 4 was adjusted to 4 and the configuration marked adjusted. Currently, active paths prepare imports using each stream's bufferCount.

```mermaid
flowchart TB
  v1["Specified bufferCount"]
  v2["Previous validation"]
  v3["Revised validation"]
  v4["Set to 4"]
  v5["Preserve larger count"]
  v6["Adjust to at least 4"]
  v1 -->|"Uses previous validation"| v2
  v2 -->|"Always overwrites"| v4
  v1 -->|"Uses revised validation"| v3
  v3 -->|"Preserves counts above 4"| v5
  v3 -->|"Marks adjusted below 4"| v6
  v3 -->|"Keeps 4 unchanged"| v4
```

A stream's buffer count does not determine the scale of every operation. Currently, cam creates requests based on the smallest number of buffers allocated to any stream.

## Preparing imports and starting

importBuffers requests the supplied count from the driver using DMABUF and, on success, creates a cache of the same size for associating buffers with indices.

```mermaid
flowchart TB
  v1["Import request"]
  v2["Cache creation"]
  v3["Import failure"]
  v4["Streaming start attempt"]
  v5["Running state"]
  v6["Release preparation <br/>resources"]
  v1 -->|"Creates cache if the driver <br/>request succeeds"| v2
  v1 -->|"Returns failure if a cache <br/>exists or the request fails"| v3
  v2 -->|"Attempts to start after <br/>preparation succeeds"| v4
  v4 -->|"Sets running state if start <br/>succeeds"| v5
  v4 -->|"Calls cleanup if start fails"| v6
```

If import fails, streaming does not start; if starting fails, the prepared resources are released. Starting an already running path returns -EBUSY. When a cache already exists, the import implementation returns -EINVAL, unlike the -EBUSY stated in the comment. This scope does not establish how the requested count maps to actual driver resources or whether success on this path leads to the entire camera starting.

## When do buffers return?

When an actual buffer is queued to the capture device, the device can fill it with data and return it.

```mermaid
flowchart TB
  v1["Actual buffer"]
  v2["Queue buffer"]
  v3["Capture device"]
  v4["Dequeue attempt"]
  v5["Returned buffer"]
  v6["No buffer"]
  v7["bufferReady"]
  v1 -->|"Provides a buffer"| v2
  v2 -->|"Passes an index and file <br/>descriptor if conditions <br/>are met"| v3
  v3 -->|"Can return a filled buffer"| v4
  v4 -->|"Can return a buffer"| v5
  v4 -->|"Can return null"| v6
  v5 -->|"Emits a notification"| v7
```

queueBuffer obtains an index from the cache and passes DMABUF file descriptors, but cannot queue the buffer if stopping is in progress, the cache is absent, or plane count and contiguity requirements are not met. If dequeueBuffer returns null, bufferReady is not emitted. A buffer notification alone does not establish that the request has completed.

## Stopping and what to check next

A running path attempts to stop streaming, then releases buffer management resources.

```mermaid
flowchart TB
  v1["Running path"]
  v2["Stop attempt"]
  v3["Release buffer management"]
  v4["Clear running state"]
  v5["Path not running"]
  v6["Immediate return"]
  v1 -->|"Attempts to stop streaming"| v2
  v2 -->|"Calls cleanup regardless of <br/>success"| v3
  v3 -->|"Clears running state after <br/>cleanup"| v4
  v5 -->|"Returns without action when <br/>stop is called"| v6
```

Resource cleanup is called even if streamOff fails, so this flow alone cannot guarantee that streaming stopped successfully. When request completion is reported after the last buffer is filled is a separate question. The next chapter examines the conditions for submitting a request and for completing it after buffer completion.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`521177161a76`](https://github.com/TTolsun/libcamera-sdd/commit/521177161a76949e85a76ddebe0694db7545ae4f)

Automated checks only. Human review pending.

<a id="doc-7"></a>

ForDeveloper

# In what order do requests complete after submission to the device?

Review copy

## Why completion waits after the last buffer finishes

A capture request's completion notification may not arrive immediately after the last buffer finishes.

```mermaid
flowchart TB
  v1["Last buffer completion"]
  v2["Handler request completion"]
  v3["Earlier request still <br/>pending"]
  v4["Application notification"]
  v1 -->|"Does not automatically <br/>complete"| v2
  v2 -->|"Notifies in submission order"| v4
  v3 -->|"Defers until the earlier <br/>request completes"| v4
```

Even when all buffers are complete, the handler must finish any required work and separately complete the request as a whole. If an earlier submitted request is still incomplete, the application notification waits even after this request has been completed.

## What a request contains

A cam session puts a frame's controls and each stream's buffer together in one request.

```mermaid
flowchart TB
  v1["cam request"]
  v2["Control list"]
  v3["Per-stream buffers"]
  v4["Result metadata"]
  v1 -->|"Contains"| v2
  v1 -->|"Associates with each stream"| v3
  v1 -->|"Makes available for <br/>inspection"| v4
```

In a multiple-stream example, the session creates as many requests as the smallest number of buffers allocated to any stream. For each request index, it adds the buffer at that index from each stream. It stops setup if allocation or buffer addition fails; this does not mean every application must include every stream. It submits requests after the camera starts successfully. If a script is present, it merges the controls for the corresponding queue number immediately before submission, overwriting existing values. It does not submit if the capture limit has already been reached. The handler must configure the device so that the request parameters apply to the frame captured into the provided buffers, but the actual timing of their application cannot be determined here.

## When is a submitted request passed to the device?

The handler passes the request at the front of the queue to the device queue function only when the request is ready and the device queue has capacity.

```mermaid
flowchart TB
  v1["Front request"]
  v2["Not ready"]
  v3["Device queue full"]
  v4["Ready with queue capacity"]
  v5["Device queue function"]
  v6["Cancelled request"]
  v1 -->|"Waits until ready"| v2
  v1 -->|"Waits when full"| v3
  v1 -->|"Proceeds when both <br/>conditions are met"| v4
  v4 -->|"Passes through if not <br/>cancelled"| v5
  v4 -->|"Completes without passing <br/>through if already cancelled"| v6
```

For example, when the device queue reaches capacity, the next request remains in the queue. Even when capacity becomes available, a later ready request does not go ahead of an unready request at the front. A readiness signal or request completion can trigger queue processing again, but both conditions are checked again. If the device queue function fails, the request is cancelled and completed. The excerpt does not reveal the full preparation process or every trigger for reprocessing.

## The boundary between buffer completion and request completion

The handler signals and tracks each buffer's completion, then explicitly completes the request as a separate step.

```mermaid
flowchart TB
  v1["Individual buffer completion"]
  v2["Buffer tracking update"]
  v3["Last buffer completion"]
  v4["Additional handler work"]
  v5["Explicit request completion"]
  v1 -->|"Updates after signaling"| v2
  v2 -->|"Checks whether all buffers <br/>are complete"| v3
  v3 -->|"Additional work may be <br/>needed"| v4
  v3 -->|"Does not automatically <br/>complete"| v5
  v4 -->|"Calls after finishing work"| v5
```

completeBuffer signals buffer completion, updates tracking state, and returns whether all buffers are complete. Treating the last buffer's completion and request completion as one event would leave no room to explain the work the handler may need to do afterward. The handler explicitly calls completeRequest, and cancelled requests can also be completed. After completeRequest returns, the handler must not access that request.

## From completion notification to the next check

Even when a request is completed, its notification waits for submission order if an earlier request is still pending.

```mermaid
flowchart TB
  v1["Earlier request pending"]
  v2["Later request completed"]
  v3["Later request notification"]
  v4["cam result output"]
  v1 -->|"Defers until completion"| v3
  v2 -->|"Proceeds in submission order"| v3
  v3 -->|"Proceeds when output <br/>conditions are met"| v4
```

If an earlier request is Pending, notification is held even if a later request completes first. For a completed request that was not cancelled, the cam session prints each buffer's sequence number and the bytes used per plane; it also prints request metadata if the option is enabled. Cancelled requests and requests processed after the capture limit has already been reached return before this output. After checking the completion notification, see the next chapter to learn when the session can reuse the request for capture after reading the results.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.

<a id="doc-8"></a>

ForDeveloper

# Why isn't a completed capture request immediately requeued?

Review copy

## Why wait for buffers after completion?

A completed capture request is not immediately requeued if the sink is still using its buffers.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["Check results"]
  v3["Sink holds request"]
  v4["Awaiting reuse"]
  v1 -->|"Check results if the limit <br/>has not yet been reached"| v2
  v2 -->|"Sink may hold the request"| v3
  v3 -->|"Defer while held"| v4
```

Once the buffers are filled and the request completes, you might expect to capture again immediately. But the sink may hold the request even after the session reads the results, so capture completion and buffer availability must be considered separately. If the capture limit has already been reached when processing begins, the session returns before reading the results.

## Why defer the completion callback to the event loop?

Lengthy processing in the completion callback can block the CameraManager thread, affecting internal camera pipeline processing and real-time performance. The design document recommends avoiding prolonged blocking of this thread.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["CameraManager thread"]
  v3["Event loop"]
  v4["Completed request processing"]
  v1 -->|"Runs on this thread"| v2
  v1 -->|"Defers uncancelled requests"| v3
  v3 -->|"Processes later"| v4
```

The current cam session ignores cancelled requests and defers processing of other completed requests to the event loop. Even with deferred processing, buffers cannot be reused while the sink holds the request; when it releases the request depends on the sink implementation.

## What happens when the sink releases a request?

If the sink indicates that it holds the request, the session waits for a release signal and then attempts to reuse it.

```mermaid
flowchart TB
  v1["Completion processing"]
  v2["Sink returns false"]
  v3["Release signal"]
  v4["Reuse attempt"]
  v5["No sink or sink returns true"]
  v6["Normal-path reuse attempt"]
  v1 -->|"Proceeds if the sink holds <br/>the request"| v2
  v2 -->|"Waits for a later signal"| v3
  v3 -->|"Triggers release handling"| v4
  v1 -->|"Proceeds if the sink does <br/>not hold the request"| v5
  v5 -->|"Proceeds if the capture <br/>limit has not been reached"| v6
```

The session ignores cancelled completed requests and defers processing of the rest to the event loop. During processing, it calculates FPS from the first buffer's timestamp, reads each buffer's sequence and bytes used per plane, and prints request metadata if the option is enabled. If the sink's processRequest returns false, normal completion processing does not immediately requeue the request. Instead, sinkRelease attempts reuse when the requestProcessed signal connected at startup arrives. If there is no sink or it returns true, and the capture limit has not been reached, the normal path attempts reuse immediately. Check the sink implementation to see when it actually emits the signal.

## Capture and submission counts have separate limits

When the capture limit is reached, normal completion processing signals completion and returns. A separate queue limit also applies to submission attempts on the release path.

```mermaid
flowchart TB
  v1["Increment completion count <br/>after sink processing"]
  v2["Capture limit reached"]
  v3["Emit captureDone and return"]
  v4["Reuse after sink release"]
  v5["Queue limit check"]
  v6["Camera submission attempt"]
  v1 -->|"Proceeds when a nonzero <br/>limit is reached"| v2
  v2 -->|"Signals completion"| v3
  v4 -->|"Checks before submission"| v5
  v5 -->|"Allows submission if the <br/>limit is zero or not yet <br/>reached"| v6
```

Even if the sink holds the request, the session increments the completion count after sink processing and result output. When a nonzero capture limit is reached, it emits captureDone and returns from normal completion processing. If the sink later sends a release signal, sinkRelease attempts to reuse and queue the request without checking the completed capture count, but does not submit it to the camera if the queue count has reached or exceeded the limit. If the limit is zero, neither limit check applies. The queue count is incremented before the camera submission call, so it cannot be assumed to count successful submissions.

## Request results and controls are cleared even when buffers are retained

ReuseBuffers resets the request state needed for the next submission while retaining the existing stream-to-buffer associations.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["ReuseBuffers"]
  v3["Retain buffer associations"]
  v4["Clear controls and result <br/>metadata"]
  v5["Fence usage path"]
  v6["Default and buffer <br/>reattachment"]
  v1 -->|"Resets for reuse"| v2
  v2 -->|"Retains associations"| v3
  v2 -->|"Clears previous values"| v4
  v5 -->|"Consider reattaching with <br/>required fences"| v6
```

Treating the request and buffers as having the same state cannot explain how existing buffers are reused while previous controls and result metadata are cleared. An empty buffer map does not acquire new buffers, and this does not establish whether the buffer's own frame metadata is cleared. The specification says not to use this flag with fences, so consider resetting with Default and reattaching the buffers with the necessary fences. If a buffer still has an earlier fence, retrieve it first. Controls needed for the next submission must be prepared again. If the session has a script and the queue limit has not been exceeded, it merges the values corresponding to the current queue count. See the next chapter on IPA exchanges for how each frame's settings and results are produced.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`Documentation/guides/application-developer.rst`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/Documentation/guides/application-developer.rst)

Automated checks only. Human review pending.

<a id="doc-9"></a>

ForDeveloper

# Why look up sensor control history again after the image buffer is ready?

Review copy

## Work remaining after the buffer is ready

Even after the image buffer is ready, the sensor controls and result metadata for that frame may still need processing.

```mermaid
flowchart TB
  v1["Uncancelled RAW image"]
  v2["Sensor control history"]
  v3["IPA processing"]
  v4["Request metadata"]
  v1 -->|"Looks up by sequence"| v2
  v2 -->|"Passes retrieved values"| v3
  v3 -->|"Links by frame number"| v4
```

It is easy to assume that all necessary processing is complete once a buffer is filled. But rkisp1 uses the sequence of an uncancelled RAW image buffer to look up control history and pass it to the IPA, then merges the metadata emitted by the IPA into the corresponding request. This shows why buffer readiness and request completion are distinct events.

## How is the IPA prepared?

The manager finds a module by name and version range and selects a proxy based on signature validity.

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

The IPA provides a common interface and a creation entry point with C linkage, where the rkisp1 module creates its IPA. rkisp1 requests version 1 and connects sensor control, parameter completion and metadata callbacks. Loading fails if creation or initialization fails. The provided scope does not establish how module discovery or signature verification works internally, how calls connect the pipeline to the manager, or the actual thread or process boundaries of each proxy.

## Requests take different paths for RAW and non-RAW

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
  v4 -->|"The statistics buffer <br/>becomes ready"| v5
  v1 -->|"Directly queues image path <br/>buffers for RAW"| v6
  v6 -->|"The image buffer becomes <br/>ready"| v7
  v5 -->|"Looks up by sequence if <br/>uncancelled"| v8
  v7 -->|"Looks up by sequence if <br/>uncancelled"| v8
  v8 -->|"Passes retrieved values <br/>with the frame number"| v9
  v5 -->|"Passes the statistics <br/>cookie if uncancelled"| v9
  v7 -->|"Passes identifier 0 if <br/>uncancelled"| v9
  v5 -->|"Marks complete if cancelled"| v10
  v7 -->|"Marks complete if cancelled"| v10
```

The IPA allocates a frame context for the supplied frame number. For non-RAW requests, after parameter calculation finishes, the pipeline queues the parameter buffer first and queues the statistics and image buffers only if that succeeds. When an uncancelled statistics buffer is ready, the pipeline uses its sequence to look up delayed control history and passes it to processStats with the corresponding frame number and statistics buffer cookie. For RAW requests, it queues available image path buffers directly instead of calculating parameters. When an uncancelled buffer is ready, it passes the history retrieved using the image sequence along with the frame number and identifier 0. In either case, if the relevant buffer is cancelled, the pipeline marks metadata processing complete without calling statistics processing.

## Why are both frame number and sequence needed?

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
  v1 -->|"Links requests and results"| v2
  v3 -->|"Looks up history for an <br/>uncancelled buffer"| v4
  v5 -->|"Identifies the buffer for <br/>non-RAW"| v6
  v4 -->|"Passes retrieved values"| v7
  v6 -->|"Provides statistics for <br/>non-RAW"| v7
  v1 -->|"Specifies the frame to <br/>process"| v7
```

The frame number passed for non-RAW statistics processing comes from the request information found for the buffer. This value remains unchanged even if the current frame number is updated to exceed the device sequence. For non-RAW, the IPA accesses the statistics buffer mapped by the cookie. For RAW, it leaves the statistics pointer null, so it does not read a statistics buffer using identifier 0. Treating the frame number and sequence as one value cannot explain both result association and control history lookup when they differ.

## Sensor control and metadata paths

Sensor controls emitted by the IPA go to a delayed control queue, while metadata is merged into the corresponding request.

```mermaid
flowchart TB
  v1["IPA algorithm processing"]
  v2["Sensor controls"]
  v3["Delayed control queue"]
  v4["Result metadata"]
  v5["Corresponding request"]
  v1 -->|"Emits first after processing"| v2
  v2 -->|"Pipeline enqueues controls"| v3
  v1 -->|"Emits after sensor controls"| v4
  v4 -->|"Finds by frame number and <br/>merges"| v5
```

The IPA records values extracted from the supplied sensor controls in the corresponding frame context and runs the active algorithms. In a RAW configuration, algorithms that do not support RAW are disabled. The pipeline's sensor control callback neither uses the frame argument nor checks the queue insertion result, so the controls are not necessarily accepted. Treating both outputs as immediately applied makes it difficult to explain how metadata is linked to a request and how controls are written to the sensor according to their individual delays.

## Why write VBLANK before other controls?

Setting VBLANK and EXPOSURE in a single VIDIOC_S_EXT_CTRLS call could cause the new EXPOSURE to be rejected. When a change in exposure time changed the VBLANK limits, the driver could validate EXPOSURE against the previous VBLANK. Listing VBLANK first in the same call did not fix the problem.

To address this, current rkisp1 marks VBLANK for priority writing. If both values are updated in the same write operation, DelayedControls writes VBLANK first in a separate call, then writes the remaining controls together. This order allows the driver to update the permitted limits before receiving the new EXPOSURE.

```mermaid
flowchart TB
  v1["Both values updated"]
  v2["Previous batch write"]
  v3["Validation against previous <br/>limits"]
  v4["Priority VBLANK write"]
  v5["Limits can update"]
  v6["Write remaining values"]
  v1 -->|"Uses the previous approach"| v2
  v2 -->|"May reject EXPOSURE"| v3
  v1 -->|"Writes first if both update <br/>in the same operation"| v4
  v4 -->|"Allows the driver to update <br/>limits"| v5
  v4 -->|"Calls without checking <br/>success"| v6
```

If control delays differ, the two values may be written at different times. The current code calls the remaining write without checking whether the priority write succeeded or the limits were updated, so it does not guarantee that the values are actually applied. DelayedControls handles only controls specified at creation, so even values to be applied immediately must be specified with a delay of 0.

## Does a history lookup prove what was applied?

Delayed control history returns values stored for a sequence; it does not read the sensor again.

```mermaid
flowchart TB
  v1["Sensor-specific control <br/>delays"]
  v2["Frame start"]
  v3["Control writes"]
  v4["Device sequence"]
  v5["Stored history"]
  v6["Actual sensor application"]
  v1 -->|"Determines write timing for <br/>each control"| v3
  v2 -->|"Triggers writes of updated <br/>values"| v3
  v4 -->|"Looks up using the maximum <br/>delay"| v5
  v5 -->|"Requires a separate check <br/>for a match"| v6
  v3 -->|"Affects application <br/>depending on write success <br/>and sensor delay"| v6
```

When a camera is created, delayed controls are initialized with sensor-specific delays, and writes are connected to frame start. Updated values are written at different times according to the difference between each control's delay and the maximum delay, with priority VBLANK written separately first. Lookup uses the sequence minus the maximum delay, or 0 if the result is negative. The documentation specifies sufficient request queue depth as a condition for application and requires avoiding reads of values that are too old in the 16-entry history. The history can correspond to values actually applied only if event delivery and sensor delays match the model and writes succeed. A TODO remains to account for internal sensor delay in the frame number when the IPA emits controls.

## Frame state to examine next

In the next chapter, see how frame state and measurements passed to the IPA are used for automatic exposure processing.

To assess what was actually applied to the sensor, check frame start event delivery, sensor-specific delays, device write results and sufficient request queue depth together.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`96c0eb338e5e`](https://github.com/TTolsun/libcamera-sdd/commit/96c0eb338e5e9168147538736b688601c00b87f9)

Automated checks only. Human review pending.

<a id="doc-10"></a>

ForDeveloper

# Why does brightness flicker when switching from auto exposure to manual?

Review copy

## Processing is called even without statistics

When switching from auto exposure to manual to preserve the current brightness, brightness can jump because the completed frame's value and the manual request apply to the sensor at different times. To understand this delay, examine which frames correspond to the requests and results. To understand the inputs to per-frame auto exposure processing, distinguish between frames with and without statistics. Frames without a histogram still undergo auto exposure processing.

```mermaid
flowchart TB
  v1["Frame statistics"]
  v2["Both statistics available"]
  v3["Missing statistics or <br/>pointer"]
  v4["Common processing with <br/>measurements"]
  v5["Common processing without <br/>optional measurements"]
  v1 -->|"Takes this path when both <br/>AEC and histogram are <br/>available"| v2
  v1 -->|"Takes this path when either <br/>statistic or a pointer is <br/>missing"| v3
  v2 -->|"Passes measurements and <br/>frame sensor values"| v4
  v3 -->|"Calls processing without <br/>optional measurements"| v5
```

Although missing statistics might suggest skipping processing, rkisp1 calls common processing without optional measurement arguments and records metering mode metadata. When both statistics are available, it builds the inputs from measurements and frame sensor values. If any RAW stream is present, no statistics buffer is provided and auto is passed as disallowed, but what common processing updates internally in that case has not been established.

## The roles of common processing and measurement

Common AGC provides the processing interface, and rkisp1 builds its inputs from hardware measurements.

```mermaid
flowchart TB
  v1["Common AGC"]
  v2["rkisp1 measurements"]
  v3["IPU3 measurements"]
  v4["Common processing input"]
  v1 -->|"Provides the input interface"| v4
  v2 -->|"Provides the AEC mean, <br/>histogram, and other inputs <br/>when both statistics are <br/>available"| v4
  v3 -->|"Builds inputs from AWB grid <br/>statistics"| v4
```

Common AGC provides configuration, request, prepare, and process interfaces and state types, while rkisp1 configures the measurement window and weights. Combining these responsibilities makes it difficult to explain why IPU3 uses different statistics to build inputs for the same interface. This division works when each hardware implementation can produce inputs that fit the interface, but a shared interface does not guarantee identical measurement results.

## Defaults for tuning files without metering modes

rkisp1 continues initialization with a default matrix mode even if it cannot read any valid metering modes from the tuning file. Previously, if no metering mode was specified, AGC initialization failed and the camera failed to initialize.

To address this, the error was downgraded to a warning and initialization was changed to continue with a default mode. The histogram weights in the current default matrix mode are all 1.

```mermaid
flowchart TB
  v1["Tuning file"]
  v2["Registered metering modes"]
  v3["Default matrix mode"]
  v1 -->|"Reads and registers valid <br/>modes"| v2
  v1 -->|"Creates a default if no <br/>valid modes exist"| v3
```

Unknown modes and modes with a weight count that does not meet hardware requirements are skipped. If at least one valid mode is read, a default matrix mode is not created, so check the tuning file to ensure the required metering modes are registered.

## Which frame's mode is used?

When both statistics are available, weights are selected using the mode recorded for that frame, even if the currently active metering mode has changed.

```mermaid
flowchart TB
  v1["Session constraints"]
  v2["Current active state"]
  v3["Frame state"]
  v4["Frame metering weights"]
  v5["Common processing"]
  v6["Gain with compression"]
  v7["Gain without compression"]
  v1 -->|"Provides sensor and frame <br/>time constraints and <br/>whether auto is allowed"| v5
  v2 -->|"Records the active metering <br/>mode during request <br/>processing"| v3
  v3 -->|"Selects weights using the <br/>recorded mode when both <br/>statistics are available"| v4
  v4 -->|"Includes weights in <br/>measurement input when both <br/>statistics are available"| v5
  v3 -->|"Provides frame sensor <br/>exposure when both <br/>statistics are available"| v5
  v3 -->|"Multiplies sensor gain by <br/>frame quantization gain <br/>when compression is enabled"| v6
  v3 -->|"Uses sensor gain when <br/>compression is disabled"| v7
  v6 -->|"Passes the multiplied gain <br/>when both statistics are <br/>available"| v5
  v7 -->|"Passes sensor gain when <br/>both statistics are <br/>available"| v5
  v2 -->|"Provides additional <br/>constraints when both <br/>statistics are available <br/>and WDR is not off"| v5
```

Even if the active metering mode changes after a mode is recorded for a frame, the frame's statistics use the weights of the recorded mode. If the request has no mode, the existing active mode is recorded. The session holds sensor and frame time constraints and whether auto is allowed, the active state holds current settings, and the frame state holds values for each frame. When the sensor values passed in match that frame, this separation supports measurement interpretation, but additional WDR constraints are selected from the active WDR state at processing time. If you copy a completed frame's exposure value into a manual request, will it still match the auto value immediately before the switch when the request takes effect?

## Why does copying a completed frame's value cause flicker?

An app developer wants to switch from auto exposure to manual while preserving the current brightness. But copying a completed frame's exposure value into the next request can cause an unexpected exposure jump when the manual value takes effect.

In the design example, when frame N+2 completes with exposure value 2, the app puts Manual and 2 in request N+3. In this example, application takes two frames from the request, so N+3 and N+4 use auto values 3 and 4, and manual value 2 is applied only at N+5.

```mermaid
flowchart TB
  v1["N+2 completed: auto value 2"]
  v2["N+3 request: Manual and 2"]
  v3["N+3 to N+4: auto values 3 <br/>and 4"]
  v4["N+5: manual value 2"]
  v1 -->|"Copies the completed value"| v2
  v2 -->|"The auto value changes <br/>while awaiting application"| v3
  v2 -->|"Applies the request two <br/>frames later"| v4
  v3 -->|"Uses manual value 2 after <br/>auto value 4"| v4
```

A completed result contains values used for a past frame. If the auto value changes during the delay, the copied value may no longer match the value immediately before the switch. The numbers are a unitless example that assumes the auto value increases by 1 per frame; a two-frame delay is not guaranteed on every device.

## What is preserved when switching modes without a value?

Request Manual mode for the control you want to switch, omit its manual value, and confirm in the completed results that its mode has changed to Manual. After reading the applied value, if direct control is needed, submit a value close to it and check subsequent results to confirm it was applied.

Omitting the value alone is not enough. The design document notes that under a policy of generally retaining submitted control values, an old manual value submitted during Auto could reappear on switching to Manual. To prevent this, the public contract ignores and does not retain the corresponding manual values submitted during Auto, and uses the last automatically calculated value when switching to Manual without a value.

ExposureTimeMode and AnalogueGainMode are independent. AeEnable changes both modes together, but individual mode settings in the same request take precedence. Check the individual modes in the result because AeEnable is input-only. You can also include a desired value in the request to switch to Manual, but brightness may change if it differs from the auto value at the time of the switch. A best-effort default is used when starting in Manual without having been in Auto.

```mermaid
flowchart TB
  v1["Auto result"]
  v2["Manual request: omit value"]
  v3["Check Manual result and <br/>applied value"]
  v4["Submit manual value if <br/>needed"]
  v5["Check applied result"]
  v1 -->|"Switches the desired control"| v2
  v2 -->|"Waits until the mode takes <br/>effect"| v3
  v3 -->|"Specifies a value close to <br/>the observed value if needed"| v4
  v4 -->|"Confirms application and <br/>retention"| v5
```

In the design example, the value is omitted from request N+3, and Manual with value 5 appears at N+5. However, the table gives 4 for N+4, the last Auto frame, while the explanation says the Manual value came from N+4, so the source of 5 cannot be determined. The value 10 in request N+7 is applied at N+9 and remains at N+10 even though the value is omitted at N+8. The example values are unitless; actual ExposureTime is measured in microseconds.

## Which results confirm that the switch is complete?

For each completed frame, check the individual modes alongside the applied ExposureTime and AnalogueGain. The switch for a control is confirmed when it is reported as Manual and its applied value remains as intended. If the value jumps or is not retained, compare the sequence of requests and completed results and continuously observe the display.

If one control remains in Auto, it may continue to adjust, so overall brightness is not fixed. AeState represents the combined algorithm state: it reports Idle if both are Manual, or Searching or Converged according to convergence if either is Auto. The design document proposes AeState in place of the existing AeLocked, so do not substitute a lock state check for checking the individual modes.

The common AGC code excerpt records a transition flag on the frame when switching from Auto to Manual without the corresponding manual value, and explains that the last calculated value is not known until prepare. The excerpt alone does not establish the full subsequent application path. The Raspberry Pi pipeline records in metadata the request sequence of the control list applied after a delay, which can be used to link requests and results in that implementation.

## How do Android locking and the Raspberry Pi approach differ?

In the Android HAL approach compared in the design document, the app enables lock while keeping AE in auto, copies the values from a result reflecting the lock, then unlocks and switches to manual. In this description, exposure and sensitivity are handled together as auto or manual, so independent switching is not supported and the app must wait for the lock to take effect.

The same document explains that the existing Raspberry Pi approach used the AEGC calculated value for a control when AeEnable was false and its manual value was 0. This special-value approach prevents 0 from being used as a normal value. The document also says that it stops updating the value to be set during the switch and does not restore previous manual exposure time and gain.

This comparison describes approaches recorded in the design document. The provided Raspberry Pi IPA code treats AeEnable as a wrapper already converted to individual modes, but the excerpt alone cannot establish all current transition behavior or special-value handling. After checking the transition result, also examine the sensor gain conversion boundary in the next section.

## Sensor gain conversion boundary

Determining which value is preserved during a switch is separate from determining the representation used for sensor control. It is not established whether this is the same implementation as in the preceding transition example, but when a sensor helper exists, it converts the input gain code to gain and the output gain to a code for sensor control.

```mermaid
flowchart TB
  v1["Input sensor gain code"]
  v2["Frame sensor gain"]
  v3["Output frame gain"]
  v4["Output sensor gain code"]
  v1 -->|"Converts with gain when a <br/>helper exists"| v2
  v1 -->|"Uses the value unchanged in <br/>the common function when no <br/>helper exists"| v2
  v3 -->|"Converts with gainCode when <br/>a helper exists"| v4
  v3 -->|"Converts to uint32#95;t in the <br/>common function when no <br/>helper exists"| v4
```

rkisp1 returns -ENODEV during initialization if it cannot create a sensor helper. Conversion without a helper is a fallback path in the common function. Exposure is passed as an integer, and the output control list also includes vertical blanking, but input extraction does not read it. The sensor-specific conversion formulas and round-trip accuracy have not been established. Check the sensor control delay and application path directly to determine whether values passed to the frame match those actually applied, then see the next chapter for how buffers and requests are linked in different environments.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`8fd673deaf9b`](https://github.com/TTolsun/libcamera-sdd/commit/8fd673deaf9beb2e9be9c81342f728c2b7b0513a) · [`Documentation/design/ae.rst`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/Documentation/design/ae.rst) · [`src/libcamera/control_ids_core.yaml`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/libcamera/control_ids_core.yaml) · [`src/ipa/libipa/agc.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/ipa/libipa/agc.cpp) · [`src/libcamera/pipeline/rpi/common/pipeline_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/libcamera/pipeline/rpi/common/pipeline_base.cpp) · [`src/ipa/rpi/common/ipa_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/ipa/rpi/common/ipa_base.cpp)

Automated checks only. Human review pending.

<a id="doc-11"></a>

ForDeveloper

# Why a fence can return after a buffer is added to a request

Review copy

## Do buffers and fences finish together?

In Android Direct, a fence can remain and return with the result even after its buffer is attached to a request.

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

It is easy to expect the request to own and handle every resource associated with an added buffer. But the common request only references the buffer, so the caller must keep it valid until the completion callback. Even after the buffer is successfully added and a valid fence is moved to it, any remaining fence returns with the result.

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

## Conditions for a Direct connection

Android Direct adds a frame buffer, whose lifetime the descriptor manages, to the request along with its stream. If the addition succeeds, it moves a valid acquire fence to the buffer.

```mermaid
flowchart TB
  v1["Android buffer handle"]
  v2["Descriptor#39;s frame buffer"]
  v3["Common request"]
  v4["Valid acquire fence"]
  v5["Rejected addition"]
  v1 -->|"Creates a frame buffer from <br/>the handle as a dmabuf"| v2
  v3 -->|"References it on successful <br/>addition"| v2
  v4 -->|"Moves to it on successful <br/>addition"| v2
  v3 -->|"Rejects invalid or <br/>duplicate streams and other <br/>cases"| v5
```

The common request attaches one buffer per stream but does not own it. Treating request attachment and descriptor lifetime management as one responsibility obscures who keeps the buffer alive until completion. An invalid fence is not set on the buffer, even if the addition succeeds. A null stream, a buffer with an existing fence, or a duplicate stream is rejected, and this Android call site does not check the return value.

## Why check for a remaining fence first?

Previously, adding a buffer with a remaining fence could return an error even though the buffer had effectively been added to the request. The order was changed to check for a fence before modifying request state. The diagram below shows how the error and request state differ.

```mermaid
flowchart TB
  v1["Buffer with a remaining <br/>fence"]
  v2["Previous check order"]
  v3["May be added despite an <br/>error"]
  v4["Current check order"]
  v5["Error before map insertion"]
  v1 -->|"Previously follows"| v2
  v2 -->|"May return an error after <br/>changing state"| v3
  v1 -->|"Now follows"| v4
  v4 -->|"Checks first"| v5
```

Currently, if a buffer still has a fence, the request returns -EEXIST before adding it to the stream-to-buffer map. The request only retains a buffer reference, so the caller must keep the buffer valid until the completion callback. If waiting for the fence to signal times out, the application must retrieve the remaining fence with FrameBuffer::releaseFence() before reusing the buffer.

## Where does a remaining fence go?

When a Direct request completes, any fence remaining on the frame buffer passes through the descriptor to become the result's release fence.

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

When valid fences are present, the request is queued to the device after all buffer fences signal. An unsignaled fence causes the request to fail on timeout. The completion path retrieves any remaining fence and sets the result buffer's acquire fence to -1. If no fence remains, there is nothing to restore. Fence handling for Internal and Mapped cannot be determined from this Direct case alone.

## GStreamer detachment and cleanup

GStreamer uses the frame buffer's cookie to find and detach the GstBuffer, while the wrapper cleans up references left in the request map.

```mermaid
flowchart TB
  v1["Pad#39;s GstBuffer"]
  v2["Frame buffer cookie"]
  v3["Common request map"]
  v4["Detached GstBuffer"]
  v5["Wrapper cleanup of <br/>remaining references"]
  v1 -->|"Links with a pointer"| v2
  v3 -->|"Stores the buffer on <br/>successful addition"| v2
  v2 -->|"Finds by stream, clears the <br/>cookie, and returns it"| v4
  v3 -->|"Cleans up remaining cookies <br/>when the wrapper is <br/>destroyed"| v5
```

If a buffer cannot be obtained from the pad pool, an error is returned without queuing the request. Detachment returns nullptr if the stream has no buffer. When addition succeeds, the frame buffer's cookie is cleared when the GstBuffer is detached, and references to remaining buffers are released when the wrapper is destroyed. However, the cookie is set without checking the addition's return value, so cleanup after a failed addition is not established. How the initial buffer reference is acquired, and how the buffer is passed on and kept alive after detachment, also require verification.

## What to check next

After examining the attached buffers' lifetimes and fences, check how each environment handles completed requests and results.

In particular, examining Android's full request and internal buffer return paths and GStreamer's buffer delivery path after detachment can show how the connections covered in this chapter lead to completion handling.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`32cc6717d268`](https://github.com/TTolsun/libcamera-sdd/commit/32cc6717d26820f55d2e8315ac2300d3a630417c)

Automated checks only. Human review pending.

<a id="doc-12"></a>

ForDeveloper

# How do Android and GStreamer handle completed requests and results?

Review copy

## Completed requests wait their turn

Request completion may not be signaled immediately, even after the last buffer is filled.

```mermaid
flowchart TB
  v1["Last buffer completed"]
  v2["Explicit request completion"]
  v3["Earlier request pending"]
  v4["Completion notification"]
  v1 -->|"Does not automatically <br/>complete the request"| v2
  v2 -->|"Notifies when its <br/>submission-order turn <br/>arrives"| v4
  v3 -->|"Delays later request <br/>notifications while pending"| v4
```

All buffers may be finished, but the handler must explicitly mark the request complete. A completed request waits for notification if an earlier submitted request is still pending; Camera emits the completion signal when its turn arrives. Canceled requests can also be signaled, so the signal alone does not establish successful capture or completion of environment-specific post-processing.

## Android stores settings and results separately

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
  v1 -->|"Stores in a separate unique <br/>pointer"| v3
  v2 -->|"Provides metadata operations"| v4
  v3 -->|"Provides metadata operations"| v4
  v4 -->|"Updates if the single <br/>arithmetic or enum value#39;s <br/>tag exists"| v5
  v4 -->|"Adds if the single <br/>arithmetic or enum value#39;s <br/>tag is missing"| v6
```

Treating settings and results as one state makes it hard to tell whether a value for the same tag is an input or a result. When setEntry receives a single arithmetic or enum value, it updates an existing tag with updateEntry or adds a missing tag with addEntry. Arrays and containers have add and update overloads, but the same automatic branching has not been confirmed. Separate fields alone do not reveal tag conversion or how results are generated and delivered.

## Scope of protection for pending post-processing

Android tracks streams needing post-processing in a map and designates a mutex to protect it.

```mermaid
flowchart TB
  v1["Pending post-processing map"]
  v2["Streams needing <br/>post-processing"]
  v3["streamsProcessMutex#95;"]
  v1 -->|"Tracks"| v2
  v3 -->|"Is designated to protect"| v1
```

Result metadata represents result information, while the pending map represents streams needing post-processing. The same protection is not designated for settings, result metadata, or completion state. The declaration alone does not establish actual lock acquisition or post-processing order.

## How does GStreamer hand off completed requests?

GStreamer queues completed requests that match and have not been canceled, then resumes the streaming task.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["Front wrapper in submission <br/>queue"]
  v3["Match check after unlock"]
  v4["Matched and not canceled"]
  v5["Mismatch or cancellation"]
  v6["Insert into completion queue"]
  v7["Unlock"]
  v8["Resume task"]
  v1 -->|"Reads metadata and removes <br/>the wrapper under lock#95;"| v2
  v2 -->|"Unlocks, then checks"| v3
  v3 -->|"Proceeds if matched and not <br/>canceled"| v4
  v3 -->|"Does not enqueue if <br/>mismatched or canceled"| v5
  v4 -->|"Inserts under a separate <br/>lock#95; acquisition"| v6
  v6 -->|"Unlocks after insertion"| v7
  v7 -->|"Calls gst#95;task#95;resume after <br/>unlocking"| v8
```

When submitting a request, camera submission and wrapper insertion occur under the same lock\_ acquisition. The callback reads metadata and removes the front wrapper under the lock, then unlocks and checks whether the requests match. Submission-order notification on the common path supports matching against the front wrapper, but the code does not check the submission return value and accesses the front before checking for an empty queue. It therefore does not guarantee correct matching after submission failure or when other submitters are present.

## What the empty-queue return value means

Even if processRequest returns -ENOBUFS, it may have processed one request during that call.

```mermaid
flowchart TB
  v1["Check completion queue"]
  v2["Queue initially empty"]
  v3["Remove one request"]
  v4["Process pads outside lock"]
  v5["Immediate -ENOBUFS"]
  v6["-ENOBUFS after processing"]
  v7["Other return value"]
  v1 -->|"Detects an initially empty <br/>queue"| v2
  v2 -->|"Returns without processing <br/>pads"| v5
  v1 -->|"Removes a request under <br/>lock#95; if available"| v3
  v3 -->|"Unlocks and processes"| v4
  v4 -->|"Returns if the queue was <br/>empty immediately after <br/>removal and no other error <br/>occurred"| v6
  v4 -->|"Returns according to <br/>conditions if requests <br/>remain or processing fails"| v7
```

If the queue is initially empty, the function immediately returns -ENOBUFS. If it removes the last request, it returns the same value after processing each pad, even when no other error occurs. It can return 0 if requests remain after removal and processing succeeds; buffer acquisition or copy failure can lead to -EPIPE. Pad processing occurs outside the lock, in keeping with the rule against holding lock\_ when calling other graph elements. When both locks are needed, stream_lock is acquired before lock\_.

## What to check after notification

After receiving a completion signal, check the request status and any remaining processing in the relevant environment separately.

The exact notification timing, the conditions for each handler's completion call, and Android's actual post-processing order are not established within this scope. Inspect the handler's completion-call conditions and Android's post-processing implementation. For GStreamer, check whether a callback occurs after submission failure, whether it is synchronous, which threads are involved, and whether other submitters exist.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
