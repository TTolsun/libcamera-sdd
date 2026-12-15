# Why look up sensor control history after the image buffer is ready?

Review copy

## Work remaining after the buffer is ready

Even after an image buffer is ready, the sensor control values and result metadata for that frame can still be processed.

```mermaid
flowchart TB
  v1["Non-cancelled RAW image"]
  v2["Sensor control history"]
  v3["IPA processing"]
  v4["Request metadata"]
  v1 -->|"Looks up by sequence"| v2
  v2 -->|"Passes retrieved values"| v3
  v3 -->|"Links by frame number"| v4
```

It is easy to assume that all processing is complete once a buffer is filled. But rkisp1 uses the sequence of a non-cancelled RAW image buffer to look up control history and pass it to the IPA, then merges the metadata emitted by the IPA into the corresponding request. This shows why buffer readiness and request completion are distinct events.

## How is the IPA prepared?

The manager finds a module by name and version range, then selects a proxy based on signature validity.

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

The IPA provides a common interface and a C linkage creation entry point, which the rkisp1 module uses to create its IPA. rkisp1 requests version 1 and connects callbacks for sensor controls, parameter completion, and metadata. Loading fails if creation or initialization fails. The provided scope does not reveal how searching and signature verification work internally, the call chain from the pipeline to the manager, or the actual thread or process boundaries of each proxy.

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
  v10["Metadata processing marked <br/>complete"]
  v1 -->|"Passes controls and <br/>allocates context"| v2
  v1 -->|"Requests calculation with a <br/>buffer cookie for non-RAW"| v3
  v3 -->|"Queues after calculation if <br/>parameter queueing succeeds"| v4
  v4 -->|"Statistics buffer becomes <br/>ready"| v5
  v1 -->|"Queues image path buffers <br/>directly for RAW"| v6
  v6 -->|"Image buffer becomes ready"| v7
  v5 -->|"Looks up by sequence if not <br/>cancelled"| v8
  v7 -->|"Looks up by sequence if not <br/>cancelled"| v8
  v8 -->|"Passes retrieved values <br/>with frame number"| v9
  v5 -->|"Passes statistics cookie if <br/>not cancelled"| v9
  v7 -->|"Passes identifier 0 if not <br/>cancelled"| v9
  v5 -->|"Marks complete if cancelled"| v10
  v7 -->|"Marks complete if cancelled"| v10
```

The IPA allocates a frame context for the supplied number. For non-RAW, once parameter calculation finishes, the pipeline queues the parameter buffer first and queues the statistics and image buffers only if that succeeds. When a non-cancelled statistics buffer is ready, the pipeline uses its sequence to look up delayed control history and passes it to processStats along with the corresponding frame number and statistics buffer cookie. For RAW, it queues existing image path buffers directly instead of calculating parameters. When a non-cancelled buffer is ready, it passes the history retrieved using the image sequence along with the frame number and identifier 0. In either case, if the buffer is cancelled, it marks metadata processing complete without calling statistics processing.

## Why are both a frame number and a sequence needed?

The frame number links requests and results, while the device sequence is used to look up sensor control history.

```mermaid
flowchart TB
  v1["Frame number"]
  v2["Request and IPA context"]
  v3["Buffer sequence"]
  v4["Sensor control history"]
  v5["Non-RAW statistics cookie"]
  v6["Mapped statistics buffer"]
  v7["IPA statistics processing"]
  v1 -->|"Links request and result"| v2
  v3 -->|"Looks up history for a <br/>non-cancelled buffer"| v4
  v5 -->|"Identifies the buffer for <br/>non-RAW"| v6
  v4 -->|"Passes retrieved values"| v7
  v6 -->|"Provides statistics for <br/>non-RAW"| v7
  v1 -->|"Specifies the frame to <br/>process"| v7
```

The frame number passed to non-RAW statistics processing comes from the request information found through the buffer. This passed value does not change even when the current frame number is updated to exceed the device sequence. For non-RAW, the IPA accesses the statistics buffer mapped by the cookie. For RAW, it leaves the statistics pointer null, so it does not read a statistics buffer using identifier 0. Treating the frame number and sequence as one value cannot explain both result association and control history lookup when they differ.

## Sensor control and metadata paths

Sensor controls emitted by the IPA go to the delayed control queue, while metadata is merged into the corresponding request.

```mermaid
flowchart TB
  v1["IPA algorithm processing"]
  v2["Sensor control values"]
  v3["Delayed control queue"]
  v4["Result metadata"]
  v5["Corresponding request"]
  v1 -->|"Emits first after processing"| v2
  v2 -->|"Pipeline enqueues"| v3
  v1 -->|"Emits after sensor controls"| v4
  v4 -->|"Finds by frame number and <br/>merges"| v5
```

The IPA records values extracted from the supplied sensor controls in the corresponding frame context and runs the active algorithms. In a RAW configuration, algorithms that do not support RAW are disabled. The pipeline's sensor control callback neither uses the frame argument nor checks the queue insertion result, so the controls cannot be assumed to have been accepted. Treating both outputs as immediately applied would make it difficult to explain how metadata is linked to a request and how controls are written to the sensor according to their individual delays.

## Does a history lookup prove actual sensor application?

Delayed control history returns values stored for a sequence; it does not read the sensor again.

```mermaid
flowchart TB
  v1["Per-sensor control delays"]
  v2["Frame start"]
  v3["Control value writes"]
  v4["Device sequence"]
  v5["Stored history"]
  v6["Actual sensor application"]
  v1 -->|"Determines write timing for <br/>each control"| v3
  v2 -->|"Triggers writes of updated <br/>values"| v3
  v4 -->|"Looks up history accounting <br/>for maximum delay"| v5
  v5 -->|"Requires separate <br/>verification of a match"| v6
  v3 -->|"Affects application <br/>depending on write success <br/>and sensor delay"| v6
```

When the camera is created, delayed controls are configured with per-sensor delays, and writes are connected to frame start. Updated values are written in groups according to the difference between each control's delay and the maximum delay. A prioritized VBLANK is written separately first. Lookup uses the position obtained by subtracting the maximum delay from the sequence, or 0 if the result is negative. The documentation specifies sufficient request queue depth as a condition for application and requires avoiding reads of values that are too old in the 16-slot history. The history can be considered representative of actual applied values only if event delivery and sensor delays match the model and writes succeed. A TODO also remains to account for internal sensor delay in the frame number used when the IPA emits controls.

## Frame state to examine next

In the next chapter, see how the frame state and measurements passed to the IPA are used for automatic exposure processing.

To assess actual sensor application, check frame start event delivery, per-sensor delays, device write results, and sufficient request queue depth together.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
