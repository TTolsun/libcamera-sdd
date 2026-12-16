# IPA Frame Processing and Delayed Sensor Controls

Review copy

## Control History and Metadata After Buffer Readiness

Even after an image buffer is ready, the sensor controls and result metadata for that frame can still be processed.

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

It is easy to assume that all processing is complete once a buffer is filled. However, rkisp1 uses the sequence of a non-cancelled RAW image buffer to look up control history, passes it to the IPA, and merges the metadata emitted by the IPA into the corresponding request. This shows why buffer readiness and request completion are distinct events.

## Parameter and Statistics Processing for RAW and Non-RAW

The pipeline passes the frame number and request controls to the IPA, then prepares buffers according to whether the frame is RAW.

```mermaid
flowchart TB
  v1["Request and frame number"]
  v2["IPA frame context"]
  v3["Non-RAW parameter <br/>computation"]
  v4["Non-RAW statistics buffer <br/>queue"]
  v5["Ready non-RAW statistics"]
  v6["RAW image buffer queue"]
  v7["Ready RAW image"]
  v8["Sensor control history"]
  v9["IPA statistics processing"]
  v10["Metadata processing complete"]
  v1 -->|"Passes controls and <br/>allocates context"| v2
  v1 -->|"Requests computation with <br/>buffer cookie for non-RAW"| v3
  v3 -->|"Queues after computation if <br/>parameter queueing succeeds"| v4
  v4 -->|"Makes statistics buffer <br/>ready"| v5
  v1 -->|"Queues image path buffers <br/>directly for RAW"| v6
  v6 -->|"Makes image buffer ready"| v7
  v5 -->|"Looks up by sequence if not <br/>cancelled"| v8
  v7 -->|"Looks up by sequence if not <br/>cancelled"| v8
  v8 -->|"Passes retrieved values <br/>with frame number"| v9
  v5 -->|"Passes statistics cookie if <br/>not cancelled"| v9
  v7 -->|"Passes identifier 0 if not <br/>cancelled"| v9
  v5 -->|"Marks complete if cancelled"| v10
  v7 -->|"Marks complete if cancelled"| v10
```

The IPA allocates a frame context for the supplied number. For non-RAW frames, once parameter computation finishes, the pipeline queues the parameter buffer first and queues the statistics and image buffers only if that succeeds. When a non-cancelled statistics buffer is ready, the pipeline uses its sequence to look up delayed control history and passes it to processStats with the corresponding frame number and statistics buffer cookie. For RAW frames, it queues the available image path buffers directly instead of computing parameters. When a non-cancelled buffer is ready, it passes the history retrieved using the image sequence along with the frame number and identifier 0. In either case, if the relevant buffer is cancelled, the pipeline marks metadata processing complete without calling statistics processing.

## Roles of Frame Numbers and Buffer Sequences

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
  v1 -->|"Links request and result"| v2
  v3 -->|"Looks up history for <br/>non-cancelled buffer"| v4
  v5 -->|"Identifies buffer for <br/>non-RAW"| v6
  v4 -->|"Passes retrieved values"| v7
  v6 -->|"Provides statistics for <br/>non-RAW"| v7
  v1 -->|"Selects frame to process"| v7
```

The frame number passed for non-RAW statistics processing is the number in the request information found from the buffer. This value does not change even if the current frame number is updated to a value greater than the device sequence. For non-RAW frames, the IPA accesses the statistics buffer mapped by the cookie. For RAW frames, it sets the statistics pointer to null and does not read a statistics buffer using identifier 0. Treating frame numbers and sequences as the same cannot explain both result association and control history lookup when the two differ.

## Sensor Control Queue and Request Metadata

Sensor controls emitted by the IPA go to the delayed control queue, and metadata is merged into the corresponding request.

```mermaid
flowchart TB
  v1["IPA algorithm processing"]
  v2["Sensor controls"]
  v3["Delayed control queue"]
  v4["Result metadata"]
  v5["Corresponding request"]
  v1 -->|"Emits first after processing"| v2
  v2 -->|"Pipeline enqueues controls"| v3
  v1 -->|"Emits after sensor controls"| v4
  v4 -->|"Finds request by frame <br/>number and merges metadata"| v5
```

The IPA records values extracted from the supplied sensor controls in the corresponding frame context and runs the active algorithms. In RAW configurations, algorithms that do not support RAW are disabled. The pipeline's sensor control callback neither uses the frame argument nor checks the queue insertion result, so the controls are not necessarily accepted. Treating both outputs as immediately applied results makes it difficult to explain how metadata is linked to a request and controls are written to the sensor according to their individual delays.

## Delayed Control History and Actual Sensor Application

Delayed control history returns values stored against a sequence; it does not reread the sensor.

```mermaid
flowchart TB
  v1["Per-sensor control delays"]
  v2["Frame start"]
  v3["Control writes"]
  v4["Device sequence"]
  v5["Stored history"]
  v6["Actual sensor application"]
  v1 -->|"Determines write timing per <br/>control"| v3
  v2 -->|"Triggers writes of updated <br/>values"| v3
  v4 -->|"Looks up using maximum delay"| v5
  v5 -->|"Requires separate <br/>verification of <br/>correspondence"| v6
  v3 -->|"Affects application <br/>depending on write success <br/>and sensor delay"| v6
```

When the camera is created, delayed controls are configured with sensor-specific delays and writes are connected to frame start. Updated values are written at different times according to the difference between each control's delay and the maximum delay, with priority VBLANK written separately first. Lookups use the sequence minus the maximum delay, or 0 if the result is negative. The documentation describes sufficient request queue depth as a condition for application and requires avoiding reads of values that are too old for the 16-slot history. The history can correspond to the values actually applied only if event delivery and sensor delays match the model and writes succeed. A TODO also remains to account for internal sensor delay in the frame number used when the IPA emits controls.

## Priority VBLANK Writes and Exposure Limits

Setting VBLANK and EXPOSURE in one VIDIOC_S_EXT_CTRLS call could cause the new EXPOSURE to be rejected. When an exposure time change altered the VBLANK limits, the driver could validate EXPOSURE against the previous VBLANK. Listing VBLANK first in the same call did not solve the problem.

To address this, current rkisp1 marks VBLANK for priority writing. If both values are updated in the same write operation, DelayedControls writes VBLANK first in a separate call, then writes the remaining controls together. This ordering allows the driver to update the permitted limits before receiving the new EXPOSURE.

```mermaid
flowchart TB
  v1["Both values updated"]
  v2["Previous batch write"]
  v3["Validation against old <br/>limits"]
  v4["Priority VBLANK write"]
  v5["Limits can be updated"]
  v6["Write remaining values"]
  v1 -->|"Uses previous approach"| v2
  v2 -->|"May reject EXPOSURE"| v3
  v1 -->|"Handles updates in same <br/>write operation"| v4
  v4 -->|"Allows driver to update <br/>limits"| v5
  v4 -->|"Calls without checking <br/>success"| v6
```

If control delays differ, the two values may also be written at different times. The current code calls the remaining write without checking whether the priority write succeeded or the limits were updated, so it does not guarantee actual application. DelayedControls handles only controls specified at creation, so even values intended for immediate application must be specified with delay 0.

## IPA Module Discovery and Proxy Selection

The manager finds a module by name and version range and selects a proxy based on signature validity.

```mermaid
flowchart TB
  v1["Name and version"]
  v2["Matching module"]
  v3["Threaded proxy"]
  v4["Isolated proxy"]
  v5["Creation failure"]
  v1 -->|"Finds matching module"| v2
  v1 -->|"Returns failure if no <br/>module exists"| v5
  v2 -->|"Creates if signature is <br/>valid"| v3
  v2 -->|"Creates if signature is <br/>invalid"| v4
  v3 -->|"Returns failure if proxy is <br/>invalid"| v5
  v4 -->|"Returns failure if proxy is <br/>invalid"| v5
```

The IPA provides a common interface and a C linkage creation entry point, and the rkisp1 module creates its IPA at that entry point. rkisp1 requests version 1, connects sensor control, parameter completion, and metadata callbacks, and fails to load if creation or initialization fails. The supplied material does not establish the internals of discovery or signature verification, the call chain from the pipeline to the manager, or the actual thread or process boundaries of each proxy.

## Mapping Lifetime of IPU3 Shared Buffers

The handler shares two types of buffers with the IPA for parameters and post-processing statistics for the same frame. The design document explains that they are passed through mapBuffers before start and mapped for CPU access, and that buffer IDs avoid repeated mapping and file handle transfers during streaming.

The IPU3 handler implementation also assigns IDs to both buffer types and passes them before starting the IPA. On the normal stop path, it stops the IPA, requests unmapBuffers, and releases the buffers. The IPA removes requested IDs from its mapping list if present and skips them otherwise.

```mermaid
flowchart TB
  v1["Buffer sharing"]
  v2["IPA start"]
  v3["Frame processing"]
  v4["IPA stop"]
  v5["Unmapping"]
  v6["Buffer release"]
  v1 -->|"Maps buffers before starting"| v2
  v2 -->|"Uses buffers by ID"| v3
  v3 -->|"Stops processing"| v4
  v4 -->|"Handler requests unmapping"| v5
  v5 -->|"Handler releases buffers"| v6
```

By design, when ImgU successfully processes a frame, the IPA receives and processes statistics through processStats and returns metadata through metadataReady. Algorithms must finish accessing buffers before unmapping. After unmapping, they cannot access them even through retained addresses.

## IPU3 Parameter Structures and use Flags

Suppose an IPU3 algorithm developer changes only part of a structure and enables its use flag to pass new ISP settings for a frame. Contrary to expectations, a reused parameter buffer may retain uninitialized values or values from a previous frame, violating the requirement that the entire structure with the enabled flag contain appropriate values.

The current computeParams initializes only the use field, not the entire buffer, and calls each algorithm's prepare. Because the kernel reads only structures whose use flag is enabled, an algorithm must set the flag for each structure it modifies and properly initialize the entire structure. Clearing the entire buffer can remove previous contents but may incur processing cost.

```mermaid
flowchart TB
  v1["Parameter buffer"]
  v2["use initialization"]
  v3["Algorithm prepare"]
  v4["Structure and flag"]
  v5["Completion signal"]
  v6["ImgU queue"]
  v1 -->|"Initializes use when ID is <br/>found"| v2
  v2 -->|"Passes buffer and frame <br/>state"| v3
  v3 -->|"Algorithm initializes <br/>structure and sets flag"| v4
  v4 -->|"Signals when prepare <br/>finishes"| v5
  v5 -->|"Handler queues with RAW <br/>frame"| v6
```

If it finds the buffer ID for the same frame, the IPA emits paramsComputed after prepare finishes without further validation. According to the design document, the handler queues this buffer to ImgU with the RAW frame. During testing, check the enabled flags and entire structures when it is safe to access them. If the ID is missing, the IPA logs an error and returns without a completion signal.

## IPU3 Frame Contexts and Statistics Matching

When statistics for a previously prepared frame return, reading only the latest state may yield a state different from the one applied to the frame that generated the statistics. The design document suggests extending per-frame history for algorithms that need it, while stating that a single IPAFrameContext without history was used when the document was written.

The presented IPU3 implementation creates a context queue of size 16 and looks up state by frame number in both computeParams and processStats. FCQueue assumes request numbers and sensor frame numbers match and increase monotonically, and the handler must keep the number of in-flight requests within the queue size. The value 16 is the queue capacity, not a guaranteed frame delay.

```mermaid
flowchart TB
  v1["Parameter preparation"]
  v2["Statistics processing"]
  v3["Frame context"]
  v4["Completion metadata"]
  v1 -->|"Looks up by frame number"| v3
  v2 -->|"Looks up by frame number"| v3
  v2 -->|"Returns results for <br/>completed frame"| v4
```

Trace and verify the preparation state, statistics, and completion metadata for the same frame. Under the public ExposureTime contract, when ExposureTimeMode is Auto, the requested ExposureTime value is ignored and metadata reports the exposure time used for that frame. If processing arrives before the request, FCQueue initializes the context and logs the event, but the late request's controls are not applied. This record contains no actual application timing or device test results, so the applied values and metadata for the frame must be verified separately.

## Frame State and Sensor Application Conditions

To assess actual sensor application, check frame start event delivery, sensor-specific delays, device write results, and sufficient request queue depth together.

In the next chapter, see how frame state and measurements passed to the IPA are used in automatic exposure processing.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`96c0eb338e5e`](https://github.com/TTolsun/libcamera-sdd/commit/96c0eb338e5e9168147538736b688601c00b87f9) · [`src/ipa/ipu3/ipu3.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipu3.cpp) · [`src/ipa/ipu3/ipu3-ipa-design-guide.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipu3-ipa-design-guide.rst) · [`src/libcamera/pipeline/ipu3/ipu3.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/pipeline/ipu3/ipu3.cpp) · [`src/ipa/ipu3/ipa_context.h`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipa_context.h) · [`src/ipa/libipa/fc_queue.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/libipa/fc_queue.cpp) · [`src/libcamera/control_ids_core.yaml`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/control_ids_core.yaml)

Automated checks only. Human review pending.
