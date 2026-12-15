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
