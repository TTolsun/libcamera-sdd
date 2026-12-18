# Why not look up controls by request sequence when statistics arrive?

Review copy

## Which sequence number corresponds to the statistics?

It is easy to expect the request sequence number to match, but the sequence number of the frame referenced by the statistics must be checked separately.

```mermaid
flowchart TB
  v1["Request sequence"]
  v2["Queue order"]
  v3["Statistics buffer sequence"]
  v4["Delayed control lookup"]
  v1 -->|"tracks"| v2
  v2 -->|"does not guarantee a match <br/>with"| v3
  v3 -->|"provides the lookup key for"| v4
```

For example, if the request and statistics buffer sequence numbers differ, the expectation that controls are looked up by request sequence number is incorrect. The request sequence number indicates the order in which requests were queued and is not guaranteed to match the image sequence number.

## What is passed when a statistics buffer arrives?

rkisp1 uses the metadata sequence number of a normal statistics buffer to look up delayed controls and passes them to the IPA.

```mermaid
flowchart TB
  v1["Statistics buffer arrival"]
  v2["Frame information check"]
  v3["Return if information <br/>missing"]
  v4["Cancellation check"]
  v5["Handle cancellation and <br/>attempt completion"]
  v6["Buffer sequence lookup"]
  v7["IPA statistics processing"]
  v1 -->|"checks"| v2
  v2 -->|"returns if absent"| v3
  v2 -->|"checks if present"| v4
  v4 -->|"handles if cancelled"| v5
  v4 -->|"looks up if not cancelled"| v6
  v6 -->|"passes the lookup result to"| v7
```

If frame information cannot be found, the function returns immediately. For a cancelled statistics buffer, it marks metadata processing complete and attempts to complete the request. On the normal path, it passes the frame information identifier and statistics buffer cookie along with the lookup result. On the raw image path, it separately looks up the image sequence number and passes 0 in place of the cookie.

## When do lookup and request completion occur?

Applying controls at frame start, looking them up after statistics arrive, and completing the request are separate responsibilities.

```mermaid
flowchart TB
  v1["ISP frame start"]
  v2["Delayed control apply call"]
  v3["Normal statistics buffer <br/>processing"]
  v4["Control lookup and IPA <br/>delivery"]
  v5["Request completion check"]
  v6["Return if conditions unmet"]
  v7["Request completion"]
  v1 -->|"calls on signal"| v2
  v2 -->|"does not establish whether <br/>values are written"| v4
  v3 -->|"looks up and passes controls"| v4
  v4 -->|"does not establish a path <br/>to completion"| v5
  v5 -->|"returns if conditions are <br/>unmet"| v6
  v5 -->|"completes if conditions are <br/>met"| v7
```

The frame start signal is connected to the apply function, but the provided code alone cannot confirm that application succeeds. Request completion checks for outstanding buffers and metadata and, for non-raw requests, also waits for the parameter buffer to be returned. Treating lookup and completion as one event would miss cases where the request must still wait. The caller must keep the buffer valid until the completion callback.

## Do fewer requests guarantee that controls are applied?

The provided scope does not establish whether the history contains 16 entries or how many requests can be retained while still guaranteeing application.

```mermaid
flowchart TB
  v1["Current RPi request"]
  v2["Delayed control list"]
  v3["Immediate control queue"]
  v4["delayContext check"]
  v5["Merge due controls"]
  v6["Retain controls not yet due"]
  v1 -->|"contains delayed controls"| v2
  v1 -->|"queues remaining controls"| v3
  v3 -->|"checks the front entry"| v4
  v4 -->|"merges if due"| v5
  v4 -->|"retains if not yet due"| v6
  v5 -->|"merges into the list"| v2
```

A separate RPi path splits delayed and immediate controls, then merges back only immediate controls that have reached delayContext. This does not prove the size of the rkisp1 history or guarantee that controls are applied. Next, inspect the DelayedControls declaration and implementation directly to determine the relationship between storage capacity, sequence number conversion, overwrite conditions, and request count limits.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
