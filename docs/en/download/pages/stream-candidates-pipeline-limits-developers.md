# Candidate Generation, Validation Order, and Stream Assignment Failures

Review copy

English translation · human review pending. Review states below refer to the Korean source.

This chapter covers the process of deciding and validating the configuration of the images to receive from the camera, applying it to the device, and then requesting image capture. It explains the order of creating and validating configuration candidates, the hardware-specific output assignment rules, the request processing order, the state after a failure, and the test coverage that was checked.

<details open>
<summary>Terms in this document: Sensor, ISP, Raw, Format, and 18 others</summary>

- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Buffer**: Memory that holds the data of one captured image. The app and the camera take turns using it.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **YUV**: A way of representing image color as one brightness component and two color difference components.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **media bus code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **ISI channel**: A hardware unit inside the ISI that processes video input. The ISI in the i.MX8MP has 2 of them.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **PiSP**: The name of the image processing hardware used in the Raspberry Pi 5. libcamera handles it with a pipeline handler separate from the one for the VC4 family.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **mapping**: Connecting a Buffer so that a program or an output device can use it. For example, when cam saves to a file, it connects the Buffer to a memory address of the program so that the Buffer contents can be read.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.
- **File descriptor**: A number that refers to a file or device opened by a program. The program uses this number to request reads, writes, and locks.

Other terms can be found in the Glossary.

</details>

## Objects involved and the overall order

A camera's sensor is the part that receives light and outputs image data. An ISP is a processing unit that turns the sensor's raw data into a usable image through steps such as color correction and noise reduction. This chapter calls an image converted in this way a processed image.

Raw is the sensor's Bayer data before it is converted to a processed video format. Bayer refers to the way red, green, and blue pixels are arranged on the sensor.

`Camera` is the object that an application calls to work with one camera. One video output of a camera is represented by an object called `Stream`.

The intended use is communicated through a value called `StreamRole`. The values that appear in this chapter are `Viewfinder` for preview, `VideoRecording` for video recording, `StillCapture` for still images, and `Raw` for raw data. Below, these values are called roles.

`CameraConfiguration` is an object that holds stream configurations in order and validates them together. One configuration inside the object is called an entry. An entry contains a format, a size, and a buffer count. A buffer is memory that holds one captured image.

A pipeline handler is an object that takes on different processing depending on the device type, and is also called a handler for short. In this chapter, `rkisp1` is the handler for an ISP that has two output paths, the main path and the self path.

`imx8-isi` is the handler that takes charge of the ISI. The ISI is a device in the i.MX8 family that receives video input and processes its size and format.

The order of normal operation is as follows.

```
Acquire the right to use the camera
generateConfiguration(): create candidate settings that fit the roles
The application changes candidate values if needed
validate(): check the configuration and adjust it if needed
configure(): apply the validated configuration to the device
Start capture and put requests in the queue
```

The step of obtaining the right to use the camera is called acquisition, and the `acquire()` function handles it. A camera appearing in the list does not mean it has been acquired.

`validate()` has three results. `Valid` means the configuration can be used as is. `Adjusted` means values were changed, and `Invalid` means the configuration cannot be accepted.

## Order of creating and selecting candidates

`generateConfiguration()` is a function that takes a list of roles and creates candidate configurations. The returned object is not a finalized configuration but a candidate to start from. Creating a candidate, editing the settings directly, and validating and applying them are separate steps.

### Processing by `Camera` and the handler

This function of `Camera` first checks the camera state. It then checks the number of roles. The camera's list of streams is returned by `streams()`.

If the number of roles exceeds the size of this list, the result is `nullptr`. The handler is called only after this check passes. Therefore, the check in `Camera` runs before the upper limit check inside the handler.

`rkisp1` and `imx8-isi` call `validate()` internally after creating the candidate, and discard the returned status. So the returned object may already have adjustments applied. An object that is `Invalid` may also be returned.

### Order in which `cam` tries the candidates

`cam` is a program that takes command-line options, configures a camera, and captures. A stream option is an option that specifies the role and settings of a desired stream.

1. If there is at least one stream option, only the one role list built from those options is tried. A code comment explains that when roles are specified explicitly, there is no need to try other roles. An entry with a missing or incorrectly written role becomes `Viewfinder`.
2. If there are no stream options at all, a single `Viewfinder` is tried first. If that fails, a single `Raw` is tried. The two roles are not requested together.
3. It is accepted if there are candidates and the number of entries equals the number of roles. Formats and sizes are not compared at this stage.
4. After applying the orientation and stream options to the candidate, `validate()` is called.
5. If the result is `Invalid`, it stops. If it is `Adjusted`, it stops only when the `--strict-formats` option is present.

### Which candidates does cam accept?

With stream options there is one role list, and Raw is not retried.

> Which candidates does cam accept?  
> cam · A / Decide role lists  
> No options: Viewfinder, then Raw  
> Try one list  
> handler · B / Generate candidate  
> One list at a time  
> Return result  
> cam · C / Compare entry count  
> Accept only if equal to role count  
> Failed, next list exists  
> Back to B  
> Count matches  
> Go to D  
> No lists left  
> Go to F  
> cam · D / Apply options, validate  
> Accepted candidate only  
> Valid or Adjusted allowed  
> Go to E  
> Apply failure, Invalid, strict  
> Adjusted  
> Go to F  
> cam · E / Keep configuration  
> Valid or allowed Adjusted  
> cam · F / Stop  
> No candidate or rejected  
> With stream options there is one role list, and Raw is not retried.  
> v1 · cam · Decide role lists  
> v1 → v2 · Try one list  
> v2 · handler · Generate candidate  
> v2 → v3 · Return result  
> v3 · cam · Compare entry count  
> v3 → v2 · Failed, next list exists  
> v3 → v4 · Count matches  
> v3 → v6 · No lists left  
> v4 · cam · Apply options, validate  
> v4 → v5 · Valid or Adjusted allowed  
> v4 → v6 · Apply failure, Invalid, strict Adjusted  
> v5 · cam · Keep configuration  
> v6 · cam · Stop

### Exceptions and cautions

Given an empty role list, `rkisp1` and `imx8-isi` return an empty configuration, and this is not a failure.

Specifying only a size still counts as having a stream option. In this case, `Raw` is not tried again. If you need Raw, you must specify `raw` directly in the role.

An adjustment already applied during the handler's internal validation may not appear again as `Adjusted` in the validation by `cam`. So passing `--strict-formats` does not mean that the request was accepted exactly as made. For each entry, compare `pixelFormat`, the format, with the original request. Compare `size`, the size, in the same way.

For example, on `imx8-isi`, a candidate in which a Raw request has been changed to `YUYV`, a YUV processed format, can also be accepted if the number of entries is the same. YUV is a way of representing color as a brightness component and color difference components. The same applies to a candidate in which Raw has gone into a processed image role.

In some cases, `cam` is built to support the display output option `--display`. With this option, it allows only one `Viewfinder` stream.

## Adding a configuration directly and revalidation in configure

`addConfiguration()` is a function that adds an entry directly to a configuration object. It appends the entry to the end of the list without any check. So you can manually create even a combination for which a role request returns no candidate. The judgment is made in `validate()`.

### Order for configuring it yourself

When building a configuration directly, we recommend the following order.

1. The number of entries, format, size, and buffer count of the original request are saved separately. This is because `validate()` modifies the object's values in place.
2. Call `validate()`, and stop if the result is `Invalid`.
3. The result is compared with the saved request to decide whether to accept it.
4. The accepted object is validated again to check that the result is `Valid`.
5. Call `configure()` on the acquired camera and check the return value.

### Processing in `configure()`

`configure()` is the function that applies a validated configuration to the device. It first checks the camera state. It then clears the `Stream` association from every entry and calls `validate()` again.

Only `Valid` passes here. `Adjusted` also results in the error `-EINVAL`. `EINVAL` is the name of the error saying that a passed value or request is not valid.

libcamera's guide to writing a handler explains that `validate()` must not trust its input. libcamera is the camera software that provides the objects and handlers in this chapter. The revalidation in `configure()` can be interpreted in the same spirit, but the guide does not directly state the reason for revalidation.

The active stream list and `Configured`, the state that marks configuration as complete, are updated after the handler succeeds.

### Where does configure reject?

Adjusted is subject to review in the application's validate, but is rejected in configure.

> Where does configure reject?  
> Application · A / Call configure  
> Acquired camera  
> State check  
> Camera · B / Check state  
> Acquired or Configured  
> Allowed state  
> Go to C  
> EACCES or ENODEV  
> Go to F  
> Camera · C / Revalidate  
> Only Valid passes  
> Valid  
> Go to D  
> Adjusted or Invalid  
> Go to F  
> handler · D / Configure hardware  
> Revalidation passed  
> Success  
> Go to E  
> Failure  
> Go to F  
> Camera · E / Update active streams  
> handler succeeded  
> Camera · F / Return error  
> Check or configuration failed  
> Adjusted is subject to review in the application's validate, but is  
> rejected in configure.  
> v1 · Application · Call configure  
> v1 → v2 · State check  
> v2 · Camera · Check state  
> v2 → v3 · Allowed state  
> v2 → v6 · EACCES or ENODEV  
> v3 · Camera · Revalidate  
> v3 → v4 · Valid  
> v3 → v6 · Adjusted or Invalid  
> v4 · handler · Configure hardware  
> v4 → v5 · Success  
> v4 → v6 · Failure  
> v5 · Camera · Update active streams  
> v6 · Camera · Return error

### Result for a Raw entry that you added yourself

If you directly add a Raw entry to the preview candidate, the outcome differs as follows.

| Condition | The added Raw entry |
| --- | --- |
| `rkisp1`, first entry is processed video | Removed |
| `imx8-isi`, camera has 1 stream | Truncated because it exceeds the limit |
| `imx8-isi`, 2 or more streams and first entry is processed video | Changed to `YUYV` |
| `imx8-isi`, 2 or more streams and first entry is Raw | Matched to the first entry's Raw format and size |

In `imx8-isi`, the preview candidate for a sensor that outputs only Bayer data can be Raw. So you need to check the format of the first entry before adding another entry. With two entries, the width limit drops to 2048, and if there is no suitable sensor size, the result is `Invalid`.

### Failure points and what to check

| Failure point | Result | What to check |
| --- | --- | --- |
| Camera disconnected | `-ENODEV` | Device state |
| Not yet acquired or a disallowed state | `-EACCES` | Whether `acquire()` was called |
| Revalidation result is not `Valid` | `-EINVAL` | Compare whether the object changed |
| Handler's `configure` fails | The handler's error value | Handler log and device state |
| Handler does not associate a `Stream` | Logs `Fatal` | Handler implementation error |

What settings remain in the hardware when the handler fails partway through was not verified. An empty configuration is judged as `Invalid` by both `rkisp1` and `imx8-isi`.

## <a id="d1-dev-rkisp1-paths"></a>Assigning the main and self paths in rkisp1

The `validate()` of `rkisp1` assigns each entry to the main path or the self path. The two paths can differ in the formats and sizes they accept.

The order of entries does not directly determine their paths. When candidates are created from roles, the first entry is based on the main path and the second entry on the self path. `validate()` decides the final assignment again.

### Number of paths

A media device is represented as a graph of connected components, and each component is called an entity. If an entity named `rkisp1_selfpath` exists, 2 paths are available. Otherwise, there is 1 path, the main path.

`createCamera()`, the function that creates a camera, registers the streams of both paths with the camera even if there is no self path. Therefore, a size of 2 for `streams()` does not mean that both streams can be received together.

### Entry cleanup

`validate()` first cleans up the list.

1. An empty configuration or an invalid sensor configuration results in `Invalid`. For the bit depth of the sensor configuration, which is the number of bits representing one pixel value, only 8, 10, and 12 are accepted.
2. Entries beyond the path count are truncated from the end and marked `Adjusted`. With one path, only the first entry remains.
3. If the first remaining entry is Raw, only that one is kept. Otherwise, all Raw entries are removed.

The reason for number 3 is that Raw and processed video cannot be captured at the same time, and a code comment explains that the first stream is allowed to decide the type.

Truncation to the upper limit happens before the Raw cleanup. So with two paths, if you pass `[YUV, Raw, YUV]`, the third is cut first, Raw is removed, and only one `YUV` remains. This means that even if you pass two processed images and one Raw, only one processed image may remain. If you pass `[Raw, YUV]`, only Raw remains.

### Evaluation order and assignment

If there are two entries and the first entry fits both paths, evaluation starts with the second entry. This is because the first entry can also be handled on whichever path the second entry does not use. If both entries fit either path, the second gets the main path and the first gets the self path.

Each entry is tested in the following order. If there is no self path, only the main path is tested.

1. Tests the main path without adjusting any values.
2. Tests the self path without adjustment.
3. Tests the main path with adjustment allowed.
4. Tests the self path with adjustment allowed.

If all remaining paths reject it, the result is `Invalid`. No code undoes the earlier assignments and searches again.

An entry with a buffer count smaller than 4 does not pass the attempt without adjustment. In the attempt with adjustment, the count is raised to 4 and the result is `Adjusted`.

### How does rkisp1 assign paths?

If there are two entries and the first fits both paths, the second entry is evaluated first.

> How does rkisp1 assign paths?  
> validate · A / Count and Raw cleanup  
> Based on first entry format  
> Remaining entries  
> B / Decide evaluation order  
> First entry fit  
> Per-entry evaluation  
> C / Try without adjustment  
> main, then self  
> Accept as is  
> Go to E  
> Neither path possible  
> Go to D  
> D / Try with adjustment  
> No-adjustment failed  
> Adjust and accept  
> Go to E  
> Reject all  
> Go to F  
> E / Path fixed  
> Acceptable  
> Next entry exists  
> Back to C  
> F / Return Invalid  
> Reject all remaining paths  
> If there are two entries and the first fits both paths, the second entry is  
> evaluated first.  
> v1 · validate · Count and Raw cleanup  
> v1 → v2 · Remaining entries  
> v2 · validate · Decide evaluation order  
> v2 → v3 · Per-entry evaluation  
> v3 · validate · Try without adjustment  
> v3 → v5 · Accept as is  
> v3 → v4 · Neither path possible  
> v4 · validate · Try with adjustment  
> v4 → v5 · Adjust and accept  
> v4 → v6 · Reject all  
> v5 · validate · Path fixed  
> v5 → v3 · Next entry exists  
> v6 · validate · Return Invalid

### Exception: when a dewarper is used

The dewarper is a device that processes video again after the ISP output, for purposes such as lens distortion correction. Processed video that uses the dewarper is judged by slightly different criteria. Even in the attempt without adjustment, adjustment of the path is allowed, and it is rejected when the dewarper output is adjusted.

Here, rejection means that this one attempt fails. It does not mean that the configuration immediately becomes `Invalid`. Processing moves on to the next attempt in the order above. In attempts that allow adjustment, the dewarper output is not rejected for having been adjusted.

### Cases where a role request is rejected

Where the rejection happens and what is logged depend on the number of roles and the number of paths. The table below assumes requests that have passed the camera state check.

| Request | Where it is rejected first | `rkisp1` log |
| --- | --- | --- |
| One path and two roles | The path count check in `rkisp1`'s `generateConfiguration()` | `Too many stream roles requested` |
| Two paths, one Raw and one other role | The Raw role check in the same function | `Can't capture both raw and processed streams` |
| Three or more roles | The stream count check in `Camera` | None, because the handler is not called |

All three cases return `nullptr`. For example, a `[Viewfinder, Raw]` request leaves a Raw mixing log on a device with two paths. On a device with one path, it is caught by the path count check first.

Neither side returns an adjusted candidate. Therefore, the Raw cleanup rules above apply to configurations that are created or modified directly.

The comment in `configure()` states that the i.MX8MP has only one path. The i.MX8MP is a member of the i.MX8 family. However, the code that calculates the limit checks whether `rkisp1_selfpath` is present, not the chip revision.

## Pipe allocation and unsupported combinations in imx8-isi

`imx8-isi` fixes the upper limit on the number of streams per camera before it checks any configuration combination. The limit is fixed in the matching stage, where the handler finds the devices it will take charge of and sets up the camera.

### How pipes are divided among cameras

A pipe is the unit in the ISI that receives and processes a stream's buffers. Each camera's share is the number of pipes divided by the number of cameras, using integer division.

`ISICameraData` is the object that holds the data for one camera. This object creates as many streams as the smaller of two values: the camera's share, and 3, which is the value of the constant `kNumStreams`.

The crossbar is a switching device that connects multiple sensor inputs to ISI pipes. For each camera, the handler picks a non-overlapping start position for the crossbar outputs and registers the routes. If there are more cameras than pipes, matching fails.

### Validation that depends on the first entry

The `validate()` of `imx8-isi` cuts off the entries that exceed the limit and marks the result as `Adjusted`. It then selects the validation method based on the format of the first remaining entry. So changing the order of the entries changes the result.

A media bus code is a value that indicates the format of data exchanged between the sensor and hardware blocks. The table below calls it code for short. RGB is a way of representing color with red, green, and blue components.

| Item | First entry is Raw (`validateRaw`) | First entry is processed video (`validateYuv`) |
| --- | --- | --- |
| First entry check | Adjusted to a supported Raw format; `Invalid` if there is no corresponding code | `Invalid` if the sensor has no suitable YUV or RGB code |
| Format of other entries | All take the first entry's Raw format | Raw and unsupported formats become `YUYV`; supported processed formats are kept |
| Size | The first entry's size is fitted to the limit, then all are set to the same size | Each entry is fitted to the limit separately |

If any value changes, the result is `Adjusted`. Streams are associated in entry order.

### Size limits and sensor size selection

If there are two or more entries, the upper limit of the input width becomes 2048. The size limit applies to width and height separately. So if you request a large size, only the width may be reduced while the height stays the same. You therefore need to check the aspect ratio as well.

The sensor size is chosen within the code that matches the format of the first entry. The first size encountered in the list that is at least the width and height of the largest request and within the width limit is selected.

### How does imx8-isi validate depending on the first entry?

The order of entries determines whether the Raw path or the processed-image path is taken.

> How does imx8-isi validate depending on the first  
> entry?  
> validate · A / Count and width limits  
> 2048 if two or more  
> First entry Raw  
> Go to B  
> First entry processed  
> Go to C  
> validateRaw · B / Match all to the first Raw  
> First entry is Raw  
> Raw code exists  
> Go to D  
> No Raw code  
> Go to F  
> validateYuv · C / Adjust processed format per entry  
> First entry is processed  
> YUV/RGB code exists  
> Go to D  
> No YUV/RGB code  
> Go to F  
> validate · D / Search sensor sizes  
> Format validation passed  
> Size exists  
> Go to E  
> No size  
> Go to F  
> validate · E / Valid or Adjusted  
> Suitable size exists  
> validate · F / Return Invalid  
> No code or size  
> The order of entries determines whether the Raw path or the  
> processed-image path is taken.  
> v1 · validate · Count and width limits  
> v1 → v2 · First entry Raw  
> v1 → v3 · First entry processed  
> v2 · validateRaw · Match all to the first Raw  
> v2 → v4 · Raw code exists  
> v2 → v6 · No Raw code  
> v3 · validateYuv · Adjust processed format per entry  
> v3 → v4 · YUV/RGB code exists  
> v3 → v6 · No YUV/RGB code  
> v4 · validate · Search sensor sizes  
> v4 → v5 · Size exists  
> v4 → v6 · No size  
> v5 · validate · Valid or Adjusted  
> v6 · validate · Return Invalid

### Exceptions and cautions

If two streams are requested and the sensor's output widths are all greater than 2048, there is no suitable size, so the result is `Invalid`.

When candidates are created from roles, there are cases where a processed video configuration cannot be created. One example is when the sensor does not provide any YUV-family code. In this case, the `StillCapture`, `Viewfinder`, and `VideoRecording` roles also get a Raw configuration. Therefore, you need to check the format of the candidates you receive.

Applying the 2048 limit when there are two or more entries is based on the i.MX8MP, which has 2 channels. This is left as a TODO comment in the code. Do not generalize the same conclusion to chips with more channels.

## Raspberry Pi's decision on Raw mixing

In this chapter, VC4 and PiSP are names that distinguish the two Raspberry Pi camera platforms. 1 directly supplied Raw and 1 processed video pass the count checks on both platforms. Within the code examined, no entry is removed, which differs from `rkisp1`, which removes Raw.

### Order of checks

The check goes through the common `validate()` and the platform-specific function `platformValidate()` that is called inside it.

1. If the configuration is empty or the sensor configuration is wrong, the result is `Invalid`.
2. Entries are split into a Raw list and an output list, and each list is sorted from the largest size.
3. The sensor format is chosen. If the sensor configuration is not specified and there is a Raw, the bit depth and size of the Raw become the reference. If the bit depth or size of an explicitly specified sensor configuration differs from the selection result, the result is `Invalid`.
4. It performs the count check and Raw adjustment that suit the platform.
5. The Raw and processed video formats are tried on the device, and changed values are applied to the configuration.

Because of step 3, adding a Raw entry can change the basis for choosing the sensor format. The detailed rules for sensor configuration are covered in the next chapter.

### Raspberry Pi validation of mixed configurations

A mix of Raw and processed streams can pass the count check and still be rejected by a later check.

> Raspberry Pi validation of mixed configurations  
> validate · Basic checks  
> Configuration and sensor  
> configuration  
> Empty or invalid  
> configuration  
> Passed  
> validate · Classify entries  
> and select sensor format  
> Basic checks passed  
> Sensor configuration  
> mismatch  
> Sensor configuration matches  
> platformValidate · Count  
> check and Raw adjustment  
> VC4 or PiSP  
> Count exceeded  
> 1 Raw, at most 2 outputs  
> validate · Try device format  
> Platform checks passed  
> Format try failed  
> Success  
> validate · Valid or Adjusted  
> Try succeeded  
> validate · Invalid  
> Check failed  
> A mix of Raw and processed streams can pass the count check and still be  
> rejected by a later check.  
> v1 · validate · Basic checks  
> v1 → v6 · Empty or invalid configuration  
> v1 → v2 · Passed  
> v2 · validate · Classify entries and select sensor format  
> v2 → v6 · Sensor configuration mismatch  
> v2 → v3 · Sensor configuration matches  
> v3 · platformValidate · Count check and Raw adjustment  
> v3 → v6 · Count exceeded  
> v3 → v4 · 1 Raw, at most 2 outputs  
> v4 · validate · Try device format  
> v4 → v6 · Format try failed  
> v4 → v5 · Success  
> v5 · validate · Valid or Adjusted  
> v6 · validate · Invalid

### Differences and unverified points

The size and format of Raw can change to fit the sensor format and platform constraints, in which case the result is `Adjusted`. If the later format test on the device fails, the result is `Invalid`.

The process of creating candidates also differs from `rkisp1` and `imx8-isi`. Raspberry Pi's `generateConfiguration()` does not call `validate()` before returning the candidates. So even if the two `[Viewfinder, Raw]` candidates come back, this does not mean they have passed the platform checks. The application must call the validation function.

The initial buffer count also differs by role: `Raw` is 2, `StillCapture` is 1, and `VideoRecording` and `Viewfinder` are 4.

A VC4 code comment says one Raw "or" two processed videos. However, the count check condition itself does not reject a mix of 1 Raw and processed video. The later part of processed video adjustment was not verified on either platform.

## Request queue and buffer count

`Request` is a unit of work that carries the buffers and control values used for capture and is put into the camera's queue. This chapter also calls it a request. The number of requests handled after configuration is complete is a value separate from the number of streams.

### Order in which requests go to the device

An application can queue as many requests as it wants. The handler puts the requests in a waiting queue and sends the ones that are ready to the device in the order they were queued. If the request at the front is not ready, later requests do not overtake it.

`maxQueuedRequestsDevice_` is the handler's limit on the number of requests sent to the device at the same time. When the number of requests in the device reaches this value, the rest wait.

```
It puts the request at the back of the waiting queue
If the number of requests in the device is at the limit, it waits
If the front request has not finished preparing, it waits
It takes out the front request and sends it to the device
If delivery fails, it cancels that request
```

### When do queued requests go to the device?

The number of queued requests can differ from the number of requests being processed by the device.

> When do queued requests go to the device?  
> Application · A / Request queueing  
> App decides the count  
> Accept  
> handler · B / Hold in waiting queue  
> Keep queueing order  
> Front request  
> handler · C / Check dispatch conditions  
> Ready and capacity available  
> Not ready or limit reached  
> Back to B  
> Ready, capacity available  
> Go to D  
> Device · D / Process request  
> rkisp1 limit 4  
> The number of queued requests can differ from the number of requests being  
> processed by the device.  
> v1 · Application · Request queueing  
> v1 → v2 · Accept  
> v2 · handler · Hold in waiting queue  
> v2 → v3 · Front request  
> v3 · handler · Check dispatch conditions  
> v3 → v2 · Not ready or limit reached  
> v3 → v4 · Ready, capacity available  
> v4 · Device · Process request

### Limit and number of buffers

`bufferCount` is a configuration value that gives the number of buffers to use for one stream. `rkisp1` sets the request limit to 4. The minimum buffer count is also 4, but the two constants have different roles.

| Value | `rkisp1` | `imx8-isi` |
| --- | --- | --- |
| Limit on requests sent to the device at once | 4 | Not set separately in the constructor; the default was not checked |
| Per-stream `bufferCount` | Candidates are made with 4; smaller values are raised to 4 | Candidates are made with 4. Processed video validation has no minimum check |

`imx8-isi` uses each stream's `bufferCount` as is when exporting and importing buffers.

### Preparation failure and start failure

A request that fails during preparation or delivery to the device is cancelled.

The `start()` of `imx8-isi` is a function that starts the active streams one after another. If it fails partway, it returns an error without rolling back, within this function, the streams it has already started. Whether the caller cleans them up has not been checked, so a fault injection test that deliberately causes an error is needed.

## Request creation and reuse in cam

`cam` creates a fixed number of requests and reuses completed requests. The request count `nbuffers` is the minimum of the buffer counts allocated for each stream.

One request holds the buffer with the same index from each stream. In streams with more buffers, the leftover buffers are not placed in these requests.

### Start order

A sink is an object that receives completed requests from `cam` and processes them. For example, it is created when the screen output or file option is used.

1. Buffers are allocated for each stream, and the number of requests is decided.
2. Requests are created and buffers are put into them. If there is a sink, the buffers are mapped to the sink.
3. Start the sink, then start the camera.
4. Queue the requests. On failure here, stop the camera and the sink.

### Checks after completion

`captureDone` is the signal sent when the capture limit is reached. The conditions are evaluated in the order shown in the table.

| Order | Condition | Behavior |
| --- | --- | --- |
| 1 | The request was cancelled | Neither processes nor requeues it |
| 2 | The capture limit was already reached | Returns immediately |
| 3 | There is a sink | Passes the request to it and records whether the sink holds it |
| 4 | Incrementing the completion count reaches the limit | Sends `captureDone` and returns |
| 5 | The sink holds the request | Returns, and attempts requeuing in `sinkRelease()` |
| 6 | Otherwise | Calls `reuse(Request::ReuseBuffers)`, then tries to queue it again |

`sinkRelease()` in the table is a function of `cam` that runs next when the sink releases a request. The call in the last row of the table makes the request be reused while keeping its buffers.

Requests held by the sink are also included in the completion count. So the termination signal is sent even if the sink holds the last request.

### cam completion check and request reuse

The limit check comes before the held-request check, and the queueing limit is also checked when queueing again.

> cam completion check and request reuse  
> cam · A / Queue request  
> Queue count within limit  
> Completion notification  
> cam · B / Deliver to sink, increment completion count  
> Not cancelled, limit not yet reached  
> Limit reached  
> Go to C  
> Not reached, held  
> Go to D  
> Not reached, not held  
> Go to E  
> cam · C / Emit captureDone  
> Completion count reaches limit  
> sink · D / Hold request  
> Limit not reached, returns false  
> sinkRelease  
> cam · E / Attempt reuse and queueing  
> Immediately or on sinkRelease  
> Queue count below limit  
> Back to A  
> The limit check comes before the held-request check, and the queueing limit  
> is also checked when queueing again.  
> v1 · cam · Queue request  
> v1 → v2 · Completion notification  
> v2 · cam · Deliver to sink, increment completion count  
> v2 → v3 · Limit reached  
> v2 → v4 · Not reached, held  
> v2 → v5 · Not reached, not held  
> v3 · cam · Emit captureDone  
> v4 · sink · Hold request  
> v4 → v5 · sinkRelease  
> v5 · cam · Attempt reuse and queueing  
> v5 → v1 · Queue count below limit

### Number of times queued, and exceptions

`queueCount_` is the number of times `cam` has queued a request. It is a different value from `captureCount_`, which is the number of completions.

When the number of times requests were queued reaches the limit, `queueRequest()` queues nothing and returns 0. The same is true when it is called from `sinkRelease()`. So if the limit is smaller than the number of requests, some requests are not queued, but this is not an error. If the limit is 0, capture continues until the user stops it.

The return value of the re-insertion is not checked. The queue count is also incremented before it is known whether delivery to the device succeeded. When investigating a shrinking number of requests, you need to check these two points.

## Partial failure of buffer delivery in imx8-isi

`imx8-isi` queues the buffers in one request to the per-stream pipes, one after another. It returns immediately on the first failure.

### Normal completion

Normal completion arrives one buffer at a time. `bufferReady()` is the function that receives a completed buffer and finds the request that the buffer belongs to. It reports request completion when the last buffer has also completed. Therefore, the arrival of one stream's buffer alone does not finish the request.

### Value used to find a pipe

| Value | Meaning |
| --- | --- |
| `xbarSourceOffset_` | The starting position: the number of previously registered cameras multiplied by the streams per camera |
| `pipeIndex()` | The stream's index plus the starting position |

The crossbar routes for all cameras are applied together when the device is acquired while the use count is 0. If applying them fails, the acquisition fails. Therefore, a product that uses two cameras must verify concurrent capture in addition to the results of testing one camera at a time.

### State after a failure partway through

This function contains no code that returns the buffers put in earlier.

According to the common handler's description, a request that fails delivery to the device is cancelled. However, when buffers already in the device are returned could not be confirmed. An error injection test that fails delivery for the second of two streams is needed.

### Request buffer delivery and partial failure

Even when an error is returned, previously accepted buffers can remain in the device.

> Request buffer delivery and partial failure  
> handler · A / Deliver next buffer  
> Request's per-stream buffers  
> Success  
> Go to B  
> Failure  
> Go to C  
> Pipe · B / Buffer accepted  
> queueBuffer succeeds  
> Buffers remaining  
> Back to A  
> No buffers remaining  
> Go to D  
> handler · C / Return error  
> queueBuffer fails  
> handler · D / Wait for request completion  
> All buffers delivered  
> Even when an error is returned, previously accepted buffers can remain in  
> the device.  
> v1 · handler · Deliver next buffer  
> v1 → v2 · Success  
> v1 → v3 · Failure  
> v2 · Pipe · Buffer accepted  
> v2 → v1 · Buffers remaining  
> v2 → v4 · No buffers remaining  
> v3 · handler · Return error  
> v4 · handler · Wait for request completion

## Confirmed test coverage and next tests

The platform behavior in this chapter was confirmed by reading the code and was not verified by execution. Three related tests were run with `Meson` in WSL, a Linux environment inside Windows. All three tests were SKIP (exit value 77). SKIP means that verification was skipped, not that it passed. No hardware tests were done.

### Tests that are written

| Test | Checks written | Not covered |
| --- | --- | --- |
| `configuration_default` | One `VideoRecording` and an empty role list | Multiple streams and Raw mixing |
| `configuration_set` | Rejection before acquisition, doubled size setting, `0x0` rejection | Per-platform limits |
| `camera_reconfigure` | 10 single-stream reconfigurations and file descriptor count | Path assignment and pipe distribution |

`vimc`, the target of these three tests, is a virtual media driver used for testing without a real camera. Therefore, even a pass does not guarantee the behavior of `rkisp1` or `imx8-isi`.

You should also consider that `camera_reconfigure` does not check the return value of the `startAndStop()` function it calls. So even if this function returns a failure, a test does not reveal it through that return value.

The `camera-sensor` test also checks the `vimc` sensor. What it checks is the code, size, resolution, and the selection by `getFormat()`; it does not cover the pipeline's stream decisions.

### Capture test of `lc-compliance`

For this test, only the code was checked. It was not run.

1. It tests four single roles and four two-role combinations.
2. With request counts of 1, 2, 3, 5, 8, and 89, they test capture, repeated start and stop, and stop with requests outstanding.
3. The number of entries in the candidates must equal the number of roles.
4. The buffer count is set to the largest value among the streams. The buffer policy therefore differs from that of `cam`.

`[Viewfinder, Raw]` and the three-role combination are not in the test list. If no candidate is received, the result is SKIP, and this does not mean that support has been confirmed.

### Tests to run next

On one target board, request `[Viewfinder, Raw]` and record whether a candidate exists, the number of entries, the formats, and the sizes. Then construct the same combination directly and compare the results of `validate()` and `configure()`. For products with two cameras, you also need to verify completion when both cameras are used at the same time.

### Board test order for two roles

This is a test plan for a success scenario in which the app directly requests Viewfinder and Raw and receives a candidate. It does not report a test that was run. The purpose is to compare the request with the results. If there is no candidate, directly constructing the configuration is a separate test.

> Board test order for two roles  
> UML / Activity  
> Test app · Request a two-role candidate  
> Request Viewfinder and Raw on an acquired camera  
> on the target board  
> \[When a candidate is returned\]  
> Test app · Record the candidate  
> Presence, entry count, formats and sizes  
> \[After recording the candidate\]  
> Test app · Build the same combination  
> directly  
> Set the requested values to compare in the entries  
> \[After building the configuration\]  
> Test app · Compare the validate result  
> In the success case, Valid with requested values  
> kept  
> \[When the result is Valid\]  
> Test app · Compare the configure result  
> Check for a return of 0 and compare applied values  
> with the request  
> This is a test plan for a success scenario in which the app directly  
> requests Viewfinder and Raw and receives a candidate. It does not report a  
> test that was run. The purpose is to compare the request with the results.  
> If there is no candidate, directly constructing the configuration is a  
> separate test.  
> v1 · Test app · Request a two-role candidate  
> v1 → v2 · When a candidate is returned  
> v2 · Test app · Record the candidate  
> v2 → v3 · After recording the candidate  
> v3 · Test app · Build the same combination directly  
> v3 → v4 · After building the configuration  
> v4 · Test app · Compare the validate result  
> v4 → v5 · When the result is Valid  
> v5 · Test app · Compare the configure result

## Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Separating candidate generation, adjustment by `validate()`, and revalidation by `configure()` helps narrow down the stage at which the request was changed or rejected. |
| Code to open first | Open `validate()` of `rkisp1` first, then follow the order of truncating entries that exceed the number of paths, handling Raw, and assigning paths. |
| Example change | If the priority of retained entries needs to change, review the order of truncation and Raw handling, and also check the number of paths with and without `rkisp1_selfpath`. |
| Scope of impact | Changing the cleanup order can change which entries remain in a configuration you created or modified yourself, and how the main and self paths are assigned. Role requests that exceed the number of paths, and mixed-role requests that include Raw, are rejected with `nullptr`, so do not use candidate acceptance by `cam` as the means of verifying this change. |
| Regression tests | If the current behavior is to be kept, test on a device with two paths whether `[YUV, Raw, YUV]` leaves one `YUV` and `[Raw, YUV]` leaves one Raw. |

[Start with the relevant section](#d1-dev-rkisp1-paths)
