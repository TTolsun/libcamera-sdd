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

   1. [Camera discovery and pipeline handler matching](#doc-3)
   2. [Capture Session Stream Configuration and Multi-Camera Routing](#doc-4)
   3. [Validating RAW formats and sizes for sensors and paths](#doc-5)
3. ForDeveloper

   1. [Frame Buffers and Capture Device Import Preparation](#doc-6)
   2. [Common request submission and ordered completion](#doc-7)
   3. [Capture Session Completion and Request Reuse](#doc-8)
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

Even after the last buffer in a capture session is filled, buffer completion alone does not mean the entire request is complete. The pipeline handler must explicitly complete the request, and request completion notifications are delivered in submission order.

## Contents

1. [The Common Camera Interface and Explicit Request Completion](#doc-2)
2. [Camera discovery and pipeline handler matching](#doc-3)
3. [Capture Session Stream Configuration and Multi-Camera Routing](#doc-4)
4. [Validating RAW formats and sizes for sensors and paths](#doc-5)
5. [Frame Buffers and Capture Device Import Preparation](#doc-6)
6. [Common request submission and ordered completion](#doc-7)
7. [Capture Session Completion and Request Reuse](#doc-8)
8. [IPA Frame Processing and Delayed Sensor Controls](#doc-9)
9. [Frame alignment for auto exposure metering and manual transitions](#doc-10)
10. [Request buffer attachment and fences in Android and GStreamer](#doc-11)
11. [Request completion across environments and Android shutdown and JPEG error handling](#doc-12)

## Architecture overview

Different camera hardware and operating environments connect through common camera and request interfaces. Pipelines handle hardware-specific configuration and request processing, while IPA algorithms process statistics to produce controls and metadata.

The diagram below shows relationships among components, from camera management to environment-specific integrations. The numbered table describes the conditions and behavior of each relationship, but the arrows alone do not indicate execution order.

```mermaid
flowchart TB
  v1["Camera management"]
  v2["Pipeline"]
  v3["Capture session"]
  v4["Common request"]
  v5["Devices and paths"]
  v6["IPA and algorithms"]
  v7["Environment integrations"]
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
| 1 | Camera management to pipeline | When a preferred pipeline list is specified, names that are found are tried in list order and names that are not found are skipped. | The manager creates handlers from registered factories and delegates matching against enumerated devices to them. |
| 2 | Capture session to pipeline | Buffers can be exported only for active streams, after configuration and before starting or after stopping. | The session generates and applies configurations from stream roles. The pipeline implements camera-specific configuration and provides buffers for active streams. |
| 3 | Pipeline to common request | The handler must explicitly complete the request even after the last buffer completes, and the request must not be accessed after the completion function returns. | The handler signals buffer completion and request completion separately, and delivers request completion notifications in submission order. |
| 4 | Capture session to common request | If a sink holds a request, it is requeued after release. Once the capture count limit is reached, normal completion handling does not requeue it. | The session reads buffer metadata from completed requests and retains the buffers when reusing requests. |
| 5 | Pipeline to devices and paths | Applies when the path is enabled and started. | The rkisp1 pipeline passes the stream buffer count to the active path, which uses it to prepare for V4L2 buffer import. |
| 6 | Pipeline to IPA and algorithms | Non-RAW requests trigger parameter computation. When a non-cancelled RAW buffer is ready, delayed controls looked up by buffer sequence are passed to statistics processing. | The rkisp1 pipeline passes the frame number and request controls to the IPA, puts sensor controls returned by the IPA into delayed controls, and merges metadata into the corresponding request. |
| 7 | Environment integrations to common request | Applies when adding a buffer succeeds. Invalid streams and streams that already have a buffer attached, among others, are rejected. | An Android Direct stream attaches a frame buffer managed by the request descriptor to the common request along with the stream, and passes a valid fence to the buffer. |

## Component responsibilities

| Component | Responsibility |
| --- | --- |
| Camera management | Enumerates devices, creates pipeline handlers from registered factories, and attempts matching. Retries matching when a device is added. |
| Pipeline | Implements hardware-specific stream configuration and request processing, and distinguishes buffer completion from request completion. rkisp1 passes per-frame controls and statistics to the IPA and receives sensor controls and metadata. |
| Capture session | Selects stream roles, applies configuration, and handles completed requests in the cam application. If a sink holds a request, requeuing is deferred until it is released. |
| Devices and paths | Represent media topology and sensor capabilities, and validate formats and sizes against rkisp1 sensor and path constraints. Try or set V4L2 formats and prepare for buffer import. |
| IPA and algorithms | The IPA manager discovers modules and creates execution proxies based on signature validity. The rkisp1 IPA processes per-frame statistics and state and passes measurements to common auto-exposure processing. |
| Environment integrations | Connect Android and GStreamer requests and buffers to common requests and manage environment-specific completion handling. Android Direct streams pass fences to buffers and return remaining fences with results. |
| Common request | Groups capture controls and per-stream frame buffers and provides completion metadata. |

## Questions for further investigation

| Question | Why further investigation is needed |
| --- | --- |
| How are rkisp1 non-RAW statistics and delayed sensor controls linked per frame, and when are the controls applied to the physical sensor? | Calls passing a statistics buffer identifier and delayed controls looked up by buffer sequence to the IPA are visible, but the surrounding branches and actual sensor application are not sufficiently visible. A TODO also notes that sensor delay must be considered in the frame number used to emit controls. |
| How do Android and GStreamer manage request and buffer ownership through completion and return them? | The attachment of Android Direct buffers and fences and the return of results have been confirmed, but overall request ownership and internal buffer return remain unclear. In GStreamer, the connection from acquiring the initial buffer reference through delivering the completed buffer to a pad also needs verification. |
| How are sensor sizes and formats validated by rkisp1 applied to the final stream configuration and device? | Adding RAW size candidates and selecting the sensor format have been confirmed, but calculation of the accumulated sensor size, storage of the validated path configuration, and its subsequent application are omitted. |

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

Automated checks only. Human review pending.

<a id="doc-2"></a>

Start Here

# The Common Camera Interface and Explicit Request Completion

Review copy

## Separating Buffer Completion from Request Completion

During capture, the final buffer may be filled before the application receives the request completion notification it is waiting for.

```mermaid
flowchart TB
  v1["Final buffer completion"]
  v2["Handler request completion"]
  v3["Application completion <br/>notification"]
  v1 -->|"Does not automatically <br/>complete the request"| v2
  v2 -->|"Notifies after explicit <br/>completion"| v3
```

The common camera interface does not complete a request merely because all its buffers are complete. The handler must explicitly complete the request before the application receives a signal.

## Explicit Completion for Metadata and Completion Ordering

Previously, a request completed automatically when its final buffer completed. With this approach, a handler could not delay completion to wait for all metadata or ensure that requests completed in the order they were queued.

To address this, request completion became an explicit handler operation, and methods were added to the base class to help complete buffers and requests.

```mermaid
flowchart TB
  v1["Final buffer completion"]
  v2["Previous automatic <br/>completion"]
  v3["Opportunity to handle <br/>metadata and ordering"]
  v4["Explicit handler completion"]
  v1 -->|"Completes automatically in <br/>the previous approach"| v2
  v1 -->|"Allows processing before <br/>explicit completion"| v3
  v3 -->|"Completes after required <br/>work"| v4
```

The handler must finish any required work after the final buffer and call completeRequest(). This gives it an opportunity to wait for metadata and manage completion order, but each handler is responsible for the necessary processing.

At introduction, the three existing handlers completed requests when their buffers completed because they did not need more complex processing.

## Camera and Pipeline Handler Responsibilities

Applications manage configurations and requests through the common Camera interface, while the PipelineHandler associated with the Camera implements hardware-specific processing.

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

Camera generates and applies configurations and creates and submits requests. It also provides start and stop operations and completion signals.

The handler provides implementation points for generating and applying configurations, exporting buffers, and processing device requests. It also handles request registration and common queue processing. Applications can use the same interface while delegating camera-specific processing to the associated handler.

## Configuration Validation and Handler Application Conditions

A stream configuration created by rkisp1 is applied by the handler only if Camera is in a state that permits configuration and validation returns exactly Valid.

```mermaid
flowchart TB
  v1["rkisp1 configuration by role"]
  v2["Configuration validation"]
  v3["Valid"]
  v4["Adjusted or Invalid"]
  v5["Handler configuration <br/>application"]
  v6["Configuration review"]
  v1 -->|"Validates the configuration"| v2
  v2 -->|"Returns Valid if valid"| v3
  v2 -->|"Returns Adjusted or Invalid"| v4
  v3 -->|"Applies in an allowed state"| v5
  v4 -->|"Rejects this application <br/>attempt"| v6
```

The rkisp1 handler generates a configuration on a path selected for the requested roles and configures the sensor and pipeline when applying it. Adjusted means values were changed to supported ones, but they are not applied by that call. The application must decide whether to accept the adjusted values or try others.

Invalid means automatic adjustment is not possible. Configuration also fails if the handler reports an application error or stream associations are missing after application.

## From Request Creation to Completion Signal

Creating a request in Camera and submitting it to the device are separate operations.

```mermaid
flowchart TB
  v1["Request creation and <br/>registration"]
  v2["Request submission checks"]
  v3["Handler request processing"]
  v4["Final buffer completion"]
  v5["Explicit request completion"]
  v6["Completion signal"]
  v1 -->|"Checks on submission"| v2
  v2 -->|"Processes valid requests"| v3
  v3 -->|"Handles buffer completion"| v4
  v4 -->|"Does not automatically <br/>complete the request"| v5
  v5 -->|"Signals on completion"| v6
```

Camera creates requests in the Configured or Running state and registers them with the handler. On submission, it checks that the camera is Running, verifies request ownership, and checks buffers and active streams. The handler separates common request processing from hardware-specific device request processing.

A completion signal does not always mean capture succeeded. See Request Submission and Completion for the per-request completion procedure, and Camera Discovery and Pipeline Handler Matching for how a handler is selected for a connected device.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`b2c06cf40975`](https://github.com/TTolsun/libcamera-sdd/commit/b2c06cf40975398eb56be74fa3cd5d1b7b13cb50)

Automated checks only. Human review pending.

<a id="doc-3"></a>

ForVendor

# Camera discovery and pipeline handler matching

Review copy

## Factory selection by preference list

A connected camera may not appear if its factory is not found in the preference list. Knowing which factories the manager tries when a list exists helps identify where discovery stopped.

```mermaid
flowchart TB
  v1["Device enumeration succeeds"]
  v2["Preference list exists"]
  v3["Try found factories only"]
  v4["No preference list"]
  v5["Try all factories"]
  v1 -->|"Follow this path if a list <br/>exists"| v2
  v2 -->|"Limit attempts to list order"| v3
  v1 -->|"Follow this path if no list <br/>exists"| v4
  v4 -->|"Select all registered <br/>factories"| v5
```

After successful device enumeration, if a preference list exists, the manager looks up names in list order, tries only known factories, and skips unknown names. It does not fall back to all factories if the list is empty or no names are found. It tries all registered factories only when there is no preference list.

If the enumerator cannot be created or device enumeration fails, initialization ends without reaching matching.

## Factory names and handler creation

The manager delegates creation of a specific handler to the factory corresponding to a name found in the preference list.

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

rkisp1 uses a registration macro to associate a name with a handler type. Instead of the manager knowing device requirements for each hardware platform, the created handler can check its own requirements. This excerpt does not show how factories are added to the list or how name lookup works internally.

## rkisp1 device matching and camera registration

The created rkisp1 handler uses the enumerator passed by the manager to check device requirements and request camera registration. The diagram distinguishes the handler's match success conditions from the manager's conditions for adding a camera to its list.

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

rkisp1 returns a successful match if it obtains the required media device, checks the hardware revision and completes the required initialization, and successfully creates at least one camera from the connected sensors. Matching fails if it cannot obtain the required device, initialization fails, or camera creation fails for every sensor.

The manager adds cameras without duplicate IDs to its list and emits cameraAdded. This excerpt does not show the internal path by which registration requests reach the manager or how failures propagate.

## Repeated matching per factory and device addition

Each time a selected factory matches successfully, the manager creates a new handler and tries again.

```mermaid
flowchart TB
  v1["Selected factory"]
  v2["New handler match"]
  v3["Retry same factory"]
  v4["Stop using factory"]
  v5["Device added signal"]
  v1 -->|"Create a handler and try <br/>matching"| v2
  v2 -->|"Continue on success"| v3
  v3 -->|"Repeat with a new instance"| v2
  v2 -->|"Stop on failure"| v4
  v5 -->|"Restart matching after <br/>successful initialization"| v1
```

For example, if rkisp1 is found in the preference list and the first match succeeds, the manager tries a new instance from the same factory. If the first match fails, it makes no further attempts with that factory.

When a device is added after successful initialization, the manager invokes the same matching process again. This loop alone does not guarantee how devices avoid being selected again or that every handler has a termination condition. Without a preference list, the per-factory loop is the same, but it tries all registered factories.

## Camera and handler reference lifetimes

A historical record notes that unbinding a UVC camera while the manager was running left the driver directory in place until the manager stopped. At the time, the manager's pipes\_ vector referenced handlers, so a handler could remain until manager cleanup even after its camera disappeared.

The pipes\_ vector was removed instead of changing the manager to release its reference when a camera disconnects. The documented rationale was that cameras were already registered directly with the manager and held strong references to their respective handlers.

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
  v2 -->|"Hold strong reference"| v3
  v1 -->|"Remove pipes#95;"| v4
  v4 -->|"Register camera"| v5
  v5 -->|"Hold strong reference"| v6
```

The current matching function holds each created handler in a local shared pointer, and cameras are registered separately with the manager. According to the historical record, a handler can also be destroyed when its last camera is destroyed. The provided current source alone does not establish whether the driver directory is removed after a UVC unbind.

## Factory selection and camera registration conditions

If the camera you want does not appear, first check whether its factory name is in the preference list.

If rkisp1 is being tried, also check whether it obtained the required device, initialization succeeded, and a camera was created from a sensor. The next chapter covers stream requests and preparation for a registered Camera.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`e34d3a4f278e`](https://github.com/TTolsun/libcamera-sdd/commit/e34d3a4f278ec8491ce3b710e989fb2083af92f3)

Automated checks only. Human review pending.

<a id="doc-4"></a>

ForVendor

# Capture Session Stream Configuration and Multi-Camera Routing

Review copy

## Candidate Selection Without Explicit Roles

If no capture roles are specified, the session first tries the Viewfinder candidate for Preview. If it has no configuration or its entry count differs from the number of requested roles, the session also tries the Raw candidate.

```mermaid
flowchart TB
  v1["No roles specified"]
  v2["Viewfinder candidate"]
  v3["Raw candidate"]
  v4["Candidate selected"]
  v5["No candidate"]
  v1 -->|"Try first"| v2
  v2 -->|"Select if configured and <br/>the entry count matches"| v4
  v2 -->|"Try if unconfigured or the <br/>entry count differs"| v3
  v3 -->|"Select if configured and <br/>the entry count matches"| v4
  v3 -->|"Stop if unconfigured or the <br/>entry count differs"| v5
```

The session selects the first candidate with a configuration whose entry count matches the number of requested roles. It does not fall back to Raw if option application or pre-validation fails after selection. If roles are specified explicitly, it tries only the specified combination.

## rkisp1 Role Combinations and Path Count Limits

In rkisp1, specifying Raw together with another role prevents configuration generation, even through the common configuration interface.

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
  v3 -->|"Reject if the path count is <br/>exceeded or generation fails"| v4
  v3 -->|"Validate if generation <br/>succeeds"| v5
```

With only one path, rkisp1 accepts up to one role; with a self path, it accepts up to two. Without a self path, requesting Raw with another role fails the path count check before the mixed-role check, and generation can also fail for a single role.

Default configuration generation prefers an available main path and validates the result at the end. However, it does not check the returned status, so neither final validity nor retention of the same path after validation is guaranteed. The combination constraints of other pipelines cannot be determined here.

## Configuration Adjustment Choices and Validation

When an application modifies the default stream configuration, a non-empty configuration alone does not guarantee that the pipeline handler can use it. This is a limitation of the existing check, which only checked whether the configuration was empty; the approach was not separately proposed and rejected.

The pipeline handler-backed validate() adjusts invalid configurations. The application can accept the changes or retry with different parameters. The documented design rationale is to pass a valid configuration to configure() so the handler can rely on its validity.

Not every configuration can be adjusted automatically. cam stops on an Invalid configuration, and even if it accepts an adjustment in normal mode, Camera::configure() returns -EINVAL if revalidation does not return Valid.

## Pre-validation and Revalidation on Application

Even if the session accepts an adjusted configuration in normal mode, Camera asks the handler to apply it only when revalidation returns exactly Valid.

```mermaid
flowchart TB
  v1["Configuration with options <br/>applied"]
  v2["Pre-validation"]
  v3["Camera state check"]
  v4["Stream association <br/>initialization"]
  v5["Camera revalidation"]
  v6["Handler application"]
  v7["Application succeeded"]
  v8["Stop"]
  v1 -->|"Validate"| v2
  v2 -->|"Request application if <br/>Valid in any mode, or <br/>Adjusted in normal mode"| v3
  v2 -->|"Stop if Invalid in any <br/>mode, or if Adjusted in <br/>strict-formats"| v8
  v3 -->|"Initialize if the state <br/>check passes"| v4
  v3 -->|"Stop if the state check <br/>fails"| v8
  v4 -->|"Revalidate after <br/>initialization"| v5
  v5 -->|"Request application if Valid"| v6
  v5 -->|"Reject if Adjusted or <br/>Invalid"| v8
  v6 -->|"Complete if application and <br/>Stream association checks <br/>succeed"| v7
  v6 -->|"Stop if application fails <br/>or a Stream association is <br/>missing"| v8
```

If pre-validation returns Adjusted, the configuration has already changed, so revalidation may return Valid after normal mode accepts it. strict-formats does not accept Adjusted, and Invalid stops the process in either mode.

After passing the state check, Camera initializes the Stream associations and revalidates the configuration. If the result is Adjusted or Invalid, the call returns -EINVAL. Even if it is Valid, an error occurs if handler application fails or a configuration entry lacks a Stream association afterward.

## Stream Buffer Allocation and Request Preparation

After applying the configuration, cam must allocate buffers for each stream and attach them to requests before it can start the camera.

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
  v2 -->|"Delegate export if <br/>allocation is not duplicated"| v3
  v2 -->|"Stop on duplicate allocation"| v7
  v3 -->|"Call the handler if state, <br/>ownership, and active <br/>checks pass"| v4
  v3 -->|"Stop if a check fails"| v7
  v4 -->|"Prepare requests if <br/>allocation succeeds for all <br/>streams"| v5
  v4 -->|"Stop if export fails"| v7
  v5 -->|"Start if request creation <br/>and buffer attachment <br/>succeed"| v6
  v5 -->|"Stop if request creation or <br/>buffer attachment fails"| v7
```

The allocator rejects duplicate allocations, delegates buffer export to Camera, and manages the returned buffers. Camera checks that it is accessible in the Configured state and that the stream belongs to it and is active. The contract permits export after configuration and before start or after stop; buffers returned by the handler must suit requests for that stream and support CPU mapping through dmabuf.

cam creates as many requests as the smallest actual allocation count across streams and attaches one buffer per stream to each request. Other applications can provide external buffers for some or all streams. Buffers managed by the allocator must not be deleted while in use.

## Shared Routing Timing for imx8-isi Multi-Camera Use

When using two cameras together, the second camera can be configured after the first has started. If shared routing is applied during each configure, the first stream is already active when the second is configured, violating the requirement to complete ISI routing before any stream becomes active.

The record from the time of the change explains that setRouting was moved from configure to match to preserve this ordering. The first camera can start either before or after the other camera is configured.

```mermaid
flowchart TB
  v1["Allocation and route <br/>preparation in match"]
  v2["First device acquisition"]
  v3["Apply all routing"]
  v4["First camera configuration <br/>and start"]
  v5["Second camera acquisition <br/>and configuration"]
  v1 -->|"Acquire after preparation"| v2
  v2 -->|"Apply on first acquisition"| v3
  v3 -->|"Configure and start <br/>afterward"| v4
  v4 -->|"Proceed after the first <br/>start in this example"| v5
```

In the provided current implementation, match allocates pipes to each camera and prepares the routing table. Actual routing is applied with ActiveFormat for all sensors on the first device acquisition and is not reapplied if the use count is already greater than zero. Thus, even in the illustrated case, the second configuration does not require shared routing to be reapplied, but each camera must use its preallocated share of pipes.

## imx8-isi Per-Camera Pipe Allocation and Stream Limits

imx8-isi fails match if it discovers more cameras than pipes. Otherwise, it assigns each camera a stream limit equal to the smaller of the integer quotient of pipes divided by cameras and kNumStreams, which is 3.

With five pipes and two cameras, each gets two streams and one pipe remains unused. If each camera requests three entries, validation first reduces the count to two and marks it Adjusted, then continues validating format and size. With eight pipes and two cameras, validation keeps all three entries and checks format and size.

```mermaid
flowchart TB
  v1["Pipe and camera counts"]
  v2["Compare integer quotient <br/>with limit of 3"]
  v3["Per-camera stream allocation"]
  v4["Three-entry request"]
  v5["Reduction to two entries"]
  v6["Format and size validation"]
  v1 -->|"Calculate the integer <br/>quotient"| v2
  v2 -->|"Allocate the smaller value"| v3
  v3 -->|"Request after allocation"| v4
  v4 -->|"Reduce for five pipes"| v5
  v5 -->|"Mark Adjusted and continue"| v6
  v4 -->|"Keep the count and continue <br/>for eight pipes"| v6
```

Allocating eight pipes to two cameras gives each the limit of three streams. The remaining two pipes do not raise that limit. The current code also applies an input width limit of 2048 pixels to configurations with two or more streams, so staying within the allocated count does not guarantee final validation success.

## Multi-Camera Configuration and Concurrent Completion Observation

When using five pipes and two cameras together, verify that new requests and buffers complete on both cameras after the second starts. First, confirm that the first camera's three-entry request was adjusted to two entries and configure it. Then prepare buffers and requests, start the camera, queue them, and observe completion of the first request and its buffers.

After the first completion, keep the first camera running and continue queueing additional requests and buffers. For the second camera, confirm the adjustment to its three-entry request and configure it, then prepare buffers and requests, start it, and queue them.

```mermaid
flowchart TB
  v1["First camera validation and <br/>configuration"]
  v2["First request preparation <br/>and start"]
  v3["Observe first completion"]
  v4["Additional first camera <br/>requests"]
  v5["Second camera validation <br/>and configuration"]
  v6["Second camera start and <br/>requests"]
  v7["Observe new completions on <br/>both"]
  v8["Check failure point"]
  v1 -->|"Confirm the adjustment and <br/>prepare"| v2
  v2 -->|"Confirm request and buffer <br/>completion"| v3
  v3 -->|"Continue queueing requests"| v4
  v4 -->|"Proceed while the first <br/>camera runs"| v5
  v5 -->|"Confirm the adjustment and <br/>prepare"| v6
  v6 -->|"Confirm new completions on <br/>both after start"| v7
  v2 -->|"Check if start or queueing <br/>fails"| v8
  v3 -->|"Check if completion is not <br/>observed"| v8
  v5 -->|"Check if configuration fails"| v8
  v6 -->|"Check if start or queueing <br/>fails"| v8
  v7 -->|"Check if new completions <br/>are missing from one or <br/>both cameras"| v8
```

The current configure sets the input pad format on every ISI pipe allocated to the camera, including pipes for unused streams. It configures output pads and capture devices for each active stream. This is intended to prevent link validation failures at start, because the prepared routing also includes unused pipes.

If configuration, start, or queueing fails, or new completions are not observed on both cameras, check the point of failure. The record contains no concurrent-use test results, so actual success must be verified by observation.

## Default Path and Path After Validation

Even if the default configuration prefers the main path, it cannot be assumed that the same path remains selected after validation.

See the next chapter for the conditions under which the sensor and path constrain format and size after roles and the default path are selected.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`2b1a908b5222`](https://github.com/TTolsun/libcamera-sdd/commit/2b1a908b5222e26317d761a18e91d6ede93b6e16) · [`92df79112fb2`](https://github.com/TTolsun/libcamera-sdd/commit/92df79112fb22a9e08cdb5f354652a5a7ade7a6e) · [`src/libcamera/pipeline/imx8-isi/imx8-isi.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/pipeline/imx8-isi/imx8-isi.cpp)

Automated checks only. Human review pending.

<a id="doc-5"></a>

ForVendor

# Validating RAW formats and sizes for sensors and paths

Review copy

## Requested RAW size and sensor returned size

Even when a RAW size is requested, the stream size may change if the sensor returns a different size. The provided material does not establish which size the sensor will choose, so the returned size must be checked.

## Explicit sensor configuration and returned size validation

RAW path validation uses the size returned by the sensor as both the minimum and maximum stream size. The diagram shows how the returned size is handled with and without an explicit sensor configuration.

```mermaid
flowchart TB
  v1["RAW request"]
  v2["No explicit configuration"]
  v3["Explicit configuration"]
  v4["Query with bounded request"]
  v5["Query with explicit output <br/>size"]
  v6["Size returned without <br/>configuration"]
  v7["Size returned with <br/>configuration"]
  v8["Bound to returned size"]
  v9["Invalid"]
  v1 -->|"Branch if no configuration"| v2
  v1 -->|"Branch if configured"| v3
  v2 -->|"Query using selected code"| v4
  v3 -->|"Query using selected code"| v5
  v4 -->|"Sensor returns size"| v6
  v5 -->|"Sensor returns size"| v7
  v6 -->|"Use as minimum and maximum"| v8
  v7 -->|"Use if it matches the <br/>explicit output size"| v8
  v7 -->|"Return if it differs from <br/>the explicit output size"| v9
```

Without an explicit configuration, the sensor is queried using the selected code and the bounded stream request size. The stream can be adjusted to the returned size even if it differs from the original request.

With an explicit configuration, the sensor is queried using the selected code and specified output size. If the sensor returns a different size, validation returns Invalid without adjusting the stream.

## RAW candidates based on sensor sizes and path limits

RAW candidates are determined by both sensor supported sizes and path size limits. The diagram shows the criteria for fixed size candidates and the default RAW format, and when the size list can be empty.

```mermaid
flowchart TB
  v1["Video format enumeration"]
  v2["Known mappings and path <br/>limits"]
  v3["Empty enumeration defaults"]
  v4["Sizes by sensor code"]
  v5["Fixed size RAW candidates"]
  v6["Default RAW format"]
  v7["No sizes after filtering"]
  v8["Successful result not <br/>guaranteed"]
  v1 -->|"Collect known mappings if <br/>results exist"| v2
  v1 -->|"Use if enumeration is empty"| v3
  v3 -->|"Provide formats and limits"| v2
  v2 -->|"Provide matching RAW <br/>formats and maximum size"| v5
  v4 -->|"Add matching sizes within <br/>limits"| v5
  v2 -->|"Select by bit count of <br/>matching formats"| v6
  v4 -->|"Provide matching bus codes"| v6
  v4 -->|"Leave empty if sizes are <br/>filtered out for all codes"| v7
  v7 -->|"Access the last element of <br/>the empty list"| v8
```

The path enumerates video formats without specifying a sensor bus code. If enumeration returns results, it collects known mappings; otherwise, it uses predetermined formats and resolution limits. If sensor resolution filtering completes successfully, each size for a matching code becomes a fixed size RAW candidate when its width and height are each within the path maximum.

The default RAW format is the matching format with the highest bit count, but the code does not check whether a size within the limits was added for that code. If filtering leaves no sizes for any code, it accesses the last element of an empty list, so neither successful candidate generation nor an error return is guaranteed. No external condition preventing this was identified.

## Fallback resizer limits for older kernels

A change once removed the fixed limits and relied solely on driver queries, but it was reverted after assertion failures on older kernels. According to the record at the time, rkisp1 drivers before Linux 6.4 had no ioctl to query limits dynamically. The limits remained zero, and if the sensor size list was empty, a back() call in the next query failed.

The fix retained driver queries and restored fixed resizer limits as a fallback. Currently, an empty format enumeration triggers use of a fixed format list while preserving the size limits supplied to the constructor.

The record at the time explained that removing the fixed values was premature because Linux 6.1 was supported through December 2027. The current code retains a TODO to remove the fixed formats and sizes when long term support for kernels before 6.4 ends.

## Conditions for replacing unsupported RAW formats

Unsupported RAW formats are replaced or rejected depending on the explicit sensor configuration and available formats. The diagram compares the conditions for switching to another RAW format or NV12.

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
  v1 -->|"Branch if no configuration"| v2
  v1 -->|"Branch if configured"| v3
  v2 -->|"Branch if supported RAW <br/>exists"| v4
  v2 -->|"Branch if no supported RAW <br/>exists"| v5
  v4 -->|"May substitute a suitable <br/>format"| v8
  v5 -->|"May switch to NV12"| v9
  v3 -->|"Branch if a valid matching <br/>format exists"| v6
  v3 -->|"Branch if no valid matching <br/>format exists"| v7
  v6 -->|"May substitute"| v8
  v7 -->|"Return Invalid"| v10
```

Path validation checks the RAW codes supported by the sensor. Without an explicit configuration, it may substitute a suitable RAW format if a supported one exists, or switch to NV12 if none exists.

With an explicit configuration, validation must find a valid RAW format matching the specified bit depth; otherwise, it returns Invalid. Even after a format substitution, the configuration must pass the subsequent size check and V4L2 test.

## Path selection and sensor format query

Overall validation first tries available paths without adjustments, then retries with adjustments allowed if necessary. The diagram shows how the selected path's validation size is used to query the sensor format.

```mermaid
flowchart TB
  v1["Path validation"]
  v2["First attempt without <br/>adjustments"]
  v3["Retry with adjustments <br/>allowed"]
  v4["Selected path configuration"]
  v5["Accumulated validation size"]
  v6["Sensor format query"]
  v7["Sensor resolution fallback"]
  v8["Invalid"]
  v1 -->|"Try first"| v2
  v2 -->|"Retry if necessary"| v3
  v2 -->|"Select if conditions are met"| v4
  v3 -->|"Select if conditions are met"| v4
  v3 -->|"Return if all paths fail"| v8
  v4 -->|"Accumulate validation size"| v5
  v5 -->|"Use with code list and main <br/>path maximum size"| v6
  v6 -->|"Substitute if returned size <br/>is null"| v7
```

When using the dewarper, the first attempt does not reject a path solely because it is Adjusted; it also checks the dewarper output and buffer conditions. If all paths fail on the retry with adjustments allowed, validation returns Invalid.

After copying the successful configuration and connecting the stream, validation accumulates the path validation size. It queries the sensor format using that size, the code list, and the main path's maximum size, substituting the sensor resolution if the returned size is null. The complete chain by which the stored sensor format and validated stream configuration are ultimately applied to the remaining devices was not established.

## Media topology and sensor capabilities

To determine supported sensor sizes, distinguish media device link queries from sensor capability queries. The diagram shows how the sensor factory and sensor relate through a media entity.

```mermaid
flowchart TB
  v1["Media device"]
  v2["Media entity"]
  v3["Link"]
  v4["Sensor factory"]
  v5["Sensor"]
  v6["Sizes and formats by code"]
  v7["Control interface"]
  v1 -->|"Queries"| v2
  v1 -->|"Queries"| v3
  v4 -->|"May receive for sensor <br/>creation"| v2
  v4 -->|"May request creation"| v5
  v5 -->|"References"| v2
  v5 -->|"Provides"| v6
  v5 -->|"Provides"| v7
```

The media device queries entities and links. The sensor factory may receive a media entity and request sensor creation; the sensor references that entity and provides sizes and formats by code and a control interface.

A link alone therefore does not reveal the sensor's supported sizes. The declarations examined also do not establish the actual topology or sensor selection order.

## V4L2 format test and application

A V4L2 test does not change the device configuration, so the values returned after actual application must also be checked. The diagram compares what the test and application check and which errors they return.

```mermaid
flowchart TB
  v1["Path configuration"]
  v2["V4L2 test"]
  v3["Store first plane <br/>information"]
  v4["Test failure"]
  v5["Application succeeds"]
  v6["Application fails"]
  v7["Size and fourcc match"]
  v8["Size or fourcc differs"]
  v9["Configuration succeeds"]
  v10["-EINVAL"]
  v1 -->|"Request test"| v2
  v2 -->|"Store stride and frameSize <br/>on success"| v3
  v2 -->|"Return Invalid on failure"| v4
  v1 -->|"Request application and <br/>succeed"| v5
  v1 -->|"Return error if application <br/>fails"| v6
  v5 -->|"Branch if returned size and <br/>fourcc match"| v7
  v5 -->|"Branch if returned size or <br/>fourcc differs"| v8
  v7 -->|"Complete configuration"| v9
  v8 -->|"Return error"| v10
```

If the test fails, validation returns Invalid. If it succeeds, validation stores the first plane's stride and frameSize, but does not copy or compare a different returned size or fourcc with the stream configuration.

If actual application fails, it returns the corresponding error. Even if application succeeds, it returns -EINVAL if the returned size or fourcc differs from the request, but it does not compare every plane attribute. The next chapter explains how the active path's buffer count is passed to device preparation.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`6e24360d3fc9`](https://github.com/TTolsun/libcamera-sdd/commit/6e24360d3fc91cbeecb4f5cf432cd194bc098618) · [`4c30ed47f656`](https://github.com/TTolsun/libcamera-sdd/commit/4c30ed47f656d67b619470b9091ebf6661b8a778)

Automated checks only. Human review pending.

<a id="doc-6"></a>

ForDeveloper

# Frame Buffers and Capture Device Import Preparation

Review copy

## Separating Frame Memory from Device Preparation

Even when cam has frame buffers ready for capture, the capture device may not yet be ready to receive them.

```mermaid
flowchart TB
  v1["cam frame buffers"]
  v2["Device import preparation"]
  v3["Capture queue"]
  v1 -->|"Provides buffers later"| v3
  v2 -->|"Prepares to manage incoming <br/>buffers"| v3
```

Before starting the camera, cam allocates per-stream buffers and attaches them to requests; the device later prepares to import buffers. This preparation does not allocate frame memory, so the memory may already exist before the device is ready to receive it. Some applications provide buffers externally, so cam's allocation order does not apply in every case.

## Minimum and User-Defined Stream Buffer Counts

In older versions of rkisp1, validation always changed bufferCount to 4, even when a user specified more frame buffers for allocation by FrameBufferAllocator.

Validation was changed to ensure a minimum of 4 buffers while preserving larger user-specified counts.

```mermaid
flowchart TB
  v1["Specified bufferCount"]
  v2["Old validation"]
  v3["Changed validation"]
  v4["Set to 4"]
  v5["Preserve larger count"]
  v6["Adjust to minimum of 4"]
  v1 -->|"Uses old validation"| v2
  v2 -->|"Always overwrites"| v4
  v1 -->|"Uses changed validation"| v3
  v3 -->|"Preserves counts above 4"| v5
  v3 -->|"Marks adjusted if below 4"| v6
  v3 -->|"Preserves a count of 4"| v4
```

The changed validation adjusts values below 4 to 4 and marks the configuration as adjusted, while preserving values of 4 or higher. Each active path now prepares imports using its stream's bufferCount, but cam determines the number of requests to create from the smallest number of buffers allocated to any stream.

## Passing Buffer Counts to Active Paths

When starting an active main path, the pipeline passes its stream's bufferCount, and the path uses that count to prepare imports. The diagram below shows the conditions under which the main and self paths each pass a count.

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

If the main path is inactive, the start call is skipped. The self path passes its own stream's bufferCount and prepares using that count only if the path exists and is active.

The count passed does not represent the count of every internal buffer. When using the dewarper, the minimum buffer count is used for the separately allocated ISP internal main path buffers. Sensor size and RAW format support are separate conditions that narrow the configuration candidates earlier; the full process by which the result is applied to the final stream configuration and device is not established here.

## DMABUF Import and Streaming Startup

importBuffers requests the specified count from the driver using DMABUF and, on success, creates a cache of the same size for index mapping.

```mermaid
flowchart TB
  v1["Import request"]
  v2["Cache creation"]
  v3["Import failure"]
  v4["Streaming start attempt"]
  v5["Running state"]
  v6["Release prepared resources"]
  v1 -->|"Creates cache if the driver <br/>request succeeds"| v2
  v1 -->|"Returns failure if a cache <br/>exists or the request fails"| v3
  v2 -->|"Attempts to start after <br/>preparation succeeds"| v4
  v4 -->|"Sets running state if start <br/>succeeds"| v5
  v4 -->|"Releases resources if start <br/>fails"| v6
```

If import fails, no attempt is made to start streaming. If start fails after a successful import, the prepared resources are released; the path is set to running only if start succeeds.

Starting an already running path returns -EBUSY. When a cache already exists, the import implementation returns -EINVAL, although the comment says -EBUSY. This scope does not establish how the requested count translates to actual driver resources or whether this path's success leads to the entire camera starting.

## Buffer Queueing and Return Notifications

Once import preparation is complete, actual buffers can be queued to the capture device, which can fill and return them.

```mermaid
flowchart TB
  v1["Actual buffer"]
  v2["Queue buffer"]
  v3["Capture device"]
  v4["Return attempt"]
  v5["Returned buffer"]
  v6["No buffer"]
  v7["bufferReady"]
  v1 -->|"Provides a buffer"| v2
  v2 -->|"Passes index and file <br/>descriptor if conditions <br/>are met"| v3
  v3 -->|"Can return a filled buffer"| v4
  v4 -->|"Can return a buffer"| v5
  v4 -->|"Can return null"| v6
  v5 -->|"Emits a notification"| v7
```

queueBuffer obtains an index from the cache and passes the DMABUF file descriptor. It cannot queue the buffer if stopping is in progress, the cache is missing, or the plane count and contiguity conditions are not met.

When dequeueBuffer returns a buffer, a bufferReady notification is emitted; when it returns null, no notification is emitted. A notification that a buffer was returned does not by itself establish that the entire request is complete.

## Stopping a Path and Releasing Buffer Management

When stopping a running path, the code attempts to stop streaming and then releases buffer management resources.

```mermaid
flowchart TB
  v1["Running path"]
  v2["Stop attempt"]
  v3["Release buffer management"]
  v4["Clear running state"]
  v5["Non-running path"]
  v6["Return immediately"]
  v1 -->|"Attempts to stop"| v2
  v2 -->|"Calls release regardless of <br/>success"| v3
  v3 -->|"Clears running state after <br/>calling release"| v4
  v5 -->|"Returns without action on <br/>stop"| v6
```

For a running path, resource release is called even if streamOff fails, and the running state is cleared afterward. This flow alone therefore cannot guarantee that streaming stopped successfully. A path that is not running returns without further action.

When request completion is reported after the last buffer is filled must be verified separately. The next chapter examines request submission and the conditions for request completion after buffer completion.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`521177161a76`](https://github.com/TTolsun/libcamera-sdd/commit/521177161a76949e85a76ddebe0694db7545ae4f)

Automated checks only. Human review pending.

<a id="doc-7"></a>

ForDeveloper

# Common request submission and ordered completion

Review copy

## Waiting for request completion after the last buffer

The application may not receive a request completion notification even after the last buffer completes. Notification timing depends on the handler completing the request and the state of earlier requests.

```mermaid
flowchart TB
  v1["Last buffer completes"]
  v2["Handler completes request"]
  v3["Earlier request still <br/>pending"]
  v4["Application notification"]
  v1 -->|"Does not automatically <br/>complete request"| v2
  v2 -->|"Notifies in submission order"| v4
  v3 -->|"Delays until earlier <br/>requests complete"| v4
```

Even after all buffers complete, the handler must finish any required work and separately complete the entire request. After the request is completed, notification to the application is delayed if an earlier submitted request has not finished.

## Request controls and per-stream buffers

Requests submitted by a cam session contain controls to apply to the frame and buffers for each stream. Result metadata is also available from the request.

```mermaid
flowchart TB
  v1["cam request"]
  v2["Control list"]
  v3["Per-stream buffers"]
  v4["Result metadata"]
  v1 -->|"Contains"| v2
  v1 -->|"Associates with each stream"| v3
  v1 -->|"Makes available for lookup"| v4
```

In the multi-stream example, the session creates as many requests as the smallest number of buffers allocated to any stream. Each request contains the buffer at the same index for each stream. If allocation or buffer addition fails, setup stops. This does not mean every application must include every stream in each request.

The session submits requests after successfully starting the camera. If a script is present, it merges the controls for the corresponding queue number immediately before submission, overwriting existing values. It does not submit if the capture count limit has already been reached.

The handler must configure the device so that the request parameters apply to the frames captured into the provided buffers. The actual timing of their application cannot be determined here.

## Request readiness and device queue submission

The handler advances the request at the front of the pending queue only when it is ready and the device queue has capacity.

```mermaid
flowchart TB
  v1["Front request"]
  v2["Not ready"]
  v3["Device queue full"]
  v4["Ready and queue has capacity"]
  v5["Device queue function"]
  v6["Canceled request"]
  v1 -->|"Waits if not ready"| v2
  v1 -->|"Waits if queue is full"| v3
  v1 -->|"Advances when both <br/>conditions are met"| v4
  v4 -->|"Passes request if not <br/>canceled"| v5
  v4 -->|"Completes without passing <br/>if already canceled"| v6
```

When the device queue reaches capacity, the next request remains in the pending queue. Even when capacity becomes available, a ready request behind the front request is not queued first if the front request is not ready.

If a request that meets the conditions is already canceled, it is completed without being passed to the device queue function. If it is passed and the function fails, the request is canceled and completed. A readiness signal or request completion may restart queue processing, but both conditions are checked again. The excerpt does not reveal the full preparation process or every trigger for reprocessing.

## Buffer completion tracking and explicit request completion

Buffer completion and request completion are handled separately.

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
  v3 -->|"Does not automatically <br/>complete request"| v5
  v4 -->|"Calls after finishing work"| v5
```

completeBuffer signals buffer completion, updates the tracking state, and returns whether all buffers are complete. Automatically completing the request solely when the last buffer completes would not explain how the handler has room to perform necessary work afterward.

The handler explicitly calls completeRequest and can also complete canceled requests. The request must not be accessed after completeRequest returns.

## Completion notifications in submission order and result output

A completed request waits for notification if an earlier submitted request is still pending.

```mermaid
flowchart TB
  v1["Earlier request pending"]
  v2["Later request completed"]
  v3["Later request notification"]
  v4["cam result output"]
  v1 -->|"Delays notification until <br/>completion"| v3
  v2 -->|"Proceeds in submission order"| v3
  v3 -->|"Proceeds if output <br/>conditions are met"| v4
```

While an earlier request is Pending, notification of a later request is held even if the later request completes first. The time a request is completed can therefore differ from the time the application receives its notification.

For completed requests that were not canceled, the cam session prints each buffer's sequence number and bytes used per plane. It also prints request metadata if the option is enabled. Canceled requests and requests processed after the capture count limit has already been reached return before output.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

Automated checks only. Human review pending.

<a id="doc-8"></a>

ForDeveloper

# Capture Session Completion and Request Reuse

Review copy

## Sink Buffer Retention and Waiting for Reuse

Even a completed capture request cannot be requeued immediately while the sink is using its buffers.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["Check results"]
  v3["Request held by sink"]
  v4["Waiting for reuse"]
  v1 -->|"Check results if the limit <br/>has not yet been reached"| v2
  v2 -->|"Sink may hold the request"| v3
  v3 -->|"Defer while held"| v4
```

Request completion does not guarantee that its buffers are available for reuse. After reading the results, the session must still account for whether the sink holds the request. If the capture limit has already been reached when processing starts, it returns before reading the results.

## Sink Release Signal and Requeueing Paths

If the sink holds a request, the session attempts to reuse it after receiving a release signal. The diagram below shows where the release and normal paths diverge depending on whether the sink holds the request.

```mermaid
flowchart TB
  v1["Completion handling"]
  v2["Sink returns false"]
  v3["Release signal"]
  v4["Reuse attempt"]
  v5["No sink or sink returns true"]
  v6["Normal path reuse attempt"]
  v1 -->|"Continue if the sink holds <br/>the request"| v2
  v2 -->|"Wait for the signal"| v3
  v3 -->|"Invoke release handling"| v4
  v1 -->|"Continue if the sink does <br/>not hold the request"| v5
  v5 -->|"Continue if the capture <br/>limit has not been reached"| v6
```

The session ignores cancelled completed requests and defers processing the rest to the event loop. During processing, it calculates FPS from the first buffer's timestamp, reads each buffer's sequence and bytes used per plane, and prints request metadata if the option is enabled.

If the sink's processRequest returns false, normal completion handling does not immediately requeue the request. When the requestProcessed signal connected at startup arrives, sinkRelease attempts to reuse it, but the sink implementation must be checked to determine when the signal occurs. If there is no sink or it returns true, the normal path immediately attempts reuse if the capture limit has not been reached.

## Completed Capture Count and Queue Submission Limit

Even after normal completion handling ends because the capture limit was reached, a separate queue limit check applies if the sink releases the request later.

```mermaid
flowchart TB
  v1["Increment completion count <br/>after sink processing"]
  v2["Capture limit reached"]
  v3["Emit captureDone and return"]
  v4["Reuse after sink release"]
  v5["Queue limit check"]
  v6["Camera submission attempt"]
  v1 -->|"Continue when a nonzero <br/>limit is reached"| v2
  v2 -->|"Signal completion"| v3
  v4 -->|"Check before submission"| v5
  v5 -->|"Allow if the limit is 0 or <br/>has not been reached"| v6
```

The session increments the completion count after sink processing and result output, even if the sink holds the request. When a nonzero capture limit is reached, it emits captureDone and returns from normal completion handling.

When sinkRelease later receives the release signal, it attempts to reuse and queue the request without checking the completed capture count. However, it does not submit the request to the camera if the queue count is at or above the limit. A limit of 0 disables both limit checks. Because the queue count increments before the camera submission call, it cannot be assumed to equal the number of successful submissions.

## Completion Callback and Event Loop Processing

A long-running completion callback can block the CameraManager thread, affecting internal camera pipeline processing and real-time performance. The current cam session defers processing of non-cancelled requests to the event loop.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["CameraManager thread"]
  v3["Event loop"]
  v4["Process completed request"]
  v1 -->|"Run on this thread"| v2
  v1 -->|"Defer non-cancelled requests"| v3
  v3 -->|"Process later"| v4
```

The design documentation recommends avoiding prolonged blocking of the CameraManager thread. The current cam session ignores cancelled requests and processes the remaining completed requests later, but deferring processing alone does not make buffers held by the sink available for reuse. The release timing depends on the sink implementation.

## Preserving Buffer Associations and Resetting Request State

Using ReuseBuffers when reusing a request resets its state while preserving existing stream-to-buffer associations.

```mermaid
flowchart TB
  v1["Completed request"]
  v2["ReuseBuffers"]
  v3["Preserve buffer associations"]
  v4["Reset controls and result <br/>metadata"]
  v5["Fence path"]
  v6["Default and buffer <br/>reassociation"]
  v1 -->|"Reset for reuse"| v2
  v2 -->|"Preserve associations"| v3
  v2 -->|"Clear previous values"| v4
  v5 -->|"Consider reassociating <br/>buffers with required fences"| v6
```

ReuseBuffers clears previous controls and result metadata, but does not create new buffers in an empty buffer map. It is not established here whether it also clears the frame metadata on the buffers themselves.

The specification says not to use this flag with fences. Consider resetting with Default and reassociating the buffers with the required fences. If a buffer still has a previous fence, reclaim it first.

Controls needed for the next submission must be prepared again. If the session has a script and the queue limit has not been exceeded, it merges the values corresponding to the current queue count. The next chapter's discussion of IPA exchange explains how each frame's settings and results are produced.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`Documentation/guides/application-developer.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/Documentation/guides/application-developer.rst)

Automated checks only. Human review pending.

<a id="doc-9"></a>

ForDeveloper

# IPA Frame Processing and Delayed Sensor Controls

Review copy

## Control History and Metadata After Buffer Readiness

An image buffer being ready does not mean all processing required by the request is complete. For a non-cancelled RAW image, the sensor control history must still be looked up and linked to the result metadata. The diagram shows where the buffer sequence and frame number are used.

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

rkisp1 looks up control history using the sequence of a non-cancelled RAW image buffer and passes it to the IPA. The metadata emitted by the IPA is merged into the corresponding request, so buffer readiness and request completion must be distinguished.

## Parameter and Statistics Processing for RAW and Non-RAW

The pipeline handles parameter and statistics buffers differently for RAW and non-RAW frames.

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
  v10["Metadata processing complete"]
  v1 -->|"Passes controls and <br/>allocates context"| v2
  v1 -->|"Requests calculation with <br/>buffer cookie for non-RAW"| v3
  v3 -->|"Queues after calculation if <br/>parameter queuing succeeds"| v4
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

When the pipeline passes the frame number and request controls, the IPA allocates a frame context for that number. For non-RAW, it requests parameter calculation with a buffer cookie and queues the statistics and image buffers only if the parameter buffer is queued successfully after calculation.

When a non-cancelled statistics buffer is ready, the pipeline looks up delayed control history by buffer sequence and passes it to processStats with the frame number and statistics buffer cookie. For RAW, it queues the available image path buffers directly without parameter calculation. When a non-cancelled image is ready, it passes the history looked up by its sequence along with the frame number and identifier 0.

On either path, if the relevant buffer is cancelled, the pipeline marks metadata processing complete without calling statistics processing.

## Roles of Frame Numbers and Buffer Sequences

Treating frame numbers and buffer sequences as the same value during statistics processing can link requests to the wrong history.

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
  v5 -->|"Identifies buffer for <br/>non-RAW"| v6
  v4 -->|"Passes retrieved values"| v7
  v6 -->|"Provides statistics for <br/>non-RAW"| v7
  v1 -->|"Specifies frame to process"| v7
```

The frame number passed for non-RAW statistics processing comes from the request information found for the buffer. Updating the current frame number to exceed the device sequence does not change the number passed, and control history is looked up by buffer sequence.

For non-RAW, the IPA accesses the statistics buffer mapped by the cookie. For RAW, the statistics pointer is null, so it does not read a statistics buffer using identifier 0.

## Sensor Control Queue and Request Metadata

Sensor controls and metadata emitted by the IPA take different paths. The diagram shows the order in which controls reach the queue and how metadata is linked to a request.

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

The IPA records values extracted from the received sensor controls in the corresponding frame context, then runs the active algorithms. In a RAW configuration, it disables algorithms that do not support RAW.

After processing, the IPA emits sensor controls first and metadata second. The pipeline finds the request by frame number and merges the metadata, but the sensor control callback neither uses the frame argument nor checks the queue insertion result, so the controls cannot be assumed to have been accepted.

## Priority VBLANK Writes and Exposure Limits

Setting VBLANK and EXPOSURE in one VIDIOC_S_EXT_CTRLS call could cause the new EXPOSURE to be rejected. The driver could check EXPOSURE against the old VBLANK even when a change in exposure time changed the VBLANK limit. Listing VBLANK first in the same call did not solve the problem.

rkisp1 currently designates VBLANK for priority writing. If both values are updated in the same write operation, DelayedControls writes VBLANK first in a separate call, then writes the remaining controls together.

```mermaid
flowchart TB
  v1["Both values updated"]
  v2["Previous batch write"]
  v3["Check against old VBLANK"]
  v4["Possible EXPOSURE rejection"]
  v5["Priority VBLANK write"]
  v6["Possible limit update"]
  v7["Write remaining values"]
  v1 -->|"Uses previous approach"| v2
  v2 -->|"Driver may check"| v3
  v3 -->|"Check may reject EXPOSURE"| v4
  v1 -->|"Writes first if both values <br/>update in the same operation"| v5
  v5 -->|"Driver may update limit"| v6
  v5 -->|"Calls without confirming <br/>priority write success or <br/>limit update"| v7
```

This order gives the driver a chance to update the allowed limit before receiving the new EXPOSURE. However, the code calls the remaining write without checking whether the priority write succeeded or the limit was updated, and differing control delays can cause the two values to be written at different times.

DelayedControls handles only controls specified at creation. Values to be applied immediately must also be specified with a delay of 0.

## Delayed Control History and Actual Sensor Application

Finding a value in delayed control history does not establish that the sensor applied it; that must be checked separately.

```mermaid
flowchart TB
  v1["Sensor-specific control <br/>delays"]
  v2["Frame start"]
  v3["Control write"]
  v4["Device sequence"]
  v5["Stored history"]
  v6["Actual sensor application"]
  v1 -->|"Determines write timing per <br/>control"| v3
  v2 -->|"Triggers writes of updated <br/>values"| v3
  v4 -->|"Looks up using maximum delay"| v5
  v5 -->|"Requires a separate match <br/>check"| v6
  v3 -->|"Affects application <br/>according to write success <br/>and sensor delay"| v6
```

When creating the camera, the pipeline creates delayed controls using sensor-specific delays and connects writes to frame start. It writes updated values separately according to the difference between each control's delay and the maximum delay, writing priority VBLANK first in a separate call.

History lookup uses the sequence minus the maximum delay, or 0 if the result is negative. Because the sensor is not read back, stored history can be considered to match applied values only if event delivery and sensor delays match the model and the writes succeed.

The documentation describes sufficient request queue depth as a condition for application and requires avoiding reads of overly old values from the 16-entry history. A TODO remains to account for internal sensor delay in the frame number used when the IPA emits controls.

## IPA Module Lookup and Proxy Selection

The IPA manager finds a module matching the name and version range, then selects a proxy based on signature validity.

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

A valid signature produces a Threaded proxy; an invalid signature produces an Isolated proxy. Creation fails if no module matches or the created proxy is invalid.

The IPA provides a common interface and a C-linkage creation entry point, through which the rkisp1 module creates its IPA. rkisp1 requests version 1 and connects callbacks for sensor controls, parameter completion, and metadata. Loading fails if creation or initialization fails.

The supplied material does not establish the internals of module lookup or signature verification, the call path from the pipeline to the manager, or the actual thread or process boundaries of each proxy.

## IPU3 Shared Buffer Mapping Lifetime

The IPU3 handler shares two types of buffers with the IPA: parameters and post-processing statistics for the same frame. The design document explains that mapBuffers passes and maps buffers for CPU access before start, and that buffer IDs avoid repeated mapping and file handle transfers during streaming.

In the implementation, the handler also assigns IDs to both buffer types and passes them before starting the IPA. On a normal stop, it stops the IPA, then releases the mappings and buffers in order.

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

When the handler requests unmapBuffers, the IPA removes each requested ID from the mapping list if present and skips it otherwise. The handler then releases the buffers, so algorithms must finish accessing them before unmapping and cannot use retained addresses afterward.

By design, when ImgU successfully processes a frame, the IPA receives and processes statistics through processStats and returns metadata through metadataReady.

## IPU3 Parameter Structures and use Flags

In a reused parameter buffer, changing only part of a structure and enabling its use flag can leave uninitialized values or values from a previous frame. The entire enabled structure must contain appropriate values.

Currently, computeParams initializes only the use field, not the entire buffer, before calling each algorithm's prepare. The kernel reads only structures whose use flags are enabled, so each algorithm must properly initialize the entire structure it modifies and set the corresponding flag.

Clearing the entire buffer could remove previous contents, but may incur processing cost.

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
  v4 -->|"Signals when prepare <br/>completes"| v5
  v5 -->|"Handler queues with RAW <br/>frame"| v6
```

If the IPA finds the buffer ID for the same frame, it emits paramsComputed after prepare completes without separate validation. According to the design document, the handler queues this buffer to ImgU with the RAW frame. During testing, check the enabled flags and entire structures when it is safe to access them.

If the ID is missing, the IPA logs an error and returns without a completion signal.

## IPU3 Frame Contexts and Statistics Alignment

When statistics return, reading only the latest state may yield a state different from the one applied to the frame that produced them. The design document suggests extending per-frame history for algorithms that need it and says that, at the time of writing, a single IPAFrameContext without history was used.

The presented IPU3 implementation creates a context queue of size 16 and looks up state by frame number in both computeParams and processStats.

FCQueue assumes request numbers and sensor frame numbers match and increase monotonically. The handler must keep the number of in-flight requests within the queue size; 16 is the queue capacity, not a guaranteed frame delay.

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

Track and check preparation state, statistics, and completion metadata together for the same frame. Under the public ExposureTime contract, a requested ExposureTime is ignored when ExposureTimeMode is Auto, and metadata reports the exposure time used for that frame.

If processing arrives before the request, FCQueue initializes the context and logs the event, but controls from the late request are not applied. This record does not include actual application timing or device test results, so the applied values and metadata for that frame must be checked separately.

## Frame State and Sensor Application Conditions

To determine whether controls were actually applied by the sensor, check frame-start event delivery, sensor-specific delays, device write results, and sufficient request queue depth together.

In the following discussion of frame alignment for automatic exposure measurement and the switch to manual mode, examine how the frame state passed to the IPA and the measurements are used.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`96c0eb338e5e`](https://github.com/TTolsun/libcamera-sdd/commit/96c0eb338e5e9168147538736b688601c00b87f9) · [`src/ipa/ipu3/ipu3.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipu3.cpp) · [`src/ipa/ipu3/ipu3-ipa-design-guide.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipu3-ipa-design-guide.rst) · [`src/libcamera/pipeline/ipu3/ipu3.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/pipeline/ipu3/ipu3.cpp) · [`src/ipa/ipu3/ipa_context.h`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipa_context.h) · [`src/ipa/libipa/fc_queue.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/libipa/fc_queue.cpp) · [`src/libcamera/control_ids_core.yaml`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/control_ids_core.yaml)

Automated checks only. Human review pending.

<a id="doc-10"></a>

ForDeveloper

# Frame alignment for auto exposure metering and manual transitions

Review copy

## Copying a completed exposure value and manual transition delay

An app using auto exposure may copy the exposure value from a completed frame and request a switch to manual to maintain the current brightness. If the automatic value changes before the request takes effect, exposure may jump at the transition.

In the following design example, when N+2 completes with exposure value 2, the app requests Manual and value 2 at N+3. The automatic value changes during the two frames it takes to apply the request.

```mermaid
flowchart TB
  v1["N+2 completes: auto value 2"]
  v2["N+3 request: Manual and 2"]
  v3["N+3 to N+4: auto values 3 <br/>and 4"]
  v4["N+5: manual value 2"]
  v1 -->|"Copies the completed value"| v2
  v2 -->|"The auto value changes <br/>while waiting for the <br/>request to take effect"| v3
  v2 -->|"Applies after two frames"| v4
  v3 -->|"Uses manual value 2 after <br/>auto value 4"| v4
```

Auto values 3 and 4 are used for N+3 and N+4, and manual value 2 is applied at N+5. A completed result contains a past frame's value, so it may differ from the automatic value immediately before the transition.

These unitless example values assume the automatic value increases by 1 per frame. A two-frame delay is not guaranteed on every device.

## Android locking and Raspberry Pi transitions

In the Android HAL approach compared in the design document, the app enables the lock while leaving AE in auto, copies the values from a result reflecting the lock, then releases the lock while switching to manual. The app must wait for the lock to take effect. In this description, exposure and sensitivity are both handled together as auto or manual, so they cannot be switched independently.

According to the same document, the previous Raspberry Pi approach used the AEGC calculated value for an item when AeEnable was false and its manual value was 0. The document explains that this prevents 0 from being used as a normal value, stops updates to the value to set at the transition, and does not restore the previous manual exposure time and gain.

This comparison is limited to the approaches recorded in the design document. The provided Raspberry Pi IPA code handles AeEnable as a wrapper that has already been converted to individual modes, but this excerpt alone cannot establish all current transition behavior or special-value handling.

## Omitting manual values and using the last automatic calculation

To preserve brightness when switching an item to manual, omit its manual value from the Manual request. Confirm that the mode is Manual in a completed result and read the applied value. If direct control is needed, submit a value close to it and check subsequent results to confirm it was applied.

The design document notes that a policy that generally preserves submitted control values could reapply an old manual value submitted during Auto at the transition, even if the value is omitted. The public contract specifies that the corresponding manual value submitted during Auto is ignored and not preserved, and that a switch to Manual without a value uses the last automatically calculated value.

ExposureTimeMode and AnalogueGainMode can be switched independently. AeEnable changes both modes together, but an individual mode specified in the same request takes precedence. AeEnable is input-only, so check the individual modes in results.

A Manual transition request can include a value, but brightness may change if it differs from the automatic value at the transition. Starting in Manual without having used Auto uses a best-effort default.

```mermaid
flowchart TB
  v1["Auto result"]
  v2["Manual request: omit value"]
  v3["Check the Manual result and <br/>applied value"]
  v4["Submit manual value if <br/>needed"]
  v5["Check the application result"]
  v1 -->|"Switches the desired item"| v2
  v2 -->|"Waits for the mode to take <br/>effect"| v3
  v3 -->|"Specifies a value close to <br/>the confirmed value if <br/>needed"| v4
  v4 -->|"Confirms application and <br/>retention"| v5
```

In the design example, the N+3 request omits the value, and the N+5 result shows Manual and value 5. However, the table shows 4 for the last Auto frame, N+4, while the explanation says the Manual value came from N+4, so the source of 5 cannot be determined.

The value 10 requested at N+7 is applied at N+9 and remains in effect at N+10 even though the value is omitted at N+8. The example values have no units; actual ExposureTime values are in microseconds.

## Confirming transitions with individual modes and applied values

To confirm a transition, inspect the individual modes and applied ExposureTime and AnalogueGain in each completed frame. The transition for an item is confirmed when it reports Manual and its value remains as intended. If the value jumps or does not persist, compare the request and completed result sequences and observe the display continuously.

If one item remains in Auto, it may continue to adjust, so overall brightness is not fixed. AeState, the combined algorithm state, reports Idle when both are Manual. If either is Auto, it reports Searching or Converged depending on convergence. The design document proposes AeState in place of the existing AeLocked, but individual modes must still be checked separately.

In the common AGC code excerpt, a transition from Auto to Manual without the corresponding manual value records a transition flag on the frame. The explanation says the last calculated value is not known until prepare, but the excerpt alone does not show the entire subsequent application process.

The Raspberry Pi pipeline records in metadata the request sequence of the control list applied after the delay. In that implementation, this record can link requests to results.

## Auto exposure processing with and without statistics

rkisp1 passes frames without a histogram to common auto exposure processing as well.

```mermaid
flowchart TB
  v1["Frame statistics"]
  v2["Both statistics present"]
  v3["Missing statistics or <br/>pointer"]
  v4["Common processing with <br/>measurement arguments"]
  v5["Common processing without <br/>optional measurement <br/>arguments"]
  v1 -->|"Selects when both AEC and <br/>histogram are present"| v2
  v1 -->|"Selects when either is <br/>missing or the pointer is <br/>absent"| v3
  v2 -->|"Passes measurements and <br/>frame sensor values"| v4
  v3 -->|"Calls without optional <br/>measurement arguments"| v5
```

When both statistics are present, it constructs the input from measurements and frame sensor values. If either is missing or the pointer is absent, it calls common processing without the optional measurement arguments and records metering mode metadata.

If any RAW stream is present, no statistics buffer is provided and auto is passed as disallowed. What common processing updates in this case has not been verified.

## Common AGC and hardware-specific measurements

Even with common AGC, the statistics used to construct measurement inputs vary by hardware.

```mermaid
flowchart TB
  v1["Common AGC"]
  v2["rkisp1 measurements"]
  v3["IPU3 measurements"]
  v4["Common processing input"]
  v1 -->|"Provides the input interface"| v4
  v2 -->|"Constructs AEC averages, <br/>histogram and other inputs <br/>when both statistics are <br/>present"| v4
  v3 -->|"Constructs input from AWB <br/>grid statistics"| v4
```

Common AGC provides configuration, request, prepare and process interfaces and state types, while rkisp1 configures measurement windows and weights. When both statistics are present, rkisp1 constructs input from AEC averages, a histogram and other data; IPU3 uses AWB grid statistics. A common interface therefore does not guarantee identical measurement results.

## Default matrix when metering modes are missing

rkisp1 continues initialization with a default matrix mode even if it reads no valid metering modes from the tuning file. Previously, if no metering mode was specified, AGC initialization failed and the camera did not initialize.

After the change, it downgrades the error to a warning and creates a default mode to continue. The current default matrix mode uses histogram weights of 1 throughout.

```mermaid
flowchart TB
  v1["Tuning file"]
  v2["Registered metering modes"]
  v3["Default matrix mode"]
  v1 -->|"Reads and registers valid <br/>modes"| v2
  v1 -->|"Creates a default if no <br/>valid modes exist"| v3
```

It skips unknown modes and modes whose weight count does not meet hardware requirements. If it reads at least one valid mode, it does not create a new default matrix mode, so check the tuning file to ensure the required modes are registered.

## Per-frame metering modes and sensor values

For a frame with both statistics, weights are selected using the mode recorded for that frame, even if the active metering mode has changed by processing time.

```mermaid
flowchart TB
  v1["Session constraints"]
  v2["Current active state"]
  v3["Frame state"]
  v4["Frame metering weights"]
  v5["Common processing"]
  v6["Gain with compression"]
  v7["Gain without compression"]
  v1 -->|"Provides sensor and <br/>frame-duration constraints <br/>and whether auto is allowed"| v5
  v2 -->|"Records the active metering <br/>mode when processing the <br/>request"| v3
  v3 -->|"Selects weights using the <br/>recorded mode when both <br/>statistics are present"| v4
  v4 -->|"Includes weights in <br/>measurement input when both <br/>statistics are present"| v5
  v3 -->|"Provides frame sensor <br/>exposure when both <br/>statistics are present"| v5
  v3 -->|"Multiplies sensor gain by <br/>frame quantization gain <br/>when compression is enabled"| v6
  v3 -->|"Uses sensor gain when <br/>compression is disabled"| v7
  v6 -->|"Passes the multiplied gain <br/>when both statistics are <br/>present"| v5
  v7 -->|"Passes sensor gain when <br/>both statistics are present"| v5
  v2 -->|"Provides additional <br/>constraints when both <br/>statistics are present and <br/>WDR is not off"| v5
```

If the request has no metering mode, the existing active mode is recorded for the frame. The session provides sensor and frame-duration constraints and whether auto is allowed; the active state holds current settings, and the frame state holds values for each frame.

When both statistics are present, it also passes the frame's sensor exposure and gain. If compression is enabled, it multiplies sensor gain by frame quantization gain; otherwise, it uses sensor gain. This distinction supports measurement interpretation only if the passed sensor values match the frame. When both statistics are present and WDR is not off, additional constraints are selected from the active WDR state at processing time.

## Converting sensor gain and control codes

Distinguish the gain to preserve during a transition from the code used for sensor control. It has not been established whether this conversion is part of the same implementation as the Raspberry Pi transition example discussed earlier.

```mermaid
flowchart TB
  v1["Input sensor gain code"]
  v2["Frame sensor gain"]
  v3["Output frame gain"]
  v4["Output sensor gain code"]
  v1 -->|"Converts using gain if a <br/>helper exists"| v2
  v1 -->|"Uses the input unchanged in <br/>the common function if no <br/>helper exists"| v2
  v3 -->|"Converts using gainCode if <br/>a helper exists"| v4
  v3 -->|"Converts to uint32#95;t in the <br/>common function if no <br/>helper exists"| v4
```

If a helper exists, it converts the input gain code to gain using gain and converts the output gain to a sensor control code using gainCode. In the common function, if no helper exists, the input code is used unchanged and the output gain is converted to uint32_t. However, rkisp1 returns -ENODEV during initialization if helper creation fails.

Exposure is passed as an integer, and the output control list also includes vertical blanking, but input extraction does not read it. Sensor-specific conversion formulas and round-trip accuracy have not been verified. Check sensor control delays and the application path directly to determine whether values passed to a frame match the values actually applied. The next chapter examines how buffers and requests are linked in different environments.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`8fd673deaf9b`](https://github.com/TTolsun/libcamera-sdd/commit/8fd673deaf9beb2e9be9c81342f728c2b7b0513a) · [`Documentation/design/ae.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/Documentation/design/ae.rst) · [`src/libcamera/control_ids_core.yaml`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/control_ids_core.yaml) · [`src/ipa/libipa/agc.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/libipa/agc.cpp) · [`src/libcamera/pipeline/rpi/common/pipeline_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/pipeline/rpi/common/pipeline_base.cpp) · [`src/ipa/rpi/common/ipa_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/rpi/common/ipa_base.cpp)

Automated checks only. Human review pending.

<a id="doc-11"></a>

ForDeveloper

# Request buffer attachment and fences in Android and GStreamer

Review copy

## Direct buffer attachment and returning remaining fences

In Android Direct, a fence that remains during processing is returned with the completion result, even after its buffer is attached to a request.

```mermaid
flowchart TB
  v1["Android Direct buffer"]
  v2["Common request"]
  v3["Valid acquire fence"]
  v4["Frame buffer"]
  v5["Fence returned in result"]
  v1 -->|"Creates a frame buffer"| v4
  v2 -->|"References on successful add"| v4
  v3 -->|"Moves on successful add"| v4
  v4 -->|"Returns any remaining fence"| v5
```

The common request references the frame buffer without owning it, so the caller must keep the buffer valid until the completion callback. Even if a valid acquire fence is moved when the buffer is successfully added, it is returned in the result if it remains at completion.

## Direct buffer lifetime and fence attachment conditions

Android Direct creates a frame buffer from the buffer handle's dmabuf and adds it to the common request with the stream.

```mermaid
flowchart TB
  v1["Android buffer handle"]
  v2["Descriptor#39;s frame buffer"]
  v3["Common request"]
  v4["Valid acquire fence"]
  v5["Add rejected"]
  v1 -->|"Creates from dmabuf"| v2
  v3 -->|"References on successful add"| v2
  v4 -->|"Moves on successful add"| v2
  v3 -->|"Rejects cases such as <br/>invalid or duplicate streams"| v5
```

The request references one buffer per stream, and the descriptor manages buffer lifetimes. Even if the add succeeds, an invalid acquire fence is not set on the buffer.

The add is rejected for a null stream, a buffer with an existing fence, or a duplicate stream. This Android call site does not check the add return value.

## Remaining fence checks and request state preservation

Previously, when adding a buffer with a remaining fence failed, the buffer could still remain added to the request.

```mermaid
flowchart TB
  v1["Buffer with remaining fence"]
  v2["Previous check order"]
  v3["May be added despite error"]
  v4["Current check order"]
  v5["Error before map insertion"]
  v1 -->|"Previously used"| v2
  v2 -->|"Could return error after <br/>state change"| v3
  v1 -->|"Now uses"| v4
  v4 -->|"Checks first"| v5
```

The current code checks for a remaining fence before changing the stream-to-buffer map, so when it returns -EEXIST because a fence remains, the buffer is not added to the map.

The request only references the buffer, so the caller must keep it valid until the completion callback. If waiting for a fence to signal times out, the application must retrieve the remaining fence with FrameBuffer::releaseFence() before reusing the buffer.

## Returning fences in Direct completion results

A fence remaining on a frame buffer is passed as the release fence in the Direct request completion result.

```mermaid
flowchart TB
  v1["Frame buffer"]
  v2["Descriptor"]
  v3["Result buffer"]
  v4["No remaining fence"]
  v1 -->|"Retrieves and restores any <br/>remaining fence"| v2
  v2 -->|"Transfers ownership of the <br/>remaining fence"| v3
  v1 -->|"Does not restore a missing <br/>fence"| v4
```

If there are valid fences, the request is queued to the device after all buffer fences signal. If a fence does not signal and the wait times out, the request fails.

The completion path retrieves any remaining fence, restores it from the descriptor, and transfers ownership to the result buffer. It sets the result buffer's acquire fence to -1 and does not restore a fence if none remains. Fence handling for Internal and Mapped cannot be determined from this Direct example alone.

## Request descriptors and wrappers by environment

The objects that own the common request and manage its surrounding state differ between Android and GStreamer.

```mermaid
flowchart TB
  v1["Open Android device"]
  v2["Request descriptor"]
  v3["Common request"]
  v4["GStreamer pad"]
  v5["Request wrapper"]
  v1 -->|"Manages request state for <br/>the successfully opened <br/>device"| v2
  v2 -->|"Owns the request"| v3
  v4 -->|"Provides streams and buffers"| v5
  v5 -->|"Owns the request"| v3
```

The Android HAL initializes the manager during initialization but does not open a camera. A separate successful device open returns the camera3 device's common field, and the request descriptor stores the frame number, per-stream buffers, and result state.

GStreamer has an always-present src pad and requestable src\_%u pads, and returns an error if request creation fails. How Android request fields are populated and the full startup path of the GStreamer element are not established here.

## GStreamer buffer detachment and reference release

GStreamer uses the cookie of the frame buffer associated with a stream to find and detach the GstBuffer.

```mermaid
flowchart TB
  v1["GStreamer"]
  v2["Stream"]
  v3["Common request map"]
  v4["Frame buffer"]
  v5["cookie"]
  v6["GstBuffer"]
  v7["Detach"]
  v8["nullptr"]
  v9["Wrapper"]
  v10["Pad pool"]
  v11["Request"]
  v12["Add"]
  v1 -->|"Finds and detaches GstBuffer"| v7
  v7 -->|"Looks up buffer by stream"| v3
  v2 -->|"Provides the buffer lookup <br/>key"| v3
  v3 -->|"Finds the buffer associated <br/>with the stream"| v4
  v4 -->|"Holds cookie"| v5
  v5 -->|"Uses cookie to find <br/>GstBuffer"| v6
  v7 -->|"Detaches the GstBuffer found"| v6
  v7 -->|"Returns nullptr if the <br/>stream has no buffer"| v8
  v7 -->|"Clears the detached <br/>buffer#39;s cookie after a <br/>successful add"| v5
  v12 -->|"Stores the buffer on success"| v3
  v12 -->|"Sets cookie without <br/>checking the return value; <br/>cleanup after add failure <br/>is unconfirmed"| v5
  v9 -->|"Releases GstBuffer <br/>references linked to <br/>cookies of frame buffers <br/>remaining in the map on <br/>destruction"| v6
  v10 -->|"Returns an error without <br/>queuing the request if <br/>buffer acquisition fails"| v11
  v6 -->|"Requires verification of <br/>initial reference <br/>acquisition and <br/>post-detachment handoff and <br/>lifetime"| v7
```

Detachment returns nullptr if the request map has no buffer for the stream. If the buffer was successfully added, detachment clears the frame buffer's cookie and returns the GstBuffer. If an undetached frame buffer remains in the map, the wrapper releases the reference to the GstBuffer associated with its cookie when the wrapper is destroyed.

If a buffer cannot be obtained from the pad pool, an error is returned without queuing the request. The cookie is set without checking the add return value, so cleanup after an add failure has not been verified. The timing of the initial buffer reference acquisition, and the buffer's handoff and lifetime after detachment, also need verification.

## Request and buffer completion paths by environment

After checking the attached buffers' lifetimes and fences, examine the completed request and result handling paths in each environment.

The complete Android request and internal buffer return paths, and the handoff path for buffers detached in GStreamer, need further investigation.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`32cc6717d268`](https://github.com/TTolsun/libcamera-sdd/commit/32cc6717d26820f55d2e8315ac2300d3a630417c)

Automated checks only. Human review pending.

<a id="doc-12"></a>

ForDeveloper

# Request completion across environments and Android shutdown and JPEG error handling

Review copy

## Early stream deletion and buffer lifetime conflicts

When a camera closes while processing capture requests on Android, pending buffers must also complete safely. Previously, deleting streams before stopping freed their buffers, and accessing those buffers during stop caused a crash.

At the time, CameraDevice::processCaptureRequest added CameraStream buffers to the request according to stream type. The diagram compares when early deletion frees buffers with when stop uses them to complete cancellation.

```mermaid
flowchart TB
  v1["processCaptureRequest"]
  v2["Stream buffers added to <br/>request"]
  v3["Early stream deletion"]
  v4["Buffer release"]
  v5["Cancellation completion <br/>during stop"]
  v6["Freed buffer access"]
  v1 -->|"Adds buffers by stream type"| v2
  v3 -->|"Frees buffers before stop"| v4
  v2 -->|"Is affected by stream <br/>deletion"| v4
  v3 -->|"Proceeds with completion if <br/>stopped after deletion"| v5
  v4 -->|"Crashes if accessed after <br/>release"| v6
  v5 -->|"May access buffers during <br/>completion"| v6
```

Stop marks buffers as FrameMetadata::FrameCancelled and completes them, so they must remain alive until then. Keeping streams alive until stop returns preserves that lifetime, but also retains the streams and their associated resources in the meantime.

## Android stop and resource release order

Currently, CameraDevice::close releases the camera after CameraDevice::stop finishes. CameraDevice::stop acquires the state mutex, calls Camera::stop, clears the descriptor queue and streams in order, and changes the state to Stopped.

The public Camera::stop contract requires pending requests to be cancelled and completed synchronously with an error status. The diagram shows how normal stop and a not-running or error return each lead to cleanup.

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
  v1 -->|"Calls with the state mutex <br/>held"| v2
  v2 -->|"Synchronously cancels and <br/>completes pending requests <br/>on normal stop"| v3
  v2 -->|"May return when not running <br/>or on error"| v4
  v3 -->|"Clears after return"| v5
  v4 -->|"Clears without checking the <br/>return value"| v5
  v5 -->|"Clears streams next"| v6
  v6 -->|"Destructor frees buffers, <br/>then the allocator"| v7
  v7 -->|"Calls release after cleanup"| v8
```

On a normal stop, cancellation completion for the same request precedes the return from Camera::stop. After it returns, the CameraStream destructor deletes allocated buffers before releasing the allocator.

Camera::stop returns without doing anything if the camera is not running, and it can also return an error. CameraDevice::stop continues cleanup without checking the return value, so cancellation completion and safe release cannot be assumed after an error return.

## Verifying cancellation completion and post-processing lifetimes

To verify a normal shutdown, follow the same request and check whether the request and its buffers are pending before stop and how each completes during stop. If any buffer is cancelled, the request status becomes RequestCancelled after all buffers complete.

Also observe whether cancellation completion precedes the return from Camera::stop during a normal stop.

```mermaid
flowchart TB
  v1["Pending request and buffers"]
  v2["Cancellation completion <br/>during normal stop"]
  v3["Stop return"]
  v4["Post-processing and <br/>callback lifetime check"]
  v5["Descriptor and stream <br/>deletion"]
  v1 -->|"Tracks buffers and status <br/>for the same request"| v2
  v2 -->|"Completes before return on <br/>normal stop under the <br/>public contract"| v3
  v3 -->|"Checks lifetime conditions <br/>before deletion"| v4
  v4 -->|"Requires verification to <br/>establish safe deletion"| v5
```

To establish that deletion is safe, post-processing must finish before deletion and no callbacks that could reference the objects may remain. These are necessary conditions, not a guarantee that the shutdown code shown waits for them separately.

Also check the results and buffer statuses delivered to Android. Verifying cancellation completion order and post-processing and callback lifetimes can explain normal shutdown in this case, but the available record cannot establish that those lifetimes are guaranteed or that cleanup is safe after a stop error.

## Ordered completion notification for common requests

As discussed in the previous chapter, request completion notification may not arrive immediately when the last buffer completes.

```mermaid
flowchart TB
  v1["Last buffer completion"]
  v2["Explicit request completion"]
  v3["Earlier request pending"]
  v4["Completion notification"]
  v1 -->|"Does not complete the <br/>request automatically"| v2
  v2 -->|"Notifies when the request’s <br/>turn in submission order <br/>arrives"| v4
  v3 -->|"Delays notification of <br/>later requests while pending"| v4
```

Even when a handler explicitly completes a request, Camera delays its completion signal until its turn if an earlier request is pending. The signal can also be emitted for requests cancelled during stop, so it alone does not establish successful capture or completion of Android post-processing.

## Android input settings and result metadata

The Android request descriptor stores input settings and result metadata separately. The diagram shows how the fields are stored and when single-value tags are updated.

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
  v4 -->|"Updates if the tag for a <br/>single arithmetic or enum <br/>value exists"| v5
  v4 -->|"Adds if the tag for a <br/>single arithmetic or enum <br/>value is missing"| v6
```

Input settings are stored by value and result metadata in a separate unique pointer, so it is possible to distinguish which field a tag belongs to. When setEntry receives a single arithmetic or enum value, it updates an existing tag with updateEntry or adds a missing tag with addEntry.

Arrays and containers have add and update overloads, but the same automatic branching has not been confirmed. Separate fields alone do not reveal how tags are transformed or results generated and delivered.

## Protection scope of the Android pending post-processing map

Android tracks streams requiring post-processing in a map.

```mermaid
flowchart TB
  v1["Pending post-processing map"]
  v2["Streams requiring <br/>post-processing"]
  v3["streamsProcessMutex#95;"]
  v1 -->|"Tracks streams"| v2
  v3 -->|"Is designated to protect <br/>the map"| v1
```

streamsProcessMutex\_ is designated to protect the pending post-processing map. Result metadata represents result information, while the map represents streams requiring post-processing; settings, result metadata, and completion status do not have the same protection designation.

This declaration alone does not establish whether the lock is actually acquired or the order of post-processing.

## GStreamer completion queue and streaming task

GStreamer enqueues a completed request and resumes the streaming task when the request matches the wrapper at the front of the submission queue and has not been cancelled. The diagram shows that the match is checked after unlocking, while queue insertion occurs in a separate lock\_ critical section.

```mermaid
flowchart TB
  v1["Completion callback"]
  v2["Front submission queue <br/>wrapper"]
  v3["Match check after unlock"]
  v4["Matched and not cancelled"]
  v5["Mismatch or cancellation"]
  v6["Completion queue insertion"]
  v7["Unlock"]
  v8["Task resume"]
  v1 -->|"Reads metadata and removes <br/>the wrapper under lock#95;"| v2
  v2 -->|"Checks the match after <br/>unlocking"| v3
  v3 -->|"Proceeds if matched and not <br/>cancelled"| v4
  v3 -->|"Does not enqueue if <br/>mismatched or cancelled"| v5
  v4 -->|"Enqueues under a separate <br/>lock#95; critical section"| v6
  v6 -->|"Unlocks after insertion"| v7
  v7 -->|"Calls gst#95;task#95;resume after <br/>unlocking"| v8
```

When submitting a request, camera submission and wrapper insertion occur in the same lock\_ critical section. The completion callback reads metadata and removes the front wrapper under the lock, then unlocks and checks whether the requests match.

A matching, non-cancelled request is added to the completion queue in a separate lock\_ critical section, and gst_task_resume is called after unlocking. Submission-order notification on the common path supports matching against the front wrapper, but the code does not check the submission return value and accesses the front before checking for an empty queue. It therefore does not guarantee a match if submission fails or other submitters exist.

## Completion queue processing and empty queue return values

Even if processRequest returns -ENOBUFS, that call may have processed one request.

```mermaid
flowchart TB
  v1["Completion queue lookup"]
  v2["Queue initially empty"]
  v3["One request dequeued"]
  v4["Pad processing outside lock"]
  v5["Immediate -ENOBUFS"]
  v6["-ENOBUFS after processing"]
  v7["Other return value"]
  v1 -->|"Checks whether the queue is <br/>initially empty"| v2
  v2 -->|"Returns without pad <br/>processing"| v5
  v1 -->|"Dequeues a request under <br/>lock#95; if present"| v3
  v3 -->|"Unlocks and processes the <br/>request"| v4
  v4 -->|"Returns if the queue was <br/>empty immediately after <br/>dequeue and no other error <br/>occurred"| v6
  v4 -->|"Returns according to <br/>conditions if requests <br/>remain or processing fails"| v7
```

If the queue is initially empty, the function immediately returns -ENOBUFS without processing pads. If a request is present, it dequeues one under lock\_ and processes each pad outside the lock. It returns the same value after processing if the queue was empty immediately after dequeue and no other error occurred.

If requests remain after dequeue and processing succeeds, it can return 0; buffer acquisition or copy failures can lead to -EPIPE. Pad processing runs outside the lock to avoid holding lock\_ when calling other graph elements. When both locks are needed, stream_lock is acquired before lock\_.

## JPEG output buffer capacity and reallocation

To receive the completed JPEG in the output buffer supplied by the Android framework, the result must remain in that buffer. According to a comment in the current EncoderLibJpeg, jpeg_mem_dest reallocates when space is insufficient, so the result may not be written to the original buffer.

The encoder passes the address and size of the output buffer's first plane to the memory destination.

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
  v1 -->|"Defines the proposed <br/>destination#39;s bounds"| v4
  v4 -->|"Limits capacity to account <br/>for the header"| v5
  v1 -->|"Post-processor determines <br/>the header location"| v6
  v5 -->|"Fails if available capacity <br/>is insufficient"| v7
```

Encoding completion alone does not establish that the original buffer contains a complete JPEG, and the excerpt does not show how the reallocated result is ultimately handled. The code proposes a custom memory destination that does not reallocate and reports failure when space is insufficient.

The post-processor places the header at jpegBufferSize minus the size of camera3_jpeg_blob. When implementing the bounded destination, JPEG data capacity must account for the actual buffer bounds and header space; captures with insufficient capacity cannot deliver a JPEG.

## Reporting JPEG capacity and buffer errors

If the proposed encoder is wired to return insufficient capacity as a negative error, the existing JPEG post-processor emits an error completion signal and returns. CameraStream converts that signal to a buffer error and passes it to CameraDevice.

CameraDevice sets the buffer status to error, sends CAMERA3_MSG_ERROR_BUFFER for the affected frame and stream, and then changes the request descriptor status to error.

```mermaid
flowchart TB
  v1["Encoder capacity shortage"]
  v2["Negative return"]
  v3["JPEG error completion"]
  v4["Buffer error status"]
  v5["Buffer error notification"]
  v6["Request descriptor error"]
  v7["Remaining post-processing <br/>completion"]
  v8["Error buffer return"]
  v1 -->|"Returns a negative error in <br/>the proposed implementation"| v2
  v2 -->|"Post-processor emits an <br/>error signal"| v3
  v3 -->|"Stream converts and <br/>forwards the status"| v4
  v4 -->|"Notifies with the frame and <br/>stream"| v5
  v5 -->|"Sets the status after <br/>notification"| v6
  v6 -->|"Removes the pending entry <br/>and waits for the rest"| v7
  v7 -->|"Delivers the result when <br/>all finish"| v8
```

If an internal buffer has finished post-processing, it is returned and its pending entry is removed. The result is delivered once all pending post-processing streams have finished.

The public camera3 contract requires an output buffer that cannot be filled to be returned with an error status and an ERROR_BUFFER notification. If the entire capture fails, all output buffers are returned in error, empty metadata and ERROR_REQUEST are sent, and individual ERROR_BUFFER or ERROR_RESULT notifications are not sent. The request descriptor's internal error status alone does not establish that a whole-capture failure was reported.

## Verifying JPEG success and insufficient capacity

Using the same request as a reference, verify both when the JPEG fits within the allowed capacity and when it exceeds it. After the result returns, check that the original framework buffer contains a complete JPEG and that header space is preserved.

For the insufficient-capacity path, apply the proposed limit and verify in order the encoder's negative return, the error notification for the affected frame and stream, and the return of the buffer with an error status. If other post-processing streams remain, wait for them before returning the result.

The custom memory destination and extended error handling are still code TODOs. The excerpt does not show the final handling of the reallocated result or Android camera JPEG CTS results, so conclusions for success and failure are limited to the buffer contents and reported status actually verified.

## Post-completion conditions by environment

After receiving a completion signal, check the request status and remaining environment-specific processing separately. The signal alone does not establish that post-processing has finished.

The exact notification time, each handler's completion call conditions, and Android's actual post-processing order were not established within this scope. Examine the relevant handler's completion call conditions and Android post-processing implementation. For GStreamer, check whether callbacks occur on submission failure, their synchrony, the threads involved, and whether other submitters exist.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`d1007485e4ee`](https://github.com/TTolsun/libcamera-sdd/commit/d1007485e4eeaf1f1c800ff954537ea6fe5cdcea) · [`src/android/camera_device.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_device.cpp) · [`src/libcamera/camera.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/camera.cpp) · [`src/android/camera_stream.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_stream.cpp) · [`src/libcamera/request.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/request.cpp) · [`src/android/camera_request.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/camera_request.cpp) · [`src/android/jpeg/encoder_libjpeg.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/jpeg/encoder_libjpeg.cpp) · [`src/android/jpeg/post_processor_jpeg.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/android/jpeg/post_processor_jpeg.cpp) · [`include/android/hardware/libhardware/include/hardware/camera3.h`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/include/android/hardware/libhardware/include/hardware/camera3.h)

Automated checks only. Human review pending.
