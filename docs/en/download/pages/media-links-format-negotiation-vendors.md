# State Checks and Retry Decisions After Path Setup Failures

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Path setup is the task of enabling the connections from the Sensor to the video input device and matching the data Format on each segment. This section explains the conditions for regarding the setup result as normal, what to check before retrying after a failure, and the extent to which test results can be trusted.

<details open>
<summary>Terms in this document: Sensor, Format, pad, media link, and 10 more</summary>

- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **media link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **active route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Formatter**: A device that adjusts the format of the pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **color space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **Competing link**: Another link that is connected to a device on the path to be used but is not used by that path. Some devices cannot enable several links at once, so such a link must be disabled first.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the Glossary.

</details>

## What makes up a path and its normal state

A Sensor is a component that receives light and outputs image data. This data passes through several devices in turn and arrives at the video input device.

A connection point where data enters or leaves a device is called a pad. The incoming side is a sink pad, and the outgoing side is a source pad.

A link is a connection between a source pad of one device and a sink pad of another device. A link has an enabled or disabled state.

A route is a setting that connects a sink pad and a source pad within one device. A route that is currently set to be connected is called an active route.

A Format is the size and data representation that devices must match when they exchange video. Video can be sent only when the Formats of the two connected pads match.

libcamera is an open source library for handling cameras on Linux and other systems. The part of libcamera that handles the processing for each device type is called a pipeline handler, or handler for short.

To judge the result as normal, the required links must be enabled. The Format read back from each pad must also match the requirement. However, these values are determined at different times, so you must read them at the appropriate time.

After path setup fails once, a required link may remain disabled even if you try again. In this case, check the actual state of the device before increasing the number of retries.

## Checking candidates, routes, links, and Formats

What you need to decide here is whether the result that a path was found also matches the actual device state.

### Difference between candidate paths and actual connections

The following is an example configuration for explanation, not a real board. The Sensor is connected to the Formatter. The Formatter is a device in the middle of the path that matches the Format of the pixel data.

`crossbar` is a switching device that connects multiple Sensor inputs to video processing channels. In the example, the two source pads of the Formatter are connected to `crossbar` by link A and link B, respectively.

In libcamera, the part that finds and records the path from the Sensor to the target device is `MediaPipeline`. The connections examined during this process are called candidate paths.

If, at the sink pad the search reached, only the route toward A is active, A is the only candidate. That does not mean the A link is enabled. Even if you enable the A link and request a Format, there is no guarantee that the device accepts that Format as is.

If the search does not obtain an active route starting from that sink pad, all source pads become candidates. Therefore, inactive routes are not always excluded from the candidates.

### Candidates by route query result

Illustrative configuration. Candidate selection is independent of whether links are enabled.

> Candidates by route query result  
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

### Normal result and when to read it

ISI is a device in the i.MX8 family that receives video input and processes its size and format. In the handler responsible for ISI, the device state is determined at three separate points in time.

1. In the `match` step, which finds devices, the path is recorded and the route table to apply to the `crossbar` is created. The processing of `MediaPipeline`, which records the path, does not change links or routes. In this step, the route table is not written to the `crossbar` device.
2. Obtaining the right to use a camera is called acquisition. On the first acquisition, `setRouting` applies the route table to the device.
3. In the `configure` step, which configures the camera, the links are first enabled with `initLinks`. Then the Sensor Format is set and passed on in order to the devices downstream.

If `setRouting` fails, camera acquisition also fails. If there is already an acquired camera, the route table is not applied again.

Therefore, read and judge the `crossbar` routes after acquisition succeeds. Read and judge the links and Formats after `configure` succeeds. The fact that a link is disabled before `configure` is not enough on its own to judge it a defect.

### Three values to check

The Kernel is the central part of the operating system and operates the hardware through drivers. A method that queries the Kernel again, such as `media-ctl -p`, can reveal the actual link state.

In the table below, the first column is the value to check, and the second column is what to look at in that value. A link's flags are markers that show the state of the link. `MEDIA_LNK_FL_ENABLED` indicates the enabled state. `MEDIA_LNK_FL_IMMUTABLE` indicates that a program cannot change the enabled state. The Format code is a value that indicates how the data is represented. The color space is information that defines things such as the color reference and the range of values.

| Values to check | What to look at |
| --- | --- |
| Route state | Sink pad and source pad that are actively connected inside a device |
| Link state | Two flags of a link between devices |
| Actual Format | Code, size, and color space read back from each pad |

The expected result is that the required path is connected and the Format matches the requirements. If the result differs, do not judge it as normal even if the path search succeeded. This chapter does not cover the specific method for querying routes.

### Separate check of the color space

The common handling that passes on the Format in order compares only the code and size. Therefore, it passes even if the color space differs.

If there is a required color space, you must read it for each pad with `ActiveFormat`, which refers to the Format currently applied on the device, and compare.

### Exceptions and cautions

In the following cases, the search treats all source pads as candidates. The result is the same even if other sink pads have active routes.

- When the device does not support routing
- When the sink pad that was reached has no active route
- When opening or querying the device fails
- When the source pad number of a route is wrong

Therefore, you must not judge that the routes are correct solely from the fact that the path search succeeded.

If the driver returns `V4L2_COLORSPACE_DEFAULT` as the color space, libcamera's `colorSpace` becomes `std::nullopt`, the state with no value. If a color space other than the default is attached to a code that libcamera does not know, it logs a warning and converts it assuming RGB encoding. RGB is a way of representing color with red, green, and blue.

## <a id="d1-vendor-retry-and-test-trust"></a>Checks before retrying, and test results

What you need to decide here is whether it is acceptable to retry the same settings as they are.

### State left after a failure

Assume that, in the earlier configuration example, the link on the Sensor side was enabled, but a failure occurred at the link on the `crossbar` side. `initLinks`, which enables the links in turn, returns an error without disabling the links it enabled earlier.

Even when passing on the Format fails, no handling that reverts already applied settings is visible. Therefore, a failure does not mean restoration to the original state.

libcamera stores the link state separately, and we will call this stored value the cache. `flags()` returns the link state in the cache without querying the device again.

The cache is updated when a `setEnabled` call that enables or disables a link succeeds. Therefore, checking only `flags()` cannot reveal device state that another party has changed.

### Check order before retrying

Check in the following order.

1. Identify the failed step from the log and the return value. For example, the handler in charge of the ISI leaves the log `Failed to set up pipe links` if it cannot enable a link.
2. Check the actual link state by a method that queries the kernel again, such as `media-ctl -p`. Query routes and active formats again from the device as well.
3. Compare the queried link state with the `flags()` values.
4. Check how the handler you use treats links on retry.

This chapter does not cover how to read the `flags()` value directly.

### Check order before retrying

A recommended inspection order, not a recovery procedure that the code performs automatically.

> Check order before retrying  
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

### Meaning of the result and what to do

`initLinks` skips links recorded as enabled in the cache. So if the cache says enabled but the device is disabled, it is inferred that retrying `initLinks` alone will not enable that link again.

The action to consider in this case is the approach of the `rkisp1` handler. This handler is in charge of Rockchip's image processing device.

This approach uses `disableLinks` to disable all changeable links so that the device state and the cache match, and then enables the required links again.

However, `disableLinks` applies to the entire media device. A media device is a device through which the Kernel groups and manages related devices and their connections. Therefore, you must first check whether another camera is using the same media device.

### Differences between handlers and cautions about configuration failure

The `simple` handler sets up a path while disabling competing links. A competing link is a link that is connected to a device on the path to be used but is not used by that path. As this shows, the state left after a failure differs from handler to handler.

Even if `configure` fails, the state of the camera object is not updated. Even if the previous state was Configured, which means configuration is complete, this does not mean that the hardware has returned to the previous configuration.

### How to read the test results

SKIP indicates that verification was skipped because a required condition was not met. It is not a pass. The columns of the table below are, in order, the test name, the execution result, and the scope of what that result tells you.

| Test | Result | What can be known |
| --- | --- | --- |
| `color-space` | `OK` | Only the conversion between color space values and strings is checked. Format negotiation between pads is not checked. |
| `media_device_link_test` | SKIP 77 | Changing link flags was not verified in this run. |
| `test_formats` | SKIP 77 | The size adjustment was not verified in this run. |

Real camera hardware has not been verified either. Therefore, on your own board, you need to make each of the following three a separate test item.

- Activation failure
- Inactive route
- Format that differs only in color space

This chapter does not cover the specific way to run these tests.

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Querying the actual link state and the format of each segment again reduces the chance of deciding whether to adopt a path while wrongly assuming that the settings have been restored. |
| Applicability conditions | You should be able to retain the log and return value of the failed step and check whether another camera uses the same media device. |
| Where to start | First, check that the links on the required path are enabled by querying the kernel again, for example with `media-ctl -p`. |
| Success criteria | After `configure` succeeds, all required links must be enabled, and the code, size, and color space read back from each pad must match the defined requirements. |
| Next checks | If the retry fails again, send the supplier a record comparing the queried link state with the libcamera `flags()` value, and ask them to confirm how the handler in use handles retries. |

[Start with the relevant section](#d1-vendor-retry-and-test-trust)
