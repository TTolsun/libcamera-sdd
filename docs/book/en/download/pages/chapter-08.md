# Why look up sensor control history after the image buffer is ready?

Review copy

## Work remains after the buffer is ready

Even after the image buffer is ready, the sensor control values and result metadata for that frame can still be processed.

```mermaid
flowchart TB
  v1["Non-cancelled RAW image"]
  v2["Sensor control history"]
  v3["IPA processing"]
  v4["Request metadata"]
  v1 -->|"Looks up by sequence"| v2
  v2 -->|"Passes the retrieved values"| v3
  v3 -->|"Links by frame number"| v4
```

It is easy to assume that all processing is complete once a buffer is filled. However, rkisp1 looks up control history using the sequence of a non-cancelled RAW image buffer, passes it to the IPA, and merges the metadata emitted by the IPA into the corresponding request. Buffer readiness and request completion are distinct events.

## How is the IPA prepared?

The manager finds a module by name and version range and selects a proxy based on signature validity.

```mermaid
flowchart TB
  v1["Name and version"]
  v2["Matching module"]
  v3["Threaded proxy"]
  v4["Isolated proxy"]
  v5["Creation failure"]
  v1 -->|"Finds a matching module"| v2
  v1 -->|"Returns if no module exists"| v5
  v2 -->|"Creates if the signature is <br/>valid"| v3
  v2 -->|"Creates if the signature is <br/>invalid"| v4
  v3 -->|"Returns if the proxy is <br/>invalid"| v5
  v4 -->|"Returns if the proxy is <br/>invalid"| v5
```

The IPA provides a common interface and a creation entry point with C linkage, and the rkisp1 module creates its IPA at that entry point. rkisp1 requests version 1, connects sensor control, parameter completion and metadata callbacks, and fails to load if creation or initialization fails. The supplied scope does not reveal the internals of module discovery or signature verification, the call path from the pipeline to the manager, or the actual thread or process boundaries of each proxy.

## Requests follow different paths for RAW and non-RAW

The pipeline passes the frame number and request controls to the IPA, then prepares buffers according to whether the request is RAW.

```mermaid
flowchart TB
  v1["Request and frame number"]
  v2["IPA frame context"]
  v3["Non-RAW parameter <br/>calculation"]
  v4["Non-RAW statistics buffer <br/>queue"]
  v5["Ready non-RAW statistics"]
  v6["RAW image buffer queue"]
  v7["Ready RAW image"]
  v8["Sensor control history"]
  v9["IPA statistics processing"]
  v10["Metadata processing complete"]
  v1 -->|"Passes controls and <br/>allocates"| v2
  v1 -->|"Requests calculation with a <br/>buffer cookie for non-RAW"| v3
  v3 -->|"Queues after calculation if <br/>parameter queuing succeeds"| v4
  v4 -->|"Statistics buffer becomes <br/>ready"| v5
  v1 -->|"Directly queues image path <br/>buffers for RAW"| v6
  v6 -->|"Image buffer becomes ready"| v7
  v5 -->|"Looks up by sequence if not <br/>cancelled"| v8
  v7 -->|"Looks up by sequence if not <br/>cancelled"| v8
  v8 -->|"Passes retrieved values <br/>with the frame number"| v9
  v5 -->|"Passes the statistics <br/>cookie if not cancelled"| v9
  v7 -->|"Passes identifier 0 if not <br/>cancelled"| v9
  v5 -->|"Marks complete if cancelled"| v10
  v7 -->|"Marks complete if cancelled"| v10
```

The IPA allocates a frame context for the supplied number. For non-RAW, once parameter calculation finishes, the pipeline queues the parameter buffer first and queues the statistics and image buffers only if that succeeds. When a non-cancelled statistics buffer is ready, the pipeline looks up delayed control history using its sequence and passes it to processStats along with the corresponding frame number and statistics buffer cookie. For RAW, it directly queues existing image path buffers instead of calculating parameters. When a non-cancelled buffer is ready, it passes the history retrieved using the image sequence along with the frame number and identifier 0. In either case, if the relevant buffer is cancelled, the pipeline marks metadata processing complete without calling statistics processing.

## Why are both frame number and sequence needed?

The frame number links requests to results, while the device sequence is used to look up sensor control history.

```mermaid
flowchart TB
  v1["Frame number"]
  v2["Request and IPA context"]
  v3["Buffer sequence"]
  v4["Sensor control history"]
  v5["Non-RAW statistics cookie"]
  v6["Mapped statistics buffer"]
  v7["IPA statistics processing"]
  v1 -->|"Links requests and results"| v2
  v3 -->|"Looks up history for a <br/>non-cancelled buffer"| v4
  v5 -->|"Identifies the buffer for <br/>non-RAW"| v6
  v4 -->|"Passes the retrieved values"| v7
  v6 -->|"Provides statistics for <br/>non-RAW"| v7
  v1 -->|"Specifies the frame to <br/>process"| v7
```

The frame number passed to non-RAW statistics processing comes from the request information found for the buffer. This value does not change even if the current frame number is updated to a value greater than the device sequence. For non-RAW, the IPA accesses the statistics buffer mapped by the cookie. For RAW, it sets the statistics pointer to null, so it does not read a statistics buffer using identifier 0. Treating frame number and sequence as the same cannot explain both result association and control history lookup when the two differ.

## Sensor control and metadata paths

Sensor controls emitted by the IPA go to a delayed queue, and metadata is merged into the corresponding request.

```mermaid
flowchart TB
  v1["IPA algorithm processing"]
  v2["Sensor controls"]
  v3["Delayed control queue"]
  v4["Result metadata"]
  v5["Corresponding request"]
  v1 -->|"Emits first after processing"| v2
  v2 -->|"Pipeline queues the controls"| v3
  v1 -->|"Emits after sensor controls"| v4
  v4 -->|"Finds the request by frame <br/>number and merges"| v5
```

The IPA records values extracted from the supplied sensor controls in the corresponding frame context and runs the active algorithms. In a RAW configuration, algorithms that do not support RAW are disabled. The pipeline's sensor control callback neither uses the frame argument nor checks the queue insertion result, so the controls cannot be assumed to have been accepted. Treating both outputs as immediately applied makes it difficult to explain how metadata is linked to a request and how controls are written to the sensor according to their individual delays.

## Does a history lookup prove actual application?

Delayed control history returns values stored for a sequence; it does not read the sensor again.

```mermaid
flowchart TB
  v1["Sensor-specific control <br/>delays"]
  v2["Frame start"]
  v3["Control writes"]
  v4["Device sequence"]
  v5["Stored history"]
  v6["Actual sensor application"]
  v1 -->|"Determines write timing for <br/>each control"| v3
  v2 -->|"Triggers writes of updated <br/>values"| v3
  v4 -->|"Looks up using the maximum <br/>delay"| v5
  v5 -->|"Requires a separate match <br/>check"| v6
  v3 -->|"Affects application <br/>depending on write success <br/>and sensor delay"| v6
```

When the camera is created, delayed controls are created with sensor-specific delays, and writes are connected to frame start. Updated values are written at different times according to the difference between each control's delay and the maximum delay; prioritized VBLANK is written separately first. The lookup uses the sequence minus the maximum delay, or 0 if the result is negative. The documentation describes sufficient request queue depth as a condition for application and requires avoiding reads of values that are too old in the 16-slot history. The history can be considered representative of values actually applied only if event delivery and sensor delays match the model and writes succeed. A TODO also remains to account for internal sensor delay in the frame number when the IPA emits controls.

## Why write VBLANK before other controls?

Setting VBLANK and EXPOSURE in a single VIDIOC_S_EXT_CTRLS call could cause the new EXPOSURE to be rejected. When a change in exposure time altered the VBLANK limits, the driver could validate EXPOSURE against the old VBLANK. Listing VBLANK first in the same call did not resolve the problem.

To address this, the current rkisp1 implementation designates VBLANK for priority writing. If both values are updated in the same write operation, DelayedControls writes VBLANK first in a separate call, then writes the remaining controls together. This order allows the driver to update the permitted limits before receiving the new EXPOSURE.

```mermaid
flowchart TB
  v1["Both values updated"]
  v2["Previous batch write"]
  v3["Validation against old <br/>limits"]
  v4["Priority VBLANK write"]
  v5["Limits can update"]
  v6["Write remaining values"]
  v1 -->|"Uses the previous approach"| v2
  v2 -->|"May reject EXPOSURE"| v3
  v1 -->|"Writes when updated in the <br/>same operation"| v4
  v4 -->|"Allows the driver to update <br/>limits"| v5
  v4 -->|"Calls without checking <br/>success"| v6
```

If control delays differ, the two values may be written at different times. The current code calls the remaining writes without checking whether the priority write succeeded or the limits were updated, so it does not guarantee actual application. DelayedControls handles only controls specified at construction, so values intended for immediate application must also be specified with delay 0.

## Frame state to examine next

In the next chapter, see how the frame state and measurements passed to the IPA are used for automatic exposure processing.

To determine what was actually applied to the sensor, also check frame start event delivery, sensor-specific delays, device write results and sufficient request queue depth.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`96c0eb338e5e`](https://github.com/TTolsun/libcamera-sdd/commit/96c0eb338e5e9168147538736b688601c00b87f9)

Automated checks only. Human review pending.
