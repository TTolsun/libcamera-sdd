# Sensor Support Conditions and Setup Failure Checks for New Boards

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The sensor supplier has shown a demo video and reported that the driver is ready. To decide on adoption, however, you need to determine what further materials to obtain beyond the fact that video is produced.

<details open>
<summary>Terms in this document: Sensor, Raw, libcamera, Format, and 18 more</summary>

- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **analog crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- **binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- **skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **pixel array**: The grid of all the pixels placed on the sensor. It also includes pixels that are not used in the image.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **bit depth**: The number of bits used to represent one pixel value.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **pixel rate**: The number of pixels per second used to calculate sensor output timing.
- **subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- **media link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Buffer**: Memory that holds the data of one captured image. The app and the camera take turns using it.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **Meson**: A build tool that configures the process of turning source code into executables and libraries. libcamera uses this tool to build and to run tests.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the Glossary.

</details>

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Checking the driver controls, per-sensor helper, tuning file, and actual modes separately can reveal preparation items that are easy to miss when an adoption decision is based on video output alone. |
| Applicability conditions | First confirm with the supplier whether the RAW sensor is handled as `CameraSensorRaw`, and define the target platform, libcamera version, and required resolution and frame rate. |
| Where to start | First, ask the driver supplier whether the six required controls, including `V4L2_CID_EXPOSURE`, and the region queries are supported, and what units the exposure values use. |
| Success criteria | Use the following as success criteria: on the target board, the returned output size and format match the request; the current analog crop readback and the binning/skipping confirmed from driver configuration data match the requirements; and the measured frame interval and image quality meet the defined requirements. |
| Next checks | If sensor initialization is rejected, send the log to the supplier and ask them to identify which control or region query is missing. |

[Start with the relevant section](#d1-vendor-driver-requirements)

## When attaching a sensor from the supported list to a new board

If you find the name of the sensor you want to adopt in the supported list, it is easy to expect that it will work right away on a new board. However, the list records the sensors that libcamera supports by manufacturer and model, not the integration results for any particular board.

| Manufacturer | Models in the list |
| --- | --- |
| Sony | `IMX214`, `IMX219`, `IMX258`, `IMX283`, `IMX290`, `IMX296`, `IMX327`, `IMX335`, `IMX415`, `IMX462`, `IMX477`, `IMX519`, `IMX708` |
| Omnivision | `OV2685`, `OV2740`, `OV4689`, `OV5640`, `OV5647`, `OV5670`, `OV5675`, `OV5693`, `OV7251`, `OV8858`, `OV8865`, `OV9281`, `OV13858`, `OV64A40` |
| On-Semi | `AR0144`, `AR0521` |
| ST-Microelectronics | `VD56G3` |
| Galaxy Core | `GC05A2`, `GC08A3` |

The official description says that a sensor can be used on supported platforms if the physical connection is handled correctly, while adding that integration work may be required. The list alone does not tell you the desired sensor modes, the state of image quality tuning, or whether it has been verified on the target platform. The documentation notes that a sensor not in the list can also be added if the Linux kernel supports it, but the amount of work required must be checked separately.

Next, check each of these five items.

1. The physical connection between the sensor and the board
2. The control and area information provided by the kernel driver
3. The sensor-specific helper
4. The tuning file for the target platform
5. The required resolution and frame rate

## <a id="d1-vendor-driver-requirements"></a>When a driver that produces video is rejected during sensor initialization

If a kernel driver has output video from another program, you might expect that libcamera can use it too. However, in addition to the video format, libcamera must read exposure, gain, output timing, and area information from the driver.

The `CameraSensorRaw` implementation, which handles RAW sensors, checks the following six controls as mandatory.

| control | Purpose |
| --- | --- |
| `V4L2_CID_ANALOGUE_GAIN` | Analogue gain |
| `V4L2_CID_EXPOSURE` | Exposure |
| `V4L2_CID_HBLANK` | Horizontal blanking |
| `V4L2_CID_VBLANK` | Vertical blanking |
| `V4L2_CID_PIXEL_RATE` | Pixel rate |
| `V4L2_CID_CAMERA_ORIENTATION` | Camera placement information |

If even one is missing, it returns an error and the log records a notice that the kernel driver needs to be fixed. This implementation also fails if it cannot read the pixel array's default crop area or current crop area.

Reading only the driver requirements document can lead to a different judgment. The document classifies `V4L2_CID_CAMERA_ORIENTATION` and the Selection API as optional requirements, but `CameraSensorRaw` checks more strictly, as described above. In the other implementation, `CameraSensorLegacy`, `validateSensorDriver` logs a warning and sets an error value when the placement information is missing, and substitutes default values when it cannot read the areas. It was not confirmed whether this error value leads to a final initialization failure.

Passing the checks does not mean the values are correct. Exposure values must be in image line units, and a driver that does not follow this produces wrong results. The checks examined only look at whether a control exists and do not determine its unit.

Next, ask the driver supplier which sensor implementation path is used, whether the six controls and area queries are supported, and what the exposure unit is. If you need horizontal or vertical flipping, also check that the flip control is writable and that it correctly reports the change in Bayer arrangement.

### Driver checks in the RAW sensor implementation

If the area query or mandatory control check fails, sensor initialization does not proceed.

> Driver checks in the RAW sensor implementation  
> CameraSensorRaw · Query crop areas  
> Initializing  
> Query OK  
> Query failed  
> CameraSensorRaw · Check  
> mandatory controls  
> Area query OK  
> CameraSensorRaw · Init failed  
> Area query failed  
> All present  
> Any missing  
> CameraSensorRaw · Continue  
> init  
> All six controls present  
> CameraSensorRaw · Return  
> error  
> Control missing  
> If the area query or mandatory control check fails, sensor initialization  
> does not proceed.  
> v1 · CameraSensorRaw · Query crop areas  
> v1 → v2 · Query OK  
> v1 → v3 · Query failed  
> v2 · CameraSensorRaw · Check mandatory controls  
> v3 · CameraSensorRaw · Init failed  
> v2 → v4 · All present  
> v2 → v5 · Any missing  
> v4 · CameraSensorRaw · Continue init  
> v5 · CameraSensorRaw · Return error

## When the driver is ready but brightness and image quality differ from expectations

You might think integration is finished once all the mandatory controls are present. The existence of a control, the interpretation of its value, and image quality tuning are separate preparation items.

The control value for analogue gain is a gain code whose unit differs from sensor to sensor. Converting between this code and the actual multiplier requires a sensor-specific `CameraSensorHelper` implementation. For example, a driver code of 100 does not mean the gain is 100 times.

The tuning file is an item that must be checked separately to match the platform's image processing. The existence of a file used on one platform should not be taken to mean that another platform is ready. The material for this chapter did not confirm whether a helper is registered for each model, whether a tuning file exists, or how the system behaves when the file is missing.

| Check item | Evidence to request from the supplier |
| --- | --- |
| helper | Whether the sensor model is registered, and the gain conversion rule |
| tuning | A file matching the target platform and sensor model |
| Image quality | Results evaluated under the target lighting and mode |

Next, check the helper and tuning file by model name in the libcamera version you will use, and even if the file exists, evaluate image quality on the target board.

## Why the crop and binning you wrote are not guaranteed to take effect

If you specify crop and binning to meet product requirements, you might expect the sensor to operate with that combination. An application that knows the sensor well can write the bit depth, analog crop, binning, skipping, and output size into `SensorConfiguration`. However, the items you can write and the items the implementation actually uses differ in scope.

| Stage | Scope of checks confirmed |
| --- | --- |
| `SensorConfiguration`'s `isValid` | Checks that the bit depth, binning factors, and skipping increments are not 0 and that the output size is not empty. |
| `CameraSensorRaw`'s and `CameraSensorLegacy`'s `applyConfiguration` | After the checks above, selects formats with a matching bit depth and looks for an output size whose width and height are exactly equal. |

The analog crop is not checked. Binning and skipping are only checked for being nonzero and are not used when selecting a format or applying it to the sensor. Therefore, modes with the same output size are not distinguished at this stage even if their crop or binning differs. A true result from `isValid` also does not mean that the sensor supports that combination.

When the application does not specify a sensor configuration, the pipeline handler selects the mode. The rules confirmed in the code are as follows.

- Raspberry Pi takes the largest RAW stream as the reference, or, if there is no RAW stream, the default bit depth and the size of the largest output stream, and selects with `findBestFormat`.
- RkISP1 selects the sensor format after assigning paths. How the reference size, `accumulatedSensorSize`, is calculated was not confirmed.

See the sections "How Raspberry Pi validates the sensor format" and "How RkISP1 selects path formats and the sensor format". These rules were not verified by running on a real board, and other platforms were not confirmed.

Next, do not use the output size as the only approval criterion. Write the required field of view, crop, and downscaling method into the requirements, then ask the driver supplier for evidence of that mode.

### How a sensor configuration is applied as a format

Format selection matches the bit depth and output size, and does not reflect the analog crop or downscaling factors.

> How a sensor configuration is applied as a format  
> Sensor implementation · Basic validity check  
> Request configuration apply  
> Pass  
> Reject  
> Sensor implementation · Match  
> bit depth and output size  
> Valid  
> Sensor implementation · Return  
> -EINVAL: validity check  
> failed  
> Not valid  
> Match  
> Mismatch  
> Sensor implementation · Try  
> flip and format setup  
> Match found  
> Sensor implementation · Return  
> -EINVAL: no match  
> No match  
> Format selection matches the bit depth and output size, and does not  
> reflect the analog crop or downscaling factors.  
> v1 · Sensor implementation · Basic validity check  
> v1 → v2 · Pass  
> v1 → v3 · Reject  
> v2 · Sensor implementation · Match bit depth and output size  
> v3 · Sensor implementation · Return -EINVAL: validity check failed  
> v2 → v4 · Match  
> v2 → v5 · Mismatch  
> v4 · Sensor implementation · Try flip and format setup  
> v5 · Sensor implementation · Return -EINVAL: no match

## Why the output is 1920×1080 but the frame time differs

It is easy to expect that the same output resolution means the same frame rate. Frame time is determined by the total length, which includes blanking in addition to the visible pixels, and by the pixel rate.

The following are **assumed values** used to show the calculation method. They are not the specification or measured results of any particular sensor.

- analog crop: 3840×2160
- binning: 2 each horizontally and vertically
- skipping: 1 (no skipping)
- Separate digital crop: none
- Output size: 1920×1080
- Horizontal blanking: 280 pixels
- Vertical blanking: 45 lines
- pixel rate: 74,250,000 pixels per second

Because skipping and digital crop do not change the size, in this example the output size is the crop width and height each divided by 2.

- Output width = 3840 ÷ 2 = 1920
- Output height = 2160 ÷ 2 = 1080
- Total line length = 1920 + 280 = 2200 pixels
- Total frame length = 1080 + 45 = 1125 lines
- Frame time = 2200 × 1125 ÷ 74,250,000 = about 0.03333 s (33.33 ms)
- Frame rate = about 30 fps

The time for one line is 2200 ÷ 74,250,000 seconds, or about 29.63 µs. In a driver that expresses exposure as a number of lines, this value is the basis for interpreting exposure time. Even with the same output size, the result differs if the blanking or pixel rate differs.

`CameraSensorRaw`'s `sensorInfo` builds a range of total lengths from the minimum and maximum blanking values. This range is not the blanking currently in effect. Next, read the current `V4L2_CID_HBLANK`, `V4L2_CID_VBLANK`, and `V4L2_CID_PIXEL_RATE` values from the real device and recalculate.

### Frame time calculation for an assumed mode

This calculation assumes no separate digital crop and is not a result from a real device.

> Frame time calculation for an assumed mode  
> UML / Activity  
> Reviewer · Assume crop 3840×2160  
> Hypothetical values  
> \[Downscale\]  
> Reviewer · Compute output 1920×1080  
> binning 2, skipping 1  
> \[Add padding\]  
> Reviewer · Compute total 2200×1125  
> Blanking 280 and 45  
> \[Divide by pixel rate\]  
> Reviewer · Compute ≈33.33 ms  
> 74250000 pixels per second  
> This calculation assumes no separate digital crop and is not a result from  
> a real device.  
> v1 · Reviewer · Assume crop 3840×2160  
> v1 → v2 · Downscale  
> v2 · Reviewer · Compute output 1920×1080  
> v2 → v3 · Add padding  
> v3 · Reviewer · Compute total 2200×1125  
> v3 → v4 · Divide by pixel rate  
> v4 · Reviewer · Compute ≈33.33 ms

## When validation passes but applying the configuration fails

You might expect a configuration that passed `validate` to succeed in `configure` as well. The two stages do different things.

`Camera`'s `configure` checks the access state and calls `validate`. If the result is not `Valid`, it returns `-EINVAL` even in the `Adjusted` case. If the pipeline handler's `configure`, called after that, fails, its error value is passed through unchanged.

The sensor implementation also differs between trial and application. `tryFormat` only tries the subdev format. `setFormat` first sets the supported flip controls and then applies the format. It can therefore fail on a flip setting that was not included in the trial. Even if applying the format fails, `setFormat` does not restore the flip values it changed earlier. It was not confirmed whether the caller recovers them.

A successful return also does not mean that the request and the result are the same. The driver can return a changed size and format code, and `applyConfiguration` returns success without comparing these values against the request again. Flipping can also change the Bayer arrangement order.

The above are risks based on the order confirmed in the code. A case where the trial succeeds and the application fails was not reproduced. `applyConfiguration` itself does not call `tryFormat`. The validation and application order of RkISP1 and Raspberry Pi was confirmed in the code but not run on a real board, and other platforms were not confirmed.

On these two platforms, a failed application can leave the following side effects.

- RkISP1 sets up links before the sensor. No code that reverts the links is visible in `configure`, even if the sensor stage fails. If a path stage fails, the sensor and ISP settings have already been applied. See the section "What remains when application fails on RkISP1".
- Raspberry Pi frees buffers and clears the `External` stream flag before configuring the sensor. No code that restores them after a failure was found in the confirmed scope. See the section "What remains when application fails on Raspberry Pi".

Next, use the failure log to determine which stage failed (`validate`, flip setting, or format setting), and even on success, compare the returned size and format with the requested values.

### Applying configuration after validation

Even after validation passes, the pipeline apply stage can return a separate error.

> Applying configuration after validation  
> Camera · Call validate  
> Access state check passed  
> Valid  
> Any other result  
> Camera · Call pipeline  
> configure  
> Result is Valid  
> Camera · Return -EINVAL  
> Result is not Valid  
> Apply failed  
> Camera · Return apply error  
> Pipeline fails  
> Even after validation passes, the pipeline apply stage can return a  
> separate error.  
> v1 · Camera · Call validate  
> v1 → v2 · Valid  
> v1 → v3 · Any other result  
> v2 · Camera · Call pipeline configure  
> v3 · Camera · Return -EINVAL  
> v2 → v4 · Apply failed  
> v4 · Camera · Return apply error

## Order for comparing calculated values with a real device

When the calculation gave 30 fps but the device shows a different value, it is easy to suspect the formula first. You should first check that the conditions used in the calculation were actually applied to the device.

1. Record the requested bit depth, crop, binning/skipping, and output size.
2. Record the output size and format code returned after application.
3. Read the current analog crop. Check binning/skipping separately in the driver configuration material.
4. Read the current horizontal and vertical blanking and the pixel rate, then recalculate the frame time.
5. Measure the interval between consecutive frames and compare it with the calculated value.

If there is a difference, compare the records starting from the earliest step. If the crop or downscaling method differs from the request, the field of view can differ, and if the blanking or pixel rate differs, the frame time differs. Also recording conditions that can affect frame length, such as exposure settings, helps narrow down the cause.

**The scope of what this chapter confirmed is limited.** In the Meson run on WSL, the `bayer-format` test was `OK` and the `camera-sensor` test was SKIP (exit value 77). SKIP is not a pass. The `camera-sensor` test is written to be skipped when there is no `vimc` device, but the reason it was skipped this time was not confirmed from the log. This test code also contains no call to `applyConfiguration`.

Real boards, sensor modes, platform configuration, flipping, frame time, and image quality were not verified. The order above is therefore a checking procedure to perform at adoption, not the result of having performed it.

### Comparing the actual device with calculated values

This is the comparison order to follow during adoption, not a result obtained on a real board in this chapter.

> Comparing the actual device with calculated values  
> UML / Activity  
> Reviewer · Record requested values  
> After mode selection  
> \[After apply\]  
> Reviewer · Check applied format and regions  
> Configure succeeded  
> \[Check conditions\]  
> Reviewer · Calculate from current timing  
> values  
> After format check  
> \[Compare with measurement\]  
> Reviewer · Measure and compare frame  
> interval  
> During video output  
> This is the comparison order to follow during adoption, not a result  
> obtained on a real board in this chapter.  
> v1 · Reviewer · Record requested values  
> v1 → v2 · After apply  
> v2 · Reviewer · Check applied format and regions  
> v2 → v3 · Check conditions  
> v3 · Reviewer · Calculate from current timing values  
> v3 → v4 · Compare with measurement  
> v4 · Reviewer · Measure and compare frame interval
