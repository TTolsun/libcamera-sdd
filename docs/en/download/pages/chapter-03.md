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
