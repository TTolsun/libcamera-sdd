# Why can the preference list prevent a handler from being found when a camera is connected?

Review copy

## Connected devices can be excluded from matching

Even with a camera connected, the manager does not try factories outside the preference list if it cannot find the corresponding factory in the list.

```mermaid
flowchart TB
  v1["Device enumeration succeeds"]
  v2["Preference list present"]
  v3["Try found factories only"]
  v4["No preference list"]
  v5["Try all factories"]
  v1 -->|"Follows this path if a list <br/>exists"| v2
  v2 -->|"Limits attempts to list <br/>order"| v3
  v1 -->|"Follows this path if no <br/>list exists"| v4
  v4 -->|"Selects all registered <br/>factories"| v5
```

You might expect every handler to check a connected device, but when a list exists, the manager looks up names in order, tries only known factories, and skips unknown names. It does not fall back to all factories if the list is empty or none of the names are found. If it cannot create an enumerator or device enumeration fails, this initialization path exits before matching.

## How does a name lead to an implementation?

A factory links a selectable name to the concrete handler type it creates.

```mermaid
flowchart TB
  v1["Manager"]
  v2["rkisp1 name"]
  v3["rkisp1 factory"]
  v4["rkisp1 handler"]
  v1 -->|"Looks up the name if listed"| v2
  v2 -->|"Selects the factory if found"| v3
  v3 -->|"Creates the handler"| v4
```

rkisp1 uses a registration macro to link its name to its handler type, and the manager delegates creation to the factory it finds. If the manager had to know device requirements itself, the selection logic would also need to know the requirements for each new piece of hardware. At this boundary, the handler can check its own requirements. The process for adding factories to the list and the internals of name lookup are not shown here.

## rkisp1 matching and camera registration

When the manager passes in the enumerator, the rkisp1 handler checks its device requirements and requests camera registration.

```mermaid
flowchart TB
  v1["Manager"]
  v2["rkisp1 handler"]
  v3["Required devices and <br/>initialization"]
  v4["Sensor Camera"]
  v5["Manager camera list"]
  v1 -->|"Passes the enumerator and <br/>requests matching"| v2
  v2 -->|"Checks requirements"| v3
  v2 -->|"Requests registration if <br/>requirements are met and <br/>creation succeeds"| v4
  v4 -->|"Adds the camera if the <br/>manager does not reject a <br/>duplicate ID"| v5
```

rkisp1 returns a successful match after obtaining the required media devices, checking the hardware revision and required initialization, and successfully creating at least one camera from the connected sensors. Matching fails if it cannot obtain the required devices, initialization fails, or camera creation fails for every sensor. The manager adds cameras without duplicate IDs to its list and emits cameraAdded, but this excerpt does not show the internal path by which registration requests reach the manager or how failures propagate.

## Successful factories are retried

The manager creates a new handler from a factory after a successful match and tries again; a failed match ends the loop for that factory.

```mermaid
flowchart TB
  v1["Selected factory"]
  v2["New handler match"]
  v3["Retry same factory"]
  v4["End factory loop"]
  v5["Device added signal"]
  v1 -->|"Creates a handler and <br/>attempts a match"| v2
  v2 -->|"Continues on success"| v3
  v3 -->|"Repeats with a new instance"| v2
  v2 -->|"Ends the loop on failure"| v4
  v5 -->|"Restarts matching after <br/>successful initialization"| v1
```

For example, if the manager finds rkisp1 in the preference list and the first match succeeds, it tries a new instance from the same factory. If the first match fails, it makes no further attempts with that factory. If a device is added after successful initialization, the manager invokes the same matching process again, but this loop alone does not establish how devices are prevented from being selected again or guarantee the termination conditions for all handlers. Without a list, the per-factory loop is the same, but it covers all registered factories.

## Why the manager's handler reference was removed

Previously, the manager's pipes\_ vector held references to handlers, so a handler could remain alive until manager cleanup even after its cameras disappeared. One report documented that a driver directory remained after a UVC camera was unbound while the manager was running and disappeared only when the manager was stopped.

The pipes\_ vector was removed instead of changing the manager to release its reference when a camera disconnected. Cameras were already registered directly with the manager and held strong references to their respective handlers. The diagram compares the reference relationships before and after the change.

```mermaid
flowchart TB
  v1["Manager before change"]
  v2["Camera before change"]
  v3["Handler before change"]
  v4["Manager after change"]
  v5["Camera after change"]
  v6["Handler after change"]
  v1 -->|"Registers the camera"| v2
  v1 -->|"References the handler <br/>through pipes#95;"| v3
  v2 -->|"Holds a strong reference"| v3
  v1 -->|"Removes pipes#95;"| v4
  v4 -->|"Registers the camera"| v5
  v5 -->|"Holds a strong reference"| v6
```

The current matching function holds the handler it creates in a local shared pointer, and cameras are registered separately with the manager. Historical records indicate that the handler can be destroyed when the last camera is destroyed, but the provided current source alone does not establish whether the driver directory is removed after a UVC unbind.

## What to check next

If the camera you want is not visible, first check whether the preference list contains the corresponding factory name.

If rkisp1 is being tried, also check the required devices, initialization, and conditions for creating cameras from sensors. The next chapter covers which streams can be requested and prepared from a registered Camera.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`e34d3a4f278e`](https://github.com/TTolsun/libcamera-sdd/commit/e34d3a4f278ec8491ce3b710e989fb2083af92f3)

Automated checks only. Human review pending.
