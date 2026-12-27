# Media Links and Format Propagation

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When camera configuration fails and you are about to retry, some of the device connections may already be enabled. Do not assume that, because a function returned an error, the Media Links and Formats applied before it were also reverted automatically.

<details open>
<summary>Terms in this document: API, Format, EINVAL, Sensor, and 18 more</summary>

- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **Formatter**: A device that adjusts the format of the pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- **Pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Active Route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **Crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Color Space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **Media Bus Code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **CSC**: Color space conversion. Here it relates to the flag that requests a color space setting on a source pad.
- **Video Node**: A V4L2 device node that a program opens to exchange video data.
- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **vimc**: A virtual media driver used for testing without a physical camera.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

A Media Link is a connection between an output point of a device and an input point of the next device. In imx8-isi, MediaPipeline::init() finds and records the path from the Sensor to the processing device. This search does not enable any Link. After initLinks() activates the Links in the configuration stage, CameraSensor sets the Sensor Format and MediaPipeline::configure() propagates it to the downstream devices. If activation of the second Link fails, the first Link may remain enabled, and if a size adjustment is detected during Format propagation, the Formats already applied may remain. Because recording the path and applying it to the devices are separate, decide which state to query again according to which call failed.

[Public API and Device Responsibilities · Pipeline Handler](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-architecture) · [Continuation or -EINVAL return after format comparison](#d1-fig-dev-format-propagation-and-color-space)

[New boards and Handlers](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html)

## Connection elements and processing order from sensor to ISI

A sensor is a component that receives light and outputs video data. In the example configuration of this chapter, the sensor, the formatter, and the `crossbar` are connected in that order.

A formatter is a device in the middle of the path that adapts the format of the pixel data, and it may be absent depending on the product configuration. The `crossbar` is a switching device that connects several sensor inputs to the processing paths of the ISI. The ISI is the part of the i.MX8 family that receives video input and processes its size and format.

A pad is a connection point where data enters or leaves a device. The side where data enters is called a sink pad, and the side where it leaves is called a source pad. A link is a connection from a source pad of one device to a sink pad of the next device, and it is either enabled or disabled.

The formatter in the example has two source pads. A setting that connects a sink pad to a source pad inside a device is called a route. A route that is currently set to be used is an active route.

A Format is the size and data representation of the video that devices exchange. The Formats of two connected pads must match for video to flow. One output through which a camera delivers video is called a stream.

The pipeline handler (below, handler) runs this process. A handler is the component responsible for processing that differs for each kind of device. This chapter covers `imx8-isi`, `rkisp1`, and `simple`.

In `imx8-isi`, the operation proceeds in the following order.

1. At the stage where it finds the devices it will handle, it finds and records a path for each sensor.
2. The routes of `crossbar` are applied at the acquisition stage, where the right to use the camera is obtained.
3. The links are enabled at the configuration stage, where the camera is set up.
4. Next, the format is set starting at the sensor and passed on to the downstream devices. This is called format propagation.

### Image Data Path

> Image Data Path  
> Output image data  
> The sensor receives light and outputs image data.  
> 1  
> Sensor  
> Adjust format in the formatter  
> When present the formatter adjusts the pixel data  
> format along the path.  
> 2  
> Middle  
> Connect paths in the crossbar  
> The crossbar connects the sensor input to an ISI  
> processing path.  
> 3  
> Switch  
> Process size and format in ISI  
> ISI receives the image input and processes its size  
> and format.  
> 4  
> Process  
> The formatter may be absent depending on the product configuration. The  
> rows show the order of connected devices.  
> v1 · Sensor · Output image data · The sensor receives light and outputs image data.  
> v2 v1 → v2 · Middle · Adjust format in the formatter · When present the formatter adjusts the pixel data format along the path. · v1\>v2  
> v3 v2 → v3 · Switch · Connect paths in the crossbar · The crossbar connects the sensor input to an ISI processing path. · v2\>v3  
> v4 v3 → v4 · Process · Process size and format in ISI · ISI receives the image input and processes its size and format. · v3\>v4

## Sensor path search and active routes

Path search is the task of finding the connections from the Sensor to the target device. The data path found this way is stored in a `MediaPipeline` object.

### Calls from path recording to format propagation

The match operation in imx8-isi calls MediaPipeline::init for each sensor to record the path to the crossbar. During acquisition, acquireDevice applies the routing when the use count is zero and does not reapply it when the device is already in use. PipelineHandlerISI::configure then enables the links through initLinks, sets the sensor format through CameraSensor, and propagates it to the downstream devices.

```
match: find and record a path for each Sensor
acquireDevice: apply the crossbar routes
configure: enable the links
configure: set the Sensor Format
configure: propagate the Format
```

### imx8-isi discovery, acquisition, and configuration order

This is the call order in the configuration example, going through the first acquisition.

> imx8-isi discovery, acquisition, and configuration order  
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
> Call order through the first acquisition in the illustrative configuration.  
> v1 · PipelineHandlerISI · Discover and record path in match  
> v1 → v2 · Camera acquisition request  
> v2 · PipelineHandlerISI · Apply crossbar route in acquireDevice  
> v2 → v3 · Acquisition succeeds  
> v3 · MediaPipeline · Enable links with initLinks  
> v3 → v4 · Success  
> v4 · CameraSensor · Set sensor format  
> v4 → v5 · Success  
> v5 · MediaPipeline · Propagate format from first link

### Breadth-first search using active routes

The search is breadth-first: it examines devices in order, starting with the nearest ones. It therefore finds the path with the fewest devices.

The starting sensor has no sink pad that was entered, so all of its source pads are examined. From the next device onward, the `routedSourcePads` function checks the active routes. It checks the routes of the sink pad through which the search entered.

The search does not look at the `ENABLED` flag, which indicates that a link is on, and it does not change the link state either. So links that are off also remain as candidates. Being a candidate does not mean that a link is on. This description applies to `MediaPipeline::init`, which `imx8-isi` uses.

Each end of a route is specified by a pad number together with a stream number. Here, the stream number is a number attached to a route inside the device. Read it as distinct from a stream that means a camera video output.

Call the links on the side of the two source pads of the Formatter A and B. If only the route on the A side is active, only link A is a candidate. In the following cases, both A and B are candidates.

- This is the case where the routes on both sides are inactive.
- This is the case where opening the device or querying the routes fails.
- This is the case where the device does not support the stream feature of routes.
- This is the case where the source pad number of a route is invalid. In this case, the results collected up to that point are discarded.

When routes are compared, only the sink pad number and the `ACTIVE` flag, which marks a route as active, are checked. The stream number attached to a route is not checked.

The order of the candidates narrowed by routes follows the order of the routing table. When two paths have the same number of devices, the one that first recorded which device came before each device remains.

### Formatter Link Candidate Selection

> Formatter Link Candidate Selection  
> Check devices from the sensor outward  
> Examine all sensor source pads and check routes from  
> the incoming sink pad on each subsequent device.  
> 1  
> Discover  
> A only · Only  
> link A is a  
> candidate  
> If only the  
> formatter route on  
> side A is active  
> only link A  
> becomes a  
> candidate.  
> Both · Links A  
> and B are  
> candidates  
> Both links become  
> candidates if both  
> sides are inactive  
> or if opening the  
> device or querying  
> routes fails.  
> Both · Support  
> and numbering  
> exceptions  
> Both links also  
> become candidates  
> if the stream  
> feature is  
> unsupported or the  
> source pad number  
> is invalid.  
> 2  
> Shortest path  
> Link enablement is not checked. If paths have the same  
> number of devices the path whose earlier device was  
> recorded first is retained.  
> 3  
> Select  
> After the common discovery step A only and both are alternative cases  
> rather than sequential steps.  
> v1 · Discover · Check devices from the sensor outward · Examine all sensor source pads and check routes from the incoming sink pad on each subsequent device.  
> v2 v1 → v2 · A only · Only link A is a candidate · If only the formatter route on side A is active only link A becomes a candidate. · v1\>v2  
> v3 v1 → v3 · Both · Links A and B are candidates · Both links become candidates if both sides are inactive or if opening the device or querying routes fails. · v1\>v3  
> v4 v1 → v4 · Both · Support and numbering exceptions · Both links also become candidates if the stream feature is unsupported or the source pad number is invalid. · v1\>v4  
> v5 · v2 → v5 · v3 → v5 · v4 → v5 · Select · Shortest path · Link enablement is not checked. If paths have the same number of devices the path whose earlier device was recorded first is retained. · v2\>v5 · v3\>v5 · v4\>v5

### Collection and application timing of crossbar routes

The search ends when it reaches the `crossbar`. Therefore, the routes of the `crossbar` itself are not used to select candidates.

After a successful search, `match` adds the active route entry for the `crossbar` to the handler's `routing_` list. This step only collects entries.

The call that applies this to the device is `crossbar_->setRouting`. `acquireDevice` makes this call when no camera is currently acquired in this handler. That is, when `useCount()`, which reports the number in use, is 0. A code comment states that routing for all available Sensors is enabled at once.

### Route error handling and implementation limits

- If there is a route but it points to the wrong side, only that side is searched. Even if the target is not reached, the discarded candidates are not examined again.
- If no path is found, `MediaPipeline::init` returns a `-ENOLINK` error. `match` skips that sensor. That camera is not registered, so acquisition and configuration do not follow either.
- If applying the routes fails, `acquireDevice` returns `false`. Because acquisition fails, execution cannot proceed to `configure`.
- If a camera is already acquired, the routes are not applied again and `true` is returned.
- If the same device enters the search queue twice through different sink pads, a combination that does not correspond to an actual route could be recorded.
- The `routedSourcePads` of `simple` behaves differently from the common implementation. When it encounters an invalid source pad, it only logs a warning and adds a null pointer to the list.

## Link activation and partial failure state

Link enabling is the task of turning on the links of the recorded path. The example configuration has a first link from the sensor to the formatter and a second link from the formatter to the `crossbar`.

### Sequential activation of disabled links

`PipelineHandlerISI::configure`, the configuration function of `imx8-isi`, calls `initLinks`. This function processes the links in turn, starting from the sensor side.

The library stores whether a link is enabled as a flag. If the stored flag already says enabled, that link is skipped. For a disabled link, `setEnabled` is called.

`MediaDevice::setupLink` requests the actual change from the Kernel. The Kernel is the central part of the operating system. The stored flag is updated only if this request succeeds.

### Link state after a failed kernel request

If the Kernel request fails, a value of the form `-errno`, which is the error number with a negative sign, is returned. The flags of that link stay as they were. If the failure occurs on the second link, the state is as follows.

- The first link remains enabled.
- The later links are not attempted.
- Execution does not enter sensor format configuration.

This function does not disable other links that compete for the same device.

### First link left enabled after second-link failure

A failure case in the illustrative configuration. No automatic recovery step is visible.

> First link left enabled after second-link failure  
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

### Rereading actual link state from the kernel

After a failure, do not judge from the stored flag alone. Query the device again. The following procedure is suggested.

1. Identify the failed link in the error log.
2. Query the current state with a tool such as `media-ctl -p`, which reads the connections between devices anew from the kernel.
3. Starting with the link on the sensor side, each link is checked for `ENABLED` in path order. Other links that should have been disabled are checked as well.

### Link switching order in rkisp1 and simple

The `configure` of **`rkisp1`** calls `initLinks`, which this handler has separately as its own. The processing order is as follows.

1. `disableLinks` disables all links that can be changed.
2. The sensor path is turned on.
3. Only the paths that correspond to outputs included in the configuration are enabled.

Here, path means an output path of the ISP, the device that processes images. There are a main path and a self path. The self path is included only if the device has it.

The previous link configuration is not restored even if a later step fails. A failure while disabling leaves only some links disabled. If there is an unknown stream, a `-EINVAL` error is returned after the links have been changed. This error indicates that a passed value or request is invalid.

**`simple`** calls `setupLinks` during initialization and in `configure`. For each device, this function first disables the enabled links that are not the incoming link on the path, and then enables the incoming link.

`IMMUTABLE` links are links whose enabled state cannot be changed, so they are not disabled. On devices that support routing, only the sink pads and source pads on the path are cleaned up. A link in the next segment may be temporarily disabled, so a failure in between could leave the path broken.

`simple` changes links during initialization too. Therefore, the statement "the search does not change link state" must not be applied to the whole initialization of `simple`.

## <a id="d1-dev-format-propagation-and-color-space"></a>Code, size, and color space handling during format propagation

Format propagation means setting the format output by the sensor on the downstream devices in order, starting from the first link. Success of a format setting function does not mean that the requested values were applied as they are. For example, even if the sensor can output the requested size, the formatter may adjust it to a different size.

### Link-by-link propagation and checking of the sensor format

`imx8-isi` first sets the Sensor Format with `sensor->setFormat`. It then runs `MediaPipeline::configure`.

While propagating the Format, this function checks that the driver has not adjusted the desired Format. A driver is software in the Kernel that operates the hardware.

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

A call that passes only a pad number is forwarded as a call for stream 0. This 0 is a stream number inside the device. It does not refer to a video output of the camera. In this case, the default for the configuration target is `ActiveFormat`, which applies to the actual state instead of only testing.

### Code or size mismatches and color space differences

A color space is information that defines how colors are interpreted and the range of their values. Differences in code and size and differences in color space are handled differently, as follows.

- If the code or size differs, `-EINVAL` is returned. At that point the adjusted format is already applied to that sink pad, and settings of earlier segments also remain.
- If only the color space differs, processing continues without an error. If there is a next link, the color space value is newly overwritten when the next source pad is read.
- The color space returned from the last link is not overwritten and remains in the `format` variable. `imx8-isi` uses this value again as the requested value when configuring the first ISI sink pad.

### <a id="d1-fig-dev-format-propagation-and-color-space"></a>Continuation or -EINVAL return after format comparison

The first link uses the sensor setup result as the request. If there is no next link, the returned color space remains in format and is used in imx8-isi's ISI sink pad setup request.

After setFormat succeeds, if the code or size differs, it leaves the adjusted format in place and returns -EINVAL. If the code and size match, it continues even if the color space differs.

> Continuation or -EINVAL return after format  
> comparison  
> MediaPipeline · Set format on sink pad  
> setFormat call succeeds  
> Match  
> Mismatch  
> MediaPipeline · Allow color  
> space difference and continue  
> Code and size both match  
> MediaPipeline · Leave  
> adjusted format, return  
> -EINVAL  
> Code or size differs  
> The first link uses the sensor setup result as the request. If there is no  
> next link, the returned color space remains in format and is used in  
> imx8-isi's ISI sink pad setup request.  
> v1 · MediaPipeline · Set format on sink pad  
> v1 → v2 · Match  
> v1 → v3 · Mismatch  
> v2 · MediaPipeline · Allow color space difference and continue  
> v3 · MediaPipeline · Leave adjusted format, return -EINVAL

### Color space in kernel requests and the CSC flag

`setFormat` applies the `colorSpace` value to the kernel request only when the value is present. The flag for color space conversion (CSC) is set only for source pads. Therefore, sink pad requests do not carry this flag.

If the value read is `V4L2_COLORSPACE_DEFAULT`, `colorSpace` is left empty.

### Follow-up setup of all ISI sink pads

After the common propagation ends, `imx8-isi` sets the Format on all ISI sink pads that belong to the camera. According to a code comment, the `crossbar` output links cannot be changed. As a result, even the ISI processing paths (pipes) of unused outputs are included in the connections. All of them are set in order to avoid a link validation failure when video streaming starts.

Here, the same `format` variable is used for every pipe in turn. The adjusted results are not compared, so a value changed at one pipe becomes the requested value for the next pipe. No value comparison is visible either in the subsequent ISI source pad configuration or in the configuration on the image capture side.

### Format checks and the video node exception in simple

`simple` propagates formats with its own function, `setupFormats`, and compares only the code and size. The configuration target follows the `whence` value received as an argument. `configure` calls this function with `ActiveFormat` after `setupLinks`.

The device that receives video at the end of the path is called a video node. If the sink side is a video node classified as `MEDIA_ENT_F_IO_V4L`, the format setting and comparison used for components inside a device are skipped.

## Settings left after configuration failure

If a failure occurs in the format stage, you need to check not only the segment where the error occurred but also the settings already changed before it. In the example, if the size was adjusted on the second link and this caused a failure, the following state may remain.

- Enabled link
- Sensor configuration
- Format of the preceding segment
- Adjusted sink format

No handling that reverts this is visible in this code. Apart from the hardware, the state that software remembers must be checked separately for each caller.

### Object state and supplied settings after Camera::configure fails

If the handler fails in Camera::configure, the activeStreams\_ list, each stream's configuration\_ value, and the camera state are not updated. However, the stream pointers in the supplied configuration are cleared at the start of the call, after which the configuration is validated, so you cannot assume they retain their original values after failure.

### Propagation of a format mismatch error to Camera

Not updating state is different from restoring the hardware.

> Propagation of a format mismatch error to Camera  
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

### Timing of enabledStreams\_ updates in imx8-isi

`enabledStreams_` is a list of video outputs that `imx8-isi` manages. This list is cleared after all ISI sink setup is finished. The per-stream setup is then repeated.

Therefore, if a failure occurs in the steps from link activation through ISI sink setup, the previous list remains as it was. If a failure occurs during the repeated per-stream setup, the list is either empty or holds only the streams that succeeded.

### Residual formats and crop state in simple

`simple` calls link setup and format setup in turn, and returns immediately when it receives a negative result. At the point where `setupFormats` fails, the links are already set up.

In this case, the update of `ScalerCropMaximum` is not reached. This value is a camera property that reports the largest rectangular area to which the image can be cropped. The internal value `scalerCrop_` is not updated either.

`setupFormats` configures the Sensor first. Therefore, if a failure occurs during `ActiveFormat` propagation, the Sensor setting and the Formats of earlier segments may remain. If the failure is in the code and size comparison, the adjusted sink Format also remains. No recovery handling is visible in this code.

### Raw and dewarper flags retained in rkisp1

`rkisp1` also uses the same common propagation. This handler updates the `isRaw_` value after setting up the links. This value indicates whether the requested output is Raw, meaning unprocessed sensor data.

`usesDewarper_`, which is updated together, indicates whether to use the device that corrects image distortion. The sensor is configured after that. Therefore, even if `pipe_.configure`, the common propagation, fails, the two values are not reverted.

### Verifying capture start and kernel formats after failure

If you change code that depends on the state after a failure, you must directly test the following two things.

- Test how it behaves when `start`, which starts capture, is called after configuration has failed.
- Test whether the Kernel keeps the Format after a failure.

## Existing test coverage and gaps in path handling

The table below shows what the related test code checks. The vimc in the table is a virtual driver used for testing without a real camera.

| Test | What the code is meant to check |
| --- | --- |
| `color-space` | Conversion between `ColorSpace` and strings |
| `media_device_link_test` | Enabling and disabling vimc links, disabling all, refusal to disable an `IMMUTABLE` link |
| `test_formats` | Pad errors of the vimc Scaler and adjustment of unrealistic sizes |

Inactive routes and color space differences are not covered by these tests. These tests also do not call `init`, `initLinks`, or `configure` of `MediaPipeline`.

Therefore, when you change the following behaviors, do not judge from the results of these tests alone. Test them separately.

- How the candidates change with routes
- State after a link enabling failure
- How a format that differs only in color space is handled

When you test a Format that differs only in color space, distinguish between the expected results. The current code proceeds without an error, so do not expect `-EINVAL`. A test that expects `-EINVAL` applies only after the code is changed to treat a color space difference as a failure too.

## Impact and regression tests for color space check changes

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | `imx8-isi` separates `initLinks`, which enables links, from `MediaPipeline::configure`, which propagates formats, so you can trace the failed stage separately. |
| Code to open first | Open `PipelineHandlerISI::configure` first and follow the call order of `initLinks`, `sensor->setFormat`, and `MediaPipeline::configure`. |
| Example change | If you receive a requirement to treat a color space difference as a failure as well, review both the condition in `MediaPipeline::configure`, which compares only the code and size, and the flow in which the color space of the last link is reused in the ISI sink pad request. |
| Scope of impact | Changing the comparison condition in the common propagation may also affect `rkisp1`, and because `simple` performs its comparison separately in `setupFormats`, you need to check separately whether it requires the same policy. |
| Regression tests | The proposed check uses an input for the second and last link with the same code and size but a different color space, and verifies that `-EINVAL` is returned, that there is no recovery handling for the enabled links and adjusted formats, and that the previous list in `enabledStreams_` is retained. Also verify that the operation continues to succeed when the color spaces match. |

[Start with the relevant section](#d1-dev-format-propagation-and-color-space)
