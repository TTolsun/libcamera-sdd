# Why can negotiation fail after a configuration is adjusted?

Review copy

## Can an adjusted configuration be used immediately?

Even after a configuration is adjusted, it must pass camera configuration and peer pad acceptance separately.

```mermaid
flowchart TB
  v1["Requested configuration"]
  v2["Adjusted configuration"]
  v3["Camera configuration check"]
  v4["Peer pad check"]
  v1 -->|"Adjust through validation"| v2
  v2 -->|"Pass to configuration"| v3
  v3 -->|"Check acceptance after <br/>successful configuration"| v4
```

Suppose validation adjusts a stream configuration created from the peer's constraints. The caller continues with the modified configuration, but whether the camera can configure it and whether the peer can accept the result are separate questions.

## What does the camera check again?

The camera revalidates immediately before configuration and proceeds to pipeline configuration only if the result is Valid.

```mermaid
flowchart TB
  v1["Initial validation"]
  v2["Negotiation failure"]
  v3["Camera state check"]
  v4["Stream association reset"]
  v5["Pre-configuration <br/>revalidation"]
  v6["Pipeline configuration"]
  v7["Configuration error"]
  v1 -->|"Return if Invalid"| v2
  v1 -->|"Configure if Valid or <br/>Adjusted"| v3
  v3 -->|"Return if access is denied"| v7
  v3 -->|"Proceed if access is allowed"| v4
  v4 -->|"Revalidate the configuration"| v5
  v5 -->|"Return if not Valid"| v7
  v5 -->|"Call if Valid"| v6
  v6 -->|"Return on failure"| v7
```

If initial validation returns Adjusted, the caller emits a notification and passes the adjusted configuration object unchanged to the configure function. After allowing state access, the function clears existing stream associations and revalidates, so it returns an error even if the second result is Adjusted. A Valid revalidation result does not guarantee that pipeline configuration will succeed.

## When does the peer pad accept the adjustment?

If initial validation returns Adjusted and camera configuration succeeds, the peer pad is queried for acceptance of the new caps.

```mermaid
flowchart TB
  v1["Camera configuration result"]
  v2["Negotiation failure"]
  v3["New caps creation"]
  v4["Initial validation result"]
  v5["Peer acceptance query"]
  v6["Caps event dispatch"]
  v7["Next pad or allocation"]
  v1 -->|"Return if configuration <br/>fails"| v2
  v1 -->|"Create if configuration <br/>succeeds"| v3
  v3 -->|"Check the initial <br/>validation result"| v4
  v4 -->|"Query if Adjusted"| v5
  v4 -->|"Send if not adjusted"| v6
  v5 -->|"Return if rejected"| v2
  v5 -->|"Send if accepted"| v6
  v6 -->|"Return if sending fails"| v2
  v6 -->|"Proceed if sending succeeds"| v7
```

Even if the adjusted configuration passes revalidation, negotiation fails if the peer rejects the new caps. If initial validation did not adjust the configuration, the explicit acceptance query is skipped, but the result of the caps event sent to each pad is still checked. Treating camera configuration and peer acceptance as a single success check cannot explain this distinction.

## When does renegotiation occur during operation?

Even when reconfiguration is requested, this path renegotiates only if the peer's response to the current caps has changed.

```mermaid
flowchart TB
  v1["Task re-entry"]
  v2["Pending EOS check"]
  v3["EOS send and return"]
  v4["Reconfiguration flag check"]
  v5["Peer caps check"]
  v6["Stop and clear request list"]
  v7["Renegotiation"]
  v8["Task stop request"]
  v9["Camera start call"]
  v10["Request queuing path"]
  v1 -->|"Check"| v2
  v2 -->|"Send if EOS is pending"| v3
  v2 -->|"Check if no EOS is pending"| v4
  v4 -->|"Query if the flag is set"| v5
  v4 -->|"Proceed if reconfiguration <br/>is unnecessary"| v10
  v5 -->|"Proceed if empty or the <br/>first structure differs"| v6
  v5 -->|"Proceed if no check finds a <br/>change"| v10
  v6 -->|"Negotiate"| v7
  v7 -->|"Request stop on failure"| v8
  v7 -->|"Call start on success"| v9
  v8 -->|"Then call start"| v9
  v9 -->|"Proceed without checking <br/>the return value"| v10
```

If the peer's response is empty or the first caps structure differs, the camera is stopped, the completed request list is cleared, and negotiation runs again. Even if negotiation fails, the code shown requests that the task stop, then calls camera start without checking its return value. When working with this path, check the adjustment result, peer acceptance, camera start result, and subsequent request queuing result separately.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
