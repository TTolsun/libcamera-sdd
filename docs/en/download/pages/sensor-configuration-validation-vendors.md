# Sensor support conditions and setup failure checks for new boards

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Even if a sensor produces images on a new board, it may not yet deliver the required field of view and frame interval. Before deciding to adopt it, review the driver and sensor documentation and test the required mode on the target board.

<details open>
<summary>Terms in this document: Sensor, Field of view, binning, skipping, and 16 more</summary>

- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Field of View**: The extent of the scene that the camera captures at one time. Reading only part of the Sensor narrows this extent.
- **Binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- **Skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **Pixel Array**: The grid of all the pixels placed on the sensor. It also includes pixels that are not used in the image.
- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Bit Depth**: The number of bits used to represent one pixel value.
- **Analog Crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Pixel Rate**: The number of pixels per second used to calculate sensor output timing.
- **Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

The same output size can yield different fields of view when the actual readout regions differ. Binning and skipping reduce size while preserving the field of view. The current sensor configuration implementation ignores crop and subsampling when calculating size, so do not assume the requested values were applied; check the actual region on the target board. To assess the requirements, also compare the frame time calculated from the current blanking values and pixel rate with the measured frame interval.

**What should I check if the calculated frame interval differs from the measured value?**

[From Camera Discovery to Capture Start · Apply config](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [From request records to frame interval measurement](#d1-fig-vendor-device-comparison)

[Flip control failure between format testing and application, and the format returned after application](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-developers.html#developer-try-versus-set-format)

## Readiness items and check order for sensor adoption

This section explains the preparation items needed for the adoption decision, the relationships between the items, and the order of checking them.

Using a sensor requires a kernel driver that controls the hardware. Check whether libcamera can read the format, which describes the image size and data representation, and the controls, which are configuration settings, from the driver. Also check whether the driver supports the Selection API for sensor region information.

Even when the driver is ready, two things must be checked separately. The first is a component called the helper, which interprets setting values that differ from Sensor to Sensor.

The second is the tuning file, which contains values that adjust image processing. Check the tuning file for each Platform. Platform is a term that refers collectively to the chip, the board, and the drivers on them.

Finally, check the Sensor mode. A Sensor mode is an operating combination that determines which region the Sensor reads and at what size and in what way it outputs images.

What to check in a Sensor mode is whether it delivers the required resolution and frame rate. The resolution is the number of pixels across and down an image, and a pixel is a single dot that makes up the image. The frame rate is the number of images output per second.

The check order is as follows.

1. Check the physical connection between the sensor and the board.
2. Check the controls and region information provided by the kernel driver.
3. Check the sensor-specific helper.
4. Check the tuning file for the target platform.
5. Check the required resolution and frame rate.

## Scope of the supported sensor list

This section explains what you can conclude when a sensor name is in the support list.

The support list records the Sensors that libcamera supports, by manufacturer and model. It is not a list of integration results on a particular board.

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

Even if you find the name in the list, check each of the five inspection items above.

The guidance says that Sensors not on the list can also be added if the Linux Kernel supports them. The amount of work required in that case must be checked separately.

## <a id="d1-vendor-driver-requirements"></a>Missing driver information and sensor initialization failure

This section explains how to determine whether the driver provides the information that libcamera needs to initialize the Sensor. Even a driver that has produced images with another program cannot be assumed to be safe. This is because libcamera has to read more information than just the Format.

The required information includes exposure and gain. Exposure is the setting for how long the Sensor receives light. Gain is the setting for the factor by which the Sensor signal is amplified.

Information about output timing is also needed. Horizontal blanking is the length added after the visible pixels in one line. Vertical blanking is the number of lines added after the visible lines in one image. The pixel rate is the number of pixels per second used in timing calculations.

The placement information is a value that tells where on the device the camera is mounted.

In the region information, the pixel array is the grid of all pixels on the sensor. The crop region is a rectangular area cut out of that grid for use.

RAW is Sensor data before it passes through an image processing unit. The implementation that handles RAW Sensors is `CameraSensorRaw`, and it requires the six controls below as a mandatory check. The left column of the table is the name of each control, and the right column is what that control is used for.

| control | Purpose |
| --- | --- |
| `V4L2_CID_ANALOGUE_GAIN` | Analogue gain |
| `V4L2_CID_EXPOSURE` | Exposure |
| `V4L2_CID_HBLANK` | Horizontal blanking |
| `V4L2_CID_VBLANK` | Vertical blanking |
| `V4L2_CID_PIXEL_RATE` | Pixel rate |
| `V4L2_CID_CAMERA_ORIENTATION` | Camera placement information |

If everything is normal, `CameraSensorRaw` reads the default crop area and the current crop area. Then, after checking all six controls, it proceeds with the next initialization.

If even one control is missing, an error is returned. In this case, a message saying that the Kernel driver needs to be fixed is left in the log. A log is a record of operations that a program leaves. Initialization also fails if either of the two crop regions cannot be read.

### RAW sensor crop query and control checks

If the area query or mandatory control check fails, sensor initialization does not proceed.

> RAW sensor crop query and control checks  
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

The unit of the exposure value must be image lines, that is, a number of lines in the image. A driver that does not follow this produces wrong results. The check above only looks at whether the control exists and does not determine its unit. Therefore, passing the check does not mean that the value is correct.

If you need to flip the image vertically or horizontally, there is more to check. It must be possible to write values to the flip controls.

The order in which color pixels are arranged on a RAW Sensor is called the Bayer pattern. If flipping changes this pattern, the driver must report the change correctly.

There is a difference between the documentation and the implementation. The driver requirements document classifies `V4L2_CID_CAMERA_ORIENTATION` and the Selection API as optional requirements. The Selection API is an interface for querying or setting rectangular areas such as the crop. However, `CameraSensorRaw` checks more strictly than the document, as described above.

There is also another kind of Sensor implementation, called `CameraSensorLegacy`. If the driver has no placement information, this implementation logs a warning and sets an error value. If it cannot read the areas, it substitutes default values.

## Sensor-specific gain conversion and platform-specific tuning

This section explains what to prepare for brightness and image quality beyond the mandatory controls. Having a control, interpreting its value correctly, and tuning image quality are separate preparation items.

The control value for analogue gain is called the gain code, and its unit differs from Sensor to Sensor. For example, a code of 100 does not mean that the gain is 100 times.

Converting between a code and the actual gain requires a Sensor-specific helper. In the code, the name of this component is `CameraSensorHelper`.

The tuning file must be checked separately to match the image processing of the platform. Having a file that is used on one platform does not mean that preparation for another platform is complete.

In the table below, the left column lists the items to review, and the right column lists the material to request from the supplier.

| Check item | Evidence to request from the supplier |
| --- | --- |
| helper | Whether the sensor model is registered, and the gain conversion rule |
| tuning | A file matching the target platform and sensor model |
| Image quality | Results evaluated under the target lighting and mode |

Check for the helper and the tuning file by Sensor model name in the libcamera version you will use. Even if the files exist, you must evaluate image quality on the target board.

## Effective scope of sensor mode requests

This section explains whether you can assume that the requested sensor mode is selected as is.

An application can write conditions for the Sensor mode in a group of settings called `SensorConfiguration`. This is a method for applications that know the Sensor well. The items that can be written are as follows.

- bit depth: The number of bits that represent one pixel value.
- analog crop: Selecting which part of the Sensor's pixels to read out.
- binning: A method that reduces the image size by averaging or summing the values of adjacent pixels of the same color.
- skipping: A method that reduces the size by not reading some adjacent pixels and skipping over them.
- Output size: the width and height of the image that the sensor outputs.

Not all of the items you write are used in the actual selection. First, `isValid` of `SensorConfiguration` performs a basic check. This check looks at whether the bit depth, binning factors and skipping increments are non-zero and whether the output size is not empty.

Next, `applyConfiguration` of the Sensor implementation applies the configuration. Both `CameraSensorRaw` and `CameraSensorLegacy` select a Format with a matching bit depth after basic checks. They then look for a Format whose width and height exactly match the output size.

If there is a properly matching format, the sensor implementation attempts to set the flips and the format. If the basic checks fail or there is no matching format, it returns `-EINVAL`. This value is an error meaning that the passed value or request is invalid.

### Bit depth and size matching to apply format

Format selection matches the bit depth and output size, and does not reflect the analog crop or downscaling factors.

> Bit depth and size matching to apply format  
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

The analog crop is not checked. Binning and skipping are only checked for being nonzero, and they are not used when selecting a Format or applying it to the Sensor.

Therefore, modes with the same output size are not distinguished at this step, even if their crop or binning differs. A result where `isValid` is true also does not mean that the Sensor supports that combination.

So do not use the output size as the only acceptance criterion. Write the required Field of view, crop, and downscaling method in your requirements. The Field of view is the extent of the scene that the camera captures at once. Then ask the driver supplier for evidence about that mode.

If the application does not specify a Sensor configuration, the pipeline handler chooses the mode. The pipeline handler is a component that takes care of the processing for each kind of device, and the selection rules differ by Platform.

Raspberry Pi uses the largest RAW output as the reference. If there is no RAW output, it uses the default bit depth and the size of the largest output as the reference. The function that selects a Format based on this reference is `findBestFormat`.

RkISP1 is the name of an ISP, and of its driver, found in some Rockchip chips and other hardware. An ISP is a processing unit that turns raw Sensor data into usable images. In libcamera, the pipeline handler of the same name is in charge of this ISP. This handler selects the Sensor Format after it assigns the paths through which images will be output.

## Frame time from blanking and pixel rate

This section explains whether modes with the same output size can be assumed to have the same frame rate.

A frame is a single image, and the frame time is the time it takes to output one image. The frame time is determined by the total length, which is the visible pixels plus the blanking, and by the pixel rate. The pixel rate is the one explained earlier.

The following are **assumed values** to show the calculation method, and are not the specifications or measurement results of any particular Sensor. The digital crop in the list means cutting out a part of the downscaled image again.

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

fps means the number of frames per second.

### Frame time for assumed crop and binning mode

This calculation assumes that there is no separate digital crop.

> Frame time for assumed crop and binning mode  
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
> This calculation assumes no separate digital crop.  
> v1 · Reviewer · Assume crop 3840×2160  
> v1 → v2 · Downscale  
> v2 · Reviewer · Compute output 1920×1080  
> v2 → v3 · Add padding  
> v3 · Reviewer · Compute total 2200×1125  
> v3 → v4 · Divide by pixel rate  
> v4 · Reviewer · Compute ≈33.33 ms

The time for one line is 2200 ÷ 74,250,000 seconds, or about 29.63 µs. In a driver that expresses exposure as a number of lines, this value is the basis for interpreting exposure time. Even with the same output size, the result differs if the blanking or pixel rate differs.

Therefore, read the current `V4L2_CID_HBLANK`, `V4L2_CID_VBLANK`, and `V4L2_CID_PIXEL_RATE` values from the actual device and calculate again.

Take care when reading the Sensor timing information that `CameraSensorRaw` creates. The total length range in this information is built from the minimum and maximum blanking values. It does not represent the blanking currently in effect.

## Differences between validation success and applied results

This section explains whether a result that passed configuration validation can be regarded as successfully applied.

`Camera` is the object that handles a camera in libcamera. Configuration handling has a `validate` step that validates the configuration. The step that applies the validated configuration is `configure`.

`configure` of `Camera` checks the access state and calls `validate`. The validation results include `Valid`, meaning valid as is, and `Adjusted`, meaning values were adjusted. If the result is not `Valid`, it returns `-EINVAL`, even in the case of `Adjusted`.

If it is `Valid`, it then calls `configure` of the pipeline handler. If this fails, that error value is passed on as is.

### Camera validation and pipeline apply errors

Even after validation passes, the pipeline apply stage can return a separate error.

> Camera validation and pipeline apply errors  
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

Even if a format test passes, application can fail while setting flip controls. If format application fails afterward, the changed flip values may remain, so check the state after failure on the target board as well.

A successful return also does not mean that the request and the result are the same. The driver may change the size and the format code before returning them. The format code is a value that indicates the data format.

`applyConfiguration`, which applies the Sensor configuration, returns success without comparing the returned values with the request again. The Bayer arrangement order may also change depending on flipping.

If it fails, use the log to determine at which stage it failed: `validate`, flip setting, or format setting. Even if it succeeds, compare the returned size and format with the requested values.

On some Platforms, side effects may remain after applying fails.

The RkISP1 pipeline handler configures the links before the Sensor. A link is a connection between one device and another. No code that reverts the links is visible in `configure`, so the changed links may remain if the Sensor step fails. If a failure occurs in the step that configures a video output path, the Sensor and ISP have already been configured.

Raspberry Pi releases the Buffers before it configures the Sensor. A Buffer is memory that holds the data of one image. It also clears the `External` mark that was attached to the video outputs. No code that restores these after a failure is visible, so the released and cleared state may remain.

## Measured checks of applied settings and frame time

This section explains what to check, and in what order, when the calculated frame time differs from the value on the actual device. Before doubting the formula, first check that the conditions used in the calculation were actually applied to the device.

1. Record the requested bit depth, crop, binning/skipping, and output size.
2. Record the output size and format code returned after application.
3. Read the current analog crop. Check binning/skipping separately in the driver configuration material.
4. Read the current horizontal and vertical blanking and the pixel rate, then recalculate the frame time.
5. Measure the interval between consecutive frames and compare it with the calculated value.

### <a id="d1-fig-vendor-device-comparison"></a>From request records to frame interval measurement

This is the order of comparison to perform during adoption.

Check the requested values and the applied format and regions, then recalculate using the current timing values. Measure the frame interval during video output and compare it with the calculation.

> From request records to frame interval measurement  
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
> This is the comparison order to follow during adoption.  
> v1 · Reviewer · Record requested values  
> v1 → v2 · After apply  
> v2 · Reviewer · Check applied format and regions  
> v2 → v3 · Check conditions  
> v3 · Reviewer · Calculate from current timing values  
> v3 → v4 · Compare with measurement  
> v4 · Reviewer · Measure and compare frame interval

If there is a difference, please compare the records starting from the earlier stages. If the crop or the downscaling method differs from the request, the Field of view may change. If the blanking or the pixel rate differs, the frame time changes.

Also recording conditions that can affect the frame length, such as the exposure setting, helps narrow down the cause.

The `camera-sensor` test in libcamera cannot be used as evidence to confirm that the Sensor configuration is applied. This is because the test code has no `applyConfiguration` call. Therefore, confirm that the Sensor configuration is applied on the target board, following the order above.

## Conditions and success criteria for sensor adoption

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Checking the driver controls, per-sensor helper, tuning file, and actual modes separately can reveal preparation items that are easy to miss when an adoption decision is based on video output alone. |
| Applicability conditions | First confirm with the supplier whether the RAW sensor is handled as `CameraSensorRaw`, and define the target platform, libcamera version, and required resolution and frame rate. |
| Where to start | First, ask the driver supplier whether the six required controls, including `V4L2_CID_EXPOSURE`, and the region queries are supported, and what units the exposure values use. |
| Success criteria | Use the following as success criteria: on the target board, the returned output size and format match the request; the current analog crop readback and the binning/skipping confirmed from driver configuration data match the requirements; and the measured frame interval and image quality meet the defined requirements. |
| Next checks | If sensor initialization is rejected, send the log to the supplier and ask them to identify which control or region query is missing. |

[Start with the relevant section](#d1-vendor-driver-requirements)
