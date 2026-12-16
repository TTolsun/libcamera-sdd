# Camera Discovery and Pipeline Handler Matching

Review copy

## Factory Attempts with a Preference List

Even if a camera is connected, the manager does not try factories outside the preference list when it cannot find the corresponding factory in the list.

```mermaid
flowchart TB
  v1["Device enumeration succeeds"]
  v2["Preference list present"]
  v3["Try found factories only"]
  v4["No preference list"]
  v5["Try all factories"]
  v1 -->|"Follow the list if present"| v2
  v2 -->|"Limit attempts to list order"| v3
  v1 -->|"Proceed without a list"| v4
  v4 -->|"Select all registered <br/>factories"| v5
```

You might expect all handlers to check a connected device, but when a list is present, the manager looks up names in order, tries only known factories, and skips unknown names. It does not fall back to all factories if the list is empty or none of the names are found. If it cannot create an enumerator or device enumeration fails, this initialization path exits before matching.

## Factory Names and Handler Creation

A factory connects a selectable name to a concrete handler type to create.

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

rkisp1 uses a registration macro to connect its name and handler type, and the manager delegates creation to the factory it finds. If the manager had to know device requirements directly, the component responsible for selection would also need to know the requirements for each new hardware device. At this boundary, the handler can check its own requirements. The process for adding factories to the list and the internals of name lookup are not shown here.

## rkisp1 Device Matching and Camera Registration

When the manager passes the enumerator, the rkisp1 handler checks its device requirements and requests camera registration.

```mermaid
flowchart TB
  v1["Manager"]
  v2["rkisp1 handler"]
  v3["Required devices and <br/>initialization"]
  v4["Sensor Camera"]
  v5["Manager camera list"]
  v1 -->|"Pass the enumerator and <br/>request matching"| v2
  v2 -->|"Check requirements"| v3
  v2 -->|"Request registration if <br/>requirements are met and <br/>creation succeeds"| v4
  v4 -->|"Add if the manager does not <br/>reject a duplicate ID"| v5
```

rkisp1 obtains the required media devices, checks the hardware revision and performs the required initialization, then returns a successful match if it creates at least one camera from the connected sensors. Matching fails if it cannot obtain a required device, initialization fails, or camera creation fails for every sensor. The manager adds cameras without duplicate IDs to its list and emits cameraAdded, but this excerpt does not show the internal path by which registration requests reach the manager or how failures propagate.

## Repeated Matching per Factory and Device Addition

After a successful match, the manager creates a new handler from the same factory and tries again. On failure, it stops repeating for that factory.

```mermaid
flowchart TB
  v1["Selected factory"]
  v2["New handler match"]
  v3["Retry same factory"]
  v4["End factory attempts"]
  v5["Device added signal"]
  v1 -->|"Create a handler and try <br/>matching"| v2
  v2 -->|"Continue on success"| v3
  v3 -->|"Repeat with a new instance"| v2
  v2 -->|"Stop on failure"| v4
  v5 -->|"Restart matching after <br/>successful initialization"| v1
```

For example, if the manager finds rkisp1 in the preference list and the first match succeeds, it tries a new instance from the same factory. If the first match fails, it makes no further attempts with that factory. When a device is added after successful initialization, the manager invokes the same matching process again. This loop alone does not establish how devices are prevented from being selected again or guarantee that every handler’s matching process will terminate. Without a list, the per-factory loop is the same, but it tries all registered factories.

## Camera and Handler Reference Lifetimes

Previously, the manager's pipes\_ vector held references to handlers, so a handler could remain until manager cleanup even after its cameras disappeared. One reported case records that after a UVC camera was unbound while the manager was running, its driver directory remained until the manager was stopped.

The pipes\_ vector was removed instead of changing the manager to release its references when cameras disconnect. The documented rationale was that cameras were already registered directly with the manager and each held a strong reference to its handler. The diagram compares the reference relationships before and after the change.

```mermaid
flowchart TB
  v1["Manager before change"]
  v2["Camera before change"]
  v3["Handler before change"]
  v4["Manager after change"]
  v5["Camera after change"]
  v6["Handler after change"]
  v1 -->|"Register camera"| v2
  v1 -->|"Reference through pipes#95;"| v3
  v2 -->|"Hold a strong reference"| v3
  v1 -->|"Remove pipes#95;"| v4
  v4 -->|"Register camera"| v5
  v5 -->|"Hold a strong reference"| v6
```

The current matching function holds each handler it creates in a local shared pointer, and cameras are registered separately with the manager. Historical records say the handler can also be destroyed when its last camera is destroyed, but the provided current source alone does not confirm whether the driver directory is removed after a UVC unbind.

## Factory Selection and Camera Registration Conditions

If the camera you want is not visible, first check whether its factory name is in the preference list.

If rkisp1 is being tried, also check the required devices, initialization, and conditions for creating cameras from sensors. The next chapter covers which streams can be requested and prepared from a registered Camera.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`e34d3a4f278e`](https://github.com/TTolsun/libcamera-sdd/commit/e34d3a4f278ec8491ce3b710e989fb2083af92f3)

Automated checks only. Human review pending.
