# Sensor mode selection and application

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A 1920×1080 preview request can still make the sensor output a larger image. Sensor mode selection determines the size and format of the image data used to produce each frame, independently of the final size requested by the application.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Image area changes from pixel array to frame output](#d1-fig-developer-sensor-mode-model)

## Output size and sensor mode

A stream is one camera output delivered to the application. A sensor mode describes the conditions, such as size and format, of each frame the sensor outputs. The image signal processor, or ISP, turns raw sensor data into a usable image, so the stream size alone does not establish the sensor mode.

In the common reference model for sensor areas, the sensor can select a region of its pixel array, reduce it by combining neighboring pixels or skipping pixels, and crop the result again. For example, combining a 3840×2160 region in 2×2 groups produces 1920×1080. This is an illustrative example, not a measurement of a particular sensor.

The current application function does not configure every stage in this model. SensorConfiguration has fields for analog crop, binning, and skipping, but `applyConfiguration()` does not set those values on the sensor.

### <a id="d1-fig-developer-sensor-mode-model"></a>Image area changes from pixel array to frame output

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
> v1 · Sensor · Prepare pixel array  
> v1 → v2 · Pixel region  
> v2 · Sensor · analog crop  
> v2 → v3 · Cropped region  
> v3 · Sensor · binning·skipping  
> v3 → v4 · Downscaled result  
> v4 · Sensor · digital crop  
> v4 → v5 · Final region  
> v5 · Sensor · Output frame

[RAW sensor information and initialization failure](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-vendors.html#vendor-driver-requirements)

## Selecting and applying sensor configuration

The application can use SensorConfiguration to specify a bit depth, the number of bits used for a pixel value, and an output size. RkISP1 and Raspberry Pi call `applyConfiguration()` when that configuration is present. Otherwise, the pipeline handler, which manages device-specific processing, passes its chosen format to `setFormat()`. imx8-isi does not read that field and instead passes a sensor format calculated from the stream to `setFormat()`.

Start with `CameraSensorRaw::applyConfiguration`, then read `CameraSensorLegacy::applyConfiguration`, which follows the same sequence. Both check some fields with `isValid()`, then look for a Bayer format with the same bit depth and an exact output size. Bayer describes the sensor's arrangement of red, green, and blue pixels. An invalid configuration or a missing candidate produces `-EINVAL`. The flip setting shown below is applied only when supported; otherwise, the format is set without configuring the flip.

Separating the handler's selection from `CameraSensor`'s application helps narrow down whether a problem arose while choosing a candidate or configuring the device. The application function does not compare the size and format returned by `setFormat()` with the selected values, so inspect `sensorFormat` after success and account for a possible change in Bayer order caused by flipping.

### Setup and error paths by format availability

> Setup and error paths by format availability  
> `CameraSensor` · Check configuration  
> isValid  
> `Valid`  
> `CameraSensor` · Select code and size  
> Configuration valid  
> Candidate found  
> No candidate  
> `CameraSensor` · Set flip  
> Candidate exists, flip supported  
> `CameraSensor` · Return  
> `-EINVAL`  
> No candidate  
> Continue setup  
> subdev · Set format  
> Flip step succeeded  
> v1 · `CameraSensor` · Check configuration  
> v1 → v2 · `Valid`  
> v2 · `CameraSensor` · Select code and size  
> v2 → v3 · Candidate found  
> v2 → v5 · No candidate  
> v3 · `CameraSensor` · Set flip  
> v5 · `CameraSensor` · Return `-EINVAL`  
> v3 → v4 · Continue setup  
> v4 · subdev · Set format

## Video node trial and sensor application

The application should first call `validate()` and inspect any adjusted settings. `Camera::configure()` validates again and accepts only `Valid`, so it rejects `Adjusted` with `-EINVAL` as well. Passing validation does not establish that device configuration will succeed.

In RkISP1, the video node passed to `tryFormat()` is the device access point that receives images for delivery to the application. The trial leaves the current configuration unchanged, and validation does not compare the returned size or FourCC, the pixel format identifier. Later, application fails with `-EINVAL` if the video node's `setFormat()` returns a different size or FourCC from the request.

Raspberry Pi uses the sensor configuration as the reference for `findBestFormat()` when one is present. Otherwise it uses the largest RAW stream, or the largest output stream if there is no RAW stream. RAW is sensor data before conversion to a processed image. Platform validation and a video node `tryFormat()` follow, and a supplied sensor configuration must match the selected bit depth and size exactly.

### Flow from reference selection to video node trial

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
> Not `Invalid`  
> \[Stream trial\]  
> video device · tryFormat and update  
> Platform validation passed  
> v1 · Validate configuration · Choose reference: sensor configuration, then largest RAW, then largest output  
> v1 → v2 · Requested conditions  
> v2 · CameraData · findBestFormat  
> v2 → v3 · Selected format  
> v3 · Validate configuration · Check configuration match  
> v3 → v4 · Continue validation  
> v4 · Platform · platformValidate  
> v4 → v5 · Stream trial  
> v5 · video device · tryFormat and update

[RkISP1 output path assignment](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html#dev-rkisp1-paths)

## Device state after application failure

RkISP1's `PipelineHandlerRkISP1::configure` first sets up media links, the data connections between devices, and then configures the sensor. If the sensor step fails, the function shows no code that restores the links it already changed. Check the last successful log and the media link state together to locate the stopping point.

When supported, the sensor's `setFormat()` configures flipping before setting the format, so a later format failure can leave the flip changed. If RkISP1 reaches path configuration, the sensor and ISP have already been configured. A failure in the video node's final comparison can also leave the earlier resizer configuration in place.

Raspberry Pi's `PipelineHandlerBase::configure` releases buffers, the memory holding image data, and clears the External flag before configuring the sensor. The code shows no restoration of those resources on failure, so do not assume the old buffers remain usable. Check the path that configures the pipeline and allocates buffers again. A later bridge configuration failure can also leave sensor and platform settings and some link changes in place.

### Sensor success and failure flows after link setup

> Sensor success and failure flows after link setup  
> pipeline · initLinks  
> Enter configure  
> Sensor after links  
> `CameraSensor` · Apply to sensor  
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
> v1 · pipeline · initLinks  
> v1 → v2 · Sensor after links  
> v2 · `CameraSensor` · Apply to sensor  
> v2 → v3 · Failure  
> v2 → v4 · Pass  
> v3 · pipeline · Abort, no link restore seen  
> v4 · pipeline · Set up pipe and ISP  
> v4 → v5 · Format propagation  
> v5 · RkISP1Path · Configure paths

[Format propagation and color space checks](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html#dev-format-propagation-and-color-space)
