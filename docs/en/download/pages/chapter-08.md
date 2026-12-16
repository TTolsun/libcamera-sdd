# IPA Frame Processing and Delayed Sensor Controls

Review copy

## Control History and Metadata After Buffer Readiness

An image buffer being ready does not mean all processing required by the request is complete. For a non-cancelled RAW image, the sensor control history must still be looked up and linked to the result metadata. The diagram shows where the buffer sequence and frame number are used.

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

rkisp1 looks up control history using the sequence of a non-cancelled RAW image buffer and passes it to the IPA. The metadata emitted by the IPA is merged into the corresponding request, so buffer readiness and request completion must be distinguished.

## Parameter and Statistics Processing for RAW and Non-RAW

The pipeline handles parameter and statistics buffers differently for RAW and non-RAW frames.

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
  v1 -->|"Passes controls and <br/>allocates context"| v2
  v1 -->|"Requests calculation with <br/>buffer cookie for non-RAW"| v3
  v3 -->|"Queues after calculation if <br/>parameter queuing succeeds"| v4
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

When the pipeline passes the frame number and request controls, the IPA allocates a frame context for that number. For non-RAW, it requests parameter calculation with a buffer cookie and queues the statistics and image buffers only if the parameter buffer is queued successfully after calculation.

When a non-cancelled statistics buffer is ready, the pipeline looks up delayed control history by buffer sequence and passes it to processStats with the frame number and statistics buffer cookie. For RAW, it queues the available image path buffers directly without parameter calculation. When a non-cancelled image is ready, it passes the history looked up by its sequence along with the frame number and identifier 0.

On either path, if the relevant buffer is cancelled, the pipeline marks metadata processing complete without calling statistics processing.

## Roles of Frame Numbers and Buffer Sequences

Treating frame numbers and buffer sequences as the same value during statistics processing can link requests to the wrong history.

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
  v5 -->|"Identifies buffer for <br/>non-RAW"| v6
  v4 -->|"Passes retrieved values"| v7
  v6 -->|"Provides statistics for <br/>non-RAW"| v7
  v1 -->|"Specifies frame to process"| v7
```

The frame number passed for non-RAW statistics processing comes from the request information found for the buffer. Updating the current frame number to exceed the device sequence does not change the number passed, and control history is looked up by buffer sequence.

For non-RAW, the IPA accesses the statistics buffer mapped by the cookie. For RAW, the statistics pointer is null, so it does not read a statistics buffer using identifier 0.

## Sensor Control Queue and Request Metadata

Sensor controls and metadata emitted by the IPA take different paths. The diagram shows the order in which controls reach the queue and how metadata is linked to a request.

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

The IPA records values extracted from the received sensor controls in the corresponding frame context, then runs the active algorithms. In a RAW configuration, it disables algorithms that do not support RAW.

After processing, the IPA emits sensor controls first and metadata second. The pipeline finds the request by frame number and merges the metadata, but the sensor control callback neither uses the frame argument nor checks the queue insertion result, so the controls cannot be assumed to have been accepted.

## Priority VBLANK Writes and Exposure Limits

Setting VBLANK and EXPOSURE in one VIDIOC_S_EXT_CTRLS call could cause the new EXPOSURE to be rejected. The driver could check EXPOSURE against the old VBLANK even when a change in exposure time changed the VBLANK limit. Listing VBLANK first in the same call did not solve the problem.

rkisp1 currently designates VBLANK for priority writing. If both values are updated in the same write operation, DelayedControls writes VBLANK first in a separate call, then writes the remaining controls together.

```mermaid
flowchart TB
  v1["Both values updated"]
  v2["Previous batch write"]
  v3["Check against old VBLANK"]
  v4["Possible EXPOSURE rejection"]
  v5["Priority VBLANK write"]
  v6["Possible limit update"]
  v7["Write remaining values"]
  v1 -->|"Uses previous approach"| v2
  v2 -->|"Driver may check"| v3
  v3 -->|"Check may reject EXPOSURE"| v4
  v1 -->|"Writes first if both values <br/>update in the same operation"| v5
  v5 -->|"Driver may update limit"| v6
  v5 -->|"Calls without confirming <br/>priority write success or <br/>limit update"| v7
```

This order gives the driver a chance to update the allowed limit before receiving the new EXPOSURE. However, the code calls the remaining write without checking whether the priority write succeeded or the limit was updated, and differing control delays can cause the two values to be written at different times.

DelayedControls handles only controls specified at creation. Values to be applied immediately must also be specified with a delay of 0.

## Delayed Control History and Actual Sensor Application

Finding a value in delayed control history does not establish that the sensor applied it; that must be checked separately.

```mermaid
flowchart TB
  v1["Sensor-specific control <br/>delays"]
  v2["Frame start"]
  v3["Control write"]
  v4["Device sequence"]
  v5["Stored history"]
  v6["Actual sensor application"]
  v1 -->|"Determines write timing per <br/>control"| v3
  v2 -->|"Triggers writes of updated <br/>values"| v3
  v4 -->|"Looks up using maximum delay"| v5
  v5 -->|"Requires a separate match <br/>check"| v6
  v3 -->|"Affects application <br/>according to write success <br/>and sensor delay"| v6
```

When creating the camera, the pipeline creates delayed controls using sensor-specific delays and connects writes to frame start. It writes updated values separately according to the difference between each control's delay and the maximum delay, writing priority VBLANK first in a separate call.

History lookup uses the sequence minus the maximum delay, or 0 if the result is negative. Because the sensor is not read back, stored history can be considered to match applied values only if event delivery and sensor delays match the model and the writes succeed.

The documentation describes sufficient request queue depth as a condition for application and requires avoiding reads of overly old values from the 16-entry history. A TODO remains to account for internal sensor delay in the frame number used when the IPA emits controls.

## IPA Module Lookup and Proxy Selection

The IPA manager finds a module matching the name and version range, then selects a proxy based on signature validity.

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

A valid signature produces a Threaded proxy; an invalid signature produces an Isolated proxy. Creation fails if no module matches or the created proxy is invalid.

The IPA provides a common interface and a C-linkage creation entry point, through which the rkisp1 module creates its IPA. rkisp1 requests version 1 and connects callbacks for sensor controls, parameter completion, and metadata. Loading fails if creation or initialization fails.

The supplied material does not establish the internals of module lookup or signature verification, the call path from the pipeline to the manager, or the actual thread or process boundaries of each proxy.

## IPU3 Shared Buffer Mapping Lifetime

The IPU3 handler shares two types of buffers with the IPA: parameters and post-processing statistics for the same frame. The design document explains that mapBuffers passes and maps buffers for CPU access before start, and that buffer IDs avoid repeated mapping and file handle transfers during streaming.

In the implementation, the handler also assigns IDs to both buffer types and passes them before starting the IPA. On a normal stop, it stops the IPA, then releases the mappings and buffers in order.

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

When the handler requests unmapBuffers, the IPA removes each requested ID from the mapping list if present and skips it otherwise. The handler then releases the buffers, so algorithms must finish accessing them before unmapping and cannot use retained addresses afterward.

By design, when ImgU successfully processes a frame, the IPA receives and processes statistics through processStats and returns metadata through metadataReady.

## IPU3 Parameter Structures and use Flags

In a reused parameter buffer, changing only part of a structure and enabling its use flag can leave uninitialized values or values from a previous frame. The entire enabled structure must contain appropriate values.

Currently, computeParams initializes only the use field, not the entire buffer, before calling each algorithm's prepare. The kernel reads only structures whose use flags are enabled, so each algorithm must properly initialize the entire structure it modifies and set the corresponding flag.

Clearing the entire buffer could remove previous contents, but may incur processing cost.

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
  v4 -->|"Signals when prepare <br/>completes"| v5
  v5 -->|"Handler queues with RAW <br/>frame"| v6
```

If the IPA finds the buffer ID for the same frame, it emits paramsComputed after prepare completes without separate validation. According to the design document, the handler queues this buffer to ImgU with the RAW frame. During testing, check the enabled flags and entire structures when it is safe to access them.

If the ID is missing, the IPA logs an error and returns without a completion signal.

## IPU3 Frame Contexts and Statistics Alignment

When statistics return, reading only the latest state may yield a state different from the one applied to the frame that produced them. The design document suggests extending per-frame history for algorithms that need it and says that, at the time of writing, a single IPAFrameContext without history was used.

The presented IPU3 implementation creates a context queue of size 16 and looks up state by frame number in both computeParams and processStats.

FCQueue assumes request numbers and sensor frame numbers match and increase monotonically. The handler must keep the number of in-flight requests within the queue size; 16 is the queue capacity, not a guaranteed frame delay.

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

Track and check preparation state, statistics, and completion metadata together for the same frame. Under the public ExposureTime contract, a requested ExposureTime is ignored when ExposureTimeMode is Auto, and metadata reports the exposure time used for that frame.

If processing arrives before the request, FCQueue initializes the context and logs the event, but controls from the late request are not applied. This record does not include actual application timing or device test results, so the applied values and metadata for that frame must be checked separately.

## Frame State and Sensor Application Conditions

To determine whether controls were actually applied by the sensor, check frame-start event delivery, sensor-specific delays, device write results, and sufficient request queue depth together.

In the following discussion of frame alignment for automatic exposure measurement and the switch to manual mode, examine how the frame state passed to the IPA and the measurements are used.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`96c0eb338e5e`](https://github.com/TTolsun/libcamera-sdd/commit/96c0eb338e5e9168147538736b688601c00b87f9) · [`src/ipa/ipu3/ipu3.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipu3.cpp) · [`src/ipa/ipu3/ipu3-ipa-design-guide.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipu3-ipa-design-guide.rst) · [`src/libcamera/pipeline/ipu3/ipu3.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/pipeline/ipu3/ipu3.cpp) · [`src/ipa/ipu3/ipa_context.h`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/ipu3/ipa_context.h) · [`src/ipa/libipa/fc_queue.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/libipa/fc_queue.cpp) · [`src/libcamera/control_ids_core.yaml`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/control_ids_core.yaml)

Automated checks only. Human review pending.
