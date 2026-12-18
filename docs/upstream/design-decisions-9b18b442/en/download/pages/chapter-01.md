# Can the search find another device when the first is in use?

Review copy

## What happens after the first device is found to be in use?

Even if the first device is in use, the search continues to check available candidates that follow.

```mermaid
flowchart TB
  v1["First candidate"]
  v2["Usage check"]
  v3["Next candidate"]
  v4["Condition check"]
  v5["Search result"]
  v6["Candidates exhausted"]
  v1 -->|"Check"| v2
  v2 -->|"Skip if in use"| v3
  v2 -->|"Check if available"| v4
  v3 -->|"Check usage"| v2
  v3 -->|"Stop if none remain"| v6
  v4 -->|"Return if matched"| v5
  v4 -->|"Continue if unmatched"| v3
```

You might expect the search to fail if the first likely match is busy, but it checks usage first and also examines later candidates. If all later candidates are in use or fail the conditions, the result is nullptr. Finding a candidate alone does not complete acquisition.

## How is a candidate's graph evaluated?

The driver must match exactly, and each specified entity condition must have a usable node.

```mermaid
flowchart TB
  v1["Candidate device"]
  v2["Driver check"]
  v3["Exact name check"]
  v4["Regex check"]
  v5["Conditions passed"]
  v6["Conditions failed"]
  v1 -->|"Check"| v2
  v2 -->|"Proceed if matched"| v3
  v2 -->|"Reject if different"| v6
  v3 -->|"Proceed if all found"| v4
  v3 -->|"Reject if any are missing"| v6
  v4 -->|"Accept if all pass"| v5
  v4 -->|"Reject if any fail"| v6
```

For each exact name condition, the search looks for at least one entity with that name and a nonempty node. Regex matching uses partial matches. Matches without nodes are skipped until a valid match is found; any subsequent entity whose name matches causes failure, even if its node is empty. If there are no entity conditions, it checks only the driver.

## Can a found candidate be used immediately?

No. A separate acquisition must succeed after the search before the handler retains the device.

```mermaid
flowchart TB
  v1["Search call"]
  v2["Search result check"]
  v3["Acquisition attempt"]
  v4["Device retained"]
  v5["Failure returned"]
  v6["Handler destruction"]
  v7["Device release"]
  v1 -->|"Pass the result"| v2
  v2 -->|"Attempt if a candidate <br/>exists"| v3
  v2 -->|"Return if no candidate <br/>exists"| v5
  v3 -->|"Retain on success"| v4
  v3 -->|"Return on failure"| v5
  v4 -->|"Retain until destruction"| v6
  v6 -->|"Release"| v7
```

If acquisition fails, for example because the state changed after the search, this helper does not search for later candidates again in the same call. A caller that searches directly is responsible for acquisition and release, while a device obtained through the helper is released when the handler is destroyed. The provided test expects the first acquisition of one device to succeed, a duplicate acquisition to fail, and reacquisition after release to succeed; it does not show results for multiple candidates.

## How do subsequent pipeline matching and camera access connect?

A handler can pass the enumerator and conditions to the search, while camera access goes through a separate state check and locking.

```mermaid
flowchart TB
  v1["Handler match entry"]
  v2["Acquisition helper"]
  v3["Enumerator search"]
  v4["Camera acquisition entry"]
  v5["Camera state check"]
  v6["Handler locking and <br/>acquisition"]
  v7["Camera release"]
  v8["Final unlock"]
  v1 -->|"May use in implementation"| v2
  v2 -->|"Pass conditions"| v3
  v4 -->|"Check state"| v5
  v5 -->|"Call synchronously if <br/>allowed"| v6
  v6 -->|"Release after success"| v7
  v7 -->|"Unlock on last release"| v8
```

The documentation says matching is attempted again with a new handler instance after a successful match, but the provided scope contains neither the implementation of that call nor a concrete handler's use of the helper. Access fails if the camera state does not allow it or if locking or camera-specific acquisition fails. Unlocking when the last camera is released is distinct from releasing the media device itself. When modifying an actual pipeline, check the handler's failure cleanup and paths for subsequent calls.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
