# Stream Candidates and Path Assignment

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You may receive a candidate configuration for preview, change one size, apply it and have it rejected. A candidate is not a finalized configuration but a starting point for validation.

<details open>
<summary>Terms in this document: Stream, StreamRole, CameraConfiguration, Raw, and 21 more</summary>

- **Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.
- **StreamRole**: A value stating the intended use, such as preview, recording, still image, or Raw.
- **CameraConfiguration**: CameraConfiguration holds StreamConfiguration objects in order and validates them together. If CameraConfiguration::validate returns Adjusted, check what changed before applying the configuration.
- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **YUV**: A way of representing image color as one brightness component and two color difference components.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **Dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **Crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **Media Bus Code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **PiSP**: The name of the image processing hardware used in the Raspberry Pi 5. libcamera handles it with a pipeline handler separate from the one for the VC4 family.
- **bufferCount**: A configuration value giving the number of buffers to use for one stream.
- **Mapping**: Connecting a Buffer so that a program or an output device can use it. For example, when cam saves to a file, it connects the Buffer to a memory address of the program so that the Buffer contents can be read.
- **vimc**: A virtual media driver used for testing without a physical camera.
- **File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.
- **lc-compliance**: A libcamera command-line program that tests whether a camera behaves as libcamera expects.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

Camera::generateConfiguration() takes a list of StreamRole values, which express the intended uses, and returns a CameraConfiguration candidate created by the Handler. A Stream is one video output of a camera. After modifying the candidate, the application calls validate() to determine whether it is Valid and usable as is, Adjusted with changed values, or Invalid and impossible to configure. Camera::configure() validates again so that values changed in the meantime are not passed to the device, and hands only a Valid configuration to the Handler. Camera is responsible for the state checks and the device-specific Handler for output combinations and path assignment, so look for the cause of a rejection in these two stages separately.

[From Camera Discovery to Capture Start · Apply config](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [Rejection paths and active stream updates in configure](#d1-fig-dev-configure-revalidation)

[Output combinations and Streams](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html)

## Stream configuration objects and application order

### Raw and processed image data

The sensor converts light into image data, and Raw is sensor Bayer data before processing. Bayer describes an arrangement of red, green, and blue pixels. The ISP applies color correction, noise reduction, and other processing to the raw data to produce processed video.

### Links between Camera, stream configurations, and handlers

libcamera is the camera software that provides the objects in this chapter. The object an application calls when it works with one camera is `Camera`.

One video output of a camera is represented by an object called `Stream`.

The intended use is indicated by a value called `StreamRole`. Below, this value is called a role. The preview role is `Viewfinder`. The video recording role is `VideoRecording`. The still image role is `StillCapture`. The raw data role is `Raw`.

The object that holds stream configurations in order and validates them together is `CameraConfiguration`. One configuration inside the object is called an entry. An entry contains the Format, size, and Buffer count. A Buffer is the memory that holds one captured image.

A pipeline handler is an object that takes care of processing that differs by device type, and it is called a handler for short. `Camera` receives the application's request and calls the handler.

The `rkisp1` handler in this chapter manages an ISP that has output paths called the main path and the self path.

The ISI is a device in the i.MX8 family that takes video input and processes its size and Format. The `imx8-isi` handler is in charge of this device.

### Steps from camera acquisition to request queuing

```
Acquire the right to use the camera
generateConfiguration(): create candidate settings that fit the roles
The application changes candidate values if needed
validate(): check the configuration and adjust it if needed
configure(): apply the validated configuration to the device
Start capture and put requests in the queue
```

Here, a request is a unit of work that asks the camera to capture an image. A queue is a list where work waits to be processed in the order it was put in.

The step of obtaining the right to use is called acquisition. The `acquire()` function handles this step. A camera appearing in the list does not mean it has been acquired.

`validate()` has three possible results.

1. `Valid` means that the configuration can be used as it is.
2. `Adjusted` means that values were changed.
3. `Invalid` means that the configuration cannot be accepted.

## Generation and selection of role-based configurations

`generateConfiguration()` is a function that takes a list of roles and creates candidate configurations. The returned object is not a finalized configuration but a candidate to start from. Creating a candidate, editing the settings directly, and validating and applying them are separate steps.

### Camera prechecks and handler candidate generation

Camera's generateConfiguration() checks the camera state and then returns nullptr if the number of roles exceeds the size of streams(). The request must pass this preliminary check to reach the handler's candidate generation and its upper limit check.

`rkisp1` and `imx8-isi` call `validate()` internally after creating the candidate, and discard the returned status. So the returned object may already have adjustments applied. An object that is `Invalid` may also be returned.

### Role retries and candidate acceptance in cam

`cam` is a program that takes command-line options, configures a camera, and captures. Among them, the stream option is where you write the role and settings of each stream you want.

1. If there is at least one stream option, only the one role list built from those options is tried. A code comment explains that when roles are specified, there is no need to try other roles. The role of an entry whose role is omitted or written wrongly becomes `Viewfinder`.
2. If there are no stream options at all, a single `Viewfinder` is tried first. If that fails, a single `Raw` is tried. The two roles are not requested together.
3. It is accepted if there are candidates and the number of entries equals the number of roles. Formats and sizes are not compared at this stage.
4. After the video orientation option and the stream options are applied to the candidate, `validate()` is called.
5. If the result is `Invalid`, it stops. If it is `Adjusted`, it stops only when the `--strict-formats` option is present.

### Branches from role-list trials to configuration storage

With stream options there is one role list, and Raw is not retried.

> Branches from role-list trials to configuration storage  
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

### Empty role lists and hidden format adjustments

Given an empty role list, `rkisp1` and `imx8-isi` return an empty configuration, and this is not a failure.

Specifying only a size still counts as having a stream option. In this case, `Raw` is not tried again. If you need Raw, you must specify `raw` directly in the role.

Adjustments already made during the handler's internal validation may not appear again as Adjusted during validation by cam. Therefore, even if --strict-formats passes, compare the pixelFormat and size of each entry with the original request.

For example, on `imx8-isi`, a Raw request can change into a candidate with a processed format called `YUYV`. This format uses the YUV method, which represents color as a brightness component and color-difference components. A candidate changed in this way can also be accepted if it has the same number of entries. The same is true for a candidate with Raw in a processed video role.

`cam` may also be built to support the display output option `--display`. With this option, it allows only one `Viewfinder` stream.

## Validation of added configurations and configure rechecks

`addConfiguration()` is a function that adds an entry directly to the configuration object. It appends to the end of the list without any check. So you can still build by hand a combination for which a role request gives no candidate. That combination is judged in `validate()`.

### Preserving requests and accepting adjusted results

When building a configuration directly, we recommend the following order.

1. The number of entries, format, size, and buffer count of the original request are saved separately. This is because `validate()` modifies the object's values in place.
2. Call `validate()`, and stop if the result is `Invalid`.
3. The result is compared with the saved request to decide whether to accept it.
4. The accepted object is validated again to check that the result is `Valid`.
5. Call `configure()` on the acquired camera and check the return value.

### State checks and Valid-only revalidation

`configure()` is the function that applies a validated configuration to the device. It first checks the camera state. If the camera is disconnected, it returns a `-ENODEV` error. If the state does not allow configuration, such as before acquisition, the error is `-EACCES`.

It then removes the `Stream` link from all entries and calls `validate()` again.

Only `Valid` passes here. `Adjusted` also becomes a `-EINVAL` error. This error means that the passed value or the request is not valid.

The libcamera handler writing guide explains that `validate()` must not trust its input. The revalidation in `configure()` can also be interpreted as having the same intent. However, this is an interpretation, and the guide does not directly state the reason for the revalidation.

If revalidation passes, the handler configures the hardware. After the handler succeeds, `Camera` updates the list of active streams. An active stream is a stream that takes part in this configuration. At this point, the camera state also becomes `Configured`, which means that configuration is complete.

### <a id="d1-fig-dev-configure-revalidation"></a>Rejection paths and active stream updates in configure

Adjusted is subject to review in the application's validate, but is rejected in configure.

Camera validates again in configure() and accepts only Valid. It returns an error if revalidation returns Adjusted or Invalid.

> Rejection paths and active stream updates in configure  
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

### Added Raw entry outcomes by hardware and first entry

If you directly add a Raw entry to the preview candidate, the outcome differs as follows.

| Condition | The added Raw entry |
| --- | --- |
| `rkisp1`, first entry is processed video | Removed |
| `imx8-isi`, camera has 1 stream | Truncated because it exceeds the limit |
| `imx8-isi`, 2 or more streams and first entry is processed video | Changed to `YUYV` |
| `imx8-isi`, 2 or more streams and first entry is Raw | Matched to the first entry's Raw format and size |

In `imx8-isi`, the preview candidate for a Sensor that outputs only Bayer data can be Raw. So you must check the Format of the first entry before adding an entry.

When there are two entries, the upper limit on width drops to 2048. If there is no suitable Sensor size at that point, the result is `Invalid`.

### Errors and checks for configure failures

| Failure point | Result | What to check |
| --- | --- | --- |
| Camera disconnected | `-ENODEV` | Device state |
| Not yet acquired or a disallowed state | `-EACCES` | Whether `acquire()` was called |
| Revalidation result is not `Valid` | `-EINVAL` | Compare whether the object changed |
| Handler's `configure` fails | The handler's error value | Handler log and device state |
| Handler does not associate a `Stream` | Logs `Fatal` | Handler implementation error |

Both `rkisp1` and `imx8-isi` judge an empty configuration as `Invalid`.

## <a id="d1-dev-rkisp1-paths"></a>Main and self path assignment in rkisp1

The `validate()` of `rkisp1` assigns each entry to the main path or the self path. The two paths can differ in the formats and sizes they accept.

The order of entries does not directly determine their paths. When candidates are created from roles, the first entry is based on the main path and the second entry on the self path. `validate()` decides the final assignment again.

### Self path availability and concurrent output limit

The operating system represents the connections between the devices that make up a camera as a graph called a media device. One component of this graph is called an entity.

If there is an entity named `rkisp1_selfpath`, 2 paths are available. If not, there is 1 path, the main path.

The function that creates a camera is `createCamera()`. This function registers the streams of both paths with the camera even if there is no self path. Therefore, a size of 2 for `streams()` does not mean that the two streams can be received together.

### Limit truncation and Raw mixing removal

`validate()` first tidies the list. The Sensor configuration that appears here is a set of settings with which the application specifies things such as the Sensor's bit depth or output size. Bit depth is the number of bits that represent one pixel value.

1. An empty configuration or a wrong Sensor configuration is `Invalid`. Only 8, 10, and 12 are accepted as the bit depth of the Sensor configuration.
2. Entries beyond the path count are truncated from the end and marked `Adjusted`. With one path, only the first entry remains.
3. If the first remaining entry is Raw, only that one is kept. Otherwise, all Raw entries are removed.

The reason for number 3 is that Raw and processed images cannot be captured at the same time. A code comment explains that the first stream is made to decide the type.

Truncation to the upper limit comes before Raw cleanup. So if you put in `[YUV, Raw, YUV]` when there are two paths, the third is cut first. Then Raw is removed and only one `YUV` remains. So even if you put in two processed images and one Raw, only one processed image may remain. If you put in `[Raw, YUV]`, only Raw remains.

### Entry evaluation order and path adjustment attempts

If there are two entries and the first entry fits both paths, evaluation starts with the second entry. This is because the first entry can also be handled on whichever path the second entry does not use. If both entries fit either path, the second gets the main path and the first gets the self path.

Each entry is tested in the following order. If there is no self path, only the main path is tested.

1. Tests the main path without adjusting any values.
2. Tests the self path without adjustment.
3. Tests the main path with adjustment allowed.
4. Tests the self path with adjustment allowed.

If all remaining paths reject it, the result is `Invalid`. No code undoes the earlier assignments and searches again.

An entry with a buffer count below 4 does not pass an attempt without adjustment. In an attempt with adjustment, the buffer count is raised to 4 and the result is `Adjusted`.

### Path acceptance, adjustment, and rejection branches

If there are two entries and the first fits both paths, the second entry is evaluated first.

> Path acceptance, adjustment, and rejection branches  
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

### Adjustment checks with a dewarper

The dewarper is a device that processes the video again after the ISP output, for purposes such as lens distortion correction. For processed images that use the dewarper, different decision criteria apply in attempts 1 and 2 above. This chapter calls these two attempts the attempts without adjustment.

In this case, values are checked in two places. First, the main path or the self path checks the values of the ISP output. Then the dewarper checks the values of the video that it will output. The dewarper output is separate from the ISP path, so the size is restored to the originally requested value before it is checked.

How an attempt without adjustment is judged depends on whether the dewarper is used. When the dewarper is not used, the attempt fails if a value changes in the check by the path, and the dewarper output is not checked.

When the dewarper is used, a changed value in the path's check does not cause failure. Instead, the attempt fails if a value is changed in the check of the dewarper output.

An attempt in which the path judges an entry as `Invalid` fails even if the dewarper is used.

One failed attempt does not immediately make the configuration `Invalid`. It moves on to the next attempt in the order above. In attempts 3 and 4, which allow adjustment, an attempt does not fail because the dewarper output was adjusted.

### Role request rejection by count and Raw mixing

Where the rejection happens and what is logged depend on the number of roles and the number of paths. The table below assumes requests that have passed the camera state check.

| Request | Where it is rejected first | `rkisp1` log |
| --- | --- | --- |
| One path and two roles | The path count check in `rkisp1`'s `generateConfiguration()` | `Too many stream roles requested` |
| Two paths, one Raw and one other role | The Raw role check in the same function | `Can't capture both raw and processed streams` |
| Three or more roles | The stream count check in `Camera` | None, because the handler is not called |

All three cases return `nullptr`. For example, a `[Viewfinder, Raw]` request leaves a Raw mixing log on a device with two paths. On a device with one path, it is caught by the path count check first.

Neither side returns an adjusted candidate. Therefore, the Raw cleanup rules above apply to configurations that are created or modified directly.

A code comment in `configure()` explains that the i.MX8MP, one of the i.MX8 family, has only one path. However, the code that calculates the upper limit checks whether `rkisp1_selfpath` is present, not the chip revision, that is, the hardware version.

## Pipe allocation and unsupported combinations in imx8-isi

`imx8-isi` first fixes the upper limit on the number of streams per camera, before it checks configuration combinations. It is fixed at the matching stage. Matching is the stage where the handler finds the devices it will take charge of and configures the camera.

### Per-camera pipe share and stream limit

A pipe is the unit in the ISI that receives and processes a stream's buffers. Each camera's share is the number of pipes divided by the number of cameras, using integer division.

The object that holds the data of one camera is `ISICameraData`. This object creates as many streams as the smaller of the per-camera share and the value 3 of the constant `kNumStreams`.

The crossbar is a switching device that connects multiple sensor inputs to ISI pipes. For each camera, the handler picks a non-overlapping start position for the crossbar outputs and registers the routes. If there are more cameras than pipes, matching fails.

### Raw and YUV validation by first entry format

The `validate()` of `imx8-isi` cuts off the entries that exceed the limit and marks the result as `Adjusted`. It then selects the validation method based on the format of the first remaining entry. So changing the order of the entries changes the result.

If the first entry is Raw, the `validateRaw` function validates it. If the first entry is processed video, the `validateYuv` function handles it.

A media bus code is a value that represents the data Format exchanged between the Sensor and hardware blocks, and it is called code below. RGB is a way of representing color with red, green, and blue components.

| Item | First entry is Raw (`validateRaw`) | First entry is processed video (`validateYuv`) |
| --- | --- | --- |
| First entry check | Adjusted to a supported Raw format; `Invalid` if there is no corresponding code | `Invalid` if the sensor has no suitable YUV or RGB code |
| Format of other entries | All take the first entry's Raw format | Raw and unsupported formats become `YUYV`; supported processed formats are kept |
| Size | The first entry's size is fitted to the limit, then all are set to the same size | Each entry is fitted to the limit separately |

If any value changes, the result is `Adjusted`. Streams are associated in entry order.

### Multistream width limit and sensor size selection

If there are two or more entries, the upper limit of the input width becomes 2048. The size limit applies to width and height separately. So if you request a large size, only the width may be reduced while the height stays the same. You therefore need to check the aspect ratio as well.

The sensor size is chosen within the code that matches the format of the first entry. The first size encountered in the list that is at least the width and height of the largest request and within the width limit is selected.

### Format adjustment and sensor size checks by first entry

The order of entries determines whether the Raw path or the processed-image path is taken.

> Format adjustment and sensor size checks by first entry  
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

### The 2048 width limit and Raw candidate fallback

If two streams are requested and the sensor's output widths are all greater than 2048, there is no suitable size, so the result is `Invalid`.

When candidates are created from roles, there are cases where a processed video configuration cannot be created. One example is when the sensor does not provide any YUV-family code. In this case, the `StillCapture`, `Viewfinder`, and `VideoRecording` roles also get a Raw configuration. Therefore, you need to check the format of the candidates you receive.

Applying the 2048 limit when there are two or more entries is based on the i.MX8MP, which has 2 channels. A channel is a hardware unit inside the ISI that processes video input. This point remains in the code as a to-do comment. So do not generalize the same conclusion to chips with more channels.

## Raw and processed stream mixing on Raspberry Pi

This chapter divides the Raspberry Pi camera Platform into VC4 and PiSP. VC4 is a family of video processing hardware in some models, and PiSP is the video processing hardware of the Raspberry Pi 5.

One directly added Raw entry and one processed video entry pass the count checks of both Platforms. This check does not remove entries, so it differs from `rkisp1`, which removes Raw.

### Sensor format selection and platform check order

The judgment uses `validate()`, which is common to both Platforms. Inside this function, `platformValidate()`, which performs the Platform-specific checks, is called.

1. If the configuration is empty or the sensor configuration is wrong, the result is `Invalid`.
2. Entries are split into a Raw list and an output list, and each list is sorted from the largest size.
3. The sensor format is chosen. If the sensor configuration is not specified and there is a Raw, the bit depth and size of the Raw become the reference. If the bit depth or size of an explicitly specified sensor configuration differs from the selection result, the result is `Invalid`.
4. It performs the count check and Raw adjustment that suit the platform.
5. The Raw and processed video formats are tried on the device, and changed values are applied to the configuration.

Because of number 3, adding a Raw entry can change how the Sensor Format is selected.

### Per-check accept/reject for mixed configs

A mix of Raw and processed streams can pass the count check and still be rejected by a later check.

> Per-check accept/reject for mixed configs  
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

### Unvalidated candidates and role-specific buffer defaults

The size and format of Raw can change to fit the sensor format and platform constraints, in which case the result is `Adjusted`. If the later format test on the device fails, the result is `Invalid`.

The process of creating candidates also differs from `rkisp1` and `imx8-isi`. Raspberry Pi's `generateConfiguration()` does not call `validate()` before returning the candidates. So even if the two `[Viewfinder, Raw]` candidates come back, this does not mean they have passed the platform checks. The application must call the validation function.

The initial buffer count also differs by role: `Raw` is 2, `StillCapture` is 1, and `VideoRecording` and `Viewfinder` are 4.

The VC4 code comment says one Raw "or" two processed images. However, the count check condition itself does not reject a mix of 1 Raw and processed images.

## Request queue limits and stream buffer counts

A `Request` is a unit of work that holds the Buffers and control values used for capture and is put into the camera queue. This chapter also calls it a request. The number of requests handled after configuration is complete is a value separate from the number of streams.

### Device dispatch by readiness and queue order

An application can queue as many requests as it wants. The handler puts the requests in a waiting queue and sends the ones that are ready to the device in the order they were queued. If the request at the front is not ready, later requests do not overtake it.

The handler keeps, in `maxQueuedRequestsDevice_`, the limit on requests sent to the device at the same time. When the requests inside the device reach this value, the rest wait.

```
It puts the request at the back of the waiting queue
If the number of requests in the device is at the limit, it waits
If the front request has not finished preparing, it waits
It takes out the front request and sends it to the device
If delivery fails, it cancels that request
```

### Wait-queue to device dispatch conditions

The number of queued requests can differ from the number of requests being processed by the device.

> Wait-queue to device dispatch conditions  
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

### Request limits and bufferCount by handler

The number of buffers used for one stream is given by a setting value called `bufferCount`.

`rkisp1` sets the limit on requests sent to the device to 4. The minimum buffer count of this handler is also 4, but the two constants have different roles. `rkisp1` sets the candidate's `bufferCount` to 4, and raises any smaller value to 4 during validation.

`imx8-isi` does not set a separate request limit in its constructor. It sets the candidate's `bufferCount` to 4, but the processed image validation has no minimum value check. When Buffers are exported and imported, each stream's `bufferCount` is used as it is.

### Request cancellation and partial stream start failure

A request that fails during preparation or delivery to the device is cancelled.

`start()` of `imx8-isi` is a function that starts the active streams one by one. If it fails partway, it returns an error without rolling back, within this function, the streams it already started. So the state after a failure must be checked with a fault injection test, which causes an error on purpose.

## Request creation and reuse in cam

`cam` creates a fixed number of requests and reuses completed requests. The number of requests is `nbuffers`, which is the minimum of the buffer counts allocated per stream.

One request holds the buffer with the same index from each stream. In streams with more buffers, the leftover buffers are not placed in these requests.

### Setup from buffer allocation to initial queuing

A sink is an object that receives completed requests from `cam` and processes them. For example, it is created when the screen output or file option is used.

1. Buffers are allocated for each stream, and the number of requests is decided.
2. A request is created and a Buffer is put into it. If there is a sink, the Buffer is mapped to the sink. A mapping is the work of connecting a Buffer so that a program or an output device can use it.
3. Start the sink, then start the camera.
4. Queue the requests. On failure here, stop the camera and the sink.

### Cancellation, capture limit, and sink retention checks

In `cam`, you can set a limit on the number of captures. The signal sent when this limit is reached is `captureDone`.

The sink can hold a request passed to it for a while. When it releases the request, this leads to the `sinkRelease()` function of `cam`.

A completed request is judged in the order of the table.

| Order | Condition | Behavior |
| --- | --- | --- |
| 1 | The request was cancelled | Neither processes nor requeues it |
| 2 | The capture limit was already reached | Returns immediately |
| 3 | There is a sink | Passes the request to it and records whether the sink holds it |
| 4 | Incrementing the completion count reaches the limit | Sends `captureDone` and returns |
| 5 | The sink holds the request | Returns, and attempts requeuing in `sinkRelease()` |
| 6 | Otherwise | Calls `reuse(Request::ReuseBuffers)`, then tries to queue it again |

The call in the last row of the table makes the request be reused while keeping the Buffers.

Requests held by the sink are also included in the completion count. So the termination signal is sent even if the sink holds the last request.

### Stop signal and requeue branches for completed requests

The limit check comes before the held-request check, and the queueing limit is also checked when queueing again.

> Stop signal and requeue branches for completed requests  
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

### Queue count limit and unchecked return values

The number of times `cam` has queued a request is `queueCount_`. This is a different value from `captureCount_`, which counts completions.

When the number of times queued reaches the limit, `queueRequest()` of `cam` queues nothing and returns 0. The same applies when it is called from `sinkRelease()`. So if the limit is smaller than the number of requests, some requests are not queued, but this is not an error. If the limit is 0, capture continues until the user stops it.

The return value of queuing it again is not checked. The queued count is also increased before it is known whether passing to the device succeeded. When investigating a drop in the number of requests, check these two points.

## Partial buffer delivery failure in imx8-isi

`imx8-isi` queues the buffers in one request to the per-stream pipes, one after another. It returns immediately on the first failure.

### Buffer completion and request completion condition

Normal completion arrives for each Buffer. The function that receives a completed Buffer is `bufferReady()`, and it finds the request that the Buffer belongs to. Request completion is reported when the last Buffer has completed. Therefore, the arrival of the Buffer of one stream alone does not finish the request.

### Crossbar source offset and pipe index

The start position that each camera uses in the crossbar is stored in `xbarSourceOffset_`. This value is the number of previously registered cameras multiplied by the number of streams per camera.

The `pipeIndex()` function obtains the number of the pipe that a stream will use. It is the stream's index plus the start position.

The crossbar routes for all cameras are applied together when the device is acquired while the use count is 0. If applying them fails, the acquisition fails. Therefore, a product that uses two cameras must verify concurrent capture in addition to the results of testing one camera at a time.

### Return timing of already delivered buffers

The function that puts in buffers one by one has no code that takes back the buffers put in earlier.

According to the description of the common handler, a request that fails to be passed to the device is cancelled. To find out when the buffers already in the device are returned in this case, a fault injection test is needed that makes passing the second of the two streams fail.

### Sequential buffer delivery and first-failure return

Even when an error is returned, previously accepted buffers can remain in the device.

> Sequential buffer delivery and first-failure return  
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

## Existing test coverage and additional board tests

Each test written in libcamera checks a different scope. When you judge a test result, you must also check that scope.

### Limits of configuration tests on vimc

| Test | Checks written | Not covered |
| --- | --- | --- |
| `configuration_default` | One `VideoRecording` and an empty role list | Multiple streams and Raw mixing |
| `configuration_set` | Rejection before acquisition, doubled size setting, `0x0` rejection | Per-platform limits |
| `camera_reconfigure` | 10 single-stream reconfigurations and file descriptor count | Path assignment and pipe distribution |

A File descriptor is a number that refers to a file or device that a program has opened.

The target of these three tests is `vimc`. This is a virtual media driver used for testing without a real camera. A driver is a program that operates a device inside the operating system. Therefore, even if the three tests pass, they do not guarantee the behavior of `rkisp1` or `imx8-isi`.

`camera_reconfigure` does not check the return value of the `startAndStop()` function that it calls. So even if this function returns a failure, that return value does not reveal it in the test.

The `camera-sensor` test also checks the `vimc` sensor. What it checks is the code, size, resolution, and the selection by `getFormat()`; it does not cover the pipeline's stream decisions.

### Role combinations and capture coverage in lc-compliance

`lc-compliance` is a command-line program that tests whether a camera behaves as libcamera expects. The capture tests are as follows.

1. It tests four single roles and four two-role combinations.
2. With request counts of 1, 2, 3, 5, 8, and 89, they test capture, repeated start and stop, and stop with requests outstanding.
3. The number of entries in the candidates must equal the number of roles.
4. The buffer count is set to the largest value among the streams. The buffer policy therefore differs from that of `cam`.

`[Viewfinder, Raw]` and the three-role combination are not in the test list.

For a role combination that received no candidate, capture behavior is not verified. Therefore, such a result must not be regarded as confirming support for that combination.

### Viewfinder–Raw and concurrent camera verification

Test on one target board in the following order.

1. Request `[Viewfinder, Raw]` and record whether there is a candidate, the number of entries, the Format, and the size.
2. Build the same combination by hand and compare the results of `validate()` and `configure()`.

For a product with two cameras, completion when both cameras are used at the same time must also be checked.

### From candidate request to manual comparison

This is the test plan for the success scenario in which the app directly requests Viewfinder and Raw and receives a candidate. The purpose is to compare the request with the result. If there is no candidate, run a separate test that builds the configuration by hand.

> From candidate request to manual comparison  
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
> requests Viewfinder and Raw and receives a candidate. The purpose is to  
> compare the request with the results. If there is no candidate, directly  
> constructing the configuration is a separate test.  
> v1 · Test app · Request a two-role candidate  
> v1 → v2 · When a candidate is returned  
> v2 · Test app · Record the candidate  
> v2 → v3 · After recording the candidate  
> v3 · Test app · Build the same combination directly  
> v3 → v4 · After building the configuration  
> v4 · Test app · Compare the validate result  
> v4 → v5 · When the result is Valid  
> v5 · Test app · Compare the configure result

## Impact and regression tests for rkisp1 cleanup changes

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Separating candidate generation, adjustment by `validate()`, and revalidation by `configure()` helps narrow down the stage at which the request was changed or rejected. |
| Code to open first | Open `validate()` of `rkisp1` first, then follow the order of truncating entries that exceed the number of paths, handling Raw, and assigning paths. |
| Example change | If the priority of retained entries needs to change, review the order of truncation and Raw handling, and also check the number of paths with and without `rkisp1_selfpath`. |
| Scope of impact | Changing the cleanup order can change which entries remain in a configuration you created or modified yourself, and how the main and self paths are assigned. Role requests that exceed the number of paths, and mixed-role requests that include Raw, are rejected with `nullptr`, so do not use candidate acceptance by `cam` as the means of verifying this change. |
| Regression tests | If the current behavior is to be kept, test on a device with two paths whether `[YUV, Raw, YUV]` leaves one `YUV` and `[Raw, YUV]` leaves one Raw. |

[Start with the relevant section](#d1-dev-rkisp1-paths)
