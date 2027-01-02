# Existing support and additions for a new board

Review copy

English translation · human review pending. Review states below refer to the Korean source.

To obtain the first frame on a new board, check the existing device and sensor support and implement only what is missing. Start with camera discovery, prepare sensor information and image calculations, and then use actual images to verify the mode and control response.

[Connection Paths from Apps to Cameras](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-stack) · [cam -l startup and list results](#d1-fig-empty-list-verdict)

## Checking existing support and the first frame

First check whether an existing pipeline handler, which manages device-specific camera processing, supports the board's device. The official documentation lists dedicated handlers for Intel IPU3 and Raspberry Pi 3, 4, and Zero, and generic handlers including uvcvideo for USB video class cameras and simple for devices including i.MX7. An unlisted device needs further investigation, and a listing does not guarantee operation on the target board.

If cam -l lists a numbered camera, use cam -c 1 to attempt acquisition and create a default configuration. Using camera … as cam0 indicates that both steps succeeded. Failed to get default stream configuration means acquisition succeeded but configuration creation failed, so investigate configuration before creating a new handler.

Then check for a completion line from cam -c 1 `--capture=1`. Do not count the start message or a cancelled request as completion. One completion line proves only that one uncancelled request completed, so check image content, display, and continuous capture separately.

An empty list or exit code 0 alone does not establish that the device is unsupported. Check the device and kernel driver, whether the handler was built and allowed to run, and device permissions before testing again.

### <a id="d1-fig-empty-list-verdict"></a>cam -l startup and list results

> cam -l startup and list results  
> CamApp (calling thread) · Call to `start()`  
> Always  
> Startup failed  
> Startup OK, -l specified  
> CamApp (calling thread) ·  
> Startup error and failure  
> Negative return value  
> CamApp (calling thread) ·  
> Heading and list lookup  
> Startup OK, -l specified  
> No entries  
> Entries present  
> CamApp (calling thread) ·  
> Empty list with no entries  
> Zero entries printed  
> CamApp (calling thread) ·  
> Number and name per entry  
> One or more entries  
> v1 · CamApp (calling thread) · Call to `start()`  
> v1 → v2 · Startup failed  
> v1 → v3 · Startup OK, -l specified  
> v2 · CamApp (calling thread) · Startup error and failure  
> v3 · CamApp (calling thread) · Heading and list lookup  
> v3 → v4 · No entries  
> v3 → v5 · Entries present  
> v4 · CamApp (calling thread) · Empty list with no entries  
> v5 · CamApp (calling thread) · Number and name per entry

[Successful startup and an empty list](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html#normal-flow)

## PipelineHandler registration and implementation

Once an existing handler is confirmed unable to manage the device, derive from `PipelineHandler`, implement `match()`, and register a name with `REGISTER_PIPELINE_HANDLER`.

UVC registers PipelineHandlerUVC under the name uvcvideo. Check that the new name does not duplicate an existing registration name.

Return `true` from `match()` only after claiming the required devices and creating and registering a camera. Return `false` when there are no more devices to handle or a camera cannot be configured.

If the same device is repeatedly tried, check device claims and camera registration, and inspect the logs for registration rejected due to a duplicate camera ID.

### Factory iteration by list presence and return value

> Factory iteration by list presence and return value  
> Manager · A / Check the preference list value.  
> Manager start  
> List exists  
> Go to B  
> No list  
> Go to C  
> B / Find the next name in the list.  
> List value set  
> Skip unknown name  
> Back to B  
> Known name  
> Go to D  
> No names left  
> Go to E  
> C / Pick the next registered factory.  
> No list value  
> Factory present  
> Go to D  
> No factories left  
> Go to E  
> D / Create a new handler with the selected factory, then call  
> `match()`.  
> Factory selection  
> Repeat if `true`  
> Back to D  
> `false`, list exists  
> Back to B  
> `false`, no list  
> Back to C  
> E / End the search.  
> No targets left  
> v1 · Manager · Check the preference list value.  
> v1 → v2 · List exists  
> v1 → v3 · No list  
> v2 · Manager · Find the next name in the list.  
> v2 → v2 · Skip unknown name  
> v2 → v4 · Known name  
> v2 → v5 · No names left  
> v3 · Manager · Pick the next registered factory.  
> v3 → v4 · Factory present  
> v3 → v5 · No factories left  
> v4 · Manager · Create a new handler with the selected factory, then call `match()`.  
> v4 → v4 · Repeat if `true`  
> v4 → v2 · `false`, list exists  
> v4 → v3 · `false`, no list  
> v5 · Manager · End the search.

[Factory selection and device ownership](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html#match-loop)

## RAW sensor driver requirements

For RAW, the sensor data before image processing, check whether the sensor log names `CameraSensorRaw` after matched by. If initialization fails before that message appears, inspect earlier errors for the same sensor before Failed to create sensor.

`CameraSensorRaw` queries CROP_BOUNDS for the pixel array crop limits, CROP_DEFAULT for the default area, and CROP for the current area. Initialization stops if any query fails, so ask the driver supplier to support all three.

Exposure controls how long the sensor receives light, and analogue gain controls signal amplification. Horizontal and vertical blanking, pixel rate, and camera orientation are also required. Missing any of V4L2_CID_EXPOSURE, V4L2_CID_ANALOGUE_GAIN, V4L2_CID_HBLANK, V4L2_CID_VBLANK, V4L2_CID_PIXEL_RATE, or V4L2_CID_CAMERA_ORIENTATION causes an error and requires a kernel driver fix.

The check only verifies that the exposure control exists, so also ask the supplier to confirm that exposure is expressed in image lines. If flipping is needed, confirm that its controls are writable and that the driver correctly reports changes to the colour pixel arrangement. CameraSensorLegacy does not fail solely for a missing orientation control and uses defaults when crop queries fail, so do not apply the same failure criteria to it.

### RAW sensor crop query and control checks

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

## CameraSensorHelper and tuning

The gain code written to a sensor is not the signal amplification multiplier, and the conversion differs by sensor. `CameraSensorHelper` converts in both directions, so check whether the model is registered in the libcamera version in use and implement the conversion if it is absent.

Tuning adjusts image quality separately from gain conversion. Prepare a tuning file for the target platform and sensor, then evaluate image quality under the lighting and modes intended for the product. Support for the same sensor on another platform does not by itself justify reusing its tuning file.

A model in the supported sensor list does not establish that the desired mode, tuning, or target board has been verified. A sensor absent from the list may still be added if the Linux kernel supports it, but the integration effort needs separate assessment.

## IPA implementation and installation

An IPA is a separate module that calculates values such as exposure and colour from image statistics. Use an existing module if its name and version match the handler and it meets product requirements. If only the sensor has changed, first check gain conversion in `CameraSensorHelper` and the tuning file, and implement or modify the IPA for the handler's interface if the required calculations are missing.

The shared object must export ipaModuleInfo and ipaCreate with C linkage. Register a new handler in pipeline_ipa_mojom_mapping, and connect a new IPA to supported_ipas and the ipas choices so it can be selected for the build. Configure shared_module installation and ipa_names, then call `IPAManager::createIPA` from the handler with the proxy class and minimum and maximum versions.

Check ipa.module_paths and the module name and version to confirm that the installed copy is selected. When signature verification is available and succeeds, the IPA runs in a separate thread in the same process. It is nevertheless isolated if ipa.force_isolation is `true`; it is also isolated in a separate process when the build does not support signature verification or when the signature is missing or invalid. The installation-time re-signing shown below applies to modules included in signing and built together with libcamera. Recheck the signature if the installed binary changes. Separately built modules are not signed automatically, so also prepare an executable worker and the user and network namespace environment needed for isolation.

### Timing of signature checks on the installed copy

> Timing of signature checks on the installed copy  
> RPATH cleanup  
> The binary changes during installation, which  
> invalidates the signature made at build time.  
> 1  
> Install  
> Re-sign installed module  
> The .sign file is generated again for the installed  
> module.  
> 2  
> After  
> Compare outputs  
> If the binary was changed afterward, check that the  
> signature still matches.  
> 3  
> Package  
> Signature verification  
> The verification result decides the execution mode.  
> 4  
> Run  
> Applies to modules built as part of a Meson build in which  
> ipa_sign_module is `true`.  
> v1 · Install · RPATH cleanup · The binary changes during installation, which invalidates the signature made at build time.  
> v2 v1 → v2 · After · Re-sign installed module · The .sign file is generated again for the installed module. · v1\>v2  
> v3 v2 → v3 · Package · Compare outputs · If the binary was changed afterward, check that the signature still matches. · v2\>v3  
> v4 v3 → v4 · Run · Signature verification · The verification result decides the execution mode. · v3\>v4

[Signature verification and execution mode](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html#proxy-decision)

## Sensor mode checks and failure response

Do not judge the field of view and sensor mode required by the product from configuration success alone. After success, compare the size and format code returned by the driver and the crop, which selects the sensor area to read, with the request. Verify binning, which combines neighbouring pixels, and skipping, which skips pixels, against the driver information.

Sensor configuration matches bit depth and output size, so verify the required field of view and reduction method even when the output size matches. If they do not match, check the modes supported by the driver and the actual applied state, then configure again to meet the product requirements.

If configuration fails, identify whether validation, flip, or format setting failed and inspect the actual device state before configuring again. A flip or RkISP1 media links may remain changed. On Raspberry Pi, released buffers and the cleared External flag may not be restored, so configure the pipeline and allocate buffers again.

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

[Selecting and applying sensor configuration](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-developers.html#developer-sensor-mode-model)

## Result delivery and actual device state

On normal paths, the RkISP1 IPA must return results with the requested frame number. For non-RAW frames that produce processed images, computeParams returns paramsComputed with bytesused, and processStats returns metadataReady with metadata. For RAW frames, check that processStats handles bufferId 0 without a statistics buffer and returns metadataReady.

A missing result signal can leave a request incomplete, so compare each frame's returned signals and completion during repeated capture. When a statistics buffer is cancelled, there is no IPA call or metadataReady signal, so request completion alone does not prove successful IPA processing. Signal delivery and completion also do not prove that image and statistics belong to the same frame or that metadata is accurate.

Check the ISI path separately. Read the crossbar route from the device after successful acquisition, then read media links, which connect devices, and each pad's format after configure succeeds. Common format propagation compares only code and size, so also compare any required colour space. A disabled link before configuration is not by itself evidence of a defect.

If ISI configuration fails partway through, previously applied links and formats can remain. Check actual links with media-ctl -p, compare them with `flags()`, which returns cached state, and then decide how to retry. The disableLinks approach used on the separate RkISP1 path turns off changeable links before setting them again, but affects the whole media device, so check whether another camera is using it before considering that approach.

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

[Format propagation and color space checks](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html#dev-format-propagation-and-color-space)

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
