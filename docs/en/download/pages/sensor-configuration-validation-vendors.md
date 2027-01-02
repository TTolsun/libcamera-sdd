# Sensor integration and tuning

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A sensor that produces a preview in another application may stop during libcamera initialization. libcamera handles device differences for the application and reads exposure and timing information as well as the image format. On the target sensor and board, check that the driver supplies the required information and that the requested behavior actually occurs.

[RKISP1 Non-RAW Control Feedback](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-feedback) · [RAW sensor crop query and control checks](#d1-fig-vendor-driver-requirements)

## RAW sensor information and initialization failure

RAW is sensor data before image processing. First check whether the sensor log names `CameraSensorRaw` after matched by. If initialization fails before that message appears, inspect earlier errors for the same sensor before Failed to create sensor.

`CameraSensorRaw` queries CROP_BOUNDS for the pixel array crop limits, CROP_DEFAULT for the default area, and CROP for the current area. Initialization stops if any query fails, so ask the driver supplier to support all three.

Exposure controls how long the sensor receives light, and analogue gain controls signal amplification. Horizontal and vertical blanking, pixel rate, and camera orientation are also required. Missing any of V4L2_CID_EXPOSURE, V4L2_CID_ANALOGUE_GAIN, V4L2_CID_HBLANK, V4L2_CID_VBLANK, V4L2_CID_PIXEL_RATE, or V4L2_CID_CAMERA_ORIENTATION causes an error and requires a kernel driver fix.

The check only verifies that the exposure control exists, so also ask the supplier to confirm that exposure is expressed in image lines. If flipping is needed, confirm that the flip controls are writable and that the driver reports changes to the colour pixel arrangement correctly. CameraSensorLegacy does not fail solely for a missing orientation control and uses defaults when crop queries fail, so do not apply the same checks to it.

### <a id="d1-fig-vendor-driver-requirements"></a>RAW sensor crop query and control checks

> RAW sensor crop query and control checks  
> `CameraSensorRaw` · Query crop areas  
> Initializing  
> Query OK  
> Query failed  
> `CameraSensorRaw` · Check  
> mandatory controls  
> Area query OK  
> `CameraSensorRaw` · Init failed  
> Area query failed  
> All present  
> Any missing  
> `CameraSensorRaw` · Continue  
> init  
> All six controls present  
> `CameraSensorRaw` · Return  
> error  
> Control missing  
> v1 · `CameraSensorRaw` · Query crop areas  
> v1 → v2 · Query OK  
> v1 → v3 · Query failed  
> v2 · `CameraSensorRaw` · Check mandatory controls  
> v3 · `CameraSensorRaw` · Init failed  
> v2 → v4 · All present  
> v2 → v5 · Any missing  
> v4 · `CameraSensorRaw` · Continue init  
> v5 · `CameraSensorRaw` · Return error

[IPA implementation and installation](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html#vendor-ipa)

## Gain conversion and tuning preparation

The gain code written to a sensor is not the gain multiplier, and the conversion differs by sensor. `CameraSensorHelper` converts in both directions, so check whether the model is registered in the libcamera version in use and implement the conversion if it is absent.

Image quality tuning is separate from that conversion. Prepare a tuning file for the target platform and sensor, then evaluate image quality under the intended lighting and modes. Support for the same sensor on another platform does not establish that its tuning file is compatible.

A model in the supported sensor list does not establish that the desired mode, tuning, or target board has been verified. A sensor absent from the list may still be added if the Linux kernel supports it, but the integration effort needs separate assessment.

## Sensor mode checks and failure response

When checking the field of view and sensor mode required by the product, do not rely on configuration success alone. After success, compare the size and format code returned by the driver and the crop, which selects the sensor area to read, with the request. Verify binning, which combines neighbouring pixels, and skipping, which skips them, against the driver information.

If configuration fails, identify whether validation, flip, or format setting failed and inspect the actual device state before configuring again. A flip changed before format setting or RkISP1 media links may remain changed. On Raspberry Pi, buffers released and the External flag cleared before sensor configuration may not be restored, so configure the pipeline and allocate buffers again.

### Bit depth and size matching to apply format

> Bit depth and size matching to apply format  
> Sensor implementation · Basic validity check  
> Request configuration apply  
> Pass  
> Reject  
> Sensor implementation · Match  
> bit depth and output size  
> `Valid`  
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
> v1 · Sensor implementation · Basic validity check  
> v1 → v2 · Pass  
> v1 → v3 · Reject  
> v2 · Sensor implementation · Match bit depth and output size  
> v3 · Sensor implementation · Return -EINVAL: validity check failed  
> v2 → v4 · Match  
> v2 → v5 · Mismatch  
> v4 · Sensor implementation · Try flip and format setup  
> v5 · Sensor implementation · Return -EINVAL: no match

[Video node trial and sensor application](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-developers.html#developer-try-versus-set-format)

## Frame timing and control response

A frame is one image. In an example without separate digital cropping, calculate its duration by multiplying output width plus horizontal blanking by output height plus vertical blanking, then dividing by pixel rate. Read the current V4L2_CID_HBLANK, V4L2_CID_VBLANK, and V4L2_CID_PIXEL_RATE, calculate the duration, and compare it with measured intervals between consecutive images. For other modes, check the dimensions and conditions used in the calculation against the driver information. The `CameraSensorRaw` timing range uses minimum and maximum blanking values, not the current blanking.

Fix the lighting and other automatic controls, change exposure and gain one at a time, and use the image buffer sequence to find the frame where brightness changes. Measure the total delay from request to change separately from the number of frames between the sensor write attempt and the change, then compare the total delay with the product limit.

In the DelayedControls DEBUG log, use the frame start sequence immediately before Setting to locate the write attempt, but do not treat Setting as proof of a successful write. If the delay after writing repeatedly differs, check write success first. When the sensor specification agrees with measurement, adjust the model exposureDelay or gainDelay in CameraSensorProperties and test again.

If sensor delay information is absent or all four values are zero, the defaults are exposure 2, gain 1, VBLANK 2, and HBLANK 2, but those values are not verified. RkISP1 does not register HBLANK for delayed control, and exposure and gain metadata alone cannot identify the frame where a change took effect. Check image brightness changes again after dropped frames, restart, and mode reconfiguration.

### From request records to frame interval measurement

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
> v1 · Reviewer · Record requested values  
> v1 → v2 · After apply  
> v2 · Reviewer · Check applied format and regions  
> v2 → v3 · Check conditions  
> v3 · Reviewer · Calculate from current timing values  
> v3 → v4 · Compare with measurement  
> v4 · Reviewer · Measure and compare frame interval

[Sequence numbers and history limits](https://ttolsun.github.io/libcamera-sdd/en/frame-control-history-developers.html#history-read)
