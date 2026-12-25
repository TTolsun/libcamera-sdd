# Pipeline Handler Sensor Format Selection, Apply Order, and Failures

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The apply function may return 0 while the sensor format read from the device differs from the request. If you are assigned to fix code that checks only the return value, first identify where the requested and applied values diverge.

<details open>
<summary>Terms in this document: pipeline handler, flip, analog crop, binning, and 19 more</summary>

- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **flip**: Flipping the image horizontally or vertically. Depending on the sensor, this can change the Bayer order.
- **analog crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- **binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- **skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- **digital crop**: Cropping a region again from the downscaled image data.
- **line length**: The length of one line as processed by the sensor, in pixels. It is the sum of the output width and HBLANK.
- **frame length**: The total length of one frame, in lines. It is the sum of the output height and VBLANK.
- **pixel rate**: The number of pixels per second used to calculate sensor output timing.
- **SensorConfiguration**: A set of settings with which an application specifies the sensor's bit depth, crop, downscaling method, and output size.
- **media bus code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **media graph**: A graph showing how the devices, pads and links that make up a camera are connected.
- **pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **tuning file**: A file containing values that tune image processing for a particular sensor and platform.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.

Other terms can be found in the Glossary.

</details>

## Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Examining the pipeline handler's format selection separately from the sensor implementation's format application lets you isolate problems in the selection rules from problems in configuring the device. |
| Code to open first | Open `CameraSensorRaw::applyConfiguration` first, then check `CameraSensorLegacy::applyConfiguration`, which operates in the same order. |
| Example change | If a returned code or size that differs from the request must be treated as a failure, compare the results after `setFormat` in the two application functions, and also decide whether to allow changes in Bayer order caused by flip. |
| Scope of impact | By the time the new error is returned, the flip and sensor format may already have changed, and the RkISP1 link changes or Raspberry Pi buffer release have also been executed earlier. |
| Regression tests | Create a test case in which the driver returns a different size, verify that the new error is returned, and check the remaining device state. Also test that the case returning the same size as requested continues to succeed. |

[Start with the relevant section](#d1-developer-sensor-apply-configuration)

## Who decides the sensor mode?

An application may request 1920×1080 video while the sensor operates in a larger mode. This is because the stream size is the size of the final image the application wants to receive, while the sensor mode is the condition of the frames the sensor outputs.

Who decides the sensor mode depends on the situation.

- If the application fills in `SensorConfiguration`, it directly specifies the bit depth and output size. The platform code checks whether a matching mode exists.
- If it does not, the pipeline handler selects a sensor format based on the requested streams.
- In either case, the actual format is finally decided by the kernel driver that receives it.

The official documentation explains that it provides a common reference model so that applications can control the sensor precisely. In this model, the picture is produced in the order of pixel array, analog crop, binning/skipping, digital crop, and output.

Let us calculate with numbers assumed for explanation. Selecting 3840×2160 with analog crop from a 4000×3000 pixel array and applying 2×2 binning gives 1920×1080. If there is no digital crop, this size is the output.

Frame time is calculated as `line length × frame length ÷ pixel rate`. The line length is the output width plus `HBLANK`, and the frame length is the output height plus `VBLANK`. Assuming `HBLANK` is 280, `VBLANK` is 45, and the pixel rate is 148,500,000 pixels per second, it is `2200 × 1125 ÷ 148,500,000`, which is 1/60 s (about 16.67ms). This is not a measurement of any particular sensor. Also remember that the pixel rate formula in the official documentation applies only to D-PHY.

The point to watch here is that the conceptual model and the current implementation are not the same. `SensorConfiguration` has `analogCrop`, `binning`, and `skipping` fields, but the apply function described in the next section does not set these values on the sensor.

Next, write down the bit depth and output size of the mode you want, and check that the combination is in the list of formats reported by the sensor.

### Processing order in the sensor conceptual model

This is the conceptual model from the official documentation. It does not mean that the current applyConfiguration sets every stage.

> Processing order in the sensor conceptual model  
> UML / Activity  
> Sensor · Prepare pixel array  
> Conceptual model  
> \[Pixel region\]  
> Sensor · analog crop  
> Select region  
> \[Cropped region\]  
> Sensor · binning·skipping  
> Set downscaling  
> \[Downscaled result\]  
> Sensor · digital crop  
> Additional crop  
> \[Final region\]  
> Sensor · Output frame  
> Output size fixed  
> This is the conceptual model from the official documentation. It does not  
> mean that the current applyConfiguration sets every stage.  
> v1 · Sensor · Prepare pixel array  
> v1 → v2 · Pixel region  
> v2 · Sensor · analog crop  
> v2 → v3 · Cropped region  
> v3 · Sensor · binning·skipping  
> v3 → v4 · Downscaled result  
> v4 · Sensor · digital crop  
> v4 → v5 · Final region  
> v5 · Sensor · Output frame

## <a id="d1-developer-sensor-apply-configuration"></a>How is SensorConfiguration applied?

Consider a case where you carefully filled in even `analogCrop`, yet the field of view does not change. Putting a value into a structure and applying it to the sensor are different things.

First, `SensorConfiguration::isValid` checks only the following.

- That `bitDepth`, `binX`, `binY`, and the four odd/even increments are not 0.
- That `outputSize` is not empty.

It does not check `analogCrop`, whether the sensor supports the configuration, or whether the arithmetic between the values is consistent. The class comment records as a todo the direction that all fields should be filled in, but this must be distinguished from the current behavior of the function.

`CameraSensorRaw::applyConfiguration` and `CameraSensorLegacy::applyConfiguration` work in the same order.

1. Check `isValid`.
2. Keep only the Bayer media bus codes with the same `bitDepth`.
3. Among the remaining codes, look for a size whose width and height exactly equal `outputSize`.
4. Set the flip and subdev format with `setFormat`.

If no candidate is found in the first three steps, it returns `-EINVAL`. The values the apply function uses from the configuration are `bitDepth` and `outputSize`, and the orientation is received through a separate `transform` argument.

**The sensor format selected during validation is not necessarily the one applied.** When there is a sensor configuration, `configure` on both platforms passes a pointer to the format variable to `applyConfiguration`. If application succeeds, that variable is overwritten with the result the apply function selected again by bit depth and exact size. `getFormat` and `findBestFormat`, used in validation, follow different selection rules, so do not assume that the code selected in validation equals the code applied.

There are also three boundary conditions.

- The `break` in the size search ends only the inner loop. If several codes support the same size, the last code in the list remains.
- `V4L2Subdevice::setFormat` can return 0 even when the driver returns a changed size or code. The apply function does not compare the returned values against the request again.
- The output argument `sensorFormat` is written only on success.

Therefore, you must not conclude from a return value of 0 alone that the requested mode was applied as is. Next, read the code and size from `sensorFormat` after application and compare them with the request.

### Apply order in applyConfiguration

If flip is not supported, the format is set without setting flip. An isValid failure also yields -EINVAL.

> Apply order in applyConfiguration  
> CameraSensor · Check configuration  
> isValid  
> Valid  
> CameraSensor · Select code and size  
> Configuration valid  
> Candidate found  
> No candidate  
> CameraSensor · Set flip  
> Candidate exists, flip supported  
> CameraSensor · Return  
> -EINVAL  
> No candidate  
> Continue setup  
> subdev · Set format  
> Flip step succeeded  
> If flip is not supported, the format is set without setting flip. An  
> isValid failure also yields -EINVAL.  
> v1 · CameraSensor · Check configuration  
> v1 → v2 · Valid  
> v2 · CameraSensor · Select code and size  
> v2 → v3 · Candidate found  
> v2 → v5 · No candidate  
> v3 · CameraSensor · Set flip  
> v5 · CameraSensor · Return -EINVAL  
> v3 → v4 · Continue setup  
> v4 · subdev · Set format

## How does RkISP1 select the path format and sensor format?

If you give a 10-bit sensor configuration and request a 12-bit RAW stream, it looks as though it would fail right away. However, the RkISP1 path can change it to a 10-bit RAW format and return `Adjusted`.

To briefly review Chapter 4, `RkISP1CameraConfiguration::validate` fits the number of streams to the number of paths, resolves a mix of RAW and processed video according to the kind of the first stream, and then assigns paths. Before that, if the sensor configuration does not pass `isValid` or the bit depth is not 8, 10, or 12, the result is `Invalid`.

Within a path, `RkISP1Path::validate` selects as follows.

| Situation | Outcome |
| --- | --- |
| There is a sensor configuration and no RAW candidate with a matching bit count | `Invalid` |
| The requested format is unsupported, the request is RAW, and there is a RAW candidate | Changes to the candidate RAW with the largest bit count |
| The requested format is unsupported, in other cases | Changed to `NV12` |
| On a RAW path with a sensor configuration, the size queried from the sensor differs from `outputSize` | `Invalid` |
| On a processed video path with a sensor configuration, the size exceeds the path resolution or differs from the query result | `Invalid` |
| There is no sensor configuration and the size does not fit | Adjusts the size |

**An empty size list needs separate attention.** `RkISP1Path::filterSensorResolution` filters out sensor sizes that exceed the path's ISP limit and then returns the last item in the list. No code is visible that guards against the case where every sensor size exceeds the limit, in which case `back()` is called on an empty list. This was not confirmed by execution. Also, if the driver's format enumeration is empty, the path substitutes a default format list and keeps the resolution limit predefined for the path.

`CameraSensorRaw::getFormat` is not a function that looks only for an exactly equal size. Among sizes at least as large as the request, it selects one with a close aspect ratio and a small area difference. So when there is a sensor configuration, the path compares the query result with `outputSize` again.

There is also a structural point that needs checking. The format loop ends when it encounters the requested format. If the processed video format appears before a RAW format with a matching bit count, the RAW candidates can be empty and the result can be `Invalid`. This is inferred from the code; whether it occurs with the actual format order was not confirmed by execution.

After path assignment, a sensor format is selected once for the whole configuration. If the first stream is RAW, the code of that format is used; otherwise all RAW codes are candidates. The size argument is `accumulatedSensorSize`, and the upper bound is the maximum resolution of the main path. From its name it is presumed to be a size that gathers the needs of the streams, but the formula that accumulates the value is not within the source range examined this time. If the queried size is empty, only the size is filled with the sensor resolution; the code is not filled.

However, when there is a sensor configuration, `configure` does not use the format selected here as the code to apply. `applyConfiguration` overwrites it with the value it selects again, so do not assume the two codes are the same.

Next, find where `accumulatedSensorSize` is updated and check which streams' sizes are reflected.

### Sensor configuration validation in the RkISP1 path

Only the case with a sensor configuration is shown. A failed tryFormat call also yields Invalid.

> Sensor configuration validation in the RkISP1 path  
> RkISP1Path · Select RAW candidate  
> Sensor configuration present  
> Absent  
> Present  
> RkISP1Path · No RAW  
> candidate, return Invalid  
> No RAW candidate  
> RkISP1Path · Check against  
> sensor size  
> RAW candidate found  
> Mismatch  
> Pass  
> RkISP1Path · Size mismatch,  
> return Invalid  
> Size condition not met  
> video node · tryFormat  
> Size condition met  
> Only the case with a sensor configuration is shown. A failed tryFormat  
> call also yields Invalid.  
> v1 · RkISP1Path · Select RAW candidate  
> v1 → v2 · Absent  
> v1 → v3 · Present  
> v2 · RkISP1Path · No RAW candidate, return Invalid  
> v3 · RkISP1Path · Check against sensor size  
> v3 → v4 · Mismatch  
> v3 → v5 · Pass  
> v4 · RkISP1Path · Size mismatch, return Invalid  
> v5 · video node · tryFormat

## How does Raspberry Pi validate the sensor format?

Sometimes validation passes even though the sensor has no exactly matching size, and sometimes the result is `Invalid`. The difference lies in whether the application specified a `SensorConfiguration`.

`RPiCameraConfiguration::validate` determines the reference bit depth and size with the following priority.

1. If there is a sensor configuration, use its values.
2. Otherwise, use the bit depth and size of the largest RAW stream.
3. If there is no RAW stream either, use the default bit depth and the size of the largest output stream.

`CameraData::findBestFormat` scores each candidate, and a lower score is better. It reflects differences in width, height, and aspect ratio, and adds a penalty for a difference in bit count. A candidate smaller than the request is at a disadvantage compared with a larger one. For example, when a width of 1920 is requested, the width score of an assumed candidate of 2028 is 27 and that of 1640 is 560. If scores are equal, the candidate evaluated later remains. This function's score has no frame rate term.

If there is a sensor configuration, the bit depth and size of the selected format must exactly equal the configuration, otherwise the result is `Invalid`. Without a configuration, this comparison is not made.

Whether the format selected by score is used for application also depends on whether there is a sensor configuration. Without one, `configure` passes this format to the sensor's `setFormat`. With one, the code selected by score does not determine the code applied. This is because in `configure`, `applyConfiguration` overwrites it with the value selected again by bit depth and exact size. The two selection rules differ, so do not assume the codes are the same.

Next, it adjusts the Bayer order of the RAW streams to match the orientation transform, runs `platformValidate`, and then reflects the result of the video device's `tryFormat` in the stream configuration. RAW and output streams are held in separate lists, but whether the platform allows the two kinds to be mixed can be determined only by reading through `platformValidate`.

Next, look at `Format` and `Score` in the validation log to check which candidate was selected and why.

### Raspberry Pi validation order

This is the main order of the success path. RAW Bayer order adjustment takes place before platformValidate.

> Raspberry Pi validation order  
> UML / Activity  
> Validate configuration · Choose reference:  
> sensor configuration, then largest RAW, then  
> largest output  
> Basic checks passed  
> \[Requested conditions\]  
> CameraData · findBestFormat  
> Determine bit depth  
> \[Selected format\]  
> Validate configuration · Check configuration  
> match  
> When sensor configuration is present  
> \[Continue validation\]  
> Platform · platformValidate  
> Not Invalid  
> \[Stream trial\]  
> video device · tryFormat and update  
> Platform validation passed  
> This is the main order of the success path. RAW Bayer order adjustment  
> takes place before platformValidate.  
> v1 · Validate configuration · Choose reference: sensor configuration, then largest RAW, then largest output  
> v1 → v2 · Requested conditions  
> v2 · CameraData · findBestFormat  
> v2 → v3 · Selected format  
> v3 · Validate configuration · Check configuration match  
> v3 → v4 · Continue validation  
> v4 · Platform · platformValidate  
> v4 → v5 · Stream trial  
> v5 · video device · tryFormat and update

## Can application fail even if tryFormat succeeds?

There can be a case where validation returns `Valid` but `configure` returns an error. This is because `tryFormat` is a call that tries a format, while `setFormat` is a call that changes the device state.

| Item | Test | Application |
| --- | --- | --- |
| Sensor subdev | Tries only the format with `TryFormat` | Sets the flip controls, then sets the format |
| RkISP1 video node | `Invalid` if the call fails; on success, copies `stride` and `frameSize` | `-EINVAL` if the resulting size or fourcc differs |
| Raspberry Pi video device | Reflects the returned format in the stream configuration | Performed in the platform-specific configuration stage |

RkISP1 validation does not compare the size and fourcc proposed by `tryFormat`. Whether the result is `Adjusted` is also judged by comparing the configuration decided before the trial with the original request. So even if the driver proposes a different value, it may not show up in validation. However, a differing value in the trial does not establish that application will necessarily fail.

The sensor side differs too. The validation code of the two platforms examined this time shows no call to the sensor's `tryFormat` or `applyConfiguration`. An error in the flip setting or subdev format setting can appear for the first time at the application stage. Also, because flip is set first, if the subsequent format setting fails, the flip values alone can remain changed.

The conditions of the public function `Camera::configure` must also be checked. This function clears each stream association and then calls `validate`; if the result is not `Valid`, it rejects even `Adjusted` with `-EINVAL`. The application should first call `validate` directly and check the adjusted values.

Next, first use the logs to determine whether the error came from the `validate` result or from device configuration inside `configure`.

## What remains when application fails on RkISP1?

It is easy to expect that, since the sensor configuration failed, the device is as it was before the call. However, `PipelineHandlerRkISP1::configure` sets up the links before the sensor.

The application order is as follows.

1. Set up the links with `initLinks`.
2. Call `applyConfiguration` if there is a sensor configuration, otherwise `setFormat`.
3. Configure the internal pipe and the ISP.
4. Configure the path for each stream. A main path that uses the dewarper configures the dewarper first.

No code that reverts the previously changed links when the sensor stage fails is visible in this function. If the path stage fails, the sensor and ISP configuration have already been completed. Within one path, the resizer is configured before the video node, so if the final format comparison fails, the resizer configuration can remain.

The behavior inside `initLinks` was not examined this time. Therefore, no claim is made about the state of each link after a failure.

Next, find the last success log to determine whether it stopped at the sensor, ISP, or path stage, and also check the link state of the media graph.

### RkISP1 apply order

By the time the sensor step fails, the link setup stage has already passed.

> RkISP1 apply order  
> pipeline · initLinks  
> Enter configure  
> Sensor after links  
> CameraSensor · Apply to sensor  
> Link step succeeded  
> Failure  
> Pass  
> pipeline · Abort, no link  
> restore seen  
> ret \< 0  
> pipeline · Set up pipe and  
> ISP  
> Sensor step passed  
> Format propagation  
> RkISP1Path · Configure paths  
> ISP stage succeeded  
> By the time the sensor step fails, the link setup stage has already passed.  
> v1 · pipeline · initLinks  
> v1 → v2 · Sensor after links  
> v2 · CameraSensor · Apply to sensor  
> v2 → v3 · Failure  
> v2 → v4 · Pass  
> v3 · pipeline · Abort, no link restore seen  
> v4 · pipeline · Set up pipe and ISP  
> v4 → v5 · Format propagation  
> v5 · RkISP1Path · Configure paths

## What remains when application fails on Raspberry Pi?

Expecting that you can keep using the previous buffers after `configure` fails may turn out wrong. `PipelineHandlerBase::configure` frees the buffers and clears the `External` stream flags before touching the sensor.

The subsequent order is as follows.

1. If there is a sensor configuration, call `applyConfiguration`. If not, pass the format selected by `findBestFormat` during validation to `setFormat`. In either case, return immediately if the return value is not 0.
2. Run `platformConfigure`.
3. Run `configureIPA`.
4. Update the property and control information.
5. Set up the links and pad formats of the bridge device.

Within the scope examined, there is no code that restores the freed buffers and cleared flags, whichever stage fails. The bridge setup is last, so if the sensor or IPA stage fails, the bridge setup has not yet been executed. Conversely, if setting a bridge pad format fails, the sensor, platform, and IPA configuration and some link changes can remain. The return value of `setEnabled`, which turns links on and off, is not checked in this part.

RkISP1 stops when the sensor return value is negative, while Raspberry Pi stops when it is not 0. Whether this difference changes the actual result depends on the return convention of the lower-level functions, which must be checked.

Next, check that the code after a failure does not reuse the previous buffers, and review the flow that performs configuration and buffer allocation again.

### Application order on Raspberry Pi

Buffer cleanup comes before applying the sensor settings, and bridge configuration is last. If a sensor configuration is present, applyConfiguration is called; otherwise, setFormat is called.

> Application order on Raspberry Pi  
> pipeline · Clean up buffers/flags  
> Enter configure  
> Apply after cleanup  
> CameraSensor · Apply config or setFormat  
> Cleanup done  
> Failure  
> Success  
> pipeline · Abort; no buffer  
> restore seen  
> ret != 0  
> Platform · platformConfigure  
> ret == 0  
> IPA configure  
> IPA · configureIPA  
> Platform configure succeeded  
> Final configuration  
> bridge · Link/pad setup  
> IPA succeeded  
> Buffer cleanup comes before applying the sensor settings, and bridge  
> configuration is last. If a sensor configuration is present,  
> applyConfiguration is called; otherwise, setFormat is called.  
> v1 · pipeline · Clean up buffers/flags  
> v1 → v2 · Apply after cleanup  
> v2 · CameraSensor · Apply config or setFormat  
> v2 → v3 · Failure  
> v2 → v4 · Success  
> v3 · pipeline · Abort; no buffer restore seen  
> v4 · Platform · platformConfigure  
> v4 → v5 · IPA configure  
> v5 · IPA · configureIPA  
> v5 → v6 · Final configuration  
> v6 · bridge · Link/pad setup

## How far do sensor exceptions and tests verify?

If a sensor is in the supported list and the test command finished without errors, integration may appear complete. However, the list does not tell you the verification status per platform, and a skipped test has not checked any behavior.

The official documentation describes driver requirements with the aim of providing a consistent sensor interface, and states that the Selection API is optional but will become mandatory in the future. The conditions in the implementation can be stricter.

- `CameraSensorRaw`, if even one of `ANALOGUE_GAIN`, `CAMERA_ORIENTATION`, `EXPOSURE`, `HBLANK`, `PIXEL_RATE`, or `VBLANK` is missing, fails with `-EINVAL`. It also fails if it cannot read the crop information of the pixel array.
- `CameraSensorLegacy` leaves a Debug log if there is no rotation control. If there is no orientation control, it logs a warning and sets the error value to `-EINVAL`. It was not confirmed whether this value leads to a sensor creation failure.

For a new sensor, record each of the following items as **Confirmed**, **Unconfirmed**, or **Not applicable**.

| Check item | What to check |
| --- | --- |
| Kernel driver | Whether it provides the mandatory controls and selection |
| `CameraSensorHelper` and sensor properties | Whether the gain conversion and properties are registered |
| tuning file | Whether there is a file for the platform to be used |
| Video conditions | Whether the required resolution and frame rate are possible |

The test coverage is as follows.

- The `camera-sensor` test takes the `vimc` sensor and compares its model name, codes, sizes, resolution, and `getFormat` selection, and also checks the focus setting if there is a lens. The result of the WSL run examined this time was `SKIP` (77).
- The `bayer-format` test passed. It is a test that checks the handling of Bayer formats and does not check sensor application.

`applyConfiguration`, the `validate` and `configure` of the two platforms, and frame time are not confirmed by these results. No testing was done on a real board.

Next, create a separate test case for each of an unsupported output size, a missing mandatory control, an application failure after a successful trial, and an empty size list on an RkISP1 path (when every sensor size exceeds the path limit), and check the return value and the remaining state.
