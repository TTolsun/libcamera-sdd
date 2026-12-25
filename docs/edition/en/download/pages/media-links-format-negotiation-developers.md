# Tracing Route Lookup, Link Activation, and Format Propagation Calls

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Suppose you are assigned a problem in which all links are enabled but camera configuration fails at the format stage. In this case, you need to check not only the segment where the error occurred but also the settings already changed before it.

<details open>
<summary>Terms in this document: ISI, media graph, CSC, subdev, and 2 more</summary>

- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **media graph**: A graph showing how the devices, pads and links that make up a camera are connected.
- **CSC**: Color space conversion. Here it relates to the flag that requests a color space setting on a source pad.
- **subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- **vimc**: A virtual media driver used for testing without a physical camera.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the Glossary.

</details>

## Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | `imx8-isi` separates `initLinks`, which enables links, from `MediaPipeline::configure`, which propagates formats, so you can trace the failed stage separately. |
| Code to open first | Open `PipelineHandlerISI::configure` first and follow the call order of `initLinks`, `sensor->setFormat`, and `MediaPipeline::configure`. |
| Example change | If you receive a requirement to treat a color space difference as a failure as well, review both the condition in `MediaPipeline::configure`, which compares only the code and size, and the flow in which the color space of the last link is reused in the ISI sink pad request. |
| Scope of impact | Changing the comparison condition in the common propagation may also affect `rkisp1`, and because `simple` performs its comparison separately in `setupFormats`, you need to check separately whether it requires the same policy. |
| Regression tests | The proposed check uses an input for the second and last link with the same code and size but a different color space, and verifies that `-EINVAL` is returned, that there is no recovery handling for the enabled links and adjusted formats, and that the previous list in `enabledStreams_` is retained. Also verify that the operation continues to succeed when the color spaces match. |

[Start with the relevant section](#d1-dev-format-propagation-and-color-space)

## How active routes affect candidates and call order

As an illustrative configuration, place a sensor, a formatter and `crossbar` in sequence, and assume the formatter has two source pads. Path selection, route application and format negotiation run at different times. In `imx8-isi`, `match` calls `MediaPipeline::init` for each sensor to record a path. On camera acquisition, `acquireDevice` applies the `crossbar` route, and after that `configure` enables links and then propagates formats.

`imx8-isi` uses `MediaPipeline::init`, which does not look at a link's `ENABLED` flag and does not change link state. So a disabled link is not removed from the candidates, and being a candidate does not mean a link is enabled.

Discovery is breadth-first, so it finds the path with the fewest devices. The starting sensor has no incoming sink pad, so all its source pads are examined. From the next device on, `routedSourcePads` checks the active routes of the incoming sink pad.

| Route situation | Discovery candidates |
| --- | --- |
| Only the A side active | Link A only |
| Both sides inactive | Both A and B |
| Device open or route query fails | Both A and B |
| Streams not supported | Both A and B |
| Route has an invalid source pad number | Collected results discarded; both A and B |

If a route exists but points to the wrong side, only that side is explored. If the target is then not reached, `-ENOLINK` is returned and the discarded candidates are not examined again. `match` skips that sensor. Comparison uses only the sink pad number and the `ACTIVE` flag, not stream numbers. When two paths have the same number of devices, the parent recorded first remains. The order of candidates narrowed by routes follows the order of the routing table.

Discovery ends on reaching `crossbar`, so the routes of `crossbar` itself are not used for candidate selection. After discovery succeeds, `match` adds active route entries for `crossbar` to `routing_`.

In `match` this table is only collected. It is applied to the device in `acquireDevice`, which calls `crossbar_->setRouting` when this handler currently has no acquired cameras (when `useCount()` is 0). If application fails, `acquireDevice` returns `false` and acquisition fails, so it cannot proceed to `configure`. If a camera is already acquired, the routes are not applied again and `true` is returned.

If routes at the discovery stage are absent or wrong, the candidates differ. If discovery fails, the camera for that sensor is not registered, so no acquisition or `configure` follows for that camera.

Two more points need care. First, inferring from the source, if the same device enters the queue twice through different sink pads, a parent combination that is not connected by an actual route may be recorded. This was not reproduced. Second, in `simple`, `routedSourcePads` on meeting an invalid source pad only logs a warning and adds a null pointer to the list. Its behavior differs from the common implementation, and the later effect could not be confirmed because the body of the discovery was not provided.

### imx8-isi discovery, acquisition and configuration order

Call order through the first acquisition in the illustrative configuration, not a measured execution record.

> imx8-isi discovery, acquisition and configuration order  
> UML / Activity  
> PipelineHandlerISI · Discover and record  
> path in match  
> Sensor processed  
> \[Camera acquisition request\]  
> PipelineHandlerISI · Apply crossbar route  
> in acquireDevice  
> No acquired cameras  
> \[Acquisition succeeds\]  
> MediaPipeline · Enable links with initLinks  
> configure called after successful acquisition  
> \[Success\]  
> CameraSensor · Set sensor format  
> Link enabling succeeds  
> \[Success\]  
> MediaPipeline · Propagate format from first  
> link  
> Sensor setup succeeds  
> Call order through the first acquisition in the illustrative configuration,  
> not a measured execution record.  
> v1 · PipelineHandlerISI · Discover and record path in match  
> v1 → v2 · Camera acquisition request  
> v2 · PipelineHandlerISI · Apply crossbar route in acquireDevice  
> v2 → v3 · Acquisition succeeds  
> v3 · MediaPipeline · Enable links with initLinks  
> v3 → v4 · Success  
> v4 · CameraSensor · Set sensor format  
> v4 → v5 · Success  
> v5 · MediaPipeline · Propagate format from first link

## Callers that enable links and the state after the first failure

The path in the illustrative configuration has a first link from the sensor to the formatter and a second link from the formatter to `crossbar`. When `PipelineHandlerISI::configure` calls `initLinks`, links are processed in order starting from the sensor side.

Links already recorded as enabled are skipped. For a disabled link, `setEnabled` is called, and the cached flag is updated only if the kernel request in `MediaDevice::setupLink` succeeds. If the request fails, `-errno` is returned and that link's flag is unchanged. If the second link fails, the first stays enabled, later links are not attempted, and sensor format setup is not entered. This function does not disable competing links.

Other handlers use a different order.

- **`rkisp1`:** `configure` calls the handler's `initLinks`. This function disables all modifiable links with `disableLinks`, enables the sensor path, then activates only the path (main path or self path) corresponding to the streams in the configuration. The self path is considered only when the device has one. A later failure does not restore the previous link configuration. A failure partway through disabling leaves only some links disabled. For an unknown stream, `-EINVAL` is returned after links have been changed.
- **`simple`:** calls, during initialization and in `configure`, the function `setupLinks`. For each device, it disables enabled links other than the incoming one and enables the incoming link. `IMMUTABLE` links are not disabled, and on devices that support routing only the sink and source pads of the path are cleaned up. Because links of the next segment can be temporarily disabled, we infer that a failure in between can leave the path broken.

The statement in the path discovery section that 'discovery does not change link state' applies to `MediaPipeline::init`. `simple` calls `setupLinks` during initialization, so do not apply that statement to the whole of `simple` initialization.

When checking actual link state after a failure, do not rely on cached flags alone; query the device again. The order below is a proposed inspection procedure and was not run on a real device.

1. Identify the failed link in the error log.
2. Query the current state with a tool that reads the kernel's media graph afresh, such as `media-ctl -p`.
3. Check `ENABLED` in path order starting from the sensor-side link, and also check other links that should be disabled.

### When the second link fails

A failure case in the illustrative configuration. No automatic recovery step is visible.

> When the second link fails  
> UML / Activity  
> MediaPipeline · First link enabled  
> successfully  
> First link was disabled  
> \[Next link\]  
> MediaPipeline · Second link enabling fails  
> Kernel request returns error  
> \[Stop immediately\]  
> PipelineHandlerISI · Return error, first  
> link left enabled  
> initLinks fails  
> A failure case in the illustrative configuration. No automatic recovery  
> step is visible.  
> v1 · MediaPipeline · First link enabled successfully  
> v1 → v2 · Next link  
> v2 · MediaPipeline · Second link enabling fails  
> v2 → v3 · Stop immediately  
> v3 · PipelineHandlerISI · Return error, first link left enabled

## <a id="d1-dev-format-propagation-and-color-space"></a>Propagating and comparing formats from the first link

In the illustrative configuration, even if the sensor can produce the requested size, the formatter can adjust it to another size. A format-setting function succeeding and the requested format being applied are different things.

`imx8-isi` first calls `sensor->setFormat` and then runs `MediaPipeline::configure`. At the first link, the sensor setup result is requested as is on the sink pad. At later links, the source pad format is read with `getFormat` and requested on the opposite sink pad with `setFormat`. Calls that pass only a pad number are delegated to stream 0, and the default is `ActiveFormat`.

The returned value is compared with the request as follows.

- If the code or size differs, `-EINVAL` is returned. At that point the adjusted format is already applied to that sink pad, and settings of earlier segments also remain.
- If only the color space differs, it proceeds without error. If there is a next link, the color space value is overwritten when the next source pad is read. The color space returned at the last link is not overwritten and remains in `format`, and `imx8-isi` reuses this value as the request for the first ISI sink pad setup.

`setFormat` puts `colorSpace` into the kernel request only when it has a value, and sets the CSC flag only for source pads. Sink pad requests therefore do not carry this flag. If the value read is `V4L2_COLORSPACE_DEFAULT`, `colorSpace` is left empty. The design reason for excluding color space from the comparison cannot be confirmed from the provided material.

`simple` has `setupFormats`, which also compares only code and size. However, it uses the `whence` passed as an argument, and skips subdev format setup and comparison when the sink is a video node with `MEDIA_ENT_F_IO_V4L`. `configure` calls this function, after `setupLinks`, with `ActiveFormat`.

After common propagation, `imx8-isi` sets the same `format` variable in turn on all ISI sink pads belonging to the camera. Adjustment results are not compared in this segment, so a value changed by an earlier pipe becomes the request for the next pipe. No value comparison is visible in the subsequent ISI source pad and capture setup either.

### Two outcomes of format comparison

The first link uses the sensor setup result as the request. If there is no next link, the returned color space remains in format and is used in imx8-isi's ISI sink pad setup request.

> Two outcomes of format comparison  
> MediaPipeline · Set format on sink pad  
> setFormat call succeeds  
> Match  
> Mismatch  
> MediaPipeline · Allow color  
> space difference and continue  
> Code and size both match  
> MediaPipeline · Leave  
> adjusted format, return  
> EINVAL  
> Code or size differs  
> The first link uses the sensor setup result as the request. If there is no  
> next link, the returned color space remains in format and is used in  
> imx8-isi's ISI sink pad setup request.  
> v1 · MediaPipeline · Set format on sink pad  
> v1 → v2 · Match  
> v1 → v3 · Mismatch  
> v2 · MediaPipeline · Allow color space difference and continue  
> v3 · MediaPipeline · Leave adjusted format, return EINVAL

## State after failure, traced in two callers

If the second link in the illustrative configuration fails because the size was adjusted, the enabled links, the sensor configuration, formats of earlier segments and the adjusted sink format can remain. No handling that reverts them is visible in the provided code. Check the remaining software state separately for each caller.

**The `imx8-isi` caller** clears `enabledStreams_` after all ISI sink setup has finished.

| Failure point | `enabledStreams_` |
| --- | --- |
| From link enabling through ISI sink setup | Previous list remains |
| During the per-stream setup loop | Empty, or only successful streams remain |

**The `simple` caller** calls `setupLinks` then `setupFormats` and returns on a negative result. If `setupFormats` fails, links have already been set up, and the later updates of `ScalerCropMaximum` and `scalerCrop_` are not reached.

`setupFormats` configures the sensor first, so a failure during `ActiveFormat` propagation can leave the sensor configuration and formats of earlier segments. If the code and size comparison failed, the adjusted sink format also remains. No recovery handling is visible in the provided code.

`rkisp1`, which uses the same common propagation, also needs care. After link setup it updates `isRaw_` and `usesDewarper_` and configures the sensor, so these values are not reverted even if `pipe_.configure` fails.

The upper-level `Camera::configure` ends immediately when the handler returns failure. `activeStreams_`, each stream's `configuration_` and the camera state are not updated. In contrast, the stream pointers in the configuration passed by the caller were cleared early in the call and then went through validation, so do not assume they hold their original values. The behavior of calling `start` after a failure, and whether the kernel retains the formats, were not confirmed.

### Order in which failure reaches upper callers

Not updating state is different from restoring the hardware.

> Order in which failure reaches upper callers  
> UML / Activity  
> MediaPipeline · Return format mismatch error  
> Code or size differs  
> \[Propagate error\]  
> PipelineHandlerISI · Return with previous  
> stream list kept  
> Common propagation fails  
> \[Propagate error\]  
> Camera · Return without updating camera  
> state  
> Handler returns error  
> Not updating state is different from restoring the hardware.  
> v1 · MediaPipeline · Return format mismatch error  
> v1 → v2 · Propagate error  
> v2 · PipelineHandlerISI · Return with previous stream list kept  
> v2 → v3 · Propagate error  
> v3 · Camera · Return without updating camera state

## What the tests cover

Distinguish the checks written in test code from the checks actually executed. The inactive routes and color space differences of the illustrative configuration are not targets of the tests below.

| Test | What the code is meant to check | Provided execution result |
| --- | --- | --- |
| `color-space` | Conversion between `ColorSpace` and strings | `OK` |
| `media_device_link_test` | Enabling and disabling vimc links, disabling all, refusal to disable an `IMMUTABLE` link | SKIP 77 |
| `test_formats` | Pad errors of the vimc Scaler and adjustment of unrealistic sizes | SKIP 77 |

SKIP 77 is not a pass. The execution record does not give the reason for skipping. The provided tests do not call the `MediaPipeline` methods `init`, `initLinks` and `configure`. So changes in candidates due to routes, the state after a link enable failure, and the result of handling formats that differ only in color space were confirmed by reading code. They are not results verified on real camera hardware.
