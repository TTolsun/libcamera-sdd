# Why requests can be rejected after a restart even when adjusted caps are accepted

Review copy

## Why can the same configuration produce different results?

Even if the adjusted configuration becomes valid, camera configuration and acceptance by the peer pad must be checked separately.

```mermaid
flowchart TB
  v1["Peer caps"]
  v2["Initial configuration <br/>validation"]
  v3["Camera revalidation"]
  v4["New caps acceptance"]
  v1 -->|"Choose the configuration"| v2
  v2 -->|"Pass the same object if <br/>Valid or Adjusted"| v3
  v3 -->|"Continue checking if <br/>configuration succeeds"| v4
```

Suppose the configuration uses the size offered by the peer, but the first validation adjusts a value. Whether the camera can actually apply that configuration and whether the peer accepts the resulting caps are separate questions. Combining them into one check cannot explain a case where the camera considers the configuration valid but the peer rejects the new caps.

## What passes from initial validation to configuration revalidation?

If the first validation returns Invalid, stop. If it returns Adjusted or Valid, pass the same configuration object to the camera.

```mermaid
flowchart TB
  v1["Initial validation"]
  v2["Invalid: stop"]
  v3["Adjusted configuration"]
  v4["Valid configuration"]
  v5["Configuration access check"]
  v6["Stream disconnection"]
  v7["Revalidation"]
  v8["Revalidation failure"]
  v9["Pipeline configuration"]
  v10["Configuration success"]
  v1 -->|"Stop if Invalid"| v2
  v1 -->|"Pass it on if Adjusted"| v3
  v1 -->|"Pass it on if Valid"| v4
  v3 -->|"Request configuration"| v5
  v4 -->|"Request configuration"| v5
  v5 -->|"Clear connections if access <br/>is allowed"| v6
  v6 -->|"Revalidate the configuration"| v7
  v7 -->|"Return EINVAL if not Valid"| v8
  v7 -->|"Delegate if Valid"| v9
  v9 -->|"Check for success and <br/>stream connections"| v10
```

If the access check fails, the function returns before clearing existing connections. If revalidation returns Adjusted again, configuration ends with EINVAL; a pipeline configuration failure is returned unchanged. Even if the pipeline succeeds, a missing stream connection clears the active list and causes failure. The color space validation documentation advises carefully checking adjusted color spaces, but the supplied material does not enumerate every adjustment possible during general validation.

## When is the peer asked to accept new caps?

The peer is queried for acceptance of new caps only when the first validation returns Adjusted; the caps event can fail even when it returns Valid.

```mermaid
flowchart TB
  v1["Configuration success"]
  v2["Initial validation result"]
  v3["Adjusted caps acceptance <br/>query"]
  v4["Acceptance rejected"]
  v5["Caps event"]
  v6["Event failure"]
  v7["Negotiation continues"]
  v1 -->|"Check the initial result"| v2
  v2 -->|"Query if Adjusted"| v3
  v3 -->|"Stop if rejected"| v4
  v3 -->|"Send the event if accepted"| v5
  v2 -->|"Send the event if Valid"| v5
  v5 -->|"Stop if sending fails"| v6
  v5 -->|"Continue if sending succeeds"| v7
```

After successful configuration, new caps are created from the configuration and the frame rate is added. If the configuration was adjusted and the peer rejects the new caps in response to the query, negotiation fails before the event. If it was not adjusted, the event is sent without a separate acceptance query. Even if the event succeeds, allocator or pool creation can fail later.

## When does the camera stop if different caps arrive during operation?

If the response for a pad requesting renegotiation is empty or its first caps structure differs, the camera is stopped, the completed list is cleared, and renegotiation begins.

```mermaid
flowchart TB
  v1["Task entry"]
  v2["EOS check"]
  v3["Pad renegotiation check"]
  v4["Peer caps query"]
  v5["Empty response or different <br/>first structure"]
  v6["Same first structure"]
  v7["Camera stop"]
  v8["Clear completed list"]
  v9["Renegotiation"]
  v1 -->|"Pause first, then check"| v2
  v2 -->|"Check if there is no EOS"| v3
  v3 -->|"Query pads requesting <br/>renegotiation"| v4
  v4 -->|"Classify as empty or <br/>different"| v5
  v4 -->|"Classify as nonempty and <br/>matching"| v6
  v6 -->|"Check remaining pads"| v3
  v5 -->|"Call stop"| v7
  v7 -->|"Clear the list after stop <br/>returns"| v8
  v8 -->|"Renegotiate"| v9
```

If the first structure matches, that pad alone does not trigger reconfiguration, and the other pads are checked. If EOS is present, it is forwarded to the pads and the function returns before this check. The stop return value is not checked, and the list cleared is the completed list. A normal camera stop synchronously completes cancellation of pending requests, but cleanup cannot be assumed for every failure of this call.

## Does queueing also stop if renegotiation or restart fails?

A renegotiation failure during operation requests that the task stop, but the current call does not return and continues attempting to start the camera and process requests.

```mermaid
flowchart TB
  v1["Renegotiation result"]
  v2["Negotiation failure"]
  v3["Stop request"]
  v4["Camera start"]
  v5["Request creation"]
  v6["Buffer acquisition"]
  v7["Camera queueing"]
  v8["Wrapper retained"]
  v9["Request processing stops"]
  v1 -->|"Report an error on failure"| v2
  v2 -->|"Request task stop"| v3
  v3 -->|"Attempt to start without <br/>returning"| v4
  v1 -->|"Attempt to start on success <br/>too"| v4
  v4 -->|"Create a request without <br/>checking the return value"| v5
  v5 -->|"Acquire buffers if creation <br/>succeeds"| v6
  v5 -->|"Stop if creation fails"| v9
  v6 -->|"Call queueing after <br/>acquiring all buffers"| v7
  v6 -->|"Return if acquisition fails"| v9
  v7 -->|"Retain the wrapper without <br/>checking the return value"| v8
```

If start fails, Camera does not transition to Running, and a later Camera queueing call may be rejected by the state check. The GStreamer side does not check that return value, however; it retains the wrapper and returns success, which does not mean the request was accepted or completed. By contrast, negotiation or start failure on initial entry returns immediately after requesting that the task stop. If there are insufficient buffers, the function returns without queueing the request wrapper. A normal completion callback moves the wrapper to the completed list and resumes the task.

## What has been verified?

The supplied tests check file counts for repeated configuration and the basic execution path of a two-stream pipeline.

The camera test makes up to 10 attempts with the same default configuration and compares file counts, but does not check each attempt's return value in the loop. The 100ms timer runs only if earlier steps succeed and execution reaches event processing. The two-stream test also does not check dynamic caps changes or restart failures. Next, check the adjusted configuration, the peer's acceptance of new caps, and the restart and queueing return values separately on the actual target pipeline.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
