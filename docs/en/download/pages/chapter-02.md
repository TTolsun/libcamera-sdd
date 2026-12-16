# Camera discovery and pipeline handler matching

Review copy

## Factory selection by preference list

A connected camera may not appear if its factory is not found in the preference list. Knowing which factories the manager tries when a list exists helps identify where discovery stopped.

```mermaid
flowchart TB
  v1["Device enumeration succeeds"]
  v2["Preference list exists"]
  v3["Try found factories only"]
  v4["No preference list"]
  v5["Try all factories"]
  v1 -->|"Follow this path if a list <br/>exists"| v2
  v2 -->|"Limit attempts to list order"| v3
  v1 -->|"Follow this path if no list <br/>exists"| v4
  v4 -->|"Select all registered <br/>factories"| v5
```

After successful device enumeration, if a preference list exists, the manager looks up names in list order, tries only known factories, and skips unknown names. It does not fall back to all factories if the list is empty or no names are found. It tries all registered factories only when there is no preference list.

If the enumerator cannot be created or device enumeration fails, initialization ends without reaching matching.

## Factory names and handler creation

The manager delegates creation of a specific handler to the factory corresponding to a name found in the preference list.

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

rkisp1 uses a registration macro to associate a name with a handler type. Instead of the manager knowing device requirements for each hardware platform, the created handler can check its own requirements. This excerpt does not show how factories are added to the list or how name lookup works internally.

## rkisp1 device matching and camera registration

The created rkisp1 handler uses the enumerator passed by the manager to check device requirements and request camera registration. The diagram distinguishes the handler's match success conditions from the manager's conditions for adding a camera to its list.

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

rkisp1 returns a successful match if it obtains the required media device, checks the hardware revision and completes the required initialization, and successfully creates at least one camera from the connected sensors. Matching fails if it cannot obtain the required device, initialization fails, or camera creation fails for every sensor.

The manager adds cameras without duplicate IDs to its list and emits cameraAdded. This excerpt does not show the internal path by which registration requests reach the manager or how failures propagate.

## Repeated matching per factory and device addition

Each time a selected factory matches successfully, the manager creates a new handler and tries again.

```mermaid
flowchart TB
  v1["Selected factory"]
  v2["New handler match"]
  v3["Retry same factory"]
  v4["Stop using factory"]
  v5["Device added signal"]
  v1 -->|"Create a handler and try <br/>matching"| v2
  v2 -->|"Continue on success"| v3
  v3 -->|"Repeat with a new instance"| v2
  v2 -->|"Stop on failure"| v4
  v5 -->|"Restart matching after <br/>successful initialization"| v1
```

For example, if rkisp1 is found in the preference list and the first match succeeds, the manager tries a new instance from the same factory. If the first match fails, it makes no further attempts with that factory.

When a device is added after successful initialization, the manager invokes the same matching process again. This loop alone does not guarantee how devices avoid being selected again or that every handler has a termination condition. Without a preference list, the per-factory loop is the same, but it tries all registered factories.

## Camera and handler reference lifetimes

A historical record notes that unbinding a UVC camera while the manager was running left the driver directory in place until the manager stopped. At the time, the manager's pipes\_ vector referenced handlers, so a handler could remain until manager cleanup even after its camera disappeared.

The pipes\_ vector was removed instead of changing the manager to release its reference when a camera disconnects. The documented rationale was that cameras were already registered directly with the manager and held strong references to their respective handlers.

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
  v2 -->|"Hold strong reference"| v3
  v1 -->|"Remove pipes#95;"| v4
  v4 -->|"Register camera"| v5
  v5 -->|"Hold strong reference"| v6
```

The current matching function holds each created handler in a local shared pointer, and cameras are registered separately with the manager. According to the historical record, a handler can also be destroyed when its last camera is destroyed. The provided current source alone does not establish whether the driver directory is removed after a UVC unbind.

## Factory selection and camera registration conditions

If the camera you want does not appear, first check whether its factory name is in the preference list.

If rkisp1 is being tried, also check whether it obtained the required device, initialization succeeded, and a camera was created from a sensor. The next chapter covers stream requests and preparation for a registered Camera.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`e34d3a4f278e`](https://github.com/TTolsun/libcamera-sdd/commit/e34d3a4f278ec8491ce3b710e989fb2083af92f3)

Automated checks only. Human review pending.
