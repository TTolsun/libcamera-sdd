# Sensor Mode Selection and Application

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When you apply a Format that passed a tryFormat() test, the returned value may differ from what you expected. A test differs from an application, which changes the current settings of the device, so the result of setFormat() must be checked again.

<details open>
<summary>Terms in this document: Format, Stream, SensorConfiguration, RkISP1, and 37 more</summary>

- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.
- **SensorConfiguration**: A set of settings with which an application specifies the sensor's bit depth, crop, downscaling method, and output size.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **CameraConfiguration**: CameraConfiguration holds StreamConfiguration objects in order and validates them together. If CameraConfiguration::validate returns Adjusted, check what changed before applying the configuration.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Bit Depth**: The number of bits used to represent one pixel value.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Pixel Array**: The grid of all the pixels placed on the sensor. It also includes pixels that are not used in the image.
- **Analog Crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- **Binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- **Skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- **Digital Crop**: Digital Crop selects a portion of image data.
- **Pixel Rate**: The number of pixels per second used to calculate sensor output timing.
- **HBLANK**: The horizontal blanking added after the visible pixels in one line.
- **VBLANK**: The vertical blanking added after the visible lines in one frame.
- **D-PHY**: A physical layer standard for exchanging video signals between a camera and a chip. It is one of several physical layers defined by MIPI.
- **Media Bus Code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **Flip**: Flipping the image horizontally or vertically. Depending on the sensor, this can change the Bayer order.
- **subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **Transform**: A transform to apply to the image orientation, such as rotation or flipping.
- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Video Node**: A V4L2 device node that a program opens to exchange video data.
- **Dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Internal Pipe**: The set of devices and links in RkISP1 that video data passes through from the Sensor to the ISP. The pipeline handler passes the Format set on the Sensor along this path to the ISP.
- **Resizer**: A device on an RkISP1 output path that crops or resizes the video sent by the ISP. It comes before the video node that receives the video. Some chips, such as the i.MX8MP, do not support cropping here.
- **Media Graph**: A graph showing how the devices, pads and links that make up a camera are connected.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Bridge**: An intermediate device placed between the Sensor and the video receiver that carries video data from one to the other. In Raspberry Pi configurations, several of them may be chained together.
- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **Pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **Tuning File**: A file containing values that tune image processing for a particular sensor and platform.
- **CameraSensorHelper**: A component that converts between a sensor-specific gain code and the actual gain multiplier.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

A Sensor Mode is a set of conditions, such as the size and format of the video that the Sensor outputs, and may differ from the Stream size the application wants to receive. If the application does not specify a SensorConfiguration, the Handler picks a Sensor Format and passes it to setFormat() of CameraSensor. What happens when one is specified depends on the Handler. RkISP1 applies it with applyConfiguration(), whereas configure() in imx8-isi passes the Sensor Format computed during validation to setFormat(). So check configure() of your target Handler to see whether the specified values take effect. The actual Format is ultimately decided by the device Driver in the Kernel, so check both the return value and the Format handed back. The Handler is responsible for selection and CameraSensor for Sensor control, so you can trace where a difference arose by separating selection from application.

[Public API and Device Responsibilities · Pipeline Handler](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-architecture) · [Setup and error paths by format availability](#d1-fig-developer-sensor-apply-configuration)

[Sensor connection and tuning](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-vendors.html)

## Responsibilities from stream request to sensor setup

An application stores the configuration of a stream, which represents one camera output, in CameraConfiguration. The pipeline handler handles device-specific operations; here we look at RkISP1 and Raspberry Pi. The ISP downstream of the sensor processes raw sensor data into a usable image.

Normal operation proceeds in the following order.

1. The application calls `validate` to validate the configuration. The result is one of `Valid`, valid as is; `Adjusted`, with adjusted values; or `Invalid`, which cannot be configured.
2. The application checks the adjusted values.
3. The application calls `Camera::configure` to apply the configuration.
4. The pipeline handler configures the Sensor and the remaining devices.

An application can also specify the Sensor bit depth and output size directly. The bit depth is the number of bits that represent one pixel value. The name of the set of values specified this way is `SensorConfiguration`.

When it configures the Sensor, the pipeline handler calls functions of the object that handles the Sensor inside libcamera. The class name of this object is `CameraSensor`. If there is a set of values, it is applied with the `applyConfiguration` function. If there is none, the Format chosen by the pipeline handler is passed to the `setFormat` function.

```
validate: check the application's request and adjust it if needed
Camera::configure: validate again and proceed only if Valid
If SensorConfiguration is present: call applyConfiguration on the Sensor object
Otherwise: call setFormat on the Sensor object with the chosen Format
Remaining device setup: the order differs by platform
```

## Sensor mode decision ownership

A Sensor mode is the conditions of the frames that the Sensor outputs. A frame is a single image.

The stream size is the size of the final image that the application wants to receive. The Sensor mode size and the stream size are different things, so the Sensor may operate in a larger mode even if a 1920×1080 image is requested.

Who decides the sensor mode depends on the situation.

- If the application fills in `SensorConfiguration`, it directly specifies the bit depth and output size. The platform code checks whether a matching mode exists.
- If this group is not filled in, the pipeline handler looks at the requested streams and chooses the sensor format.
- In either case, the Kernel driver finally receives and determines the actual format. A Kernel driver is a program in the core part of the operating system that operates the hardware.

### Reference model for pixel cropping and reduction

The official documentation explains that it provides a common reference model so that applications can control the Sensor precisely. This model produces the image in the following order.

1. The pixel array is the grid of all pixels laid out on the Sensor.
2. The analog crop selects the portion of that active area to read out.
3. Binning reduces the size by combining or averaging neighboring pixels of the same color. Skipping reduces the size by skipping some pixels.
4. The digital crop cuts out a part of the downscaled data again.
5. The sensor outputs the result.

### Image area changes from pixel array to frame output

This is the conceptual model from the official documentation. It does not mean that the current applyConfiguration sets every stage.

> Image area changes from pixel array to frame output  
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

We will use numbers assumed for explanation. From a 4000×3000 pixel array, analog crop selects 3840×2160. Applying 2×2 binning to this gives 1920×1080. Without digital crop, this size is the output.

### Frame time from blanking and pixel rate

To calculate the frame time, multiply the line length, which is the output width plus the horizontal blanking HBLANK, by the frame length, which is the output height plus the vertical blanking VBLANK, then divide by the pixel rate, the number of pixels per second. For example, if HBLANK is 280, VBLANK is 45, and the pixel rate is 148,500,000 pixels per second, multiplying 2200 by 1125 and dividing by the pixel rate gives approximately 16.67ms.

### Scope differences between the conceptual model and implementation

The numbers above are not measurements of a particular Sensor. The pixel rate formula in the official documentation applies only to D-PHY. D-PHY is a physical layer standard for exchanging video signals between a camera and a chip.

The conceptual model and the current implementation are not the same. `SensorConfiguration` has the `analogCrop`, `binning`, and `skipping` fields. However, `applyConfiguration`, which applies the configuration to the Sensor, does not set these values on the Sensor.

Next, write down the bit depth and output size of the mode you want. Check that this combination is in the list of Formats that the Sensor reports.

## <a id="d1-developer-sensor-apply-configuration"></a>SensorConfiguration application to the sensor

`applyConfiguration` is the function with which the Sensor object applies `SensorConfiguration` to the device. Storing values in a structure and applying them to the Sensor are different things.

### Field checks performed by isValid

The `SensorConfiguration::isValid` function checks whether the configuration has been filled in. It checks only the following.

- That `bitDepth`, `binX`, `binY`, and the four odd/even increments are not 0.
- That `outputSize` is not empty.

It does not check `analogCrop`, whether the Sensor supports the configuration, or whether the calculations between the values are correct. The class comment records, as a todo, the direction that all fields should be required to be filled in. This must be distinguished from the current behavior of the function.

### Format setup from bit depth and output size

There are two classes that implement the Sensor: `CameraSensorRaw` and `CameraSensorLegacy`. The apply functions of the two classes work in the same order.

1. Check `isValid`.
2. Only the Bayer media bus codes with the same `bitDepth` are kept. A media bus code is a value that indicates the data Format between hardware blocks, and Bayer refers to the arrangement of red, green, and blue pixels on the Sensor.
3. Among the remaining codes, look for a size whose width and height exactly equal `outputSize`.
4. It sets the flip and the subdev Format with `setFormat`. A flip is an operation that mirrors the image horizontally or vertically. A subdev is a device that controls a component, such as a Sensor, separately.

If the three preceding steps do not yield a valid configuration or candidate, `-EINVAL` is returned. `EINVAL` is the name of the error meaning that a value or request is not valid.

### <a id="d1-fig-developer-sensor-apply-configuration"></a>Setup and error paths by format availability

If flip is not supported, the format is set without setting flip. An isValid failure also yields -EINVAL.

For a valid configuration, the function returns -EINVAL if there is no candidate with a code matching the requested bit depth and the exact output size. If flip is unsupported, it sets the format without setting flip. Even if setFormat succeeds, this function does not compare the code and size returned by the driver with the selected values, so the caller must check them. If sensorFormat was provided, the actual applied format is returned there on success. Flip may also change the Bayer order and code.

> Setup and error paths by format availability  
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

The values that the apply function uses from the configuration are `bitDepth` and `outputSize`. The flip direction is received as a separate `transform` argument. A transform is a conversion applied to the orientation of the image, such as rotation or flipping.

### Format selection differences between validation and application

If a sensor configuration exists, `configure` on both platforms passes a pointer to the format variable to `applyConfiguration`. If applying succeeds, that variable is overwritten with the result that the apply function selected again using the bit depth and the exact size.

Validation uses a selection function, either `getFormat` or `findBestFormat`. Because the selection rules differ, do not assume that the code chosen during validation is the same as the code that is applied.

### Mismatch between successful return and applied format

- The `break` in the size search ends only the inner loop. If several codes support the same size, the last code in the list remains.
- `V4L2Subdevice::setFormat` can return 0 even when the driver returns a changed size or code. The apply function does not compare the returned values against the request again.
- The output argument `sensorFormat` is written only on success.

Therefore, you must not conclude from a return value of 0 alone that the requested mode was applied as is. Next, read the code and size from `sensorFormat` after application and compare them with the request.

When comparing codes, the effect of flip must be taken into account. On some Sensors, applying a flip changes the Bayer order, and the code may change as well. A source comment in `CameraSensorRaw` states that returning the actually applied Format is meaningful when an orientation transform has changed the Bayer order. Therefore, a difference in code alone is not enough to decide whether it is an error.

## RkISP1 output path and sensor format selection

The ISP in RkISP1 has output paths called the main path and the self path. The two paths may accept different Formats and sizes.

### Stream combination validation and path assignment

The `RkISP1CameraConfiguration::validate` function validates the entire RkISP1 stream configuration. It works in the following order.

1. With a Sensor configuration, an `isValid` check and a bit depth check are performed. If it fails `isValid` or the bit depth is not 8, 10, or 12, the result is `Invalid`.
2. The number of streams is matched to the number of paths.
3. If Raw and processed images are mixed, the configuration is adjusted to match the kind of the first stream. Raw is the Sensor's Bayer data before the ISP converts it into a processed image Format. The two kinds cannot be captured at the same time.
4. A path is assigned to each stream.

### Raw candidate selection and size checks in RkISP1Path

The object that handles one output path is `RkISP1Path`. The `validate` function of this object checks the list of Formats supported by the path one by one from the front. While doing so, it both looks for the requested Format and collects Raw candidates. A Raw candidate is a Format that can be chosen instead when the requested Raw Format cannot be used.

Only Raw formats that the sensor supports are candidates. If a sensor configuration exists, only the formats among them whose bit count equals the bit depth of the configuration are kept. If there is no sensor configuration, candidates are not filtered by bit count.

Checking stops once the requested format passes the conditions above and matches an entry in the list. In this case, Raw formats later in the list do not become candidates.

On the other hand, if the requested Raw Format does not meet the conditions above, the search does not stop when it reaches that Format and goes on checking the later Formats. A requested Format excluded in this way is handled as an unsupported Format.

`NV12` in the table below is one of the processed image Formats. A video node is an access point to a video device provided by the operating system, and `tryFormat` is a call that tries out a Format on this device.

| Situation | Outcome |
| --- | --- |
| There is a Sensor configuration, and there is no Raw candidate with a matching number of bits | `Invalid` |
| The requested format is not supported, it is a Raw request, and there are Raw candidates | Changes it to the candidate Raw format with the largest bit count |
| The requested format is unsupported, in other cases | Changed to `NV12` |
| On the Raw path with a Sensor configuration, the size from the Sensor query differs from `outputSize` | `Invalid` |
| On a processed video path with a sensor configuration, the size exceeds the path resolution or differs from the query result | `Invalid` |
| There is no sensor configuration and the size does not fit | Adjusts the size |

`NV12` is used instead because all versions of the ISP support this Format on both paths.

A replacement for an unsupported Raw request is chosen from the Raw candidates. If there is a sensor configuration, these candidates are only the formats that match its bit depth. So if you give a 10-bit sensor configuration and request a 12-bit Raw stream, it may not fail immediately. The path may change it to a 10-bit Raw format and return `Adjusted`.

### Raw candidate, size checks to format trial

Only the case with a sensor configuration is shown. A failed tryFormat call also yields Invalid.

> Raw candidate, size checks to format trial  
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

The sensor lookup uses `getFormat` of the sensor object. If the sensor implementation is `CameraSensorRaw`, this function does not search only for the exactly matching size. Among sizes at or above the request, it picks one with a close aspect ratio and a small area difference. So if a sensor configuration exists, the path compares the lookup result with `outputSize` again.

### Shared sensor format based on path sizes

After path assignment is finished, the Sensor Format is chosen once for the whole configuration. If the first stream is Raw, the code of that Format is used. Otherwise, all Raw codes are taken as candidates.

The size argument is a variable named `accumulatedSensorSize`. Each time stream validation succeeds, it is updated by comparing the existing value with the size of that path using `std::max`.

The dewarper is a device after the ISP output that does things such as lens distortion correction. Even when the dewarper is used, this variable takes the path size from before it is restored to the final output size.

The upper size limit is the maximum resolution of the main path. If the queried size is empty, only the size is filled with the sensor resolution. The code is not filled in.

With a Sensor configuration, `configure` does not use the Format chosen here as the applied code. `applyConfiguration` overwrites it with the value it chooses again, so do not assume the two codes are the same.

### Edge cases in size lists, format lists, and Raw candidates

`RkISP1Path::filterSensorResolution` is a function that filters out Sensor sizes that exceed the ISP limit of the path. It then returns the last item of the remaining list.

No code is visible that prevents the case where all Sensor sizes exceed the limit. In that case, `back()` may end up being called on an empty list.

If the driver's Format enumeration is empty, the path falls back to a default Format list. The resolution limit keeps the value preset for the path.

Even when a processed image Format is requested while a Sensor configuration is present, the check of the Format list ends at the requested Format. If the requested processed image Format comes earlier in the list than the Raw with the matching number of bits, that Raw is not checked, so the Raw candidate remains empty. In this case, even though a processed image was requested, it falls under the first situation in the table above and can become `Invalid`.

Next, check which stream's size is reflected at the places where `accumulatedSensorSize` is updated.

## Score-based sensor format validation on Raspberry Pi

The `RPiCameraConfiguration::validate` function validates the Raspberry Pi stream configuration. It first determines the reference bit depth and size in the following order of priority.

1. If there is a sensor configuration, use its values.
2. If there is none, the bit depth and size of the largest Raw stream are used.
3. If there is no Raw stream either, the default bit depth and the size of the largest output stream are used.

Next, the `findBestFormat` function scores each candidate Sensor Format. This function belongs to the `CameraData` object. A lower score is better.

The score reflects differences in width, height, and aspect ratio. A difference in bit count also adds a penalty. A candidate smaller than the request is at a disadvantage compared with a larger one.

For example, assume that a width of 1920 is requested. The width score of candidate width 2028 is 27, and the width score of 1640 is 560.

Next, it adjusts the Bayer order of the Raw stream to match the orientation transform. It then runs `platformValidate`, the Platform-specific validation function.

Finally, it calls `tryFormat` on the video node. The returned result is reflected in the stream configuration.

### Flow from reference selection to video node trial

This is the main order of the success path. RAW Bayer order adjustment takes place before platformValidate.

> Flow from reference selection to video node trial  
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

### Matching rules and applied format with or without SensorConfiguration

With a Sensor configuration, the bit depth and size of the chosen Format must exactly match the configuration. If they differ, the result is `Invalid`. Without a configuration, this comparison is not performed. So validation can pass even if the Sensor does not have the exact same size.

Without a configuration, `configure` passes the Format chosen by score to the Sensor's `setFormat`.

With a configuration, the code chosen by score does not determine the applied code. This is because `configure` overwrites it with the value that `applyConfiguration` chooses again. The two selection rules differ, so do not assume the codes are the same.

### Score ties and omission of frame rate

If scores are equal, the candidate evaluated later remains. The score in this function has no frame rate term. The frame rate is the number of frames produced per second.

Raw streams and output streams are kept in separate lists. When you change the behavior that mixes the two kinds, please read through `platformValidate` as well.

Next, look at `Format` and `Score` in the validation log to check which candidate was selected and why.

## Differences between tryFormat trials and setFormat application

`tryFormat` is a call that tries out a Format. `setFormat` is a call that changes the device state. Therefore, even if validation returns `Valid`, `configure` can still return an error.

| Target | Test | Application |
| --- | --- | --- |
| Sensor subdev | Tries only the format with `TryFormat` | The flip controls are changed first, and then the Format is set |
| RkISP1 video node | `Invalid` if the call fails; on success, copies `stride` and `frameSize` | `-EINVAL` if the resulting size or fourcc differs |
| Raspberry Pi video node | Reflects the returned format in the stream configuration | Performed in the platform-specific configuration stage |

`stride` is the number of bytes from the start of one image line to the start of the next line. A fourcc is a four-character code that identifies a pixel Format.

### Valid-only precondition in Camera::configure

`Camera::configure` clears each stream association and then calls `validate`. If the result is not `Valid`, it rejects even `Adjusted` with `-EINVAL`. Therefore, the application should first call `validate` directly and check the adjusted values.

### Application errors not exposed by validation

RkISP1 validation does not compare the size and fourcc proposed by `tryFormat`. Whether the result is `Adjusted` is also decided by comparing the configuration set before the trial with the original request.

So even if the driver proposes a different value, validation may not reveal it. However, a different value in a test does not mean that applying it will always fail.

No call to the Sensor's `tryFormat` or `applyConfiguration` is visible in the validation code of either Platform. Errors in the flip setting or the subdev Format setting may first appear at the apply stage.

Because flip is set first, if the subsequent Format setting fails, only the flip values may remain changed.

Next, look at the logs first, and distinguish errors in the `validate` result from errors in the device setup inside `configure`.

## RkISP1 link, sensor, and path setup with failure state

The function that applies the validated configuration to the RkISP1 devices is `PipelineHandlerRkISP1::configure`. It sets up the links before the Sensor. A link is a connection that joins the data connection points of devices to each other.

The application order is as follows.

1. Set up the links with `initLinks`.
2. Call `applyConfiguration` if there is a sensor configuration, otherwise `setFormat`.
3. It sets up the Internal pipe and the ISP. The Internal pipe is the set of devices and links that image data passes through from the Sensor to the ISP.
4. Configure the path for each stream. A main path that uses the dewarper configures the dewarper first.

### Sensor success and failure flows after link setup

By the time the sensor step fails, the link setup stage has already passed.

> Sensor success and failure flows after link setup  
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

### Residual link and resizer settings by failure stage

Even if the Sensor step fails, no code is visible in this function that reverts the links changed earlier. So you cannot assume the device is as it was before the call.

If a failure occurs at the path stage, the Sensor and ISP setup has already been completed.

Within one path, the resizer is configured and then the video node is configured. The resizer is a device that crops or resizes the image sent by the ISP. Because of this order, the resizer configuration can remain if the final Format comparison fails.

Next, find the last success log and check at which stage it stopped: Sensor, ISP, or path. Also check the link states in the media graph, which shows how devices and links are connected.

## Raspberry Pi buffer, sensor, and bridge setup with failure state

The function that applies the Raspberry Pi configuration to the devices is `PipelineHandlerBase::configure`. It releases the Buffers before it touches the Sensor. A Buffer is memory that holds the data of one image.

At the same point, it also clears the `External` stream flag. The order after that is as follows.

1. With a Sensor configuration, it calls `applyConfiguration`. Without one, it passes the Format chosen by `findBestFormat` during validation to `setFormat`. In either case, if the return value is not 0, it returns immediately.
2. Runs `platformConfigure`, the platform-specific configuration function.
3. It runs `configureIPA`. An IPA is a module that uses camera statistics to calculate image quality settings such as exposure and color.
4. The properties and control information are updated. A control is an item that reads or changes a setting value of the driver.
5. It sets up the links and pad Formats of the bridge device. The bridge is an intermediate device that carries image data between the Sensor and the image receiver. A pad is a connection point where data enters or leaves a device.

### Flow from buffer cleanup to bridge setup

Buffer cleanup comes before applying the sensor settings, and bridge configuration is last. If a sensor configuration is present, applyConfiguration is called; otherwise, setFormat is called.

> Flow from buffer cleanup to bridge setup  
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

### Buffer and bridge state by failure stage

Whichever step fails, no code is seen that restores the released Buffers or the cleared flags. Therefore, you must not assume that the previous Buffers can still be used after a failure.

The bridge setup is the last step. If a failure occurs at the Sensor or IPA step, the bridge setup has not yet run.

In contrast, if setting the pad Format on the bridge fails, the Sensor, platform, and IPA settings and some link changes may remain. This part does not check the return value of `setEnabled`, which enables and disables links.

RkISP1 stops when the Sensor return value is negative, while Raspberry Pi stops if it is not 0. When you change this condition, please check the return convention of the lower-level function.

Next, check that the code after a failure does not reuse previous Buffers. Also review the flow that performs configuration and Buffer allocation again.

## Integration requirements and test coverage for new sensors

When you integrate a new Sensor, you need to look separately at the driver requirements and at what the tests check. Even if a Sensor is in the supported list, that does not tell you its validation status on each Platform.

### Selection API support and required control conditions

The official documentation describes driver requirements with the aim of providing a consistent Sensor interface. It states that the Selection API, which queries or sets rectangle areas, is optional and is expected to become mandatory in the future.

The conditions in the implementation can be stricter.

- `CameraSensorRaw` fails with `-EINVAL` if any one of the `ANALOGUE_GAIN`, `CAMERA_ORIENTATION`, `EXPOSURE`, `HBLANK`, `PIXEL_RATE`, and `VBLANK` controls is missing. It also fails if it cannot read the crop information of the pixel array.
- `CameraSensorLegacy` logs a Debug message if there is no rotation control. If there is no orientation control, it logs a warning and sets the error value to `-EINVAL`.

### Driver, properties, tuning file, and video condition checks

For a new sensor, record each of the following items as **Confirmed**, **Unconfirmed**, or **Not applicable**.

| Check item | What to check |
| --- | --- |
| Kernel driver | Whether it provides the mandatory controls and selection |
| `CameraSensorHelper` and sensor properties | Whether the gain conversion and properties are registered |
| tuning file | Whether there is a file for the platform to be used |
| Video conditions | Whether the required resolution and frame rate are possible |

CameraSensorHelper converts between sensor gain setting codes and actual gain factors, while a tuning file contains values that adjust image processing.

### Coverage of camera-sensor and bayer-format tests

- The `camera-sensor` test uses the Sensor of `vimc`, a virtual media driver. It compares the model name, codes, sizes, resolution, and the selection made by `getFormat`, and if there is a lens device, it also checks the focus setting.
- The `bayer-format` test checks the handling of Bayer Formats and does not check application to the Sensor.

### Additional tests for size, control, and application failures

Next, turn each of the situations below into a separate test case, and check the return value and the state left behind.

- Request an unsupported output size.
- A required control is missing.
- Applying fails after the test succeeds.
- On RkISP1, all Sensor sizes exceed the path limits, so the size list becomes empty.

## Impact and regression tests for applied-format checks

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Examining the pipeline handler's format selection separately from the sensor implementation's format application lets you isolate problems in the selection rules from problems in configuring the device. |
| Code to open first | Open `CameraSensorRaw::applyConfiguration` first, then check `CameraSensorLegacy::applyConfiguration`, which operates in the same order. |
| Example change | If a returned code or size that differs from the request must be treated as a failure, compare the results after `setFormat` in the two application functions, and also decide whether to allow changes in Bayer order caused by flip. |
| Scope of impact | By the time the new error is returned, the flip and sensor format may already have changed, and the RkISP1 link changes or Raspberry Pi buffer release have also been executed earlier. |
| Regression tests | Create a test case in which the driver returns a different size, verify that the new error is returned, and check the remaining device state. Also test that the case returning the same size as requested continues to succeed. |

[Start with the relevant section](#d1-developer-sensor-apply-configuration)
