# Tracing Route Lookup, Link Activation, and Format Propagation Calls

Review copy

English translation · human review pending. Review states below refer to the Korean source.

This chapter covers how to find data paths between the devices that make up a camera, enable the connections, and match the data formats. It explains the call order of this process, the state left after a failure, and the scope that the tests check.

<details open>
<summary>Terms in this document: media link, Format, Sensor, Formatter, and 13 more</summary>

- **media link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Formatter**: A device that adjusts the format of the pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **active route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **media bus code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **color space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **CSC**: Color space conversion. Here it relates to the flag that requests a color space setting on a source pad.
- **video node**: A V4L2 device node that a program opens to exchange video data.
- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **vimc**: A virtual media driver used for testing without a physical camera.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the Glossary.

</details>

## Devices involved and processing order

A sensor is a component that receives light and outputs video data. In the example configuration of this chapter, the sensor, the formatter, and the `crossbar` are connected in that order.

A formatter is a device in the middle of the path that adapts the format of the pixel data, and it may be absent depending on the product configuration. The `crossbar` is a switching device that connects several sensor inputs to the processing paths of the ISI. The ISI is the part of the i.MX8 family that receives video input and processes its size and format.

A pad is a connection point where data enters or leaves a device. The side where data enters is called a sink pad, and the side where it leaves is called a source pad. A link is a connection from a source pad of one device to a sink pad of the next device, and it is either enabled or disabled.

The formatter in the example has two source pads. A setting that connects a sink pad to a source pad inside a device is called a route. A route that is currently set to be used is an active route.

A format is the size and data representation of the video that devices exchange. The formats of two connected pads must match for video to stream through them.

The component that carries out this process is the pipeline handler (hereafter, handler). Each handler does different processing for its type of device. This chapter covers `imx8-isi`, `rkisp1`, and `simple`.

In `imx8-isi`, the operation proceeds in the following order.

1. At the stage where it finds the devices it will handle, it finds and records a path for each sensor.
2. The routes of `crossbar` are applied at the acquisition stage, where the right to use the camera is obtained.
3. The links are enabled at the configuration stage, where the camera is set up.
4. Next, the format is set starting at the sensor and passed on to the downstream devices. This is called format propagation.

## Path search and active routes

Path search means finding the connections that lead from the sensor to the target device. `MediaPipeline` is the object that stores the data path found this way.

### Normal operation

`match` is the function that finds the devices a handler will manage and tries to build cameras from them. In `imx8-isi`, this function calls `MediaPipeline::init` for each sensor. This call finds and records the path from the sensor to the `crossbar`.

In the acquire stage, a handler function called `acquireDevice` applies the routes to the device. The following configuration stage is handled by the `configure` function.

```
match: find and record a path for each Sensor
acquireDevice: apply the crossbar routes
configure: enable the links
configure: set the Sensor Format
configure: propagate the Format
```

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

### Search method

The search is breadth-first: it examines devices in order, starting with the nearest ones. It therefore finds the path with the fewest devices.

The starting sensor has no sink pad that was entered, so all of its source pads are examined. From the next device onward, the `routedSourcePads` function checks the active routes. It checks the routes of the sink pad through which the search entered.

The search does not look at the `ENABLED` flag, which indicates that a link is enabled, and it does not change the link state either. So disabled links also remain as candidates. Being a candidate does not mean that a link is enabled. This description applies to the `MediaPipeline::init` that `imx8-isi` uses.

Each end of a route is specified by a pad number together with a stream number. Here, the stream number is a number attached to a route inside the device. It must be read as distinct from a stream that means an output through which the camera delivers video.

If the links on the two source pad sides of the formatter are called A and B, the candidates are determined as follows.

| Route situation | Discovery candidates |
| --- | --- |
| Only the A side active | Link A only |
| Both sides inactive | Both A and B |
| Device open or route query fails | Both A and B |
| The device does not support the stream feature of routes | Both A and B |
| Route has an invalid source pad number | Collected results discarded; both A and B |

When routes are compared, only the sink pad number and the `ACTIVE` flag, which marks a route as active, are checked. The stream numbers attached to a route are not checked. The candidates narrowed down by routes are ordered as in the routing table. If two paths have the same number of devices, the one that first records which device came before each device remains.

### Routes of the `crossbar`

The search ends when it reaches the `crossbar`. Therefore, the routes of the `crossbar` itself are not used to select candidates.

After the search succeeds, `match` adds the active route entry for the `crossbar` to the `routing_` list. At this stage, the entries are only collected.

The call that applies this to the device is `crossbar_->setRouting`. `acquireDevice` makes this call when no camera is acquired in this handler, that is, when `useCount()` is 0. A code comment states that routing for all usable sensors is enabled at once.

### Exceptions and cautions

- If there is a route but it points to the wrong side, only that side is searched. Even if the target is not reached, the discarded candidates are not examined again.
- If no path is found, `MediaPipeline::init` returns a `-ENOLINK` error. `match` skips that sensor. That camera is not registered, so acquisition and configuration do not follow either.
- If applying the routes fails, `acquireDevice` returns `false`. Because acquisition fails, execution cannot proceed to `configure`.
- If a camera is already acquired, the routes are not applied again and `true` is returned.
- As inferred from the source, when the same device enters the search queue twice through different sink pads, a combination that does not follow an actual route may be recorded. This behavior has not been reproduced.
- When the `routedSourcePads` of `simple` encounters an invalid source pad, it only logs a warning and adds a null pointer to the list. This differs from the common implementation. The later effect could not be checked because the body of the search was not provided.

## Enabling links and the state after a failure

Link enabling is the task of turning on the links of the recorded path. The example configuration has a first link from the sensor to the formatter and a second link from the formatter to the `crossbar`.

### Normal operation

`PipelineHandlerISI::configure`, the configuration function of `imx8-isi`, calls `initLinks`. This function processes the links in turn, starting from the sensor side.

If the flag stored in the library is already on, that link is skipped. For a disabled link, `setEnabled` is called.

`MediaDevice::setupLink` asks the kernel, the central part of the operating system, to make the actual change. The saved flag is updated only if this request succeeds.

### On failure

If the kernel request fails, an error of the form `-errno` is returned and the flags of that link stay unchanged. If it fails on the second link, the state is as follows.

- The first link remains enabled.
- The later links are not attempted.
- Execution does not enter sensor format configuration.

This function does not disable other links that compete for the same device.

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

### State check

After a failure, do not decide from the saved flag alone. Query the device again. The procedure below is a proposal and has not been verified by running it on a real device.

1. Identify the failed link in the error log.
2. Query the current state with a tool such as `media-ctl -p`, which reads the connections between devices anew from the kernel.
3. Starting with the link on the sensor side, each link is checked for `ENABLED` in path order. Other links that should have been disabled are checked as well.

### Differences in other handlers

The `configure` of **`rkisp1`** calls `initLinks`, which this handler has separately as its own. The processing order is as follows.

1. `disableLinks` disables all links that can be changed.
2. The sensor path is turned on.
3. Only the paths that correspond to outputs included in the configuration are enabled.

Here, path means an output path of the ISP, the device that processes images. There are a main path and a self path. The self path is included only if the device has it.

Even if a later step fails, the previous link configuration is not restored. If a failure occurs while disabling links, only some of them are left disabled. If there is an unknown stream, that is, an unknown video output, a `-EINVAL` error is returned after the links have been changed.

**`simple`** calls `setupLinks` during initialization and in `configure`. For each device, this function first disables the enabled links that are not the incoming link on the path, and then enables the incoming link.

An `IMMUTABLE` link is a link whose enabled state cannot be changed, so it is not disabled. On devices that support routing, only the sink pads and source pads on the path are cleaned up. Links in a later segment may be temporarily disabled. We therefore infer that a failure in the meantime can leave the path broken.

`simple` changes links during initialization too. Therefore, the statement "the search does not change link state" must not be applied to the whole initialization of `simple`.

## <a id="d1-dev-format-propagation-and-color-space"></a>Format propagation and value comparison

Format propagation means setting the format output by the sensor on the downstream devices in order, starting from the first link. Success of a format setting function does not mean that the requested values were applied as they are. For example, even if the sensor can output the requested size, the formatter may adjust it to a different size.

### Normal operation

`imx8-isi` first sets the sensor format with `sensor->setFormat`. It then runs `MediaPipeline::configure`. This function propagates the format while checking that drivers have not adjusted the requested format.

The values compared during the check are the media bus code and the size. The media bus code is a value that indicates the data format exchanged between devices, and it does not mean source code. Where the text below refers to the "code" of a format, it means this value.

```
Set the Sensor Format
Repeat for each link in order:
  If not the first link, read the source pad Format
  Request that Format on the opposite sink pad
  Compare the returned media bus code and size right away
  If different, return -EINVAL (next link is not configured)
```

For the first link, the sensor configuration result is requested on the sink pad. For the links after it, the format of the source pad is read with `getFormat`. That value is then requested on the opposite sink pad with `setFormat`.

A call that passes only a pad number is forwarded as a call for stream 0. This 0 is the device-internal stream number explained in the previous section, and it does not refer to a video output of the camera. In this case, the default configuration target is `ActiveFormat`, which applies the setting to the actual state rather than only testing it.

### Comparison result

A color space is information that defines how colors are interpreted and the range of their values. Differences in code and size and differences in color space are handled differently, as follows.

- If the code or size differs, `-EINVAL` is returned. At that point the adjusted format is already applied to that sink pad, and settings of earlier segments also remain.
- If only the color space differs, processing continues without an error. If there is a next link, the color space value is newly overwritten when the next source pad is read.
- The color space returned from the last link is not overwritten and remains in the `format` variable. `imx8-isi` uses this value again as the requested value when configuring the first ISI sink pad.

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

### Color space request

`setFormat` applies the `colorSpace` value to the kernel request only when the value is present. The flag for color space conversion (CSC) is set only for source pads. Therefore, sink pad requests do not carry this flag.

If the value read is `V4L2_COLORSPACE_DEFAULT`, `colorSpace` is left empty. This material cannot establish the design reason for excluding the color space from the comparison.

### All ISI sink pad settings

After the common propagation is finished, `imx8-isi` sets the format on all ISI sink pads that belong to the camera. According to a code comment, the `crossbar` output links cannot be changed, so even the ISI processing paths (pipes) of unused outputs are included in the connections. All of them are set to avoid a link validation failure when video streaming starts.

Here, the same `format` variable is used for every pipe in turn. The adjusted results are not compared, so a value changed at one pipe becomes the requested value for the next pipe. No value comparison is visible either in the subsequent ISI source pad configuration or in the configuration on the image capture side.

### Differences in `simple`

`simple` propagates formats with its own function, `setupFormats`, and compares only the code and size. The configuration target follows the `whence` value received as an argument. `configure` calls this function with `ActiveFormat` after `setupLinks`.

The device that receives video at the end of the path is called a video node. If the sink side is a video node classified as `MEDIA_ENT_F_IO_V4L`, the format setting and comparison used for components inside a device are skipped.

## State that remains after a configuration failure

If a failure occurs in the format stage, you need to check not only the segment where the error occurred but also the settings already changed before it. In the example, if the size was adjusted on the second link and this caused a failure, the following state may remain.

- Enabled link
- Sensor configuration
- Format of the preceding segment
- Adjusted sink format

The code checked in this chapter is not the whole implementation but selected excerpts. No processing that reverts this is visible in the checked excerpts. Apart from the hardware, the state remembered by software must be checked separately for each caller.

### Upper-level caller

`Camera::configure` is the higher-level function that calls the handler's configuration function. If the handler returns a failure, this function exits immediately. As a result, the `activeStreams_` list, the `configuration_` value of each video output, and the camera state are not updated.

In contrast, the configuration that the caller passed to `Camera::configure` cannot be considered unchanged. The stream pointers in this configuration are cleared early in the `Camera::configure` call and then go through validation. Therefore, you must not assume that the pointer values after a failure are the original values.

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

### `imx8-isi`

`enabledStreams_` is the list of video outputs managed on the `imx8-isi` side. This list is cleared after all ISI sink configuration is finished. The per-output (stream) configuration is then repeated.

| Failure point | `enabledStreams_` |
| --- | --- |
| From link enabling through ISI sink setup | Previous list remains |
| During the per-stream setup loop | Empty, or only successful streams remain |

### `simple`

`simple` calls link setup and format setup in turn, and returns immediately when it receives a negative result. At the point where `setupFormats` fails, the links are already set up.

In this case, the update of `ScalerCropMaximum` is not reached. This value is a camera property that reports the largest rectangular area to which the image can be cropped. The internal value `scalerCrop_` is not updated either.

`setupFormats` configures the sensor first. So if a failure occurs during `ActiveFormat` propagation, the sensor configuration and the formats of earlier segments may remain. If the failure is in the code and size comparison, the adjusted sink format also remains. No recovery handling is visible in the code excerpts that were checked.

### `rkisp1`

`rkisp1` also uses the same common propagation. This handler updates the `isRaw_` value after setting up the links. This value indicates whether the requested output is Raw, meaning unprocessed sensor data.

`usesDewarper_`, which is updated together, indicates whether to use the device that corrects image distortion. The sensor is configured after that. Therefore, even if `pipe_.configure`, the common propagation, fails, the two values are not reverted.

### Points not verified

The behavior of calling `start`, which starts capture, after a failure was not checked. Whether the kernel keeps the format was also not checked.

## What the tests cover

Checks written in the test code must be distinguished from checks that were actually run. Inactive routes and color space differences are not covered by the tests below.

vimc in the table is a virtual driver used for testing without a real camera. SKIP is a result label indicating that the test's verification was skipped.

| Test | What the code is meant to check | Provided execution result |
| --- | --- | --- |
| `color-space` | Conversion between `ColorSpace` and strings | `OK` |
| `media_device_link_test` | Enabling and disabling vimc links, disabling all, refusal to disable an `IMMUTABLE` link | SKIP 77 |
| `test_formats` | Pad errors of the vimc Scaler and adjustment of unrealistic sizes | SKIP 77 |

SKIP 77 is not a pass. The execution record does not give the reason for the skip.

These tests do not call `init`, `initLinks`, or `configure` of `MediaPipeline`. Therefore, the following was confirmed by reading the code. It is not a result verified on real camera hardware.

- How the candidates change with routes
- State after a link enabling failure
- How a format that differs only in color space is handled

## Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | `imx8-isi` separates `initLinks`, which enables links, from `MediaPipeline::configure`, which propagates formats, so you can trace the failed stage separately. |
| Code to open first | Open `PipelineHandlerISI::configure` first and follow the call order of `initLinks`, `sensor->setFormat`, and `MediaPipeline::configure`. |
| Example change | If you receive a requirement to treat a color space difference as a failure as well, review both the condition in `MediaPipeline::configure`, which compares only the code and size, and the flow in which the color space of the last link is reused in the ISI sink pad request. |
| Scope of impact | Changing the comparison condition in the common propagation may also affect `rkisp1`, and because `simple` performs its comparison separately in `setupFormats`, you need to check separately whether it requires the same policy. |
| Regression tests | The proposed check uses an input for the second and last link with the same code and size but a different color space, and verifies that `-EINVAL` is returned, that there is no recovery handling for the enabled links and adjusted formats, and that the previous list in `enabledStreams_` is retained. Also verify that the operation continues to succeed when the color spaces match. |

[Start with the relevant section](#d1-dev-format-propagation-and-color-space)
