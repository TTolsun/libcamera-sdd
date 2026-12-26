# State checks and retry decisions after path setup failures

Review copy

English translation · human review pending. Review states below refer to the Korean source.

If no video appears after you reconfigure a camera path, first check the state an earlier failure left the device in. This chapter distinguishes candidate paths from actual connections and examines the conditions for adopting a path and testing it again.

<details open>
<summary>Terms in this document: color space, Format, pad, Kernel, and 11 more</summary>

- **color space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **media link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **active route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Formatter**: A device that adjusts the format of the pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **Competing link**: Another link that is connected to a device on the path to be used but is not used by that path. Some devices cannot enable several links at once, so such a link must be disabled first.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

Even when two tests use the same code and size, one may have a color space different from the requested one. Common format propagation does not return an error for a color space difference alone, so you must read and compare the color space of each pad separately from checking whether configuration succeeded.

**What should I check before retrying a failed path configuration?**

[From Camera Discovery to Capture Start · Apply config](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [Kernel query, cache check, recovery review](#d1-fig-vendor-retry-and-test-trust)

[Handling branches for code and size mismatches and color space differences](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html#dev-format-propagation-and-color-space)

## Camera path components and conditions for a normal state

The image data output by the sensor passes through several devices in turn and arrives at the video input device. A connection point on a device where data enters or leaves is called a pad. The side where data enters is a sink pad, and the side where it leaves is a source pad.

A link is a connection between a source pad of one device and a sink pad of another device. A link has an enabled or disabled state.

A route is a setting that connects a sink pad and a source pad within one device. A route that is currently set to be connected is called an active route.

A Format is the size and data representation that devices must match when they exchange video. Video can be sent only when the Formats of the two connected pads match.

libcamera is an open source library for handling cameras on Linux and other systems. The part of libcamera that handles the processing for each device type is called a pipeline handler, or handler for short.

To judge the result as correct, the required links must be enabled. The format read back from each pad must also match the requirements. These values are determined at different times, so you must read each at the appropriate time.

If path setup fails once and you try again, a required link may still be disabled. So check the actual state of the device before increasing the number of retries.

## Candidate paths checked against actual device state

What you need to decide here is whether the result that a path was found also matches the actual device state.

### Candidate paths versus link activation

The following is an example configuration for explanation, not a real board. In this example, the sensor is connected to a formatter. A formatter is a device in the middle of the path that matches the format of the pixel data.

A `crossbar` is a switching device that connects several sensor inputs to video processing paths. The formatter in the example has two source pads. The two pads are connected to the `crossbar` by link A and link B, respectively.

A candidate path found by MediaPipeline is different from a path that is actually enabled. If only the route toward A is active at the sink pad reached by the search, only A becomes a candidate. If no active route can be obtained, all source pads become candidates. Even if you enable the link to A, you must separately check whether the device accepts the requested format unchanged.

### Link candidate selection from active formatter routes

Illustrative configuration. Candidate selection is independent of whether links are enabled.

> Link candidate selection from active formatter routes  
> MediaPipeline · Query formatter active routes  
> Formatter reached via a sink pad  
> Only A active  
> No active route obtained for this sink  
> MediaPipeline · Only link A  
> selected as candidate  
> Only A-side active route obtained  
> for reached sink pad  
> MediaPipeline · Expand both  
> links A and B as candidates  
> No active route obtained for  
> reached sink pad  
> Illustrative configuration. Candidate selection is independent of whether  
> links are enabled.  
> v1 · MediaPipeline · Query formatter active routes  
> v1 → v2 · Only A active  
> v1 → v3 · No active route obtained for this sink  
> v2 · MediaPipeline · Only link A selected as candidate  
> v3 · MediaPipeline · Expand both links A and B as candidates

### Timing of ISI route, link and format setup

ISI is a device in the i.MX8 family that receives video input and processes its size and format. In the handler responsible for ISI, the device state is determined at three separate points in time.

1. In the `match` stage, which finds the devices, the path is recorded and a routing table is created. The routing table is the list of routes to apply to the `crossbar`. The `MediaPipeline` processing that records the path does not change links or routes. At this stage, the routing table is not written to the `crossbar` device.
2. Obtaining the right to use a camera is called acquisition. The routing table is applied to the device at the first acquisition.
3. In the `configure` stage, which configures the camera, the links are enabled first. Then the sensor format is set and passed on to the following devices in turn.

If applying the routing table fails, camera acquisition also fails. If there is already an acquired camera, the routing table is not applied again.

Therefore, read and judge the routes of the `crossbar` after acquisition succeeds. Read and judge the links and formats after `configure` succeeds. The mere fact that a link is disabled before `configure` is not enough to judge it a defect.

### Route and Format Application

> Route and Format Application  
> Record paths and build the table  
> Links and routes are not changed and the route table  
> is not written to the device at this point.  
> 1  
> Discover  
> First · Apply the table on  
> first acquisition  
> If applying the route table  
> fails camera acquisition also  
> fails.  
> Later · Camera already  
> acquired  
> If a camera is already  
> acquired the route table is  
> not applied again.  
> 2  
> Set links and formats  
> Links are enabled first and the sensor format is  
> passed to downstream devices.  
> 3  
> Configure  
> Determine state after success  
> Routes are checked after successful acquisition and  
> links and formats after successful configuration.  
> 4  
> Check  
> The first and subsequent acquisition cases are alternatives rather than  
> sequential steps.  
> v1 · Discover · Record paths and build the table · Links and routes are not changed and the route table is not written to the device at this point.  
> v2 v1 → v2 · First · Apply the table on first acquisition · If applying the route table fails camera acquisition also fails. · v1\>v2  
> v3 v1 → v3 · Later · Camera already acquired · If a camera is already acquired the route table is not applied again. · v1\>v3  
> v4 · v2 → v4 · v3 → v4 · Configure · Set links and formats · Links are enabled first and the sensor format is passed to downstream devices. · v2\>v4 · v3\>v4  
> v5 v4 → v5 · Check · Determine state after success · Routes are checked after successful acquisition and links and formats after successful configuration. · v4\>v5

### Route, link, and actual format criteria

The Kernel is the central part of the operating system and operates the hardware through drivers. A method that queries the Kernel again, such as `media-ctl -p`, can reveal the actual link state.

An indicator of the state of a link is called a flag. The `MEDIA_LNK_FL_ENABLED` flag indicates that the link is enabled. The `MEDIA_LNK_FL_IMMUTABLE` flag indicates that a program cannot change the enabled state.

A format contains a code, which is a value that indicates how the data is represented. A color space is information that defines things such as the color reference and the value range.

The first column of the table below is the value to check, and the second column is what to look for in that value.

| Values to check | What to look at |
| --- | --- |
| Route state | Sink pad and source pad that are actively connected inside a device |
| Link state | Two flags of a link between devices |
| Actual Format | Code, size, and color space read back from each pad |

The expected result is that the required path is connected and the formats match the requirements. If the result differs, do not judge it as correct, even if the path search succeeded.

### Color space omitted from format propagation checks

The common handling that passes on the Format in order compares only the code and size. Therefore, it passes even if the color space differs.

If there is a required color space, you must read and compare the format on each pad. What you read here is the format currently applied on the device, which the code refers to as `ActiveFormat`.

### Special cases in route fallback and color space conversion

In the following cases, the search treats all source pads as candidates. The result is the same even if other sink pads have active routes.

- When the device does not support routing
- When the sink pad that was reached has no active route
- When opening or querying the device fails
- When the source pad number of a route is wrong

Therefore, you must not judge that the routes are correct solely from the fact that the path search succeeded.

V4L2 is the kernel interface that programs on Linux use to control video devices. If the driver returns `V4L2_COLORSPACE_DEFAULT` as the color space, libcamera's color space value is left empty (`std::nullopt`).

RGB is a way of representing color with red, green, and blue. If a code unknown to libcamera has a non-default color space attached, libcamera logs a warning. It then converts it by assuming RGB encoding.

## <a id="d1-vendor-retry-and-test-trust"></a>Retry conditions and test coverage after setup failure

What you need to decide here is whether it is acceptable to retry the same settings as they are.

### Partially applied settings and cached link state

In the example, if enabling the link on the crossbar side fails after the link on the sensor side has been enabled, the earlier link remains enabled. A failure during format propagation also leaves settings that have already been applied in place, so failure does not mean the original state has been restored.

libcamera keeps its own stored copy of the link state. This stored value is called the cache here. `flags()` returns the cached link state without querying the device again.

The cache is updated when libcamera succeeds in enabling or disabling a link. So checking only `flags()` cannot reveal a device state that another party has changed.

### Failure stage identification and device state requery

Check in the following order.

1. Identify the failed step from the log and the return value. For example, the handler in charge of the ISI leaves the log `Failed to set up pipe links` if it cannot enable a link.
2. Check the actual link state by a method that queries the kernel again, such as `media-ctl -p`. Query routes and active formats again from the device as well.
3. Compare the queried link state with the `flags()` values.
4. Check how the handler you use treats links on retry.

### <a id="d1-fig-vendor-retry-and-test-trust"></a>Kernel query, cache check, recovery review

A recommended inspection order, not a recovery procedure that the code performs automatically.

Check the failed step and return value, then query the links, routes and formats from the kernel again. Compare the link state with the flags() cache, then check how the handler resets links.

> Kernel query, cache check, recovery review  
> UML / Activity  
> Developer · Check failed step and return  
> value  
> Configure call fails  
> \[Re-query device\]  
> Developer · Re-query links, routes and  
> formats from kernel  
> Failed step identified  
> \[Compare cache\]  
> Developer · Compare queried link state with  
> flags() cache  
> Actual device state known  
> \[Review recovery method\]  
> Developer · Check how handler resets links  
> Cache/device agreement known  
> A recommended inspection order, not a recovery procedure that the code  
> performs automatically.  
> v1 · Developer · Check failed step and return value  
> v1 → v2 · Re-query device  
> v2 · Developer · Re-query links, routes and formats from kernel  
> v2 → v3 · Compare cache  
> v3 · Developer · Compare queried link state with flags() cache  
> v3 → v4 · Review recovery method  
> v4 · Developer · Check how handler resets links

### Recovery from mismatched cached and device link states

`initLinks` skips links that are recorded as enabled in the cache. So if the cache says enabled but the device is disabled, retrying only `initLinks` may not enable that link again.

In this case, review the approach of the `rkisp1` handler. This handler is responsible for Rockchip's image processing device.

This method uses `disableLinks` to disable all changeable links, which brings the device state and the cache into agreement, and then enables the required links again.

However, `disableLinks` applies to the entire media device. A media device is a device through which the Kernel groups and manages related devices and their connections. Therefore, you must first check whether another camera is using the same media device.

### Test-specific coverage and unexecuted checks

Each test checks a different scope, so trust a test result only within that scope. For example, the `color-space` test checks only the conversion between color space values and strings. This test does not check the process of matching formats between pads.

If the required conditions are not met, a test may be unable to perform its check. Such a result must not be treated as a pass. For example, if `media_device_link_test`, which checks link flag changes, cannot perform its check, that behavior is unverified. The same applies to `test_formats`, which checks size adjustment.

On your own company's board, you should make each of the following three a separate test item.

- Activation failure
- Inactive route
- Format that differs only in color space

### Handler-specific residual state and limits of object state

The state left after a failure differs from handler to handler. For example, the `simple` handler disables competing links while it sets up the path. A competing link is a link that is connected to a device on the path to be used, but is not used by that path.

If `configure` fails, the state of the camera object is not updated. Even if the previous state was Configured, which means configuration was complete, this does not mean the hardware has returned to the previous configuration.

## Conditions and success criteria for path adoption

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Querying the actual link state and the format of each segment again reduces the chance of deciding whether to adopt a path while wrongly assuming that the settings have been restored. |
| Applicability conditions | You should be able to retain the log and return value of the failed step and check whether another camera uses the same media device. |
| Where to start | First, check that the links on the required path are enabled by querying the kernel again, for example with `media-ctl -p`. |
| Success criteria | After `configure` succeeds, all required links must be enabled, and the code, size, and color space read back from each pad must match the defined requirements. |
| Next checks | If the retry fails again, send the supplier a record comparing the queried link state with the libcamera `flags()` value, and ask them to confirm how the handler in use handles retries. |

[Start with the relevant section](#d1-vendor-retry-and-test-trust)
