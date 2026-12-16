# The Common Camera Interface and Explicit Request Completion

Review copy

## Separating Buffer Completion from Request Completion

During capture, the final buffer may be filled before the application receives the request completion notification it is waiting for.

```mermaid
flowchart TB
  v1["Final buffer completion"]
  v2["Handler request completion"]
  v3["Application completion <br/>notification"]
  v1 -->|"Does not automatically <br/>complete the request"| v2
  v2 -->|"Notifies after explicit <br/>completion"| v3
```

The common camera interface does not complete a request merely because all its buffers are complete. The handler must explicitly complete the request before the application receives a signal.

## Explicit Completion for Metadata and Completion Ordering

Previously, a request completed automatically when its final buffer completed. With this approach, a handler could not delay completion to wait for all metadata or ensure that requests completed in the order they were queued.

To address this, request completion became an explicit handler operation, and methods were added to the base class to help complete buffers and requests.

```mermaid
flowchart TB
  v1["Final buffer completion"]
  v2["Previous automatic <br/>completion"]
  v3["Opportunity to handle <br/>metadata and ordering"]
  v4["Explicit handler completion"]
  v1 -->|"Completes automatically in <br/>the previous approach"| v2
  v1 -->|"Allows processing before <br/>explicit completion"| v3
  v3 -->|"Completes after required <br/>work"| v4
```

The handler must finish any required work after the final buffer and call completeRequest(). This gives it an opportunity to wait for metadata and manage completion order, but each handler is responsible for the necessary processing.

At introduction, the three existing handlers completed requests when their buffers completed because they did not need more complex processing.

## Camera and Pipeline Handler Responsibilities

Applications manage configurations and requests through the common Camera interface, while the PipelineHandler associated with the Camera implements hardware-specific processing.

```mermaid
flowchart TB
  v1["Application"]
  v2["Camera"]
  v3["Associated handler"]
  v4["Hardware-specific <br/>implementation"]
  v1 -->|"Uses the common interface"| v2
  v2 -->|"Holds the handler"| v3
  v3 -->|"Delegates configuration and <br/>device request processing"| v4
```

Camera generates and applies configurations and creates and submits requests. It also provides start and stop operations and completion signals.

The handler provides implementation points for generating and applying configurations, exporting buffers, and processing device requests. It also handles request registration and common queue processing. Applications can use the same interface while delegating camera-specific processing to the associated handler.

## Configuration Validation and Handler Application Conditions

A stream configuration created by rkisp1 is applied by the handler only if Camera is in a state that permits configuration and validation returns exactly Valid.

```mermaid
flowchart TB
  v1["rkisp1 configuration by role"]
  v2["Configuration validation"]
  v3["Valid"]
  v4["Adjusted or Invalid"]
  v5["Handler configuration <br/>application"]
  v6["Configuration review"]
  v1 -->|"Validates the configuration"| v2
  v2 -->|"Returns Valid if valid"| v3
  v2 -->|"Returns Adjusted or Invalid"| v4
  v3 -->|"Applies in an allowed state"| v5
  v4 -->|"Rejects this application <br/>attempt"| v6
```

The rkisp1 handler generates a configuration on a path selected for the requested roles and configures the sensor and pipeline when applying it. Adjusted means values were changed to supported ones, but they are not applied by that call. The application must decide whether to accept the adjusted values or try others.

Invalid means automatic adjustment is not possible. Configuration also fails if the handler reports an application error or stream associations are missing after application.

## From Request Creation to Completion Signal

Creating a request in Camera and submitting it to the device are separate operations.

```mermaid
flowchart TB
  v1["Request creation and <br/>registration"]
  v2["Request submission checks"]
  v3["Handler request processing"]
  v4["Final buffer completion"]
  v5["Explicit request completion"]
  v6["Completion signal"]
  v1 -->|"Checks on submission"| v2
  v2 -->|"Processes valid requests"| v3
  v3 -->|"Handles buffer completion"| v4
  v4 -->|"Does not automatically <br/>complete the request"| v5
  v5 -->|"Signals on completion"| v6
```

Camera creates requests in the Configured or Running state and registers them with the handler. On submission, it checks that the camera is Running, verifies request ownership, and checks buffers and active streams. The handler separates common request processing from hardware-specific device request processing.

A completion signal does not always mean capture succeeded. See Request Submission and Completion for the per-request completion procedure, and Camera Discovery and Pipeline Handler Matching for how a handler is selected for a connected device.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`b2c06cf40975`](https://github.com/TTolsun/libcamera-sdd/commit/b2c06cf40975398eb56be74fa3cd5d1b7b13cb50)

Automated checks only. Human review pending.
