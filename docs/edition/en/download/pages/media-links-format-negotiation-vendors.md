# State Checks and Retry Decisions After Path Setup Failures

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A required link may still be disabled even after path setup fails once and is retried. In this case, check the actual device state before increasing the retry count.

<details open>
<summary>Terms in this document: media link, Format, Kernel, pad, and 8 more</summary>

- **media link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **color space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **active route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Formatter**: A device that adjusts the format of the pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the Glossary.

</details>

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Querying the actual link state and the format of each segment again reduces the chance of deciding whether to adopt a path while wrongly assuming that the settings have been restored. |
| Applicability conditions | You should be able to retain the log and return value of the failed step and check whether another camera uses the same media device. |
| Where to start | First, check that the links on the required path are enabled by querying the kernel again, for example with `media-ctl -p`. |
| Success criteria | After `configure` succeeds, all required links must be enabled, and the code, size, and color space read back from each pad must match the defined requirements. |
| Next checks | If the retry fails again, send the supplier a record comparing the queried link state with the libcamera `flags()` value, and ask them to confirm how the handler in use handles retries. |

[Start with the relevant section](#d1-vendor-retry-and-test-trust)

## Checking candidate paths, active routes and enabled links separately

The following is an illustrative configuration, not a real board. Assume a sensor is connected to a formatter, and the formatter's two source pads are connected to `crossbar` by link A and link B respectively. If only the route toward A is active from the sink pad reached by discovery, A is the only discovery candidate. That does not mean link A is enabled. Also, enabling link A and requesting a format does not guarantee that the device accepts that format unchanged.

You therefore need to check the following three values separately.

1. **Route state:** Check which sink pad and source pad are actively connected inside the device.
2. **Link state:** Check whether links between devices have the `MEDIA_LNK_FL_ENABLED` and `MEDIA_LNK_FL_IMMUTABLE` flags.
3. **Actual format:** Check the code, size and color space read back from each pad.

The first entry point is the one that `PipelineHandlerISI::match` calls, namely `MediaPipeline::init`. This function only records a path and does not change links or routes. Inactive routes are not always excluded from the candidates either. If no active route starting at the reached sink pad is obtained, all source pads become candidates. This applies when routing is not supported, when this sink pad has no active route, when opening or querying the device fails, and when a route has an invalid source pad number. The result is the same even if another sink pad has an active route. So do not judge that routes are correct merely because path discovery succeeded.

In ISI, device state is set at the following three separate points.

1. `match` records the path and builds the routing table to apply to `crossbar`. At this point it does not write the table to the `crossbar` device.
2. When the handler is first acquired, `acquireDevice` applies the table with `setRouting`. If `setRouting` fails, camera acquisition also fails. If a camera is already acquired, it is not applied again.
3. `configure` enables links with `initLinks`, then sets the sensor format and propagates it.

Therefore, read and judge the `crossbar` route after acquisition succeeds, and links and formats after `configure` succeeds. A link being disabled before `configure` is not by itself grounds for judging it a defect.

Color space requirements must be verified separately. Common format propagation compares only code and size, so it passes even when the color space differs. If a color space is required, read it for each pad with `ActiveFormat` and compare. If the driver returns `V4L2_COLORSPACE_DEFAULT`, `colorSpace` becomes `std::nullopt`. If an unknown code carries a non-default color space, a warning is logged and it is converted on the assumption of RGB encoding.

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

## <a id="d1-vendor-retry-and-test-trust"></a>What to check before retrying after a failure

In the illustrative configuration, assume the sensor-side link was enabled but the failure occurred at the `crossbar`-side link. `MediaPipeline::initLinks` returns an error without disabling the link it enabled earlier. When format propagation fails, too, no handling that reverts already applied settings is visible. Failure does not mean restoration to the original state.

`MediaLink::flags()` returns the value libcamera has stored, without querying the device again. This value is updated when `setEnabled` succeeds. Checking only `flags()` therefore cannot reveal device state changed by another party.

Before retrying, check in the following order.

1. Identify the failed step from the logs and return values.
2. Check the actual link state by a method that queries the kernel again, such as `media-ctl -p`. Query routes and active formats again from the device as well.
3. Compare the queried link state with the `flags()` values.
4. Check how the handler you use treats links on retry.

`MediaPipeline::initLinks` skips links recorded as enabled in the cache. So if the cache says enabled but the device is disabled, it is inferred that retrying `initLinks` alone will not enable that link again.

A measure to consider in this case is the `rkisp1` approach: disable all modifiable links with `disableLinks` to bring device state and cache into agreement, then enable the required links again. However, `disableLinks` applies to the whole media device, so first check whether another camera is using the same media device. `simple` sets up the path while disabling competing links, so the state left behind differs between handlers.

When `Camera::configure` fails, the camera state is not updated. Even if the previous state was Configured, this does not mean the hardware returned to the previous configuration.

Read the provided test results as follows.

- `color-space` is `OK`. However, it only checks conversion between `ColorSpace` and strings and does not check format negotiation between pads.
- `media_device_link_test` is SKIP 77. Changing link flags was not verified in this run.
- `test_formats` is also SKIP 77. Size adjustment was not verified in this run.

Real camera hardware was not verified either. On your own board, include enable failure, inactive routes, and formats that differ only in color space as separate test items.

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
