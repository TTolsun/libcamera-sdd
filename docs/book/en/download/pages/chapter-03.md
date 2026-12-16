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
