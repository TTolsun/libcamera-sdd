# The connection succeeded, but do the color spaces match?

Review copy

## What must match?

The two connected pads must have the same code and dimensions, but this check alone cannot establish that their color spaces match.

```mermaid
flowchart TB
  v1["Source format"]
  v2["Sink configuration result"]
  v3["Code and dimensions <br/>comparison"]
  v4["Mismatch error"]
  v5["Next link after match"]
  v1 -->|"Pass to configuration"| v2
  v2 -->|"Compare on success"| v3
  v3 -->|"Return on mismatch"| v4
  v3 -->|"Continue on match"| v5
```

For example, if sink configuration succeeds and only the color space changes while the code and dimensions remain unchanged, this explicit comparison passes. However, if configuration itself fails, an error is returned before the comparison, so a configuration with a different color space is not always accepted.

## Does finding a path enable its links?

Path discovery and link activation are separate responsibilities, and a successful search alone does not trigger activation.

```mermaid
flowchart TB
  v1["Path discovery"]
  v2["Target found"]
  v3["Stored path"]
  v4["Target not found"]
  v5["Separate activation call"]
  v6["Link status check"]
  v7["Activation request"]
  v8["Next link"]
  v9["Activation error"]
  v1 -->|"Continue if found"| v2
  v2 -->|"Store the path"| v3
  v1 -->|"Return if not found"| v4
  v3 -->|"Can be called separately <br/>later"| v5
  v5 -->|"Check status"| v6
  v6 -->|"Request activation if <br/>disabled"| v7
  v6 -->|"Continue if enabled"| v8
  v7 -->|"Continue on success"| v8
  v7 -->|"Return on failure"| v9
```

The search follows source pads obtained from active routes; if the result is empty, it considers all source pads as candidates. Treating these two responsibilities as one makes it difficult to explain why already enabled links are not enabled again and why a failure to enable a disabled link is returned immediately.

## What is compared after an intermediate entity?

For each link, the sink is checked against the format of the immediately preceding source, so a new source format is read after an intermediate entity.

```mermaid
flowchart TB
  v1["Sensor source check"]
  v2["Caller-provided format"]
  v3["Open intermediate source"]
  v4["Read source format"]
  v5["Copy source format"]
  v6["Open and configure sink"]
  v7["Code and dimensions <br/>comparison"]
  v8["Next link"]
  v9["Return error"]
  v1 -->|"Use if sensor"| v2
  v1 -->|"Open if not sensor"| v3
  v3 -->|"Read on success"| v4
  v3 -->|"Return on open failure"| v9
  v4 -->|"Copy on success"| v5
  v4 -->|"Return on failure"| v9
  v2 -->|"Copy as reference"| v5
  v5 -->|"Set on sink"| v6
  v6 -->|"Compare on success"| v7
  v6 -->|"Return on open or <br/>configuration failure"| v9
  v7 -->|"Continue on match"| v8
  v7 -->|"Return on mismatch"| v9
```

Even if an intermediate entity's input and output formats differ, this function's comparison can pass if the code and dimensions match at both ends of each link. When requested by pad number, the declared forwarding code uses stream 0 and the active format, but the actual format accessor's internal behavior is not established here.

## What should you check after an error?

Configuration stops immediately on error, so the caller must check the return value and consider any state already applied.

The provided function contains no code to roll back previously configured links, and it is unclear what state the device and format values retain when a lower-level call fails. When configuring an actual path, check the return value and each link's code and dimensions, and separately verify color space consistency if required.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
