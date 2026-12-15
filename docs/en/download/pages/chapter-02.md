# Why can the preference list prevent finding a handler for a connected camera?

Review copy

## A factory can be left out of the attempts even when a device is connected

Even with a camera connected, if the manager cannot find its factory in the preference list, it does not try factories outside the list instead.

```mermaid
flowchart TB
  v1["Device enumeration succeeds"]
  v2["Preference list present"]
  v3["Try found factories only"]
  v4["No preference list"]
  v5["Try all factories"]
  v1 -->|"If a list exists"| v2
  v2 -->|"Limit attempts to list order"| v3
  v1 -->|"If no list exists"| v4
  v4 -->|"Select all registered <br/>factories"| v5
```

You might expect every handler to check a connected device, but when a list exists, the manager looks up names in order, tries only known factories, and skips unknown names. It does not fall back to all factories if the list is empty or none of the names are found. If it cannot create an enumerator or device enumeration fails, this initialization path ends before matching.

## How does a name lead to an implementation?

A factory connects a name used for selection to a concrete handler type to create.

```mermaid
flowchart TB
  v1["Manager"]
  v2["rkisp1 name"]
  v3["rkisp1 factory"]
  v4["rkisp1 handler"]
  v1 -->|"Look up if listed"| v2
  v2 -->|"Select if found"| v3
  v3 -->|"Create"| v4
```

rkisp1 uses a registration macro to connect its name to its handler type, and the manager delegates creation to the factory it finds. If the manager had to know the device requirements directly, the component responsible for selection would need to know the requirements for each new hardware platform. At this boundary, the handler can check its own requirements. This excerpt does not show how factories are added to the list or how name lookup works internally.

## rkisp1 matching and camera registration

When the manager passes an enumerator, the rkisp1 handler checks its device requirements and requests camera registration.

```mermaid
flowchart TB
  v1["Manager"]
  v2["rkisp1 handler"]
  v3["Required device and <br/>initialization"]
  v4["Sensor Camera"]
  v5["Manager camera list"]
  v1 -->|"Pass the enumerator and <br/>request matching"| v2
  v2 -->|"Check requirements"| v3
  v2 -->|"Request registration if <br/>requirements are met and <br/>creation succeeds"| v4
  v4 -->|"Add if the manager does not <br/>reject it for a duplicate ID"| v5
```

After obtaining the required media device and checking the hardware revision and required initialization, rkisp1 returns a successful match if it creates at least one camera from the connected sensors. Matching fails if it cannot obtain the required device, initialization fails, or camera creation fails for every sensor. The manager adds cameras without duplicate IDs to its list and emits cameraAdded, but this excerpt does not show the internal path by which registration requests reach the manager or how failures propagate.

## Successful factories are retried

The manager creates a new handler from a factory after a successful match and tries again. When matching fails, it stops repeating for that factory.

```mermaid
flowchart TB
  v1["Selected factory"]
  v2["New handler match"]
  v3["Retry same factory"]
  v4["Stop for this factory"]
  v5["Device added signal"]
  v1 -->|"Create a handler and try <br/>matching"| v2
  v2 -->|"Continue on success"| v3
  v3 -->|"Repeat with a new instance"| v2
  v2 -->|"Stop on failure"| v4
  v5 -->|"Restart matching after <br/>successful initialization"| v1
```

For example, if the manager finds rkisp1 in the preference list and the first match succeeds, it tries a new instance from the same factory. If the first match fails, it makes no further attempts with that factory. If a device is added after successful initialization, the manager invokes the same matching process again, but this repetition alone does not establish how devices are prevented from being selected again or guarantee termination conditions for every handler. Without a list, the per-factory repetition is the same, but it covers all registered factories.

## What to check next

If the camera you want is missing, first check whether its factory name is in the preference list.

If rkisp1 is among the factories being tried, also check the required device, initialization, and conditions for creating cameras from sensors. The next chapter covers which streams can be requested and prepared on a registered Camera.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
