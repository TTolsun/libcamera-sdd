# Why is no camera created after a device is found?

Review copy

## What remains after finding a device?

A camera may not be registered even if a media device is found.

```mermaid
flowchart TB
  v1["Device criteria"]
  v2["Enumerator search"]
  v3["Handler decision"]
  v4["Camera registration"]
  v1 -->|"specifies"| v2
  v3 -->|"constructs"| v1
  v2 -->|"distinguishes search <br/>results from the decision"| v3
  v3 -->|"performs conditionally"| v4
```

The enumerator provides an interface for finding devices, while the pipeline handler decides whether its implementation can create a camera. Treating these responsibilities as one makes it hard to explain cases where a device is acquired but registration fails because sensor path identification or initialization fails. The provided declarations alone do not show whether the handler's device acquisition directly calls the search.

## When does RkISP1 fail or register a camera?

RkISP1 returns success only after acquiring a device, completing preparation, and registering a camera for at least one sensor.

```mermaid
flowchart TB
  v1["RkISP1 criteria"]
  v2["Device acquisition"]
  v3["Acquisition result"]
  v4["Revision check"]
  v5["Secondary path check"]
  v6["Required node and main path <br/>preparation"]
  v7["Secondary path <br/>initialization"]
  v8["Per-sensor creation"]
  v9["Registration status"]
  v10["Return failure"]
  v11["Return success"]
  v1 -->|"passes"| v2
  v2 -->|"returns"| v3
  v3 -->|"returns if no device was <br/>acquired"| v10
  v3 -->|"checks if a device was <br/>acquired"| v4
  v4 -->|"returns if the revision is 0"| v10
  v4 -->|"checks if the revision is <br/>nonzero"| v5
  v5 -->|"records whether it exists, <br/>then prepares"| v6
  v6 -->|"returns if preparation fails"| v10
  v6 -->|"initializes if preparation <br/>succeeds and the secondary <br/>path exists"| v7
  v6 -->|"proceeds if preparation <br/>succeeds and the secondary <br/>path is absent"| v8
  v7 -->|"returns if initialization <br/>fails"| v10
  v7 -->|"proceeds if initialization <br/>succeeds"| v8
  v8 -->|"collects results"| v9
  v9 -->|"returns if a camera is <br/>registered"| v11
  v9 -->|"returns if no camera is <br/>registered"| v10
```

The handler requests a device using driver and five entity criteria, then records whether the secondary path exists immediately after checking the revision. After preparing the required nodes and main path, it skips secondary path initialization if the path is absent, but fails immediately if initialization fails when the path exists. If creation fails for one sensor, it continues trying the others. If all attempts fail or there are no sensors, it fails even if it acquired a device.

## What does the registered factory create?

RkISP1 registration defines a static factory object that creates the corresponding handler type.

```mermaid
flowchart TB
  v1["RkISP1 registration"]
  v2["Type-specific factory"]
  v3["createInstance"]
  v4["RkISP1 handler"]
  v1 -->|"defines"| v2
  v2 -->|"implements"| v3
  v3 -->|"creates"| v4
```

The type-specific creation implementation creates one handler object using the manager pointer it receives. The provided declarations and implementation alone do not reveal who selects the factory, how many times it is called, or when the device is checked after creation. Next, examine the factory caller and device acquisition implementation to trace the scope of creation and who returns the resources.

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
