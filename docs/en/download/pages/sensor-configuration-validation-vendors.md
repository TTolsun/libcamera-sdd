# Sensor Support Conditions and Setup Failure Checks for New Boards

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A sensor adoption review checks whether preparations are in place to use a sensor, the part that turns light into image data, on a new board. Through this review, you can determine what material you need to receive besides image output, and what checks remain before you decide on adoption.

<details open>
<summary>Terms in this document: Sensor, libcamera, Kernel, Format, and 20 more</summary>

- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **pixel array**: The grid of all the pixels placed on the sensor. It also includes pixels that are not used in the image.
- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- **bit depth**: The number of bits used to represent one pixel value.
- **analog crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- **skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- **Field of view**: The extent of the scene that the camera captures at one time. Reading only part of the Sensor narrows this extent.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **pixel rate**: The number of pixels per second used to calculate sensor output timing.
- **subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- **media link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Buffer**: Memory that holds the data of one captured image. The app and the camera take turns using it.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **Meson**: A build tool that configures the process of turning source code into executables and libraries. libcamera uses this tool to build and to run tests.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the Glossary.

</details>

## What you need for the adoption decision, and the order of checks

This section explains the items to prepare for an adoption decision, how those items relate, and the order in which to check them.

libcamera is an open source library that handles cameras with complex structures in environments such as Linux. The Kernel is the central part of an operating system, and it operates the hardware through drivers. Therefore, to use a Sensor, you first need a Kernel Sensor driver.

libcamera reads from the driver the image size and the Format, which is the way the image is represented. It also reads or changes setting items called controls. It must also read the area information that tells which part of the Sensor is used.

Even when the driver is ready, you must check two things separately. One is a component called a helper, which interprets setting values that differ from sensor to sensor. The other is a tuning file, which holds values that adjust image processing. Check the tuning file per platform. A platform here means the chip, the board, and the drivers on it, taken together.

Finally, check the sensor mode. A sensor mode is an operating combination that determines which area the sensor reads, and at what size and in what way it outputs images. See whether this mode provides the resolution you need (the number of horizontal and vertical pixels in an image) and the frame rate you need (the number of images output per second). A pixel is one of the dots that make up an image.

The check order is as follows.

1. Check the physical connection between the sensor and the board.
2. Check the controls and region information provided by the kernel driver.
3. Check the sensor-specific helper.
4. Check the tuning file for the target platform.
5. Check the required resolution and frame rate.

## Meaning and limits of the support list

This section explains what you can conclude when a sensor name is in the support list.

The support list lists the sensors that libcamera supports, by manufacturer and model. It does not list the results of integration on specific boards.

In the table below, find the manufacturer in the left column, and find the model name of the sensor you want to adopt in the right column.

| Manufacturer | Models in the list |
| --- | --- |
| Sony | `IMX214`, `IMX219`, `IMX258`, `IMX283`, `IMX290`, `IMX296`, `IMX327`, `IMX335`, `IMX415`, `IMX462`, `IMX477`, `IMX519`, `IMX708` |
| Omnivision | `OV2685`, `OV2740`, `OV4689`, `OV5640`, `OV5647`, `OV5670`, `OV5675`, `OV5693`, `OV7251`, `OV8858`, `OV8865`, `OV9281`, `OV13858`, `OV64A40` |
| On-Semi | `AR0144`, `AR0521` |
| ST-Microelectronics | `VD56G3` |
| Galaxy Core | `GC05A2`, `GC08A3` |

According to the official description, it can be used on supported platforms if the physical connection is handled correctly. However, the description also says that integration work may be needed.

So even if a name is in the list, you cannot know the following three things.

- Desired sensor mode
- State of the tuning that adjusts image quality
- Whether it has been verified on the target platform

Please review each of the five items in the previous section.

The guidance says that a sensor not in the list can also be added if the Linux kernel supports it. You must check the required amount of work separately.

## <a id="d1-vendor-driver-requirements"></a>Driver checks and rejection of sensor initialization

This section explains how to judge whether a driver provides the information that libcamera needs for sensor initialization. Even if a driver has produced images with another program, libcamera must read more information than just the format.

The required information includes exposure and gain. Exposure is a setting for the time during which the Sensor receives light, and gain is a setting for the factor by which the Sensor signal is amplified.

Information about output timing is also needed. Horizontal blanking is the length added after the visible pixels in a line, and vertical blanking is the number of lines added after the visible lines in a frame. The pixel rate is the number of pixels per second used in timing calculations. Placement information is a value that tells where the camera is located on the device.

In the region information, the pixel array is the grid of all pixels on the sensor. The crop region is a rectangular area cut out of that grid for use.

RAW is Sensor data before it passes through the image processing unit. `CameraSensorRaw`, the implementation that handles RAW Sensors, requires and checks the six controls below. The left column of the table is the name of the control, and the right column is its use.

| control | Purpose |
| --- | --- |
| `V4L2_CID_ANALOGUE_GAIN` | Analogue gain |
| `V4L2_CID_EXPOSURE` | Exposure |
| `V4L2_CID_HBLANK` | Horizontal blanking |
| `V4L2_CID_VBLANK` | Vertical blanking |
| `V4L2_CID_PIXEL_RATE` | Pixel rate |
| `V4L2_CID_CAMERA_ORIENTATION` | Camera placement information |

Normally, `CameraSensorRaw` reads the default crop region and the current crop region, checks all six controls, and then proceeds with the next initialization.

If even one control is missing, it returns an error, and a message saying that the Kernel driver needs to be fixed is left in the log (a record of its operation that a program leaves). It also fails if either of the two crop areas cannot be read.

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

Please confirm the following with the driver supplier.

- Which sensor implementation path is used
- Whether the six controls and region queries are supported
- What the unit of the exposure value is

The exposure value must be in units of image lines, that is, the number of lines in the image. A driver that does not follow this produces wrong results. The check that was examined only looks at whether the control exists and does not determine the unit, so passing the check does not mean the value is correct.

This chapter does not cover how to query controls and regions directly.

If you need horizontal or vertical flipping, there is more to check. It must be possible to write values to the flip controls. Also, if flipping changes the Bayer pattern, which is the order in which color pixels are arranged in a RAW sensor, the driver must report that change correctly.

The documentation and the implementation differ. The driver requirements document classifies `V4L2_CID_CAMERA_ORIENTATION` and the Selection API as optional requirements. The Selection API is an interface for querying or setting rectangular areas such as a crop. As described above, `CameraSensorRaw` checks more strictly than the document.

The other implementation, `CameraSensorLegacy`, logs a warning and sets an error value if there is no camera placement information when it checks the driver. If it cannot read a region, it substitutes a default value. Whether this error value leads to a final initialization failure could not be checked.

## Preparing gain conversion and image quality tuning

This section explains what to prepare for brightness and image quality beyond the mandatory controls. Having a control, interpreting its value correctly, and tuning image quality are separate preparation items.

The control value for analogue gain is called the gain code, and its unit differs from sensor to sensor. For example, a code of 100 does not mean a gain of 100 times. Converting between the code and the actual multiplier requires `CameraSensorHelper`, the sensor-specific helper implementation.

The tuning file must be checked separately to match the image processing of the platform. Having a file that is used on one platform does not mean that preparation for another platform is complete.

In the table below, the left column lists the items to review, and the right column lists the material to request from the supplier.

| Check item | Evidence to request from the supplier |
| --- | --- |
| helper | Whether the sensor model is registered, and the gain conversion rule |
| tuning | A file matching the target platform and sensor model |
| Image quality | Results evaluated under the target lighting and mode |

In the libcamera version you will use, check for the helper and the tuning file by sensor model name. Even if the file exists, you must evaluate image quality on the target board. This chapter does not cover the specific methods for checking and evaluation.

With the material for this chapter, we could not verify whether per-model helpers are registered, whether tuning files exist, or what happens when a file is missing.

## How far crop and binning requests are reflected

This section explains whether you can assume that the requested sensor mode is selected as is.

An application that knows the sensor well can write sensor mode conditions in a set of settings called `SensorConfiguration`. The items it can specify are as follows.

- bit depth: The number of bits that represent one pixel value.
- analog crop: Selecting which part of the Sensor's pixels to read out.
- binning: A method that reduces the image size by averaging or summing the values of adjacent pixels of the same color.
- skipping: A method that reduces the size by not reading some adjacent pixels and skipping over them.
- Output size: the width and height of the image that the sensor outputs.

Not every item you can write down is used in the actual selection. In the table below, the left column is the check stage, and the right column is the scope of checks confirmed at that stage. `CameraSensorLegacy` is a different sensor implementation from `CameraSensorRaw`.

| Stage | Scope of checks confirmed |
| --- | --- |
| `SensorConfiguration`'s `isValid` | Checks that the bit depth, binning factors, and skipping increments are not 0 and that the output size is not empty. |
| `CameraSensorRaw`'s and `CameraSensorLegacy`'s `applyConfiguration` | After the checks above, selects formats with a matching bit depth and looks for an output size whose width and height are exactly equal. |

If there is a properly matching format, the sensor implementation attempts to set the flips and the format. If the basic checks fail or there is no matching format, it returns `-EINVAL`. This value is an error meaning that the passed value or request is invalid.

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

The analog crop is not checked. Binning and skipping are only checked for being nonzero and are not used when selecting a format or applying it to the sensor. Therefore, modes with the same output size are not distinguished at this stage even if their crop or binning differs. A true result from `isValid` also does not mean that the sensor supports that combination.

Therefore, do not use only the output size as the approval criterion. Write the required field of view (the extent of the scene captured at once), crop, and downscaling method in the requirements. Then ask the driver supplier for the evidence for that mode.

If the application does not specify a sensor configuration, the pipeline handler, which is responsible for handling each type of device, chooses the mode. The rules confirmed in the code differ by platform.

Raspberry Pi uses the largest RAW output as the reference. If there is no RAW output, it uses the default bit depth and the size of the largest output as the reference. The function that selects a Format based on this reference is `findBestFormat`.

RkISP1 is the name of the image processing unit (ISP) included in some Rockchip chips and others, and of its driver. libcamera has a pipeline handler of the same name that handles this ISP. This RkISP1 pipeline handler selects the Sensor Format after it assigns the paths through which the video will be output. How it calculates the reference size at this point could not be checked.

These two rules have not been confirmed by running them on a real board. Other platforms could not be checked.

## Values that determine frame time

This section explains whether modes with the same output size can be assumed to have the same frame rate.

A frame is a single image, and the frame time is the time it takes to output one. The frame time is determined by the total length, including blanking in addition to the visible pixels, and by the pixel rate. The pixel rate is the number of pixels per second described earlier.

The following are **assumed values** to show the calculation method, and are not the specifications or measurement results of a particular Sensor. Digital crop means cutting out a part of the downscaled image again.

- analog crop: 3840×2160
- binning: 2 each horizontally and vertically
- skipping: 1 (no skipping)
- No separate digital crop is applied.
- Output size: 1920×1080
- Horizontal blanking: 280 pixels
- Vertical blanking: 45 lines
- pixel rate: 74,250,000 pixels per second

In this example, skipping and digital crop do not change the size. So the output size is the crop width and height, each divided by 2.

- Output width = 3840 ÷ 2 = 1920
- Output height = 2160 ÷ 2 = 1080
- Total line length = 1920 + 280 = 2200 pixels
- Total frame length = 1080 + 45 = 1125 lines
- Frame time = 2200 × 1125 ÷ 74,250,000 = about 0.03333 s (33.33 ms)
- Frame rate = about 30 fps

Here, fps means the number of frames per second.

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

The time for one line is 2200 ÷ 74,250,000 seconds, or about 29.63 µs. In a driver that expresses exposure as a number of lines, this value is the basis for interpreting exposure time. Even with the same output size, the result differs if the blanking or pixel rate differs.

So read the current `V4L2_CID_HBLANK`, `V4L2_CID_VBLANK`, and `V4L2_CID_PIXEL_RATE` values on the real device and calculate again. This chapter does not cover how to read the values.

When `CameraSensorRaw` builds the Sensor's timing information, it makes the range of the total length from the minimum and maximum blanking values. This range is not the blanking that is currently applied.

## Passing configuration validation and failing to apply it

This section explains whether a result that passed configuration validation can be regarded as successfully applied.

`Camera` is the object that handles a camera in libcamera. `validate` is the step that validates the configuration, and `configure` is the step that applies the configuration.

`configure` of `Camera` checks the access state and calls `validate`. The validation results include `Valid`, meaning valid as is, and `Adjusted`, meaning values were adjusted. If the result is not `Valid`, it returns `-EINVAL`, even in the case of `Adjusted`.

If it is `Valid`, it then calls `configure` of the pipeline handler. If this fails, that error value is passed on as is.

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

The sensor implementation also differs between trying and applying. A subdev is a device that exposes a part of a video device, such as a sensor, so that a program can control it separately. The try function `tryFormat` tries only the subdev format.

The apply function `setFormat` first sets the supported flip controls and then applies the format. So it can fail with a flip setting that was not included in the test. Even if applying the format fails, `setFormat` does not restore the flip values it changed earlier. We could not verify whether the caller restores them.

A success return also does not mean that the result matches the request. The driver can return a changed size and format code (a value that indicates the data format). `applyConfiguration`, which applies the sensor configuration, does not compare these values with the request again and returns success. The Bayer pattern order can also differ depending on flipping.

If it fails, use the log to determine at which stage it failed: `validate`, flip setting, or format setting. Even if it succeeds, compare the returned size and format with the requested values.

The above is a risk based on the order confirmed in the code. It is not a reproduced case where the test succeeds and applying fails. `applyConfiguration` itself does not call `tryFormat`.

The validation and apply order of RkISP1 and Raspberry Pi was checked in the code, but it was not run on actual boards. Other platforms could not be checked. On these two platforms, a failed apply can leave the following side effects.

The RkISP1 pipeline handler sets up the links before the Sensor. A link is a connection between one device and another. Even if the Sensor step fails, no code that reverts the links is visible in `configure`. If a failure occurs in the step that configures the video output path, the Sensor and ISP have already been configured.

Raspberry Pi releases the Buffers (memory that holds the data of one image) before it configures the Sensor. It also clears the `External` mark that was attached to the video outputs. There is no code in the checked scope that restores these after a failure.

## Comparing calculated values with the actual device

This section explains what to check, and in what order, when the calculated frame time differs from the value on the actual device. Before doubting the formula, first check that the conditions used in the calculation were actually applied to the device.

1. Record the requested bit depth, crop, binning/skipping, and output size.
2. Record the output size and format code returned after application.
3. Read the current analog crop. Check binning/skipping separately in the driver configuration material.
4. Read the current horizontal and vertical blanking and the pixel rate, then recalculate the frame time.
5. Measure the interval between consecutive frames and compare it with the calculated value.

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

If there is a difference, compare the records starting from the earlier stages. If the crop or downscaling method differs from the request, the field of view can differ. If the blanking or pixel rate differs, the frame time changes. Also recording conditions that can affect frame length, such as exposure settings, helps narrow down the cause.

This chapter does not cover the specific way to read the values and measure the intervals.

**The scope of what this chapter confirmed is limited.** The tests were run in WSL, a feature that runs a Linux environment on Windows. The `bayer-format` test, run with the build tool Meson, was `OK`.

The `camera-sensor` test was SKIP (exit value 77), and SKIP is not a pass. This test is written to be skipped if `vimc`, a virtual device used for testing without a real camera, is not present. However, the cause of this skip was not checked in the log. This test code also has no `applyConfiguration` call.

The real board, sensor modes, platform settings, flipping, frame time, and image quality have not been verified. So the order above is a checking procedure to carry out during adoption, not the result of having carried it out.

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Checking the driver controls, per-sensor helper, tuning file, and actual modes separately can reveal preparation items that are easy to miss when an adoption decision is based on video output alone. |
| Applicability conditions | First confirm with the supplier whether the RAW sensor is handled as `CameraSensorRaw`, and define the target platform, libcamera version, and required resolution and frame rate. |
| Where to start | First, ask the driver supplier whether the six required controls, including `V4L2_CID_EXPOSURE`, and the region queries are supported, and what units the exposure values use. |
| Success criteria | Use the following as success criteria: on the target board, the returned output size and format match the request; the current analog crop readback and the binning/skipping confirmed from driver configuration data match the requirements; and the measured frame interval and image quality meet the defined requirements. |
| Next checks | If sensor initialization is rejected, send the log to the supplier and ask them to identify which control or region query is missing. |

[Start with the relevant section](#d1-vendor-driver-requirements)
