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
