# libcamera Design Document · Whole document

12 pages

- **Analyzed source commit**: `8b48f906ecdd66c3e00b24394856163a17320510`
- **Source site**: [https://ttolsun.github.io/libcamera-sdd/en/](https://ttolsun.github.io/libcamera-sdd/en/)

This file combines every page of the site into one copy. Code and documents changed after it was made are not included, so check the analyzed source commit. Automated checks such as citation checks are not human review approval. Each page ends with its generation and review record.

## Contents

1. Start Here

   1. [How capture requests are processed across different cameras](#doc-1)
   2. [The Common Camera Interface and Explicit Request Completion](#doc-2)
2. ForVendor

   1. [Camera Discovery and Pipeline Handler Matching](#doc-3)
   2. [Capture session stream configuration and multi-camera routing](#doc-4)
   3. [Validating RAW formats and sizes for sensors and paths](#doc-5)
3. ForDeveloper

   1. [Frame Buffers and Capture Device Import Preparation](#doc-6)
   2. [Common request submission and ordered completion](#doc-7)
   3. [Capture session completion and request reuse](#doc-8)
   4. [IPA Frame Processing and Delayed Sensor Controls](#doc-9)
   5. [Frame alignment for auto exposure metering and manual transitions](#doc-10)
   6. [Request buffer attachment and fences in Android and GStreamer](#doc-11)
   7. [Request completion across environments and Android shutdown and JPEG error handling](#doc-12)

<a id="doc-1"></a>

Start Here

# How capture requests are processed across different cameras

### ForVendor

[Camera Discovery →](#doc-3)

### ForDeveloper

[Device Buffer Preparation →](#doc-6)

[Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html) · [Code index](https://ttolsun.github.io/libcamera-sdd/en/component-index.html)

Review copy

When the last buffer is filled in the session that started capture but request completion is not immediately reported, how is the camera selected, and how do frame settings and results flow through the system?

## Contents

1. [The Common Camera Interface and Explicit Request Completion](#doc-2)
2. [Camera Discovery and Pipeline Handler Matching](#doc-3)
3. [Capture session stream configuration and multi-camera routing](#doc-4)
4. [Validating RAW formats and sizes for sensors and paths](#doc-5)
5. [Frame Buffers and Capture Device Import Preparation](#doc-6)
6. [Common request submission and ordered completion](#doc-7)
7. [Capture session completion and request reuse](#doc-8)
8. [IPA Frame Processing and Delayed Sensor Controls](#doc-9)
9. [Frame alignment for auto exposure metering and manual transitions](#doc-10)
10. [Request buffer attachment and fences in Android and GStreamer](#doc-11)
11. [Request completion across environments and Android shutdown and JPEG error handling](#doc-12)

## Architecture overview

Common camera and request interfaces support capture across different camera hardware and environments. Pipelines handle hardware-specific configuration and requests, while IPA algorithms process statistics to produce controls and metadata.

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
  v1 -->|"Relationship 1"| v2
  v3 -->|"Relationship 2"| v2
  v2 -->|"Relationship 3"| v4
  v3 -->|"Relationship 4"| v4
  v2 -->|"Relationship 5"| v5
  v2 -->|"Relationship 6"| v6
  v7 -->|"Relationship 7"| v4
```

| Number | Relationship | Conditions | Behavior |
| --- | --- | --- | --- |
| 1 | Camera management to pipeline | When a preferred pipeline list is specified, found names are tried in list order and names not found are skipped. | The manager creates handlers using registered factories and delegates matching against enumerated devices to them. |
| 2 | Capture session to pipeline | Buffers can be exported only for active streams, after configuration and before starting or after stopping. | The session generates and applies configurations from stream roles, while the pipeline implements camera-specific configuration and buffer provision for active streams. |
| 3 | Pipeline to common request | The handler must explicitly complete the request even after the last buffer completes, and the request must not be accessed after the completion function returns. | The handler reports buffer and request completion separately and delivers request completion notifications in submission order. |
| 4 | Capture session to common request | If a sink holds a request, the session requeues it after release. When the capture count limit is reached, normal completion handling does not requeue it. | The session reads buffer metadata from completed requests and retains buffers when reusing requests. |
| 5 | Pipeline to devices and paths | Applies when the enabled path is being started. | The rkisp1 pipeline passes the stream buffer count to the active path, which uses it to prepare V4L2 buffer import. |
| 6 | Pipeline to IPA and algorithms | Non-RAW requests trigger parameter calculation. When a non-cancelled RAW buffer is ready, delayed control values looked up by buffer sequence are passed for statistics processing. | The rkisp1 pipeline passes frame numbers and request controls to the IPA, puts sensor controls returned by the IPA into delayed controls, and merges metadata into the corresponding request. |
| 7 | Platform integration to common request | Applies when adding a buffer succeeds; invalid streams and streams that already have a buffer attached, among others, are rejected. | An Android Direct stream attaches the frame buffer managed by the request descriptor to the common request along with the stream, and passes a valid fence to the buffer. |

## Component responsibilities

| Component | Responsibility |
| --- | --- |
| Camera management | Enumerates devices, creates pipeline handlers using registered factories, and attempts matching. Retries matching when a device is added. |
| Pipeline | Implements hardware-specific stream configuration and request handling, and distinguishes buffer completion from request completion. rkisp1 passes per-frame controls and statistics to the IPA and receives sensor controls and metadata. |
| Capture session | Selects stream roles, applies configuration, and handles completed requests in the cam application. If a sink holds a request, it defers requeueing until the request is released. |
| Devices and paths | Represent media topology and sensor capabilities, and validate formats and sizes against rkisp1 sensor and path constraints. Try or set V4L2 formats and prepare buffer import. |
| IPA and algorithms | The IPA manager finds modules and creates execution proxies based on signature validity. The rkisp1 IPA processes per-frame statistics and state and passes measurements to common auto-exposure processing. |
| Platform integration | Connects Android and GStreamer requests and buffers to common requests and manages platform-specific completion handling. Android Direct streams pass fences to buffers and return remaining fences with results. |
| Common request | Groups capture controls and per-stream frame buffers and provides completion metadata. |

## Questions for further investigation

| Question | Why further investigation is needed |
| --- | --- |
| How are rkisp1 non-RAW statistics and delayed sensor controls linked per frame, and when are the controls applied to the physical sensor? | Calls passing a statistics buffer identifier and delayed controls looked up by buffer sequence to the IPA are visible, but the surrounding branches and the implementation that applies the controls to the sensor are not sufficiently clear. A TODO also remains to account for sensor delay in the frame number used to emit controls. |
| How do Android and GStreamer manage ownership of requests and buffers through completion, and how do they return them? | The association of Android Direct buffers and fences and the return of results are confirmed, but overall request ownership and internal buffer return remain unclear. For GStreamer, the path from acquiring the initial buffer reference to passing the completed buffer to a pad also needs verification. |
| How are sensor sizes and formats validated by rkisp1 applied to the final stream configuration and device? | Adding RAW size candidates and selecting a sensor format are confirmed, but calculation of the accumulated sensor size, storage of the validated path configuration, and its subsequent application are omitted. |

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

Automated checks only. Human review pending.

<a id="doc-2"></a>

Start Here

# The Common Camera Interface and Explicit Request Completion

Review copy

## Separating Buffer Completion from Request Completion

During capture, the request completion notification may not arrive immediately after the last buffer is filled.

```mermaid
flowchart TB
  v1["Last buffer completion"]
  v2["Handler request completion"]
  v3["Application completion <br/>notification"]
  v1 -->|"Does not automatically <br/>complete the request"| v2
  v2 -->|"Notifies after explicit <br/>completion"| v3
```

It is easy to assume that a request completes automatically when all its buffers are done, but the common camera interface emits a completion signal only when the handler explicitly completes the request. Treating both completions as the same event cannot explain a situation where the last buffer is done but the request is still incomplete.

## Explicit Completion for Metadata and Completion Order

Previously, a request completed automatically when its last buffer finished. Handlers therefore could not defer completion while waiting for all metadata or guarantee that requests completed in queue order.

To address this, request completion was changed to require explicit handling by the handler, and methods were added to the base class to help complete buffers and requests. Handlers must still call completeRequest() after completing any necessary work following the last buffer. This gives them an opportunity to wait for metadata and manage completion order, but each handler must perform the necessary work.

```mermaid
flowchart TB
  v1["Last buffer completion"]
  v2["Previous automatic <br/>completion"]
  v3["Opportunity to handle <br/>metadata and order"]
  v4["Explicit handler completion"]
  v1 -->|"Completes automatically in <br/>the previous approach"| v2
  v1 -->|"With explicit completion"| v3
  v3 -->|"Completes after necessary <br/>work"| v4
```

Explicit completion does not always mean a delay. When it was introduced, the three existing handlers needed no more complex processing, so they completed requests as soon as their buffers completed.

## Camera and Pipeline Handler Responsibilities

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

## Configuration Validation and Handler Application Conditions

Even a stream configuration generated by rkisp1 is applied by the handler only when validation returns exactly Valid.

```mermaid
flowchart TB
  v1["rkisp1 configuration by role"]
  v2["Configuration validation"]
  v3["Valid"]
  v4["Adjusted or Invalid"]
  v5["Handler configuration <br/>application"]
  v6["Configuration review"]
  v1 -->|"Validates the configuration"| v2
  v2 -->|"Returns Valid for a valid <br/>configuration"| v3
  v2 -->|"Returns Adjusted or Invalid <br/>when the configuration is <br/>adjusted or cannot be made <br/>valid"| v4
  v3 -->|"Applies in an allowed state"| v5
  v4 -->|"Rejects this application <br/>attempt"| v6
```

The rkisp1 handler generates a configuration from paths selected for the requested roles and configures the sensor and pipeline when applying it. When Camera is in a state that permits configuration and validation returns Adjusted, the call does not apply the configuration even though the values have been changed to feasible ones. The application must decide whether to accept the adjusted values or try others. Invalid means automatic adjustment is impossible. A handler application error or missing stream association after application also prevents successful configuration.

## From Request Creation to Completion Signal

Even when request creation and submission use the common interface, the handler must explicitly complete the request after the last buffer.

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

Camera creates requests in the Configured or Running state and registers them with the handler, but registration alone does not submit them to the device. On submission, it checks the Running state, request ownership, buffers, and active streams, among other things. The handler separates common request processing from hardware-specific device request processing. The handler must explicitly complete the request even after the last buffer finishes, and a completion signal does not always indicate a successful capture. Next, see how a handler is selected for a connected device.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`b2c06cf40975`](https://github.com/TTolsun/libcamera-sdd/commit/b2c06cf40975398eb56be74fa3cd5d1b7b13cb50)

Automated checks only. Human review pending.

<a id="doc-3"></a>

ForVendor

# Camera Discovery and Pipeline Handler Matching

Review copy

## Factory Attempts with a Preference List

Even if a camera is connected, the manager does not try factories outside the preference list when it cannot find the corresponding factory in the list.

```mermaid
flowchart TB
  v1["Device enumeration succeeds"]
  v2["Preference list present"]
  v3["Try found factories only"]
  v4["No preference list"]
  v5["Try all factories"]
  v1 -->|"Follow the list if present"| v2
  v2 -->|"Limit attempts to list order"| v3
  v1 -->|"Proceed without a list"| v4
  v4 -->|"Select all registered <br/>factories"| v5
```

You might expect all handlers to check a connected device, but when a list is present, the manager looks up names in order, tries only known factories, and skips unknown names. It does not fall back to all factories if the list is empty or none of the names are found. If it cannot create an enumerator or device enumeration fails, this initialization path exits before matching.

## Factory Names and Handler Creation

A factory connects a selectable name to a concrete handler type to create.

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

rkisp1 uses a registration macro to connect its name and handler type, and the manager delegates creation to the factory it finds. If the manager had to know device requirements directly, the component responsible for selection would also need to know the requirements for each new hardware device. At this boundary, the handler can check its own requirements. The process for adding factories to the list and the internals of name lookup are not shown here.

## rkisp1 Device Matching and Camera Registration

When the manager passes the enumerator, the rkisp1 handler checks its device requirements and requests camera registration.

```mermaid
flowchart TB
  v1["Manager"]
  v2["rkisp1 handler"]
  v3["Required devices and <br/>initialization"]
  v4["Sensor Camera"]
  v5["Manager camera list"]
  v1 -->|"Pass the enumerator and <br/>request matching"| v2
  v2 -->|"Check requirements"| v3
  v2 -->|"Request registration if <br/>requirements are met and <br/>creation succeeds"| v4
  v4 -->|"Add if the manager does not <br/>reject a duplicate ID"| v5
```

rkisp1 obtains the required media devices, checks the hardware revision and performs the required initialization, then returns a successful match if it creates at least one camera from the connected sensors. Matching fails if it cannot obtain a required device, initialization fails, or camera creation fails for every sensor. The manager adds cameras without duplicate IDs to its list and emits cameraAdded, but this excerpt does not show the internal path by which registration requests reach the manager or how failures propagate.

## Repeated Matching per Factory and Device Addition

After a successful match, the manager creates a new handler from the same factory and tries again. On failure, it stops repeating for that factory.

```mermaid
flowchart TB
  v1["Selected factory"]
  v2["New handler match"]
  v3["Retry same factory"]
  v4["End factory attempts"]
  v5["Device added signal"]
  v1 -->|"Create a handler and try <br/>matching"| v2
  v2 -->|"Continue on success"| v3
  v3 -->|"Repeat with a new instance"| v2
  v2 -->|"Stop on failure"| v4
  v5 -->|"Restart matching after <br/>successful initialization"| v1
```

For example, if the manager finds rkisp1 in the preference list and the first match succeeds, it tries a new instance from the same factory. If the first match fails, it makes no further attempts with that factory. When a device is added after successful initialization, the manager invokes the same matching process again. This loop alone does not establish how devices are prevented from being selected again or guarantee that every handler’s matching process will terminate. Without a list, the per-factory loop is the same, but it tries all registered factories.

## Camera and Handler Reference Lifetimes

Previously, the manager's pipes\_ vector held references to handlers, so a handler could remain until manager cleanup even after its cameras disappeared. One reported case records that after a UVC camera was unbound while the manager was running, its driver directory remained until the manager was stopped.

The pipes\_ vector was removed instead of changing the manager to release its references when cameras disconnect. The documented rationale was that cameras were already registered directly with the manager and each held a strong reference to its handler. The diagram compares the reference relationships before and after the change.

```mermaid
flowchart TB
  v1["Manager before change"]
  v2["Camera before change"]
  v3["Handler before change"]
  v4["Manager after change"]
  v5["Camera after change"]
  v6["Handler after change"]
  v1 -->|"Register camera"| v2
  v1 -->|"Reference through pipes#95;"| v3
  v2 -->|"Hold a strong reference"| v3
  v1 -->|"Remove pipes#95;"| v4
  v4 -->|"Register camera"| v5
  v5 -->|"Hold a strong reference"| v6
```

The current matching function holds each handler it creates in a local shared pointer, and cameras are registered separately with the manager. Historical records say the handler can also be destroyed when its last camera is destroyed, but the provided current source alone does not confirm whether the driver directory is removed after a UVC unbind.

## Factory Selection and Camera Registration Conditions

If the camera you want is not visible, first check whether its factory name is in the preference list.

If rkisp1 is being tried, also check the required devices, initialization, and conditions for creating cameras from sensors. The next chapter covers which streams can be requested and prepared from a registered Camera.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`e34d3a4f278e`](https://github.com/TTolsun/libcamera-sdd/commit/e34d3a4f278ec8491ce3b710e989fb2083af92f3)

Automated checks only. Human review pending.

<a id="doc-4"></a>

ForVendor

# Capture session stream configuration and multi-camera routing

Review copy

## Candidate selection when no role is specified

When no capture role is specified, it might seem that only preview is tried, but Raw is also tried if the first candidate does not meet the selection criteria.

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

The session selects the first candidate with a configuration whose entry count matches the number of requested roles. Once selected, it does not return to the Raw candidate if option application or pre-validation fails. When roles are specified explicitly, it tries only that combination.

## rkisp1 role combinations and path count limits

In rkisp1, explicitly combining Raw with another role causes configuration generation to be rejected, even through the common configuration interface.

```mermaid
flowchart TB
  v1["Explicit roles"]
  v2["Raw and another role"]
  v3["Single role or processed <br/>role combination"]
  v4["Generation rejected"]
  v5["Default configuration and <br/>validation"]
  v1 -->|"Specify together"| v2
  v1 -->|"Specify"| v3
  v2 -->|"Reject"| v4
  v3 -->|"Reject if the path count is <br/>exceeded or generation fails"| v4
  v3 -->|"Validate if generation <br/>succeeds"| v5
```

With one available path, it accepts at most one role; with a self path, it accepts at most two. If Raw and another role are requested without a self path, the request fails for exceeding the path count before the mixed-role check; generation can also fail for a single role. Default generation prefers an available main path and validates at the end, but does not check the returned status, so the generated configuration is not necessarily valid or guaranteed to retain the same path. Constraints on combinations in other pipelines cannot be determined here.

## Configuration adjustment and validation

The previous check only tested whether the stream configuration was empty, making it difficult to guarantee that a valid configuration reached the pipeline handler if the application modified the defaults. This was a limitation of the previous approach, not a separately documented rejected alternative.

The pipeline handler-backed validate() adjusts invalid configurations and lets the application accept the changes or retry with different parameters. The documented design rationale was to pass a valid configuration to configure() so the handler could rely on its validity.

Some configurations still cannot be adjusted automatically. cam stops on such Invalid configurations, and even if it accepts adjustments in normal mode, Camera::configure() returns -EINVAL if revalidation is not Valid.

## Pre-validation and revalidation during configuration

Even if the session accepts an adjusted configuration in normal mode, Camera must return exactly Valid on revalidation before it asks the handler to apply it.

```mermaid
flowchart TB
  v1["Configuration with options <br/>applied"]
  v2["Pre-validation"]
  v3["Camera state check"]
  v4["Stream association reset"]
  v5["Camera revalidation"]
  v6["Handler configuration"]
  v7["Configuration succeeded"]
  v8["Stop"]
  v1 -->|"Validate"| v2
  v2 -->|"Request configuration if <br/>Valid or Adjusted in normal <br/>mode"| v3
  v2 -->|"Stop if Invalid, or if <br/>Adjusted in strict-formats <br/>mode"| v8
  v3 -->|"Reset associations if the <br/>state check passes"| v4
  v3 -->|"Stop if the state check <br/>fails"| v8
  v4 -->|"Revalidate after resetting <br/>associations"| v5
  v5 -->|"Request configuration if <br/>Valid"| v6
  v5 -->|"Reject if Adjusted or <br/>Invalid"| v8
  v6 -->|"Complete if configuration <br/>and Stream association <br/>checks succeed"| v7
  v6 -->|"Stop if configuration fails <br/>or a Stream association is <br/>missing"| v8
```

Adjusted during pre-validation means the configuration has already changed, so revalidation can return Valid after the adjustment is accepted in normal mode. In strict-formats mode, pre-validation stops on Adjusted or Invalid. After passing the state check, Camera resets Stream associations and revalidates; if revalidation returns Adjusted or Invalid, the call returns -EINVAL. Even if revalidation returns Valid, an error occurs if handler configuration fails or a configuration entry lacks a Stream association afterward.

## Stream buffer allocation and request preparation

After successfully applying the configuration, cam prepares buffers for each configured stream, attaches them to requests, and starts the camera.

```mermaid
flowchart TB
  v1["Configuration succeeded"]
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

The allocator rejects duplicate allocations, delegates export to Camera, and manages the returned buffers. Camera checks access in the Configured state and verifies that the stream belongs to it and is active, so the session cannot export a stream merely because it selected it. The contract permits export after configuration and before start, or after stop; buffers returned by the handler must be suitable for requests on that stream and CPU-mappable via dmabuf. cam creates as many requests as the minimum actual allocation count and attaches one buffer per stream to each request. Other applications can provide external buffers for some or all streams and must prevent allocator buffers from being deleted while in use.

## Shared routing timing for imx8-isi multi-camera use

An application may want to configure two cameras separately and use them together, but it can also configure the second after starting the first. If shared routing were applied during each camera's configure, the first stream would already be active when the second is configured, violating the requirement to finish ISI routing before any stream becomes active.

The record from the change explains that setRouting was moved from configure to match to preserve this ordering. The first camera can start either before or after the other camera is configured.

```mermaid
flowchart TB
  v1["Allocation and route <br/>preparation in match"]
  v2["First device acquisition"]
  v3["Apply all routing"]
  v4["Configure and start first <br/>camera"]
  v5["Acquire and configure <br/>second camera"]
  v1 -->|"Acquire after preparation"| v2
  v2 -->|"Apply on first acquisition"| v3
  v3 -->|"Configure and start <br/>afterward"| v4
  v4 -->|"Proceed after the first <br/>start in this case"| v5
```

In the provided current implementation, match allocates pipes per camera and prepares the routing table. Routing is actually applied with ActiveFormat for all sensors on the first device acquisition and is not reapplied if the use count is already greater than 0. Thus, even when the second camera is configured after the first starts, shared routing need not be reapplied, but each camera must use its preallocated share of pipes.

## imx8-isi per-camera pipe allocation and stream limit

The current implementation assigns each camera a number of streams equal to the smaller of the integer quotient of the pipe count divided by the discovered camera count and kNumStreams, which is 3. match fails if there are more cameras than pipes.

With five pipes and two cameras, each is assigned two streams and one pipe remains. If each camera requests three entries, validation first reduces the count to two and marks the configuration Adjusted, then continues validating format and size.

```mermaid
flowchart TB
  v1["Pipe and camera counts"]
  v2["Compare quotient with limit <br/>of 3"]
  v3["Per-camera stream allocation"]
  v4["Request three entries"]
  v5["Reduce to two entries"]
  v6["Format and size validation"]
  v1 -->|"Calculate integer quotient"| v2
  v2 -->|"Allocate using the smaller <br/>value"| v3
  v3 -->|"Request after allocation"| v4
  v4 -->|"Reduce with five pipes"| v5
  v5 -->|"Mark Adjusted and continue"| v6
  v4 -->|"Keep the count and continue <br/>with eight pipes"| v6
```

With eight pipes and two cameras, each receives the maximum of three streams; the two remaining pipes do not increase that limit. The current code also applies a 2048-pixel input width limit to configurations with two or more streams, so the allocated count alone does not guarantee final validation success.

## Multi-camera configuration and observing concurrent completions

In the five-pipe case, validate the first camera's three-entry request, confirm that it was adjusted to two entries, and configure it. Prepare buffers and requests, start the camera, queue the requests, and observe whether the first request and its buffers complete.

After the first completion, keep the first camera running and continue queueing additional requests and buffers. For the second camera, confirm the adjustment to its three-entry request, configure it, prepare buffers and requests, start it, and queue the requests. To establish concurrent processing, check that new requests and buffers complete on both cameras after the second starts.

```mermaid
flowchart TB
  v1["First camera validation and <br/>configuration"]
  v2["First request preparation <br/>and start"]
  v3["Observe first completion"]
  v4["Additional first-camera <br/>requests"]
  v5["Second camera validation <br/>and configuration"]
  v6["Second camera start and <br/>requests"]
  v7["Observe new completions on <br/>both cameras"]
  v8["Check failure point"]
  v1 -->|"Confirm adjustment and <br/>prepare"| v2
  v2 -->|"Check request and buffer <br/>completion"| v3
  v3 -->|"Continue queueing requests"| v4
  v4 -->|"Proceed while the first <br/>camera runs"| v5
  v5 -->|"Confirm adjustment and <br/>prepare"| v6
  v6 -->|"Check new completions on <br/>both cameras after start"| v7
  v2 -->|"Check if start or queueing <br/>fails"| v8
  v3 -->|"Check if completion is not <br/>observed"| v8
  v5 -->|"Check if configuration fails"| v8
  v6 -->|"Check if start or queueing <br/>fails"| v8
  v7 -->|"Check if completions are <br/>not observed on both cameras"| v8
```

The current configure sets input pad formats for all ISI pipes allocated to the camera, including those for unused streams, and configures output pads and capture devices for each active stream. This avoids link validation failures at start because the prepared routing also includes unused pipes. Check the relevant point if an error occurs at any step or new completions are not observed on both cameras. The record contains no results from concurrent-use testing, so actual success must be verified by observation.

## Default path and path after validation

Even if the main path is preferred by default, the same path is not guaranteed to be selected after validation.

After selecting roles and a default path, see the next chapter for how sensors and paths constrain format and size.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`2b1a908b5222`](https://github.com/TTolsun/libcamera-sdd/commit/2b1a908b5222e26317d761a18e91d6ede93b6e16) · [`92df79112fb2`](https://github.com/TTolsun/libcamera-sdd/commit/92df79112fb22a9e08cdb5f354652a5a7ade7a6e) · [`src/libcamera/pipeline/imx8-isi/imx8-isi.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/pipeline/imx8-isi/imx8-isi.cpp)

Automated checks only. Human review pending.

<a id="doc-5"></a>

ForVendor

# Validating RAW formats and sizes for sensors and paths

Review copy

## Requested RAW size and sensor-returned size

You might expect a requested RAW size to remain unchanged, but the stream size can change if the sensor returns a different size. The available information does not establish which size the sensor will choose.

## Explicit sensor configuration and returned size validation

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
  v8["Constrain to returned size"]
  v9["Invalid"]
  v1 -->|"Branch if no configuration <br/>exists"| v2
  v1 -->|"Branch if a configuration <br/>exists"| v3
  v2 -->|"Query using the selected <br/>code"| v4
  v3 -->|"Query using the selected <br/>code"| v5
  v4 -->|"Sensor returns size"| v6
  v5 -->|"Sensor returns size"| v7
  v6 -->|"Use as minimum and maximum"| v8
  v7 -->|"Use if it matches the <br/>explicit output size"| v8
  v7 -->|"Return Invalid if it <br/>differs from the explicit <br/>output size"| v9
```

Without an explicit configuration, the query uses the constrained stream request size, so the stream can be adjusted to the returned size even if it differs from the original request. With an explicit configuration, the query uses the specified output size and returns Invalid if the result differs. Both cases use the sensor-returned size as the basis, but a mismatch with an explicit output size is handled separately.

## Media topology and sensor capabilities

The media device enumerates entities and links, while the sensor provides sizes and formats by code and a control interface.

```mermaid
flowchart TB
  v1["Media device"]
  v2["Entities and links"]
  v3["Sensor factory"]
  v4["Sensor"]
  v5["Formats and controls"]
  v1 -->|"Enumerates"| v2
  v3 -->|"Accepts an entity for <br/>creation"| v2
  v3 -->|"Requests creation"| v4
  v4 -->|"References an entity"| v2
  v4 -->|"Provides"| v5
```

The sensor factory can accept a media entity and request sensor creation. Conflating link discovery with querying sensor capabilities can lead to the mistaken assumption that a link alone reveals supported sizes. The confirmed declarations do not establish the actual topology or sensor selection order.

## RAW candidates based on sensor sizes and path limits

If the sensor resolution filter completes normally, each sensor size for a matching code whose width and height do not exceed the path's respective maximum width and height becomes a fixed-size RAW candidate.

```mermaid
flowchart TB
  v1["Video format enumeration"]
  v2["Known mappings and path <br/>limits"]
  v3["Defaults for empty <br/>enumeration"]
  v4["Sensor sizes by code"]
  v5["Fixed-size RAW candidates"]
  v6["Default RAW format"]
  v7["No sizes remain after <br/>filtering"]
  v8["Normal result not guaranteed"]
  v1 -->|"Collect known mappings if <br/>results exist"| v2
  v1 -->|"Use defaults if results are <br/>empty"| v3
  v3 -->|"Provide formats and limits"| v2
  v2 -->|"Provide matching RAW <br/>formats and maximum size"| v5
  v4 -->|"Add matching sizes within <br/>limits"| v5
  v2 -->|"Select by matching format <br/>bit count"| v6
  v4 -->|"Provide matching bus codes"| v6
  v4 -->|"Leave empty if sizes for <br/>all codes are filtered out"| v7
  v7 -->|"Access the last element of <br/>the empty list"| v8
```

The path enumerates video formats without specifying a sensor bus code and uses predetermined formats and resolution limits if the result is empty. It selects the matching format with the highest bit count as the default RAW format, but does not check whether any sizes within the limits were added for that code. If filtering leaves no sizes for any code, it accesses the last element of an empty list, so neither normal candidate generation nor an error return is guaranteed. No external condition preventing this was identified.

## Fallback resizer limits for older kernels

A change that removed fixed limits and relied solely on driver queries was reverted after causing an assertion failure on older kernels. According to the record at the time, rkisp1 drivers before Linux 6.4 had no ioctl to query limits dynamically. With the limits remaining at zero, if the sensor size list was empty, the back() call in the next query failed.

To address this, fixed resizer limits were restored as a fallback while retaining driver queries. Currently, if format enumeration returns no results, the code uses a fixed format list and retains the size limits supplied to the constructor.

The record at the time explained that removing the fixed values was premature because Linux 6.1 would be supported through December 2027. The current code still has a TODO to remove the fixed formats and sizes when long-term support for kernels before 6.4 ends.

## Fallback conditions for unsupported RAW formats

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
  v8["Replacement RAW format"]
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
  v7 -->|"Return Invalid"| v10
```

Path validation checks the RAW codes supported by the sensor and, if an explicit sensor configuration exists, its bit depth. If it cannot find a valid RAW format matching the explicit configuration, it returns Invalid. Even if a format is substituted, it must still pass the subsequent size check and V4L2 test.

## Path selection and sensor format query

Overall validation first tries available paths without adjustment, then permits adjustment if needed.

```mermaid
flowchart TB
  v1["Path validation"]
  v2["First attempt without <br/>adjustment"]
  v3["Retry with adjustment"]
  v4["Selected path configuration"]
  v5["Accumulated validation size"]
  v6["Sensor format query"]
  v7["Sensor resolution fallback"]
  v8["Invalid"]
  v1 -->|"Try first"| v2
  v2 -->|"Retry if needed"| v3
  v2 -->|"Select if conditions are met"| v4
  v3 -->|"Select if conditions are met"| v4
  v3 -->|"Return Invalid if all paths <br/>fail"| v8
  v4 -->|"Accumulate validation sizes"| v5
  v5 -->|"Use the code list and main <br/>path maximum size together"| v6
  v6 -->|"Use fallback if the <br/>returned size is null"| v7
```

When using the dewarper, the first attempt does not reject a path solely because it is Adjusted; it checks the dewarper output and buffer conditions. After copying successful configurations and connecting streams, validation accumulates the path validation sizes and queries the sensor format. The complete chain that ultimately applies the stored sensor format and validated stream configurations to the remaining devices has not been confirmed.

## Comparing V4L2 format tests and actual application

A V4L2 test does not change device settings, and the returned size and format must also be checked after actual application.

```mermaid
flowchart TB
  v1["Path configuration"]
  v2["V4L2 test"]
  v3["Store first plane <br/>information"]
  v4["Test failure"]
  v5["Application succeeded"]
  v6["Application failed"]
  v7["Size and fourcc match"]
  v8["Size or fourcc mismatch"]
  v9["Configuration succeeded"]
  v10["-EINVAL"]
  v1 -->|"Request a test"| v2
  v2 -->|"Store stride and frameSize <br/>on success"| v3
  v2 -->|"Return Invalid on failure"| v4
  v1 -->|"Request actual application <br/>and succeed"| v5
  v1 -->|"Return an error if <br/>application fails"| v6
  v5 -->|"Branch if returned size and <br/>fourcc match"| v7
  v5 -->|"Branch if returned size or <br/>fourcc differs"| v8
  v7 -->|"Complete configuration"| v9
  v8 -->|"Return an error"| v10
```

Even if the test returns a different size or fourcc, path validation stores the first plane's stride and size without copying the returned size or fourcc to the stream configuration or comparing them. If the returned size or fourcc differs after actual application succeeds, it returns -EINVAL, but it does not compare every plane property. When checking a requested RAW size, inspect the returned size and fourcc, and see the next chapter for how the active path's buffer count is passed to device preparation.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`6e24360d3fc9`](https://github.com/TTolsun/libcamera-sdd/commit/6e24360d3fc91cbeecb4f5cf432cd194bc098618) · [`4c30ed47f656`](https://github.com/TTolsun/libcamera-sdd/commit/4c30ed47f656d67b619470b9091ebf6661b8a778)

Automated checks only. Human review pending.

<a id="doc-6"></a>

ForDeveloper

# Frame Buffers and Capture Device Import Preparation

Review copy

## Separating Frame Memory from Device Preparation

Even after cam allocates buffers for capture, the device must prepare separately to accept them.

```mermaid
flowchart TB
  v1["cam frame buffers"]
  v2["Device import preparation"]
  v3["Capture queue"]
  v1 -->|"Provides buffers later"| v3
  v2 -->|"Prepares to manage incoming <br/>buffers"| v3
```

Allocating buffers may seem to complete device preparation, but cam allocates per-stream buffers and attaches them to requests before starting the camera, while the device prepares for import later. Import preparation itself does not allocate frame memory. Treating these responsibilities as one cannot explain a state where memory is available but the device is not yet ready to accept it. Some applications provide buffers externally, so cam's allocation order does not apply in every case.

## Minimum and User-Defined Stream Buffer Counts

Previously, rkisp1 always changed bufferCount to 4 when validating a stream configuration. A larger count specified by the user for allocation with FrameBufferAllocator was not preserved.

To address this, validation was changed to preserve larger user-specified counts while maintaining a minimum of 4. That change adjusted counts below 4 to 4 and marked the configuration as adjusted. Current active paths prepare for import using each stream's bufferCount.

```mermaid
flowchart TB
  v1["Specified bufferCount"]
  v2["Previous validation"]
  v3["Validation after the change"]
  v4["Set to 4"]
  v5["Preserve larger count"]
  v6["Adjust to minimum of 4"]
  v1 -->|"Uses previous validation"| v2
  v2 -->|"Always overwrites"| v4
  v1 -->|"Uses validation after the <br/>change"| v3
  v3 -->|"Preserves counts above 4"| v5
  v3 -->|"Marks adjusted if below 4"| v6
  v3 -->|"Keeps 4 unchanged"| v4
```

A stream's buffer count does not determine the scale of every operation. Currently, cam creates requests based on the smallest number of buffers allocated to any stream.

## Passing Buffer Counts to Active Paths

When the main path is active, the pipeline passes its stream's bufferCount to the path, which prepares to import the same number of buffers.

```mermaid
flowchart TB
  v1["Active main stream"]
  v2["Start main path"]
  v3["Import preparation"]
  v4["Inactive main path"]
  v5["Skip start call"]
  v6["Existing and active self <br/>stream"]
  v7["Start self path"]
  v1 -->|"Passes bufferCount"| v2
  v2 -->|"Passes the same count"| v3
  v4 -->|"Skips start"| v5
  v6 -->|"Passes its own bufferCount"| v7
  v7 -->|"Prepares using its own count"| v3
```

The self path also receives its own stream's count only when it exists and is active. Sensor size and RAW format support are separate conditions that narrow configuration candidates earlier; the full process by which the result is applied to the final stream configuration and device is not established here. When using the dewarper, separately provisioned ISP internal main path buffers use the minimum buffer count, so the passed count does not represent every internal buffer count.

## DMABUF Import and Streaming Start

importBuffers requests the supplied count from the driver using DMABUF and, on success, creates a cache with the same number of entries for index association.

```mermaid
flowchart TB
  v1["Import request"]
  v2["Cache creation"]
  v3["Import failure"]
  v4["Streaming start attempt"]
  v5["Running state"]
  v6["Release prepared resources"]
  v1 -->|"Creates cache if the driver <br/>request succeeds"| v2
  v1 -->|"Returns if a cache exists <br/>or the request fails"| v3
  v2 -->|"Attempts start after <br/>preparation succeeds"| v4
  v4 -->|"Sets running state if start <br/>succeeds"| v5
  v4 -->|"Releases resources if start <br/>fails"| v6
```

If import fails, streaming is not started; if starting fails, the prepared resources are released. Starting an already running path returns -EBUSY. When a cache already exists, the import implementation returns -EINVAL, although the comment says -EBUSY. This scope does not establish how the requested count maps to actual driver resources or whether success on this path leads to the entire camera starting.

## Buffer Queueing and Return Notification

When an actual buffer is queued to the capture device, the device can fill it with data and return it.

```mermaid
flowchart TB
  v1["Actual buffer"]
  v2["Queue buffer"]
  v3["Capture device"]
  v4["Return attempt"]
  v5["Returned buffer"]
  v6["No buffer"]
  v7["bufferReady"]
  v1 -->|"Provides buffer"| v2
  v2 -->|"Passes index and file <br/>descriptors if conditions <br/>are met"| v3
  v3 -->|"Can return a filled buffer"| v4
  v4 -->|"Can return a buffer"| v5
  v4 -->|"Can return null"| v6
  v5 -->|"Emits notification"| v7
```

queueBuffer obtains an index from the cache and passes the DMABUF file descriptors, but it cannot queue the buffer if the device is stopping, the cache is absent, or the plane count and contiguity conditions are not met. If dequeueBuffer returns null, bufferReady is not emitted. A buffer notification alone does not establish that a request has completed.

## Stopping a Path and Releasing Buffer Management

A running path attempts to stop streaming and then releases buffer management resources.

```mermaid
flowchart TB
  v1["Running path"]
  v2["Stop attempt"]
  v3["Release buffer management"]
  v4["Clear running state"]
  v5["Path not running"]
  v6["Return immediately"]
  v1 -->|"Attempts to stop streaming"| v2
  v2 -->|"Calls release regardless of <br/>success"| v3
  v3 -->|"Clears running state after <br/>release"| v4
  v5 -->|"Returns without work on stop"| v6
```

Because resource release is called even if streamOff fails, this flow alone cannot guarantee that streaming stopped successfully. When request completion is reported after the last buffer is filled is a separate question. See the next chapter for the conditions for submitting a request and completing it after buffer completion.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`521177161a76`](https://github.com/TTolsun/libcamera-sdd/commit/521177161a76949e85a76ddebe0694db7545ae4f)

Automated checks only. Human review pending.

<a id="doc-7"></a>

ForDeveloper

# Common request submission and ordered completion

Review copy

## Waiting for request completion after the last buffer

A capture request completion notification may not arrive immediately after the last buffer completes.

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

Although a request might seem complete as soon as all its buffers finish, the handler must separately complete the whole request after any necessary work. Even if the request has been completed, application notification waits until earlier submitted requests have finished.

## Request controls and per-stream buffers

A cam session includes frame controls and a buffer for each stream in a single request.

```mermaid
flowchart TB
  v1["cam request"]
  v2["Control list"]
  v3["Per-stream buffers"]
  v4["Result metadata"]
  v1 -->|"Contains"| v2
  v1 -->|"Associates with each stream"| v3
  v1 -->|"Makes available for <br/>retrieval"| v4
```

In the multiple-stream case, the session creates as many requests as the smallest number of buffers allocated to any stream, and adds the buffer at the same index from each stream to each request. It aborts configuration if allocation or buffer addition fails; this does not mean every application must include every stream. The session submits requests after the camera starts successfully. If a script is present, it merges the controls for the corresponding queue number immediately before submission, overwriting existing values. It does not submit if the capture limit has already been reached. The handler must configure the device so the request parameters apply to the frames captured into the supplied buffers, but the actual time of application cannot be determined here.

## Request readiness and device queue submission

The handler passes the request at the front of the pending queue to the device queue function only when the request is ready and the device queue has capacity.

```mermaid
flowchart TB
  v1["Front request"]
  v2["Not ready"]
  v3["Device queue full"]
  v4["Ready and queue has capacity"]
  v5["Device queue function"]
  v6["Cancelled request"]
  v1 -->|"Waits if not ready"| v2
  v1 -->|"Waits if the queue is full"| v3
  v1 -->|"Proceeds when both <br/>conditions are met"| v4
  v4 -->|"Passes to the function if <br/>not cancelled"| v5
  v4 -->|"Completes without passing <br/>to the function if already <br/>cancelled"| v6
```

For example, when the device queue reaches capacity, the next request remains in the pending queue. Even when capacity becomes available, a later request is not queued ahead of an unready front request, even if the later request is ready. A readiness signal or request completion can trigger queue processing again, but both conditions are checked again. If the device queue function fails, the request is cancelled and completed. The excerpt does not establish the full readiness process or every trigger for reprocessing.

## Buffer completion tracking and explicit request completion

The handler signals and tracks each buffer's completion, then separately and explicitly completes the whole request.

```mermaid
flowchart TB
  v1["Individual buffer completion"]
  v2["Buffer tracking update"]
  v3["Last buffer completion"]
  v4["Additional handler work"]
  v5["Explicit request completion"]
  v1 -->|"Updates tracking after <br/>signaling"| v2
  v2 -->|"Checks whether all buffers <br/>are complete"| v3
  v3 -->|"Additional work may remain <br/>if needed"| v4
  v3 -->|"Does not automatically <br/>complete"| v5
  v4 -->|"Calls after finishing the <br/>work"| v5
```

completeBuffer signals buffer completion, updates the tracking state, and returns whether all buffers are complete. Treating the last buffer completion and request completion as one event would leave no room to explain the work the handler may need to perform afterward. The handler explicitly calls completeRequest, and cancelled requests can also be completed. The handler must not access the request after completeRequest returns.

## Completion notifications in submission order and result output

Even when a request is completed, its notification waits for submission order if an earlier request is still pending.

```mermaid
flowchart TB
  v1["Earlier request pending"]
  v2["Later request completed"]
  v3["Later request notification"]
  v4["cam result output"]
  v1 -->|"Defers until the earlier <br/>request completes"| v3
  v2 -->|"Notifies in submission order"| v3
  v3 -->|"Outputs when conditions are <br/>met"| v4
```

If an earlier request is Pending, notification is held even if a later request completes first. For a completed request that was not cancelled, the cam session prints each buffer's sequence and the bytes used in each plane; if the option is enabled, it also prints request metadata. Cancelled requests and requests processed after the capture limit has already been reached return before this output. After reviewing completion notifications, see the next chapter for when the session can reuse a request for capture after reading its results.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

Automated checks only. Human review pending.

<a id="doc-8"></a>

ForDeveloper

# Capture session completion and request reuse

Review copy

## Sink buffer retention and waiting for reuse

A completed capture request is not immediately requeued if the sink is still using its buffers.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["Result inspection"]
  v3["Sink retains request"]
  v4["Waiting for reuse"]
  v1 -->|"Inspect if the limit has <br/>not been reached"| v2
  v2 -->|"Sink may retain the request"| v3
  v3 -->|"Defer reuse while retained"| v4
```

Once the buffers are filled and the request is complete, it is easy to expect another capture immediately. However, the sink may retain the request even after the session reads the results, so capture completion and buffer availability must be considered separately. If the capture limit has already been reached when processing starts, the session returns before reading the results.

## Sink release signal and requeueing paths

When the sink indicates that it has retained a request, the session waits for a release signal before attempting reuse.

```mermaid
flowchart TB
  v1["Completion processing"]
  v2["Sink returns false"]
  v3["Release signal"]
  v4["Reuse attempt"]
  v5["No sink or true return"]
  v6["Normal path reuse attempt"]
  v1 -->|"Continue if the sink <br/>retains the request"| v2
  v2 -->|"Wait for the signal"| v3
  v3 -->|"Trigger release handling"| v4
  v1 -->|"Continue if the sink does <br/>not retain the request"| v5
  v5 -->|"Continue if the capture <br/>limit has not been reached"| v6
```

The session ignores cancelled completed requests and defers processing of the others to the event loop. During processing, it calculates FPS from the first buffer's timestamp, reads each buffer's sequence and bytes used per plane, and prints request metadata if the option is enabled. If the sink's processRequest returns false, normal completion processing does not immediately requeue the request. Instead, sinkRelease attempts reuse when it receives the requestProcessed signal connected at startup. If there is no sink or it returns true, and the capture limit has not been reached, the normal path attempts reuse immediately. Check the sink implementation to determine when it actually emits the signal.

## Capture completion count and queue submission limit

When the capture limit is reached, normal completion processing signals completion and returns. A separate queue limit also applies to submission attempts on the release path.

```mermaid
flowchart TB
  v1["Completion count increment <br/>after sink processing"]
  v2["Capture limit reached"]
  v3["captureDone emission and <br/>return"]
  v4["Reuse after sink release"]
  v5["Queue limit check"]
  v6["Camera submission attempt"]
  v1 -->|"Continue when the nonzero <br/>limit is reached"| v2
  v2 -->|"Signal completion"| v3
  v4 -->|"Check before submission"| v5
  v5 -->|"Allow if the limit is zero <br/>or not yet reached"| v6
```

Even if the sink retains the request, the session increments the completion count after sink processing and result output. When it reaches a nonzero capture limit, it emits captureDone and returns from normal completion processing. If the sink later sends a release signal, sinkRelease attempts reuse and calls the queue function without checking the capture completion count, but does not submit to the camera if the queue count is at or above the limit. Neither limit check applies when the limit is zero. The queue count is incremented before the camera submission call, so it cannot be assumed to count successful submissions.

## Completion callbacks and event loop processing

Lengthy processing in a completion callback can block the CameraManager thread, affecting internal camera pipeline processing and real-time performance. The design documentation recommends avoiding prolonged blocking of this thread.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["CameraManager thread"]
  v3["Event loop"]
  v4["Completed request processing"]
  v1 -->|"Run on this thread"| v2
  v1 -->|"Defer non-cancelled requests"| v3
  v3 -->|"Process later"| v4
```

The current cam session ignores cancelled requests and defers processing of other completed requests to the event loop. Even with deferred processing, buffers cannot be reused while the sink retains the request, and the release timing depends on the sink implementation.

## Preserving buffer associations and resetting request state

ReuseBuffers preserves existing stream-to-buffer associations while resetting request state for the next submission.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["ReuseBuffers"]
  v3["Preserved buffer <br/>associations"]
  v4["Reset controls and result <br/>metadata"]
  v5["Fence usage path"]
  v6["Default and buffer <br/>reattachment"]
  v1 -->|"Reset for reuse"| v2
  v2 -->|"Preserve associations"| v3
  v2 -->|"Clear previous values"| v4
  v5 -->|"Consider reattachment with <br/>required fences"| v6
```

Treating requests and buffers as having the same state cannot explain how existing buffers can be reused while previous controls and result metadata are cleared. An empty buffer map does not gain new buffers, and it is not established here whether the buffers' own frame metadata is cleared. The specification says not to use this flag with fences, so consider resetting with Default and reattaching the buffers with the required fences. If a buffer still has a previous fence, it must first be retrieved. Controls needed for the next submission must be prepared again. If the session has a script and the queue limit has not been exceeded, it merges the values corresponding to the current queue count. See the IPA exchange in the next chapter for how each frame's settings and results are produced.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`Documentation/guides/application-developer.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/Documentation/guides/application-developer.rst)

Automated checks only. Human review pending.

<a id="doc-9"></a>

ForDeveloper

# IPA Frame Processing and Delayed Sensor Controls

Review copy

## Control History and Metadata After Buffer Readiness

Even after an image buffer is ready, the sensor controls and result metadata for that frame can still be processed.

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

It is easy to assume that all processing is complete once a buffer is filled. However, rkisp1 uses the sequence of a non-cancelled RAW image buffer to look up control history, passes it to the IPA, and merges the metadata emitted by the IPA into the corresponding request. This shows why buffer readiness and request completion are distinct events.

## Parameter and Statistics Processing for RAW and Non-RAW

The pipeline passes the frame number and request controls to the IPA, then prepares buffers according to whether the frame is RAW.

```mermaid
flowchart TB
  v1["Request and frame number"]
  v2["IPA frame context"]
  v3["Non-RAW parameter <br/>computation"]
  v4["Non-RAW statistics buffer <br/>queue"]
  v5["Ready non-RAW statistics"]
  v6["RAW image buffer queue"]
  v7["Ready RAW image"]
  v8["Sensor control history"]
  v9["IPA statistics processing"]
  v10["Metadata processing complete"]
  v1 -->|"Passes controls and <br/>allocates context"| v2
  v1 -->|"Requests computation with <br/>buffer cookie for non-RAW"| v3
  v3 -->|"Queues after computation if <br/>parameter queueing succeeds"| v4
  v4 -->|"Makes statistics buffer <br/>ready"| v5
  v1 -->|"Queues image path buffers <br/>directly for RAW"| v6
  v6 -->|"Makes image buffer ready"| v7
  v5 -->|"Looks up by sequence if not <br/>cancelled"| v8
  v7 -->|"Looks up by sequence if not <br/>cancelled"| v8
  v8 -->|"Passes retrieved values <br/>with frame number"| v9
  v5 -->|"Passes statistics cookie if <br/>not cancelled"| v9
  v7 -->|"Passes identifier 0 if not <br/>cancelled"| v9
  v5 -->|"Marks complete if cancelled"| v10
  v7 -->|"Marks complete if cancelled"| v10
```

The IPA allocates a frame context for the supplied number. For non-RAW frames, once parameter computation finishes, the pipeline queues the parameter buffer first and queues the statistics and image buffers only if that succeeds. When a non-cancelled statistics buffer is ready, the pipeline uses its sequence to look up delayed control history and passes it to processStats with the corresponding frame number and statistics buffer cookie. For RAW frames, it queues the available image path buffers directly instead of computing parameters. When a non-cancelled buffer is ready, it passes the history retrieved using the image sequence along with the frame number and identifier 0. In either case, if the relevant buffer is cancelled, the pipeline marks metadata processing complete without calling statistics processing.

## Roles of Frame Numbers and Buffer Sequences

The frame number links requests to results, while the device sequence is used to look up sensor control history.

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
  v3 -->|"Looks up history for <br/>non-cancelled buffer"| v4
  v5 -->|"Identifies buffer for <br/>non-RAW"| v6
  v4 -->|"Passes retrieved values"| v7
  v6 -->|"Provides statistics for <br/>non-RAW"| v7
  v1 -->|"Selects frame to process"| v7
```

The frame number passed for non-RAW statistics processing is the number in the request information found from the buffer. This value does not change even if the current frame number is updated to a value greater than the device sequence. For non-RAW frames, the IPA accesses the statistics buffer mapped by the cookie. For RAW frames, it sets the statistics pointer to null and does not read a statistics buffer using identifier 0. Treating frame numbers and sequences as the same cannot explain both result association and control history lookup when the two differ.

## Sensor Control Queue and Request Metadata

Sensor controls emitted by the IPA go to the delayed control queue, and metadata is merged into the corresponding request.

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
  v4 -->|"Finds request by frame <br/>number and merges metadata"| v5
```

The IPA records values extracted from the supplied sensor controls in the corresponding frame context and runs the active algorithms. In RAW configurations, algorithms that do not support RAW are disabled. The pipeline's sensor control callback neither uses the frame argument nor checks the queue insertion result, so the controls are not necessarily accepted. Treating both outputs as immediately applied results makes it difficult to explain how metadata is linked to a request and controls are written to the sensor according to their individual delays.

## Delayed Control History and Actual Sensor Application

Delayed control history returns values stored against a sequence; it does not reread the sensor.

```mermaid
flowchart TB
  v1["Per-sensor control delays"]
  v2["Frame start"]
  v3["Control writes"]
  v4["Device sequence"]
  v5["Stored history"]
  v6["Actual sensor application"]
  v1 -->|"Determines write timing per <br/>control"| v3
  v2 -->|"Triggers writes of updated <br/>values"| v3
  v4 -->|"Looks up using maximum delay"| v5
  v5 -->|"Requires separate <br/>verification of <br/>correspondence"| v6
  v3 -->|"Affects application <br/>depending on write success <br/>and sensor delay"| v6
```

When the camera is created, delayed controls are configured with sensor-specific delays and writes are connected to frame start. Updated values are written at different times according to the difference between each control's delay and the maximum delay, with priority VBLANK written separately first. Lookups use the sequence minus the maximum delay, or 0 if the result is negative. The documentation describes sufficient request queue depth as a condition for application and requires avoiding reads of values that are too old for the 16-slot history. The history can correspond to the values actually applied only if event delivery and sensor delays match the model and writes succeed. A TODO also remains to account for internal sensor delay in the frame number used when the IPA emits controls.

## Priority VBLANK Writes and Exposure Limits

Setting VBLANK and EXPOSURE in one VIDIOC_S_EXT_CTRLS call could cause the new EXPOSURE to be rejected. When an exposure time change altered the VBLANK limits, the driver could validate EXPOSURE against the previous VBLANK. Listing VBLANK first in the same call did not solve the problem.

To address this, current rkisp1 marks VBLANK for priority writing. If both values are updated in the same write operation, DelayedControls writes VBLANK first in a separate call, then writes the remaining controls together. This ordering allows the driver to update the permitted limits before receiving the new EXPOSURE.

```mermaid
flowchart TB
  v1["Both values updated"]
  v2["Previous batch write"]
  v3["Validation against old <br/>limits"]
  v4["Priority VBLANK write"]
  v5["Limits can be updated"]
  v6["Write remaining values"]
  v1 -->|"Uses previous approach"| v2
  v2 -->|"May reject EXPOSURE"| v3
  v1 -->|"Handles updates in same <br/>write operation"| v4
  v4 -->|"Allows driver to update <br/>limits"| v5
  v4 -->|"Calls without checking <br/>success"| v6
```

If control delays differ, the two values may also be written at different times. The current code calls the remaining write without checking whether the priority write succeeded or the limits were updated, so it does not guarantee actual application. DelayedControls handles only controls specified at creation, so even values intended for immediate application must be specified with delay 0.

## IPA Module Discovery and Proxy Selection

The manager finds a module by name and version range and selects a proxy based on signature validity.

```mermaid
flowchart TB
  v1["Name and version"]
  v2["Matching module"]
  v3["Threaded proxy"]
  v4["Isolated proxy"]
  v5["Creation failure"]
  v1 -->|"Finds matching module"| v2
  v1 -->|"Returns failure if no <br/>module exists"| v5
  v2 -->|"Creates if signature is <br/>valid"| v3
  v2 -->|"Creates if signature is <br/>invalid"| v4
  v3 -->|"Returns failure if proxy is <br/>invalid"| v5
  v4 -->|"Returns failure if proxy is <br/>invalid"| v5
```

The IPA provides a common interface and a C linkage creation entry point, and the rkisp1 module creates its IPA at that entry point. rkisp1 requests version 1, connects sensor control, parameter completion, and metadata callbacks, and fails to load if creation or initialization fails. The supplied material does not establish the internals of discovery or signature verification, the call chain from the pipeline to the manager, or the actual thread or process boundaries of each proxy.

## Mapping Lifetime of IPU3 Shared Buffers

The handler shares two types of buffers with the IPA for parameters and post-processing statistics for the same frame. The design document explains that they are passed through mapBuffers before start and mapped for CPU access, and that buffer IDs avoid repeated mapping and file handle transfers during streaming.

The IPU3 handler implementation also assigns IDs to both buffer types and passes them before starting the IPA. On the normal stop path, it stops the IPA, requests unmapBuffers, and releases the buffers. The IPA removes requested IDs from its mapping list if present and skips them otherwise.

```mermaid
flowchart TB
  v1["Buffer sharing"]
  v2["IPA start"]
  v3["Frame processing"]
  v4["IPA stop"]
  v5["Unmapping"]
  v6["Buffer release"]
  v1 -->|"Maps buffers before starting"| v2
  v2 -->|"Uses buffers by ID"| v3
  v3 -->|"Stops processing"| v4
  v4 -->|"Handler requests unmapping"| v5
  v5 -->|"Handler releases buffers"| v6
```

By design, when ImgU successfully processes a frame, the IPA receives and processes statistics through processStats and returns metadata through metadataReady. Algorithms must finish accessing buffers before unmapping. After unmapping, they cannot access them even through retained addresses.

## IPU3 Parameter Structures and use Flags

Suppose an IPU3 algorithm developer changes only part of a structure and enables its use flag to pass new ISP settings for a frame. Contrary to expectations, a reused parameter buffer may retain uninitialized values or values from a previous frame, violating the requirement that the entire structure with the enabled flag contain appropriate values.

The current computeParams initializes only the use field, not the entire buffer, and calls each algorithm's prepare. Because the kernel reads only structures whose use flag is enabled, an algorithm must set the flag for each structure it modifies and properly initialize the entire structure. Clearing the entire buffer can remove previous contents but may incur processing cost.

```mermaid
flowchart TB
  v1["Parameter buffer"]
  v2["use initialization"]
  v3["Algorithm prepare"]
  v4["Structure and flag"]
  v5["Completion signal"]
  v6["ImgU queue"]
  v1 -->|"Initializes use when ID is <br/>found"| v2
  v2 -->|"Passes buffer and frame <br/>state"| v3
  v3 -->|"Algorithm initializes <br/>structure and sets flag"| v4
  v4 -->|"Signals when prepare <br/>finishes"| v5
  v5 -->|"Handler queues with RAW <br/>frame"| v6
```

If it finds the buffer ID for the same frame, the IPA emits paramsComputed after prepare finishes without further validation. According to the design document, the handler queues this buffer to ImgU with the RAW frame. During testing, check the enabled flags and entire structures when it is safe to access them. If the ID is missing, the IPA logs an error and returns without a completion signal.

## IPU3 Frame Contexts and Statistics Matching

When statistics for a previously prepared frame return, reading only the latest state may yield a state different from the one applied to the frame that generated the statistics. The design document suggests extending per-frame history for algorithms that need it, while stating that a single IPAFrameContext without history was used when the document was written.

The presented IPU3 implementation creates a context queue of size 16 and looks up state by frame number in both computeParams and processStats. FCQueue assumes request numbers and sensor frame numbers match and increase monotonically, and the handler must keep the number of in-flight requests within the queue size. The value 16 is the queue capacity, not a guaranteed frame delay.

```mermaid
flowchart TB
  v1["Parameter preparation"]
  v2["Statistics processing"]
  v3["Frame context"]
  v4["Completion metadata"]
  v1 -->|"Looks up by frame number"| v3
  v2 -->|"Looks up by frame number"| v3
  v2 -->|"Returns results for <br/>completed frame"| v4
```

Trace and verify the preparation state, statistics, and completion metadata for the same frame. Under the public ExposureTime contract, when ExposureTimeMode is Auto, the requested ExposureTime value is ignored and metadata reports the exposure time used for that frame. If processing arrives before the request, FCQueue initializes the context and logs the event, but the late request's controls are not applied. This record contains no actual application timing or device test results, so the applied values and metadata for the frame must be verified separately.

## Frame State and Sensor Application Conditions

To assess actual sensor application, check frame start event delivery, sensor-specific delays, device write results, and sufficient request queue depth together.

In the next chapter, see how frame state and measurements passed to the IPA are used in automatic exposure processing.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`96c0eb338e5e`](https://github.com/TTolsun/libcamera-sdd/commit/96c0eb338e5e9168147538736b688601c00b87f9) · [`src/ipa/ipu3/ipu3.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipu3.cpp) · [`src/ipa/ipu3/ipu3-ipa-design-guide.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipu3-ipa-design-guide.rst) · [`src/libcamera/pipeline/ipu3/ipu3.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/pipeline/ipu3/ipu3.cpp) · [`src/ipa/ipu3/ipa_context.h`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipa_context.h) · [`src/ipa/libipa/fc_queue.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/libipa/fc_queue.cpp) · [`src/libcamera/control_ids_core.yaml`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/control_ids_core.yaml)

Automated checks only. Human review pending.

<a id="doc-10"></a>

ForDeveloper

# Frame alignment for auto exposure metering and manual transitions

Review copy

## Copying completed exposure values and manual transition delay

An app developer wants to switch from auto exposure to manual while preserving the current brightness. Copying the exposure value from a completed frame into the next request can cause an unexpected exposure jump when the manual value takes effect.

In the design example, when frame N+2 completes with exposure value 2, the app puts Manual and 2 in request N+3. In this example, application takes two frames, so N+3 and N+4 use auto values 3 and 4, and manual value 2 takes effect only at N+5.

```mermaid
flowchart TB
  v1["N+2 complete: auto value 2"]
  v2["N+3 request: Manual and 2"]
  v3["N+3 to N+4: auto values 3 <br/>and 4"]
  v4["N+5: manual value 2"]
  v1 -->|"Copy the completed value"| v2
  v2 -->|"Auto values change while <br/>awaiting application"| v3
  v2 -->|"Apply after two frames"| v4
  v3 -->|"Use manual value 2 after <br/>auto value 4"| v4
```

A completed result contains values used for a past frame. If the auto value changes during the delay, the copied value no longer matches the value immediately before the transition. The numbers are unitless examples that assume the auto value increases by 1 per frame; a two-frame delay is not guaranteed on every device.

## Omitting the manual value and using the last auto-calculated value

Request Manual mode for the item being switched, omit its manual value, and confirm that the mode changes to Manual in the completed result. After reading the applied value, if direct control is needed, submit a value close to it and verify its actual application in subsequent results.

Omitting the value alone is not enough. The design document notes that under a policy that generally preserves submitted control values, an old manual value submitted during Auto could reappear on transition to Manual. To prevent this, the public contract ignores and does not preserve the corresponding manual value submitted during Auto, and uses the last auto-calculated value when switching to Manual without a value.

ExposureTimeMode and AnalogueGainMode are independent. AeEnable changes both modes together, but individual modes specified in the same request take precedence. Check the individual modes in the result instead of AeEnable, which is input-only. A desired value can also accompany a Manual transition request, but brightness may change if it differs from the auto value at the transition. A best available default is used when starting in Manual without previously entering Auto.

```mermaid
flowchart TB
  v1["Auto result"]
  v2["Manual request: value <br/>omitted"]
  v3["Verify Manual result and <br/>applied value"]
  v4["Submit manual value if <br/>needed"]
  v5["Verify applied result"]
  v1 -->|"Switch the desired item"| v2
  v2 -->|"Wait for the mode to take <br/>effect"| v3
  v3 -->|"If needed, specify a value <br/>close to the verified value"| v4
  v4 -->|"Verify application and <br/>retention"| v5
```

In the design example, the N+3 request omits the value, and Manual with value 5 appears at N+5. However, the last Auto frame in the table, N+4, has value 4, while the description says the Manual value came from N+4, so the source of 5 cannot be established. The value 10 in request N+7 takes effect at N+9 and remains at N+10 even though N+8 omits the value. The example values are unitless; actual ExposureTime is in microseconds.

## Verifying transitions using individual modes and applied values

For each completed frame, check the individual modes together with the applied ExposureTime and AnalogueGain. A transition is confirmed when the item reports Manual and its applied value remains as intended. If the value jumps or does not persist, compare the sequence of requests and completed results and continuously observe the image.

If one item remains in Auto, it may continue to adjust, so overall brightness is not fixed. AeState represents the combined algorithm state: it reports Idle when both are Manual, and Searching or Converged according to convergence when either is Auto. The design document proposes AeState in place of the existing AeLocked, so do not substitute a lock-state check for checking the individual modes.

The common AGC code excerpt explains that when switching from Auto to Manual without the corresponding manual value, it records a transition flag on the frame, and the last calculated value is not known until prepare. This excerpt alone does not establish the full subsequent application path. The Raspberry Pi pipeline records the request sequence of the control list applied after the delay in metadata, which can be used to connect requests and results in that implementation.

## Auto exposure processing with and without statistics

Frames missing a histogram still undergo auto exposure processing. To understand the inputs to per-frame auto exposure processing, distinguish between frames with and without statistics.

```mermaid
flowchart TB
  v1["Frame statistics"]
  v2["Both statistics present"]
  v3["Missing statistics or <br/>pointer"]
  v4["Common processing with <br/>measurement arguments"]
  v5["Common processing without <br/>optional measurement <br/>arguments"]
  v1 -->|"Select when both AEC and <br/>histogram are present"| v2
  v1 -->|"Select when either is <br/>missing or the pointer is <br/>absent"| v3
  v2 -->|"Pass measurements and frame <br/>sensor values"| v4
  v3 -->|"Call without optional <br/>measurement arguments"| v5
```

Although missing statistics might suggest skipping processing, rkisp1 calls common processing without optional measurement arguments and records metering mode metadata. When both statistics are present, it builds inputs from measurements and frame sensor values. If any RAW stream is present, no statistics buffer is provided and false is passed for whether automatic control is allowed, but what common processing updates internally in that case is unverified.

## Common AGC and hardware-specific measurements

Common AGC provides the processing interface, and rkisp1 builds inputs from hardware measurements.

```mermaid
flowchart TB
  v1["Common AGC"]
  v2["rkisp1 measurements"]
  v3["IPU3 measurements"]
  v4["Common processing inputs"]
  v1 -->|"Provide the input interface"| v4
  v2 -->|"Build inputs including AEC <br/>mean and histogram when <br/>both statistics are present"| v4
  v3 -->|"Build inputs from AWB grid <br/>statistics"| v4
```

Common AGC provides configure, request, prepare, and process interfaces and state types, while rkisp1 configures measurement windows and weights. Treating these responsibilities as one makes it difficult to explain how IPU3 uses different statistics to build inputs for the same interface. This division works when each hardware implementation can produce inputs that fit the interface, but a shared interface does not guarantee identical measurement results.

## Default matrix when metering modes are missing

rkisp1 continues initialization with a default matrix mode even if it reads no valid metering modes from the tuning file. Previously, if no metering mode was specified, AGC initialization failed and the camera also failed to initialize.

To address this, the error was downgraded to a warning and initialization was changed to continue with a default mode. The histogram weights in the current default matrix mode are all 1.

```mermaid
flowchart TB
  v1["Tuning file"]
  v2["Registered metering modes"]
  v3["Default matrix mode"]
  v1 -->|"Read and register valid <br/>modes"| v2
  v1 -->|"Create when no valid modes <br/>exist"| v3
```

Unknown modes and modes with a weight count that differs from hardware requirements are skipped. If at least one mode is read successfully, a default matrix mode is not created, so check the tuning file to ensure the required metering modes are registered.

## Per-frame metering modes and sensor values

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
  v1 -->|"Provide sensor and <br/>frame-duration constraints <br/>and whether automatic <br/>control is allowed"| v5
  v2 -->|"Record the active metering <br/>mode during request <br/>processing"| v3
  v3 -->|"Select using the recorded <br/>mode when both statistics <br/>are present"| v4
  v4 -->|"Include in measurement <br/>inputs when both statistics <br/>are present"| v5
  v3 -->|"Provide frame sensor <br/>exposure when both <br/>statistics are present"| v5
  v3 -->|"Multiply sensor gain by <br/>frame quantization gain <br/>when compression is enabled"| v6
  v3 -->|"Use sensor gain when <br/>compression is disabled"| v7
  v6 -->|"Pass the multiplied gain <br/>when both statistics are <br/>present"| v5
  v7 -->|"Pass sensor gain when both <br/>statistics are present"| v5
  v2 -->|"Provide additional <br/>constraints when both <br/>statistics are present and <br/>WDR is not off"| v5
```

Even if the active metering mode changes after a mode is recorded for a frame, that frame's statistics use the weights of the recorded mode. If the request has no mode, the existing active mode is recorded. The session holds sensor and frame-duration constraints and whether automatic control is allowed, the active state holds current settings, and the frame state holds per-frame values. This distinction supports interpretation of measurements when the supplied sensor values match the frame, but additional WDR constraints are selected from the active WDR state at processing time.

## Android lock and Raspberry Pi transition approaches

In the Android HAL approach compared by the design document, AE remains automatic while the lock is enabled. The app copies values from a result reflecting the lock, then releases the lock and switches to manual. This description treats exposure and sensitivity together as automatic or manual, so it does not support switching them individually, and the app must wait for the lock to take effect.

The same document explains that in the existing Raspberry Pi approach, when AeEnable was false and a manual value was 0, the AEGC-calculated value was used for that item. This special-value approach prevents 0 from being used as a normal value. The document also states that it stops updating the values to set during the transition and does not restore the previous manual exposure time and gain.

This comparison describes the approaches recorded in the design document. The supplied Raspberry Pi IPA code handles AeEnable as a wrapper already converted into individual modes, but the excerpt alone cannot establish all current transition behavior or special-value handling. After verifying the transition result, also examine the sensor gain conversion boundary in the next section.

## Converting sensor gain and control codes

Determining which value to retain during a transition is separate from determining how values used for sensor control are represented. It is unverified whether this is the same implementation as the earlier transition example, but when a sensor helper is available, it converts an input gain code to gain and output gain to a code for sensor control.

```mermaid
flowchart TB
  v1["Input sensor gain code"]
  v2["Frame sensor gain"]
  v3["Output frame gain"]
  v4["Output sensor gain code"]
  v1 -->|"Convert using gain if a <br/>helper is available"| v2
  v1 -->|"Use unchanged in the common <br/>function if no helper is <br/>available"| v2
  v3 -->|"Convert using gainCode if a <br/>helper is available"| v4
  v3 -->|"Convert to uint32#95;t in the <br/>common function if no <br/>helper is available"| v4
```

rkisp1 returns -ENODEV during initialization if sensor helper creation fails. Conversion without a helper is a fallback path in the common function. Exposure is passed as an integer, and the output control list also includes vertical blanking, but input extraction does not read it. Sensor-specific conversion formulas and round-trip accuracy have not been verified. Directly check sensor control delays and the application path to determine whether values passed to the frame match those actually applied, then see the next chapter for how buffers and requests are connected in different usage environments.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`8fd673deaf9b`](https://github.com/TTolsun/libcamera-sdd/commit/8fd673deaf9beb2e9be9c81342f728c2b7b0513a) · [`Documentation/design/ae.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/Documentation/design/ae.rst) · [`src/libcamera/control_ids_core.yaml`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/control_ids_core.yaml) · [`src/ipa/libipa/agc.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/libipa/agc.cpp) · [`src/libcamera/pipeline/rpi/common/pipeline_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/pipeline/rpi/common/pipeline_base.cpp) · [`src/ipa/rpi/common/ipa_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/rpi/common/ipa_base.cpp)

Automated checks only. Human review pending.

<a id="doc-11"></a>

ForDeveloper

# Request buffer attachment and fences in Android and GStreamer

Review copy

## Direct buffer attachment and return of remaining fences

In Android Direct, a fence may remain and be returned with the result after a buffer is attached to a request.

```mermaid
flowchart TB
  v1["Android Direct buffer"]
  v2["Common request"]
  v3["Valid acquire fence"]
  v4["Frame buffer"]
  v5["Returned fence in result"]
  v1 -->|"Creates a frame buffer"| v4
  v2 -->|"References it if addition <br/>succeeds"| v4
  v3 -->|"Is moved to the buffer if <br/>addition succeeds"| v4
  v4 -->|"Returns any remaining fence"| v5
```

It is easy to assume that adding a buffer makes the request own and handle all related resources. However, the common request references the buffer, so the caller must keep it valid until the completion callback. Even after a valid fence is successfully added, any remaining fence is returned in the result.

## Direct buffer lifetime and fence attachment conditions

Android Direct adds a frame buffer, whose lifetime is managed by the descriptor, to the request with its stream. If the addition succeeds, it moves any valid acquire fence to the buffer.

```mermaid
flowchart TB
  v1["Android buffer handle"]
  v2["Descriptor#39;s frame buffer"]
  v3["Common request"]
  v4["Valid acquire fence"]
  v5["Rejected addition"]
  v1 -->|"Creates a dmabuf-backed <br/>frame buffer from the handle"| v2
  v3 -->|"References it if addition <br/>succeeds"| v2
  v4 -->|"Is moved to the buffer if <br/>addition succeeds"| v2
  v3 -->|"Rejects invalid or <br/>duplicate streams and other <br/>invalid cases"| v5
```

The common request attaches one buffer per stream but does not own it. Treating request attachment and descriptor lifetime management as a single responsibility obscures who keeps the buffer alive until completion. If the fence is invalid, it is not set on the buffer even if the addition succeeds. A null stream, a buffer with an existing fence, or a duplicate stream is rejected, and this Android call site does not check the return value.

## Checking for remaining fences and preserving request state

Previously, adding a buffer with a remaining fence could return an error while leaving the buffer effectively added to the request. The checks were reordered to look for a fence before changing request state. The diagram below shows how the error and request state differ.

```mermaid
flowchart TB
  v1["Buffer with remaining fence"]
  v2["Previous check order"]
  v3["May be added despite error"]
  v4["Current check order"]
  v5["Error before map insertion"]
  v1 -->|"Previously uses"| v2
  v2 -->|"May return an error after <br/>changing state"| v3
  v1 -->|"Now uses"| v4
  v4 -->|"Checks first"| v5
```

Currently, if a buffer has a remaining fence, the request returns -EEXIST before adding it to the stream-to-buffer map. The request holds only a reference to the buffer, so the caller must keep it valid until the completion callback. If waiting for the fence signal times out, the application must retrieve the remaining fence with FrameBuffer::releaseFence() before reusing the buffer.

## Returning fences in Direct completion results

When a Direct request completes, any fence remaining on the frame buffer passes through the descriptor to the result as a release fence.

```mermaid
flowchart TB
  v1["Frame buffer"]
  v2["Descriptor"]
  v3["Result buffer"]
  v4["No remaining fence"]
  v1 -->|"Retrieves and restores any <br/>remaining fence"| v2
  v2 -->|"Transfers ownership of the <br/>remaining fence"| v3
  v1 -->|"Does not restore a fence if <br/>none remains"| v4
```

When valid fences are present, the request is queued to the device after the fences on all buffers have signaled. An unsignaled fence causes the request to fail on timeout. The completion path retrieves any remaining fence and sets the result buffer's acquire fence to -1. If no fence remains, there is nothing to restore. Fence handling for Internal and Mapped cannot be determined from this Direct case alone.

## Request descriptors and wrappers by environment

Android uses a request descriptor, while GStreamer uses pads and a request wrapper, to connect to the common request.

```mermaid
flowchart TB
  v1["Android device open"]
  v2["Request descriptor"]
  v3["Common request"]
  v4["GStreamer pad"]
  v5["Request wrapper"]
  v1 -->|"Manages request state for <br/>the opened device"| v2
  v2 -->|"Owns the request"| v3
  v4 -->|"Provides streams and buffers"| v5
  v5 -->|"Owns the request"| v3
```

Android HAL initialization initializes the manager without opening a camera. A separate successful device open returns the camera3 device's common member. The descriptor stores the frame number, per-stream buffers, and result state. GStreamer has an always-present src pad and a requestable src\_%u pad, and returns an error if request creation fails. How Android request fields are populated and the full startup path of the GStreamer element are not established here.

## GStreamer buffer detachment and reference release

GStreamer uses the frame buffer's cookie to find and detach the GstBuffer, and the wrapper cleans up references remaining in the request map.

```mermaid
flowchart TB
  v1["Pad#39;s GstBuffer"]
  v2["Frame buffer cookie"]
  v3["Common request map"]
  v4["Detached GstBuffer"]
  v5["Wrapper cleanup of <br/>remaining references"]
  v1 -->|"Links it by pointer"| v2
  v3 -->|"Stores the buffer if <br/>addition succeeds"| v2
  v2 -->|"Finds it by stream, clears <br/>the cookie, and returns it"| v4
  v3 -->|"Cleans up remaining cookies <br/>when the wrapper is <br/>destroyed"| v5
```

If a buffer cannot be obtained from the pad pool, the code returns an error without queuing the request. If the stream has no buffer, detachment returns nullptr. When addition succeeds, detachment clears the buffer's cookie, and remaining buffers are unreferenced when the wrapper is destroyed. However, the cookie is set without checking the addition return value, so cleanup after a failed addition is not established. The initial acquisition of the buffer reference, and its delivery and lifetime after detachment, also need verification.

## Request and buffer completion paths by environment

After examining the attached buffers' lifetimes and fences, see how each environment handles completed requests and results.

In particular, examining Android's full request and internal buffer return paths and GStreamer's buffer delivery path after detachment can show how the connections described in this chapter lead into completion handling.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`32cc6717d268`](https://github.com/TTolsun/libcamera-sdd/commit/32cc6717d26820f55d2e8315ac2300d3a630417c)

Automated checks only. Human review pending.

<a id="doc-12"></a>

ForDeveloper

# Request completion across environments and Android shutdown and JPEG error handling

Review copy

## Deleting streams before stopping causes a buffer lifetime conflict

Android users expected the camera to close safely even while capture requests were in progress. Previously, however, streams were deleted before stopping, freeing buffers attached to requests. Accessing those buffers during stop caused a crash.

At the time, CameraDevice::processCaptureRequest added CameraStream buffers to a request according to the stream type. Cleaning up streams first violates the requirement that buffers remain alive while stop marks them FrameMetadata::FrameCancelled and completes them.

```mermaid
flowchart TB
  v1["processCaptureRequest"]
  v2["Stream buffers added to <br/>request"]
  v3["Early stream deletion"]
  v4["Buffer release"]
  v5["Cancellation completion <br/>during stop"]
  v6["Freed buffer access"]
  v1 -->|"Adds buffers according to <br/>stream type"| v2
  v3 -->|"Frees buffers before stop"| v4
  v2 -->|"Is affected by stream <br/>deletion"| v4
  v3 -->|"Proceeds with completion <br/>when stopped after deletion"| v5
  v4 -->|"Crashes if accessed after <br/>release"| v6
  v5 -->|"May access buffers during <br/>completion"| v6
```

Keeping streams alive until the stop call returns preserves the buffer lifetime needed for cancellation completion. The shutdown path must retain the streams and related resources in the meantime.

## Android stop and resource release order

CameraDevice::close currently calls CameraDevice::stop and then releases the camera. CameraDevice::stop acquires the state mutex, calls Camera::stop, clears the descriptor queue and streams in that order, and changes the state to Stopped.

The public Camera::stop contract promises to synchronously cancel and complete pending requests in an error state. On a normal stop, cancellation of the same request completes before stop returns. The CameraStream destructor then clears allocated buffers before releasing the allocator.

```mermaid
flowchart TB
  v1["close"]
  v2["Camera::stop"]
  v3["Normal stop"]
  v4["Not running or error"]
  v5["Descriptor queue deletion"]
  v6["Stream deletion"]
  v7["Buffer and allocator release"]
  v8["Camera release"]
  v1 -->|"Acquires the state mutex <br/>and calls stop"| v2
  v2 -->|"Synchronously cancels and <br/>completes pending requests <br/>on normal stop"| v3
  v2 -->|"May return if not running <br/>or on error"| v4
  v3 -->|"Clears after return"| v5
  v4 -->|"Clears without checking the <br/>return value"| v5
  v5 -->|"Clears next"| v6
  v6 -->|"Destructor releases <br/>buffers, then the allocator"| v7
  v7 -->|"Calls release after cleanup"| v8
```

Camera::stop returns without action if the camera is not running and may also return an error. CameraDevice::stop currently continues cleanup without checking the return value, so an error return alone does not establish that cancellation completed or release is safe.

## Conditions for verifying cancellation completion and post-processing lifetimes

Track the same request to check whether it and its buffers are pending before stop, and how each buffer and the request complete during a normal stop. If any buffer is cancelled, the request state becomes RequestCancelled after all buffers complete.

On a normal stop, observe whether request cancellation completes before Camera::stop returns. Before deleting descriptors and streams, also verify that post-processing has finished and no callbacks remain that could reference those objects. These are necessary lifetime conditions; they do not mean the shutdown code shown waits separately.

```mermaid
flowchart TB
  v1["Pending request and buffers"]
  v2["Cancellation completion <br/>during normal stop"]
  v3["Stop return"]
  v4["Post-processing and <br/>callback lifetime check"]
  v5["Descriptor and stream <br/>deletion"]
  v1 -->|"Tracks buffers and state of <br/>the same request"| v2
  v2 -->|"Completes before return on <br/>normal stop under the <br/>public contract"| v3
  v3 -->|"Checks lifetime conditions <br/>before deletion"| v4
  v4 -->|"Requires verification to <br/>determine whether deletion <br/>is safe"| v5
```

Also check the results and buffer states delivered to Android. Verifying cancellation completion order and post-processing and callback lifetimes can explain normal shutdown in this case, but the supplied record alone cannot establish the latter guarantees or safety when stop fails.

## Ordered completion notification for common requests

A request completion notification may not arrive immediately when the last buffer is filled, including for requests cancelled during stop.

```mermaid
flowchart TB
  v1["Last buffer completion"]
  v2["Explicit request completion"]
  v3["Earlier request pending"]
  v4["Completion notification"]
  v1 -->|"Does not complete the <br/>request automatically"| v2
  v2 -->|"Notifies when its <br/>submission-order turn <br/>arrives"| v4
  v3 -->|"Delays later request <br/>notifications while pending"| v4
```

Although notification may seem imminent once all buffers complete, the handler must explicitly complete the request. Even a completed request waits for notification if an earlier submitted request is pending; Camera emits the completion signal when its turn arrives. Cancelled requests can also be notified, so the signal alone does not establish successful capture or completion of environment-specific post-processing.

## Android input settings and result metadata

The Android request descriptor stores input settings and result metadata in separate fields.

```mermaid
flowchart TB
  v1["Request descriptor"]
  v2["Input settings"]
  v3["Result metadata"]
  v4["Single-value setEntry"]
  v5["Existing tag update"]
  v6["Missing tag addition"]
  v1 -->|"Stores by value"| v2
  v1 -->|"Stores in a separate unique <br/>pointer"| v3
  v2 -->|"Provides metadata operations"| v4
  v3 -->|"Provides metadata operations"| v4
  v4 -->|"Updates if the tag exists <br/>for a single arithmetic or <br/>enum value"| v5
  v4 -->|"Adds if the tag is absent <br/>for a single arithmetic or <br/>enum value"| v6
```

Treating settings and results as one state makes it hard to tell whether a value for the same tag is an input or a result. Passing a single arithmetic or enum value to setEntry updates an existing tag with updateEntry or adds a missing tag with addEntry. Arrays and containers have add and update overloads, but the same automatic branch has not been confirmed. Separate fields alone do not reveal tag conversion or result generation and delivery.

## Protection scope of the Android post-processing pending map

Android tracks streams requiring post-processing in a map and designates a mutex to protect it.

```mermaid
flowchart TB
  v1["Pending post-processing map"]
  v2["Streams requiring <br/>post-processing"]
  v3["streamsProcessMutex#95;"]
  v1 -->|"Tracks streams"| v2
  v3 -->|"Is designated to protect <br/>the map"| v1
```

Result metadata represents result information, while the pending map represents streams requiring post-processing. The same protection designation does not apply to settings, result metadata, or completion state. The declaration alone does not establish actual lock acquisition or post-processing order.

## JPEG output buffer capacity and reallocation

The Android framework expects to receive the completed JPEG in the output buffer supplied with the capture request. However, according to the current EncoderLibJpeg comment, jpeg_mem_dest reallocates when space is insufficient, so the result may not be written to the original buffer.

The encoder passes the address and size of the output buffer's first plane to the memory destination. Assuming that completed encoding means the original buffer contains the complete result fails if reallocation occurs. The excerpt does not establish how the reallocated result is ultimately handled.

```mermaid
flowchart TB
  v1["Output buffer plane"]
  v2["Current memory destination"]
  v3["Reallocated memory"]
  v4["Proposed bounded destination"]
  v5["JPEG data space"]
  v6["Blob header space"]
  v7["Insufficient capacity error"]
  v1 -->|"Passes address and size"| v2
  v2 -->|"Reallocates if space is <br/>insufficient"| v3
  v1 -->|"Defines the proposed <br/>destination bounds"| v4
  v4 -->|"Limits capacity to account <br/>for the header"| v5
  v1 -->|"Post-processor determines <br/>the header location"| v6
  v5 -->|"Fails if available capacity <br/>is insufficient"| v7
```

The code proposes a custom memory destination that prevents reallocation and reports failure when space is insufficient. An implementation must define the actual buffer bounds and JPEG data capacity with the post-processor placing the header at jpegBufferSize minus the size of camera3_jpeg_blob. Preserving the original buffer and header space means a JPEG cannot be delivered for captures with insufficient capacity.

## JPEG capacity exhaustion and buffer error propagation

If the proposed encoder is wired to return a negative error for insufficient capacity, the existing JPEG post-processor emits an error completion signal and returns. CameraStream converts the signal to a buffer error and passes it to CameraDevice.

CameraDevice first sets the buffer state to error, sends CAMERA3_MSG_ERROR_BUFFER for the affected frame and stream, and then sets the request descriptor state to error. It returns the post-processed internal buffer if present and delivers the result when all pending post-processing streams have finished.

```mermaid
flowchart TB
  v1["Encoder capacity exhaustion"]
  v2["Negative return"]
  v3["JPEG error completion"]
  v4["Buffer error state"]
  v5["Buffer error notification"]
  v6["Request descriptor error"]
  v7["Remaining post-processing <br/>completion"]
  v8["Error buffer return"]
  v1 -->|"Returns an error in the <br/>proposed implementation"| v2
  v2 -->|"Post-processor emits an <br/>error signal"| v3
  v3 -->|"Stream converts and passes <br/>the status"| v4
  v4 -->|"Notifies with the frame and <br/>stream"| v5
  v5 -->|"Sets the state after <br/>notification"| v6
  v6 -->|"Removes the pending entry <br/>and waits for the rest"| v7
  v7 -->|"Delivers the result when <br/>all finish"| v8
```

The public camera3 contract requires an output buffer that cannot be filled to be returned in an error state and ERROR_BUFFER to be reported. A separate rule applies when the entire capture fails: return all output buffers in error, send empty metadata and ERROR_REQUEST, and do not send individual ERROR_BUFFER or ERROR_RESULT notifications. The request descriptor's internal error state alone does not establish that a full capture failure was reported.

## Verification conditions for JPEG success and insufficient capacity

Using the same request as a basis, check both cases: the JPEG fits within the allowed capacity and it exceeds that capacity. After the result is returned, check whether the original framework buffer contains a complete JPEG and whether header space was preserved.

For the insufficient-capacity path, apply the proposed limit and then verify the encoder's negative return, the error notification for the affected frame and stream, and the return of the buffer in an error state, in that order. If other post-processing streams remain, wait until the result is returned.

The custom memory destination and extended error handling remain code TODOs. The excerpt does not show the final handling of the reallocated result or Android camera JPEG CTS results, so the checks above remain to be performed. Conclusions are limited to what verification establishes about buffer contents and reported states for success and failure.

## GStreamer completion queue and streaming task

GStreamer queues completed requests that match and are not cancelled, then resumes the streaming task.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["Front wrapper in submission <br/>queue"]
  v3["Match check after unlock"]
  v4["Matched and not cancelled"]
  v5["Mismatch or cancellation"]
  v6["Completion queue insertion"]
  v7["Unlock"]
  v8["Task resume"]
  v1 -->|"Reads metadata and removes <br/>the wrapper under lock#95;"| v2
  v2 -->|"Checks after releasing the <br/>lock"| v3
  v3 -->|"Proceeds if matched and not <br/>cancelled"| v4
  v3 -->|"Does not queue if <br/>mismatched or cancelled"| v5
  v4 -->|"Inserts under a separate <br/>lock#95; section"| v6
  v6 -->|"Releases the lock after <br/>insertion"| v7
  v7 -->|"Calls gst#95;task#95;resume after <br/>unlocking"| v8
```

When submitting a request, camera submission and wrapper insertion occur in the same lock\_ section. The callback reads metadata and removes the front wrapper under the lock, then unlocks and checks for a request match. Submission-order notifications in the common path support matching against the front wrapper, but the code does not check the submission return value and accesses the front before checking for an empty queue. It therefore does not guarantee matching if submission fails or other submitters exist.

## Completion queue processing and empty queue return values

Even if processRequest returns -ENOBUFS, it may have processed one request during that call.

```mermaid
flowchart TB
  v1["Completion queue check"]
  v2["Initially empty queue"]
  v3["One request dequeued"]
  v4["Pad processing outside lock"]
  v5["Immediate -ENOBUFS"]
  v6["-ENOBUFS after processing"]
  v7["Other return value"]
  v1 -->|"Detects an initially empty <br/>queue"| v2
  v2 -->|"Returns without pad <br/>processing"| v5
  v1 -->|"Dequeues under lock#95; if a <br/>request exists"| v3
  v3 -->|"Unlocks and processes the <br/>request"| v4
  v4 -->|"Returns if the queue was <br/>empty immediately after <br/>dequeue and no other error <br/>occurred"| v6
  v4 -->|"Returns according to <br/>conditions if requests <br/>remain or processing fails"| v7
```

If the queue is initially empty, the function immediately returns -ENOBUFS. If it dequeues the last request, it returns the same value after per-pad processing even if no other error occurs. It may return 0 if requests remain after dequeue and processing succeeds; buffer acquisition or copy failure may lead to -EPIPE. Pad processing occurs outside the lock to comply with the rule against holding lock\_ when calling other graph elements. When both locks are needed, stream_lock is acquired before lock\_.

## Post-completion processing conditions by environment

After receiving a completion signal, check the request state and remaining processing for the relevant environment separately.

The exact notification timing, handler-specific conditions for calling completion, and actual Android post-processing order are not established here. Examine each handler's completion-call conditions and the Android post-processing implementation. For GStreamer, check whether a callback occurs on submission failure, whether it is synchronous, which threads are involved, and whether other submitters exist.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`d1007485e4ee`](https://github.com/TTolsun/libcamera-sdd/commit/d1007485e4eeaf1f1c800ff954537ea6fe5cdcea) · [`src/android/camera_device.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_device.cpp) · [`src/libcamera/camera.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/camera.cpp) · [`src/android/camera_stream.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_stream.cpp) · [`src/libcamera/request.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/request.cpp) · [`src/android/camera_request.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_request.cpp) · [`src/android/jpeg/encoder_libjpeg.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/jpeg/encoder_libjpeg.cpp) · [`src/android/jpeg/post_processor_jpeg.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/jpeg/post_processor_jpeg.cpp) · [`include/android/hardware/libhardware/include/hardware/camera3.h`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/include/android/hardware/libhardware/include/hardware/camera3.h)

Automated checks only. Human review pending.
