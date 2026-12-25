# Camera HAL SDD · Whole document

14 pages

This copy reflects the documentation at export time. Automated checks do not imply human approval.

## Contents

1. Getting started

   1. [Document guide](#doc-1)
   2. [Glossary](#doc-2)
2. For Vendors

   1. [Support Criteria and Next Steps for an Empty Camera List](#doc-3)
   2. [Vendor Handler Adoption Criteria and Fixes for Undetected Devices](#doc-4)
   3. [External camera alert and classification rules, open-failure handling](#doc-5)
   4. [Conditions and Stop Criteria for Simultaneous Raw and Preview Capture](#doc-6)
   5. [Sensor Support Conditions and Setup Failure Checks for New Boards](#doc-7)
   6. [State Checks and Retry Decisions After Path Setup Failures](#doc-8)
3. For Developers

   1. [CameraManager List Creation and Acquisition Failure Paths](#doc-9)
   2. [Tracing Factory Registration, match() Loops and Device Release](#doc-10)
   3. [CameraHalManager notification and open flows with failure causes](#doc-11)
   4. [Candidate Generation, Validation Order, and Stream Assignment Failures](#doc-12)
   5. [Pipeline Handler Sensor Format Selection, Apply Order, and Failures](#doc-13)
   6. [Tracing Route Lookup, Link Activation, and Format Propagation Calls](#doc-14)

<a id="doc-1"></a>

Getting started

# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

This document is an unofficial, AI-generated SDD based on public libcamera. The descriptions are pinned to libcamera v0.8.0, commit `9b18b442`. You can read it if you know how to run commands in a terminal.

<details open>
<summary>Terms in this document: AI, SDD, API, CPU, and 9 more</summary>

- **AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- **SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **CPU**: A CPU is the central processing unit that executes program instructions in a computer. In this context, IPA is needed only on platforms where the host CPU controls the ISP, which is the image processing unit.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **CameraManager**: The entry point through which a program first talks to libcamera. It finds devices, manages the camera list and works on a dedicated thread.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the [Glossary](#doc-2).

</details>

## Product overview

`libcamera` is an open source library for handling complex cameras on Linux, Android, and ChromeOS. Its design goal is to hide the differences in hardware that must be controlled together, such as sensors, receivers, and the `ISP`, and to give applications a consistent way to use them. However, this does not mean that every device is supported. Support depends on device-specific conditions such as the kernel driver, the handler, and the build configuration.

Your first check starts with the camera list. Even if the output of `cam -l` shows only `Available cameras:` with no entries, this alone is not enough to determine the cause or to conclude that the camera is unsupported. You need to check separately, in order, whether the camera appears in the list, whether it can be acquired, and whether frames complete.

## Key features

The official requirements cover camera enumeration and connect/disconnect notifications, use of one camera by a single process, multiple streams, per-frame controls, capability queries, and `3A` algorithms. In addition to the native API, there are also paths for connecting through `GStreamer`, a `V4L2` compatibility layer, and the `Android Camera HAL`. These are the intent and scope stated by the project, not results measured on a specific device. You need to check the available stream combinations and controls for each device.

Start with the chapter that matches what you want to do. Chapter 1 covers empty lists and your first success, Chapter 2 covers handler selection and lifetime, and Chapter 3 covers notifications and opening for external cameras. See Chapter 4 for the stream combination you want, Chapter 5 for validating and applying sensor settings, and Chapter 6 for link enablement and format negotiation.

## Architecture

Behind a common API, `libcamera` divides the responsibilities of camera management, device-specific processing, and image algorithms. This structure is meant to separate device-specific differences from the common parts.

| Component | Responsibility |
| --- | --- |
| `CameraManager` | Enumerates and manages cameras, and reports connection and disconnection if the kernel device supports it. |
| `Camera` | Provides the API used to acquire, configure, and capture from an individual camera. |
| `Pipeline Handler` | Matches devices, and handles configuration and execution of the device-specific pipeline. |
| `IPA` | On platforms that need it, uses algorithms such as `3A` to control the `ISP`. |

The table distinguishes responsibilities. It does not mean that every request passes through all four components in order. In particular, `IPA` is needed only on platforms where the host CPU controls the `ISP`, and sensors with a built-in `ISP` are not controlled by an `IPA` module.

## Getting started with customer deployment

First classify where the candidate device falls within the support scope. First success is defined as a state in which the camera entry in `cam -l`, successful acquisition, and completion of one frame have each been verified and recorded.

- [How should you interpret a device missing from the support table, or an empty camera list?](#d3-reader-guide)
- [What should you check if there is no attempt record for the delivered vendor handler?](#d4-reader-guide)
- [What should count as passing for external camera hotplug support?](#d5-reader-guide)
- [Can you promise the same stream combination when more cameras are added?](#d6-reader-guide)
- [What materials, besides a demo video, should you obtain to adopt a new sensor?](#d7-reader-guide)
- [What device state should be checked before retrying path setup?](#d8-reader-guide)

## Developer code navigation

On Debian/Ubuntu, install `g++` or `clang`, `meson` (1.0.1 or later), `ninja-build`, `pkg-config`, `libyaml-dev`, `python3-yaml`, `python3-ply`, `python3-jinja2`, and `libevent-dev` for `cam`. In the `libcamera` source obtained with `git clone`, run `meson setup build` and `ninja -C build install`, then check the list with `cam -l`.

- [At which stage should you start tracing a camera session creation failure?](#d9-reader-guide)
- [Will matching of the same device repeat if all camera IDs are duplicates?](#d10-reader-guide)
- [What is at risk if an external camera is removed before the callback is registered?](#d11-reader-guide)
- [If some of the requested streams disappear, which processing sequence should you examine?](#d12-reader-guide)
- [Where should you look first if applying succeeds but the sensor format differs?](#d13-reader-guide)
- [If format setup fails after the links are enabled, what has already changed?](#d14-reader-guide)

## Scope of the Six Chapters

| Chapter | Content covered | What you can judge after reading |
| --- | --- | --- |
| Chapter 1 | For Vendors — Support Criteria and Next Steps for an Empty Camera List · For Developers — CameraManager List Creation and Acquisition Failure Paths | Distinguish what an empty `cam -l` list does and does not tell you. Check the first success in three separate stages: 'visible in the list, acquired, frame completed'. |
| Chapter 2 | For Vendors — Vendor Handler Adoption Criteria and Fixes for Undetected Devices · For Developers — Tracing Factory Registration, match() Loops and Device Release | Judge whether the attempted handlers and the camera ID list must be checked together even when the exit code is 0. Also distinguish the fact that a test exists from the fact that the risk in question was verified. |
| Chapter 3 | For Vendors — External camera alert and classification rules, open-failure handling · For Developers — CameraHalManager notification and open flows with failure causes | Judge that a `PRESENT` notification means the camera is registered in the list and does not guarantee that opening it succeeds. The product must decide how to handle an open failure after the notification, whether to retry, and what to tell the user. |
| Chapter 4 | For Vendors — Conditions and Stop Criteria for Simultaneous Raw and Preview Capture · For Developers — Candidate Generation, Validation Order, and Stream Assignment Failures | Judge that `rkisp1` and `imx8-isi` cannot be configured to deliver Raw video and a processed video preview from the same camera at once. Even after receiving a candidate, separately check that the number of entries, formats and sizes match the request. |
| Chapter 5 | For Vendors — Sensor Support Conditions and Setup Failure Checks for New Boards · For Developers — Pipeline Handler Sensor Format Selection, Apply Order, and Failures | Judge that a sensor being in the supported list does not mean integration on the target board is complete. Check the kernel driver, the helper and sensor properties, the tuning file and the video conditions individually. Also distinguish a successful test from successful application of the actual configuration. |
| Chapter 6 | For Vendors — State Checks and Retry Decisions After Path Setup Failures · For Developers — Tracing Route Lookup, Link Activation, and Format Propagation Calls | Judge that successful path discovery alone does not show that routes, links and formats are correct. Check the three values separately: judge the ISI `crossbar` route after acquisition succeeds, and links and formats after `configure` succeeds. If a color space is required, compare it separately for each pad. |

Chapter 3 is a static analysis of the Android adapter in public libcamera. **It was not tested on a real Android device.**

The platform behavior in Chapter 4 was confirmed by reading code. **It was not verified by execution or on hardware.**

In Chapter 5, read the requirements stated in the official documentation separately from the conditions of the actual implementation. The official documentation leaves the Selection API optional while stating that it is expected to become mandatory, but the conditions in the implementation can be stricter. **Behavior on a real sensor was not verified.**

The Chapter 6 descriptions of route candidate selection, link enabling and format propagation were confirmed by reading implementation code. Do not take them as behavior guaranteed by the official documentation or as execution results. **Behavior on a real sensor was not verified.**

## Reading Order

1. If you are deciding on adoption or support, read **For Vendors**.
2. If you want to follow the code and narrow down a cause, continue through **For Developers**.

## Kinds of Evidence

The descriptions differ in the strength of their evidence. In particular, read the intent written in official documentation separately from the behavior of the actual implementation.

| Term | Meaning |
| --- | --- |
| Measured | libcamera v0.8.0 was run on WSL Ubuntu and its output was checked. |
| Code path | Implementation confirmed by reading the pinned source; it does not mean that branch was executed. |
| Official documentation | The support scope and intent stated by the project; it does not mean the implementation or execution results were confirmed. |
| Unconfirmed | No conclusion is drawn from the present material. |

## Limits of the Experiments

No real camera device was tested. Successful acquisition, capture, and device connection and disconnection were not executed either. The execution results in this document therefore cannot by themselves establish whether a particular device is supported or works correctly.

The `hotplug-cameras` test and the `statemachine` test related to Chapter 3 were both skipped in this WSL environment (SKIP 77), so they cannot be considered passed. Nor are these two tests meant to verify the adapter's `PRESENT` notification, ID classification, absence of callbacks, concurrency, or removal of an open device.

The configuration tests related to Chapter 4, `configuration_default`, `configuration_set` and `camera_reconfigure`, were also all skipped (SKIP 77). All three target `vimc`, so even a pass would not guarantee the behavior of `rkisp1` or `imx8-isi`.

The `bayer-format` test related to Chapter 5 passed. However, this test checks the handling of Bayer formats and does not check whether a configuration is applied to a sensor. The `camera-sensor` test was skipped (SKIP 77), so it cannot be considered passed. These results cannot confirm `applyConfiguration`, `validate` and `configure` on the two platforms, or frame timing, and the behavior of real sensors and boards was not verified.

The `color-space` test related to Chapter 6 passed. However, what this test is meant to check is conversion between `ColorSpace` and strings. `media_device_link_test` and `test_formats` were each skipped (SKIP 77), so they cannot be considered passed. The provided tests do not call the `MediaPipeline` methods `init`, `initLinks` and `configure`. Therefore, changes in candidates due to routes, the state after a link enable failure, and the result of handling formats that differ only in color space were not verified by tests, nor on a real sensor.

<a id="doc-2"></a>

Getting started

# Glossary

Review copy

English translation · human review pending. Review states below refer to the Korean source.

**A collection of the meanings of the abbreviations and domain terms that appear in the documents.**

Click an underlined term in the body text to see its meaning right there. You can also search by term name in the document search.

Jump to: [A](#d2-term-acquisition-acquire) · [B](#d2-term-bayer-pattern) · [C](#d2-term-callback) · [D](#d2-term-deadlock) · [E](#d2-term-ebusy) · [F](#d2-term-facing) · [H](#d2-term-hal) · [I](#d2-term-id) · [L](#d2-term-line-length) · [M](#d2-term-main-path-self-path) · [N](#d2-term-not_present) · [P](#d2-term-pad) · [R](#d2-term-raw) · [S](#d2-term-sdd) · [T](#d2-term-transform) · [U](#d2-term-usb) · [V](#d2-term-v4l2) · [W](#d2-term-weak-reference) · [Y](#d2-term-yuv)

- <a id="d2-term-acquisition-acquire"></a>**Acquisition (acquire)**: The stage in which you obtain the right to use a camera chosen from the list. A camera that is visible in the list has not thereby been acquired.
- **active route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- **AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- **analog crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- <a id="d2-term-bayer-pattern"></a>**Bayer pattern**: The order in which red, green, and blue pixels are arranged in a RAW sensor.
- **binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- **bufferCount**: A configuration value giving the number of buffers to use for one stream.
- <a id="d2-term-callback"></a>**Callback**: A function registered in advance to be called when a state change occurs.
- **Camera list (snapshot)**: A copy of the list as it was at the moment \`cameras()\` was called. It is like a photograph: if devices are added or removed later, the copy you already received does not change.
- **CameraConfiguration**: An object that holds stream configurations in order and validates them together.
- **CameraManager**: The entry point through which a program first talks to libcamera. It finds devices, manages the camera list and works on a dedicated thread.
- **CameraSensorHelper**: A component that converts between a sensor-specific gain code and the actual gain multiplier.
- **CameraSession**: The object that the \`cam\` program creates to select, acquire and configure one camera.
- **candidate path**: A connection examined during path discovery. It does not mean the link is enabled or that data is flowing.
- **color space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **CPU**: A CPU is the central processing unit that executes program instructions in a computer. In this context, IPA is needed only on platforms where the host CPU controls the ISP, which is the image processing unit.
- **crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **CSC**: Color space conversion. Here it relates to the flag that requests a color space setting on a source pad.
- <a id="d2-term-deadlock"></a>**Deadlock**: A state in which two or more execution flows each wait for the other's work to finish and cannot proceed.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- **Deferred deletion**: A method that does not delete an object immediately, but requests that its owning thread delete it later.
- **Device lock**: A lock taken while a camera is in use to prevent other libcamera processes from using it. It is effective among participants that follow the same scheme.
- **Device node**: A device access point provided by the operating system so that an entity can be opened and used.
- **DeviceMatch**: A search condition that describes the wanted media device by driver name and entity conditions.
- **dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **digital crop**: Cropping a region again from the downscaled image data.
- **DW100**: The model name of a hardware unit used to correct image shapes that a lens has bent or distorted.
- <a id="d2-term-ebusy"></a>**EBUSY**: In this Android open path, EBUSY is the lower-layer error for a camera that is not in the Available state or for a failed PipelineHandler acquisition.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **ENOLINK**: The negative error value that \`MediaPipeline::init\` returns when it finds no path to the target device.
- **EUSERS**: EUSERS is what the Android open entry point returns in place of EBUSY, and it does not prove that another process is using the camera.
- **EXTERNAL**: A facing value indicating that a camera is classified as attached outside the device rather than on its front or back.
- <a id="d2-term-facing"></a>**Facing**: A value indicating whether a camera is reported as front, back, or external.
- **Factory registration**: The state of being on the roster of handlers that can be created. Being on the roster does not mean that a device for the handler has been found.
- **flip**: Flipping the image horizontally or vertically. Depending on the sensor, this can change the Bayer order.
- **FourCC**: A code that identifies a pixel format with four characters.
- **Frame completion**: The state in which one requested image has finished processing and has been returned to the program.
- **frame length**: The total length of one frame, in lines. It is the sum of the output height and VBLANK.
- <a id="d2-term-hal"></a>**HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- **HBLANK**: The horizontal blanking added after the visible pixels in one line.
- **Hotplug**: Connecting or disconnecting a device while the system is running.
- <a id="d2-term-id"></a>**ID**: A name or number assigned to distinguish one particular item from others.
- **immutable link**: A link whose enabled state cannot be changed from user space.
- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- **IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- <a id="d2-term-line-length"></a>**line length**: The length of one line as processed by the sensor, in pixels. It is the sum of the output width and HBLANK.
- <a id="d2-term-main-path-self-path"></a>**main path / self path**: The two output paths of the rkisp1 ISP; the formats and sizes each can accept may differ.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **media bus code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **Media entity**: A building block of the graph of a media device.
- **media graph**: A graph showing how the devices, pads and links that make up a camera are connected.
- **media link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **MediaDevice**: An object that represents one kernel media device inside libcamera.
- <a id="d2-term-not_present"></a>**NOT_PRESENT**: A status value that tells the framework a camera is gone.
- **NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- <a id="d2-term-pad"></a>**pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **pixel rate**: The number of pixels per second used to calculate sensor output timing.
- **Preferred pipeline list**: A setting that defines the names and order of the handlers to try. If it has a value, handlers outside the list are not tried.
- **PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- <a id="d2-term-raw"></a>**Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **Reentrancy**: A function of the same object being called again before the function has finished.
- **Release (release)**: The stage in which the acquired right of use is handed back.
- **Request**: A unit of work that holds the buffers and control values for capture and is queued to the camera.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- <a id="d2-term-sdd"></a>**SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **SensorConfiguration**: A set of settings with which an application specifies the sensor's bit depth, crop, downscaling method, and output size.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.
- **skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- **Stream**: An object representing one output through which the camera delivers video.
- **StreamRole**: A value stating the intended use, such as preview, recording, still image, or Raw.
- **stride**: The number of bytes in memory from the start of one image line to the start of the next.
- **subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- <a id="d2-term-transform"></a>**transform**: A transform to apply to the image orientation, such as rotation or flipping.
- **TryFormat**: A configuration mode that tries which format a subdev accepts without changing the active state.
- **tuning file**: A file containing values that tune image processing for a particular sensor and platform.
- <a id="d2-term-usb"></a>**USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- <a id="d2-term-v4l2"></a>**V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **V4L2 control**: A V4L2 item for reading or changing a driver setting such as exposure or gain.
- **VBLANK**: The vertical blanking added after the visible lines in one frame.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **vimc**: A virtual media driver used for testing without a physical camera.
- <a id="d2-term-weak-reference"></a>**Weak reference**: A reference that points to a target but does not extend the lifetime of the target.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- <a id="d2-term-yuv"></a>**YUV**: A way of representing image color as one brightness component and two color difference components.

<a id="doc-3"></a>

For Vendors

# Support Criteria and Next Steps for an Empty Camera List

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When evaluating a candidate device, its name may not appear in the supported-target table. In this case, do not exclude it immediately; classify it as requiring further verification.

<details open>
<summary>Terms in this document: pipeline handler, API, IPU3, NXP, and 3 more</summary>

- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- **NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- **RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d3-reader-guide"></a>Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | libcamera delegates device-specific camera processing to a pipeline handler and provides a single API to higher-level programs. |
| Applicability conditions | The target device and kernel driver must be present on the system, and you must also check whether the relevant handler is included in the build, the handler restriction settings, and the access permissions of the executing account. |
| Where to start | First, use the support coverage table to classify whether the target device falls under a dedicated handler, a generic handler, or is not listed. |
| Success criteria | First success is the state in which the camera entry in `cam -l`, successful acquisition, and completion of one frame have each been separately verified and recorded. |
| Next checks | If the list is empty, run `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l` and include the command, full output, exit code, device model, and handlers included in the build with your support inquiry. |

[Start with the relevant section](#d3-support-scope-classification)

## Interpreting an empty list

Running `cam -l` showed not a single camera line under `Available cameras:` and the exit code was 0, but **this alone does not let you judge the device "unsupported".**

```
Available cameras:
```

The example above is the list portion, excluding log lines.

| What this result tells you | What this result does not tell you |
| --- | --- |
| The camera manager started. | Whether a device is connected |
| The list was empty at the time of the query. | Whether the hardware is supported |
| `cam` finished without an error. | Why the list is empty |

Exit code 0 does not mean "a camera was found". Initialization can succeed even when zero cameras are found.

### cam -l: startup and list result

These are conditional branches, not concurrent execution. The list can be empty even when startup succeeds, and this diagram does not show why it is empty.

> cam -l: startup and list result  
> CamApp (calling thread) · Call to start()  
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
> These are conditional branches, not concurrent execution. The list can be  
> empty even when startup succeeds, and this diagram does not show why it is  
> empty.  
> v1 · CamApp (calling thread) · Call to start()  
> v1 → v2 · Startup failed  
> v1 → v3 · Startup OK, -l specified  
> v2 · CamApp (calling thread) · Startup error and failure  
> v3 · CamApp (calling thread) · Heading and list lookup  
> v3 → v4 · No entries  
> v3 → v5 · Entries present  
> v4 · CamApp (calling thread) · Empty list with no entries  
> v5 · CamApp (calling thread) · Number and name per entry

## <a id="d3-support-scope-classification"></a>Classifying the support scope

libcamera is a library that delegates the device-specific camera processing to pipeline handlers and offers a single API to the programs above it. When you evaluate adoption, therefore, first check **whether there is a handler to take on the target device**.

| Category | Targets listed in the official documentation | Judgment |
| --- | --- | --- |
| Dedicated handler | Arm Mali-C55, Intel IPU3, NXP i.MX8MP, Raspberry Pi 3·4·Zero, Rockchip RK3399 | Verify on the actual device. |
| Generic handler | USB Video Class cameras (`uvcvideo`), i.MX7, IPU6 and Allwinner Sun6i (`simple`) | Verify on the actual device. |
| Not listed | Targets not named above | **Further verification** is required. |

`vimc` is a virtual driver for testing, so keep it separate from supported product targets. Success with `vimc` does not prove support for real hardware.

To settle whether a device is supported, check all of the following conditions:

1. Check that the target device and its kernel driver are present on the system.
2. Check that your build includes the corresponding handler.
3. Check for a setting that restricts the handlers (`pipelines_match_list`).
4. Check that the account running the program can access the device.

Being listed in the documentation does not guarantee that a particular device works. The effect of access permissions on an empty list was not reproduced with this material.

## The three boundaries of first success

First success is defined as **at least one camera visible in the list, a successful acquisition and one completed frame**. Record the three stages separately, because success at one stage does not guarantee success at the next.

| Stage | How to check | Success signal | Measured this time |
| --- | --- | --- | --- |
| 1. List | `cam -l` | A numbered camera entry | There were no entries. |
| 2. Acquisition | `cam -c 1` | In the API, `acquire()` returns 0. `cam` has no message that reports only a successful acquisition. `Using camera … as cam0` means that both acquisition and session configuration succeeded. `Failed to get default stream configuration` means that acquisition succeeded and session configuration failed. | It failed at the selection stage, before acquisition was called. |
| 3. Frame | `cam -c 1 --capture=1` | A completion line for one frame (code path below) | Not executed. No capture was made on a real device. |

If the list is empty, do not proceed to the capture stage.

The completion line for stage 3 has the following form. This form was confirmed from the **Code path**, not from measured output.

```
<seconds>.<6-digit microseconds> (<fps> fps) cam0-stream0 seq: <6-digit number> bytesused: <byte count>
```

With multiple planes, the byte counts are separated by `/`. `cam0: Capture 1 frames` announces that capture has started, so do not count it as a completion line. A cancelled request (`RequestCancelled`) does not count as a frame completion either.

Capture can fail to start even when session configuration succeeds, and no completion line may appear even after capture has started. Follow the observation table to record both cases.

The first completion line proves only that one request that was not cancelled completed and was processed by `cam`. It does not prove that the image content is correct, that saving to a file or display on screen works, or that continuous capture is possible. This output path does not check the error status of the buffer either.

After selecting a camera, `cam -c 1` goes on to attempt acquisition and default configuration. `Failed to create camera session` alone does not tell you whether selection, acquisition or configuration failed, so check the surrounding cause messages in the full output as well. In execution order the cause message comes first, but collecting `cerr` and `cout` together can make the order appear changed. It did appear changed in the measured run too. If configuration fails, record stage 2 in two parts as "acquisition succeeded, configuration failed". `Using camera …` is printed when the session's configuration object is ready. This output does not mean that the configuration was applied to the camera or that a frame was received.

### cam -c 1: select to configure

These are conditional branches, not concurrent execution. The measured run ended at selection failure; the acquisition branches are unexecuted code paths.

> cam -c 1: select to configure  
> CameraSession · Lookup by number or ID  
> ID if number lookup fails  
> No object  
> Object found  
> CameraSession · Selection  
> failure message  
> acquire() not called  
> CameraSession · Call to  
> acquire()  
> Camera object found  
> Acquisition failed  
> Acquired, config failed  
> Acquired, config  
> succeeded  
> CameraSession ·  
> Acquire failure  
> message  
> Acquisition failed  
> CameraSession ·  
> Config failure  
> message  
> Config failed after  
> acquire  
> CamApp · Using  
> camera message  
> Acquire and session  
> setup OK  
> These are conditional branches, not concurrent execution. The measured run  
> ended at selection failure; the acquisition branches are unexecuted code  
> paths.  
> v1 · CameraSession · Lookup by number or ID  
> v1 → v2 · No object  
> v1 → v3 · Object found  
> v2 · CameraSession · Selection failure message  
> v3 · CameraSession · Call to acquire()  
> v3 → v4 · Acquisition failed  
> v3 → v5 · Acquired, config failed  
> v3 → v6 · Acquired, config succeeded  
> v4 · CameraSession · Acquire failure message  
> v5 · CameraSession · Config failure message  
> v6 · CamApp · Using camera message

## Observed results and next actions

First, check the list again while keeping detailed logs.

```
LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l
```

| What you observed | Next action |
| --- | --- |
| `Failed to start camera manager` is printed. | Preserve the error text from the startup stage and check the device enumeration environment. |
| The list is empty. | Do not proceed to the capture stage. Check, in turn, the device and driver, whether the handler is included and how it is configured, access permissions, and the matching logs. |
| `Camera 1 not found` is printed. | Do not treat this as an acquisition problem; resolve the list first. |
| `Failed to acquire camera …` is printed. | Pass on the surrounding cause messages from the full output as well. Do not conclude that another process holds the camera. |
| `Failed to get default stream configuration` is printed. | The acquisition call succeeded and generating the default configuration failed. Record stage 2 in two parts as "acquisition succeeded, configuration failed". |
| Another configuration error is printed, such as `Failed to update configuration` or `Camera configuration invalid`. | Record it as a session configuration failure after acquisition, and preserve the options used and the error text. |
| `Using camera … as cam0` is printed. | Acquisition and session configuration succeeded. Check frame completion separately. If the list contains a camera, run `cam -c 1 --capture=1`. |
| `Failed to configure camera` is printed. | Record it as "acquisition and session configuration succeeded, applying the capture configuration failed", and preserve the command used and the full output. |
| `Failed to start camera session` is printed. Look before and after it in the full output for a cause message such as `Can't allocate buffers`, `Can't create request`, `Can't set buffer for request`, `Failed to start capture` or `Can't queue request`. (Code path) | Record it as "acquisition and session configuration succeeded, stage 3 failed", and preserve the full output including the cause messages. |
| After `cam0: Capture 1 frames` is printed, the program does not finish and no completion line appears, or you press Ctrl-C and `Exiting` is printed. (Code path) | Record it as "frame not completed", together with the waiting time chosen by the tester. Do not regard exit code 0 after ending with Ctrl-C as success. |
| A completion line containing `seq:` and `bytesused:` is printed. (Code path) | Record it as completion of one frame. A cancelled request does not count as a frame completion. |

The order of checks above is a suggestion for narrowing down the cause, not a table that determines the cause. When you ask about support, include the command you ran, the full output, the exit code, the device model and the handlers included in the build.

<a id="doc-4"></a>

For Vendors

# Vendor Handler Adoption Criteria and Fixes for Undetected Devices

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The acceptance log may show no trace of an attempt even though the delivered build includes the vendor handler. In this case, check the test environment's preference list before investigating device defects.

<details open>
<summary>Terms in this document: DEBUG, ID, vimc, WSL, and 1 more</summary>

- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **vimc**: A virtual media driver used for testing without a physical camera.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d4-reader-guide"></a>Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Using a preference list lets you configure which handlers are attempted and in what order. |
| Applicability conditions | The vendor handler must be included in the build, and its registered name must not collide with that of another handler. |
| Where to start | In the same execution environment as the application, check whether the vendor handler name appears in the `LIBCAMERA_PIPELINES_MATCH_LIST` environment variable and in `pipelines_match_list` in the configuration file. |
| Success criteria | Check the DEBUG log for the vendor handler's attempt and the `matched` record; the expected ID must appear in the camera list. |
| Next checks | If there is no record of an attempt, check the spelling of the names in the list and whether an environment variable takes precedence. If the name is still absent from `Found registered` when run without the list, ask the vendor whether it is included in the build. |

[Start with the relevant section](#d4-preferred-list)

## Five experiments with the same success code

There were five runs, and all five exited with code 0. However, the handlers tried differed. Let us also consider whether it is safe to judge a run "normal" from the exit code alone.

**How to reproduce**

1. Use a `cam` executable that you built yourself.
2. Run the commands below in order from the top. Each command sets the environment variables anew.
3. For each run, record the `Found` logs, the `matched` logs, the list under `Available cameras:`, and the exit code.

| Order | Command | Observed attempts | Cameras | Exit code |
| --- | --- | --- | --- | --- |
| 1 | `unset LIBCAMERA_PIPELINES_MATCH_LIST; LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | Registered uvcvideo, vimc | None | 0 |
| 2 | `LIBCAMERA_PIPELINES_MATCH_LIST=invalid LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | No attempt logs | None | 0 |
| 3 | `LIBCAMERA_PIPELINES_MATCH_LIST=invalid,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | uvcvideo | None | 0 |
| 4 | `LIBCAMERA_PIPELINES_MATCH_LIST=vimc,uvcvideo,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | vimc, uvcvideo, uvcvideo | None | 0 |
| 5 | `LIBCAMERA_PIPELINES_MATCH_LIST= LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | Registered uvcvideo, vimc | None | 0 |

**What the measurements support**

- In the unfiltered log output, the camera list was empty in all five runs.
- No `matched` log appeared at all. We therefore interpret this as no `match()` having succeeded in these runs.
- A `Found` log means "tried", not "found a device".

**Limits of the judgment**

| Item | Details |
| --- | --- |
| Execution environment | WSL Ubuntu with no physical camera. |
| What cannot be compared | It was not confirmed whether the number of cameras changes with the list. |
| What was not recorded | The state of the configuration files was not recorded separately. |
| Not tested | RkISP1 and actual vendor devices were not run. |

For adoption testing, we recommend including the **camera ID list** in the pass criteria along with the exit code.

## <a id="d4-preferred-list"></a>Scope of attempts with a preference list

The preference list is not a setting that only sets priority. When a list exists, **the scope of attempts itself narrows to the list.**

**How to check the current configuration**

The experiment commands in the previous section set the environment variables anew. To check the current state, do not change the environment variables, and follow the steps below in the same execution environment as the application.

1. Run `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?`. If you see `Found listed`, attempts were made from the list. If you see `Found registered`, all were tried. If you see neither, check whether every name in the list is unregistered.
2. Run `printenv LIBCAMERA_PIPELINES_MATCH_LIST; echo $?`. If the variable is not set, the exit code is 1. If it is an empty string, an empty line is printed and the exit code is 0.
3. Check `$XDG_CONFIG_HOME/libcamera/configuration.yaml`. If `XDG_CONFIG_HOME` is not set, check `~/.config/libcamera/configuration.yaml`.
4. If there is no user configuration file, check the system configuration file. If `XDG_CONFIG_HOME` is an empty string, the user configuration file is not read either. The build that was examined searches for the system configuration file in the following order.

   1. `/usr/local/etc/libcamera/configuration.yaml`
   2. `/usr/local/share/libcamera/configuration.yaml` (checked when the first file does not exist)

   If the first file exists, the search does not move on to the second file, even if opening or parsing fails or `version` is not 1.

   These paths depend on the install location settings of the build (`prefix`, `sysconfdir`, `datadir`). Therefore, use the command below to query the generated configuration of the build that produced the libcamera your application uses. If the build directory is not `build`, you must change the path in the command.

   ```
   grep -E "LIBCAMERA_(SYSCONF|DATA)_DIR" build/config.h
   ```

   First check `configuration.yaml` under the printed `LIBCAMERA_SYSCONF_DIR`; if that file is missing, check `configuration.yaml` under `LIBCAMERA_DATA_DIR`.

Write the configuration file in the format below.

```
version: 1
configuration:
  pipelines_match_list:
    - vimc
    - uvcvideo
```

If a user configuration file exists, the search does not move on to the system configuration file, even if parsing fails or `version` is not 1. In that case, check the `Configuration` error logs.

**Behavior by configuration state**

| Configuration state | Behavior | Caution |
| --- | --- | --- |
| No list value | All registered factories are tried. | Do not assume the registration order is part of the specification. |
| List value present | Tried in list order. | Factories outside the list are not tried. |
| Unknown name | Skipped. | There is no warning log. |
| Same name repeated | Tried again as many times as it is listed. | Duplicates are not removed. |
| Environment variable is an empty string | Does not override. | If the configuration file has a list, that list remains in effect. |

A non-empty environment variable takes precedence over the list in the configuration file. Even if every name is misspelled, it does not fall back to trying all factories. In a secure execution environment, the environment variable may not be read.

**Measured results with temporary configuration files**

| List in configuration file | Environment variable | Handlers tried |
| --- | --- | --- |
| `[vimc]` | Unset or empty string | vimc |
| `[vimc]` | `uvcvideo` | uvcvideo |
| `[]` | Unset or empty string | Registered uvcvideo, vimc |
| `[]` | `uvcvideo` | uvcvideo |

In this experiment, an empty list `[]` in the configuration file led to all factories being tried. This experiment is separate from the five runs in the previous section and does not tell us the state of the configuration files at that time.

### Factory attempt order

If a list exists, only the names in the list are tried. On either path, match() must return false before moving to the next target. The repetition on true is a result of reading the source and was not observed by execution.

> Factory attempt order  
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
> match().  
> Factory selection  
> Repeat if true  
> Back to D  
> false, list exists  
> Back to B  
> false, no list  
> Back to C  
> E / End the search.  
> No targets left  
> If a list exists, only the names in the list are tried. On either path,  
> match() must return false before moving to the next target. The repetition  
> on true is a result of reading the source and was not observed by  
> execution.  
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
> v4 · Manager · Create a new handler with the selected factory, then call match().  
> v4 → v4 · Repeat if true  
> v4 → v2 · false, list exists  
> v4 → v3 · false, no list  
> v5 · Manager · End the search.

## Vendor handler registration

A vendor handler is written as a class that inherits `PipelineHandler`, and its implementation registers the class and name with the `REGISTER_PIPELINE_HANDLER` macro. This creates one `PipelineHandlerFactory` object, which is added to the factory list.

| Check order | What to check | Symptom on failure |
| --- | --- | --- |
| 1 | Check that the handler is included in the build. | The name does not appear in the `Found registered` logs even when run without a list. |
| 2 | Check that the registered name does not collide with another handler. | Name lookup picks only the first matching factory. |
| 3 | If you use a preference list, check that the same name is in it. | It is passed over with no attempt log. |
| 4 | Check the `matched` log and the camera ID. | It may have been tried, but no device met the conditions or initialization failed. |

The code does not check name uniqueness, so the vendor must manage it. In this experimental build, the only names seen in the registration logs were uvcvideo and vimc. How to add a handler to the build configuration is outside the verified scope of this chapter.

**The return contract that `match()` must honor**

The manager creates a new handler from the selected factory, calls `match()`, and repeats this until false is returned.

| Return value | What the handler must do | What happens next |
| --- | --- | --- |
| true | Reserve the required devices, then create and register the cameras. | A new handler from the same factory tries again. |
| false | Report that it could not create a camera. | The repetition ends, and the handler releases its reserved devices as it is destroyed. |

**Cases where the repetition may not end**

- If it returns true without reserving a device, the next handler may return true again under the same conditions.
- If it returns true without creating a camera, the handler releases the device as it is destroyed, so the next handler can reserve the same device again.
- The same may happen if every registered camera is rejected as a duplicate ID. This is an interpretation of the source and was not confirmed by execution.

**Why the handler stays alive**

The camera list of the manager holds a strong reference to `Camera`, and `Camera` holds a strong reference to the handler that created it. The handler, in contrast, holds only weak references to cameras. So if no `Camera` is alive, the handler is destroyed at the end of that iteration.

**The RkISP1 case**

| Situation | Return value of `match()` |
| --- | --- |
| It could not reserve a device meeting the conditions. | false |
| Hardware revision check or node initialization failed. | false |
| It could not create any sensor camera. | false |
| It created at least one sensor camera. | true |

This table results from reading the source. The success path of RkISP1 was not measured.

## Device matching condition table

If your device is not picked up, fill in the table below from the top. The RkISP1 values in the right-hand columns are examples, not rules common to all handlers.

| Check item | Common rule | RkISP1 example | Your value |
| --- | --- | --- | --- |
| Reservation state | Devices already reserved are not examined. | Same |  |
| Driver name | Must be exactly equal. | rkisp1 |  |
| Required entities | The name must be equal and a device node must exist. | rkisp1_isp, rkisp1_resizer_mainpath, rkisp1_mainpath, rkisp1_stats, rkisp1_params |  |
| Regex entities | A partial match of the name is allowed, following the order rules below. | Not used |  |
| Optional entities | The handler decides separately. | rkisp1_selfpath |  |
| Additional initialization | Defined by the handler. | Hardware revision, node opening, camera creation per sensor |  |

**Order rules for regular expressions**

For each regular expression, the entity list of the device is examined in a fixed order (the order of `device->entities()`).

| Order of entities whose names match | Result |
| --- | --- |
| One with a node | Succeeds. |
| One with a node followed by another match (with or without a node) | Fails. A `Multiple entities match regex` error is logged. |
| One without a node followed by one with a node | Skips the item without a node and succeeds. |
| Only items without nodes | Fails. |

If both the required entity conditions and the regular expression conditions are empty, a match is made on the driver name alone. Include the necessary entities in the conditions so that unintended devices are not reserved.

Even if a device satisfies the condition table, no camera appears if initialization fails. Also, success of `match()` does not guarantee registration in the camera list, because duplicate IDs are rejected.

## When devices are released

Calling `release()` on a camera does not mean the handler releases the device. In application code review, distinguish the following.

| Behavior | What is freed | What remains |
| --- | --- | --- |
| Last `Camera::release()` | Inter-process lock | Device reservation by the handler |
| `CameraManager` stop | Camera references held by the manager | Camera references held by the application |
| Handler destruction | Device reservation | Device objects, while the enumerator is alive |

If the application keeps holding a shared pointer to `Camera`, the handler stays alive and the device reservation is retained. In the shutdown procedure, we recommend dropping the camera references held by the application first and then stopping the manager. This comes from reading the source and was not tested by execution.

### Lifetime of reservation and return

The manager must be stopped only after the application has released all of its camera references. If the last reference is released after the stop, the deletion request is not processed, so the handler and the device reservation may remain. This section was checked only in the source and was not tested by execution.

> Lifetime of reservation and return  
> handler · A / Reserves the device and registers the camera.  
> match() succeeds  
> Camera use  
> Go to B  
> Exit without use  
> Go to D  
> Camera · B / Takes an inter-process lock.  
> Application's acquire() succeeds  
> Use ended  
> Camera · C / release() unlocks the lock. The device reservation  
> remains.  
> Last use released  
> Manager stop  
> Manager · D / Releases its own camera references while stopping.  
> Application calls stop()  
> References released first  
> Go to E  
> References remain  
> Go to F  
> handler · E / Returns the reserved devices on destruction.  
> Application holds no camera references  
> Application · F / The reference is released late, so the return  
> is not guaranteed.  
> Reference kept at stop  
> The manager must be stopped only after the application has released all of  
> its camera references. If the last reference is released after the stop,  
> the deletion request is not processed, so the handler and the device  
> reservation may remain. This section was checked only in the source and was  
> not tested by execution.  
> v1 · handler · Reserves the device and registers the camera.  
> v1 → v2 · Camera use  
> v1 → v4 · Exit without use  
> v2 · Camera · Takes an inter-process lock.  
> v2 → v3 · Use ended  
> v3 · Camera · release() unlocks the lock. The device reservation remains.  
> v3 → v4 · Manager stop  
> v4 · Manager · Releases its own camera references while stopping.  
> v4 → v5 · References released first  
> v4 → v6 · References remain  
> v5 · handler · Returns the reserved devices on destruction.  
> v6 · Application · The reference is released late, so the return is not guaranteed.

### Device claim and lock periods

> Device claim and lock periods  
> UML / Activity  
> Handler · Claim the device  
> During device matching, not yet locked  
> \[Application acquires the camera\]  
> Handler · Lock the device  
> First camera acquisition  
> \[Last use is released\]  
> Handler · Unlock the device  
> The claim remains  
> \[Last strong handler reference  
> disappears\]  
> Handler · Release the device claim  
> During handler destruction  
> This is a normal single-camera case, not a measurement. A claim means the  
> handler holds the device, while a lock keeps other libcamera processes from  
> using it during camera use. Unlocking does not end the claim, which lasts  
> until the handler is destroyed.  
> v1 · Handler · Claim the device  
> v1 → v2 · Application acquires the camera  
> v2 · Handler · Lock the device  
> v2 → v3 · Last use is released  
> v3 · Handler · Unlock the device  
> v3 → v4 · Last strong handler reference disappears  
> v4 · Handler · Release the device claim

<a id="doc-5"></a>

For Vendors

# External camera alert and classification rules, open-failure handling

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The customer requirements document says only "hotplug support," so you need to decide what qualifies as passing. You also need to decide whether external cameras will be offered and the scope of concurrent use.

<details open>
<summary>Terms in this document: ID, USB, UVC, HAL</summary>

- **ID**: A name or number assigned to distinguish one particular item from others.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d5-reader-guide"></a>Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Separating required items, product decision items, and unverified items helps avoid promising that notification support alone guarantees camera usability. |
| Applicability conditions | This guide applies to products that use the libcamera Android adapter, and its explanations are based on code cross-checking, not on execution on a device. |
| Where to start | First, decide whether external cameras will be offered as a product feature. If any camera is to be treated as internal, check the location entry in the configuration file with the development team. |
| Success criteria | For the connection criterion, record receipt of `PRESENT` and successful camera opening separately. For the disconnection criterion, check receipt of `NOT_PRESENT`, that there is no abnormal termination when disconnecting while the camera is open, and that disconnecting before callback registration is safe (receiving a notification issued before registration is not required). Both criteria must be met. The risk of disconnection before registration is inferred from code inspection, not measured, so ask the development team to confirm it. |
| Next checks | If no notification arrives, collect the logs from the registration process; if opening fails, collect the error code at that time and the logs immediately preceding it, and send them to the development team. |

[Start with the relevant section](#d5-vendor-requirement-levels)

## The difference between notification and opening

**Scene (a hypothetical for explanation):** An external camera was connected and the product received a `PRESENT` notification. However, opening the camera immediately afterwards failed.

**Immediate judgment:** `PRESENT` is a notification that "the camera has been registered in the list", not a guarantee that opening will succeed. Open failures must still be handled after the notification.

**Conditions for the notification**

- During registration, the camera must be acquired temporarily and its capability information read successfully. If acquisition or stream/metadata initialization fails, the camera is not added to the list and there is no notification. No automatic retry after this failure has been identified.
- If a callback already exists at registration, `PRESENT` is received immediately.
- An external camera (ID 1000 or higher) registered before the callback receives `PRESENT` when the callback is registered, provided it is still in the list. So connecting it first does not by itself cause the notification to be missed.

**Why opening can fail separately:** An open request is checked again at that moment.

1. The notification callback must be registered.
2. The camera with the requested ID must still be in the list.
3. Exclusive use of the camera must be newly obtained at that time.

**Caution:** Even if opening fails, no behavior that cancels the earlier notification or retries automatically has been identified. The product must decide whether to retry and how to inform the user.

This description results from reading and cross-checking the code of the public Android adapter. It was not confirmed by running it on an Android device.

### Open results after notification

If acquisition or initialization fails during registration, there is no notification, and opening can still fail after a notification is received.

> Open results after notification  
> Adapter · External camera registration  
> Acquire and init succeed  
> Callback exists  
> No callback  
> Adapter · Immediate PRESENT  
> Callback exists at cameraAdded  
> Adapter · PRESENT from  
> setCallbacks  
> Called later, camera still listed  
> After notification  
> After notification  
> Framework · Open request  
> Depends on product behavior  
> Checks pass  
> Checks fail  
> Adapter · Open succeeds  
> ID exists, acquire succeeds  
> Adapter · Return error  
> No ID or acquire fails  
> If acquisition or initialization fails during registration, there is no  
> notification, and opening can still fail after a notification is received.  
> v1 · Adapter · External camera registration  
> v1 → v2 · Callback exists  
> v1 → v3 · No callback  
> v2 · Adapter · Immediate PRESENT  
> v3 · Adapter · PRESENT from setCallbacks  
> v2 → v4 · After notification  
> v3 → v4 · After notification  
> v4 · Framework · Open request  
> v4 → v5 · Checks pass  
> v4 → v6 · Checks fail  
> v5 · Adapter · Open succeeds  
> v6 · Adapter · Return error

## <a id="d5-vendor-requirement-levels"></a>Required, optional, and unconfirmed

The table below is a starting point for comparison with customer requirements. "Required" means an item in the public requirements documentation; it does not mean that the implementation has been verified.

| Item | Item | What has been checked so far |
| --- | --- | --- |
| Required | Support for connection and disconnection (hotplug) | The add and remove notification paths were confirmed in the code. |
| Required | Each camera is used by only one process at a time | The path that obtains exclusive use on open was confirmed in the code. |
| Optional (product decision) | Whether to offer external cameras as a product feature | The adapter can also register an external camera that has no configuration entry. |
| Optional (product decision) | Concurrent use of multiple cameras | The product scenario must be defined first. |
| Unconfirmed | Whether the desired camera combination actually works concurrently | There is no verification using devices. |

**Cautions for concurrent use**

- Cameras that share the same hardware processing path may be unavailable to another process while one process is using them. The other process can still list them.
- The public adapter leaves "conflicting devices" empty in the camera information and reports a resource cost of 0. Do not conclude from these values that concurrent use is possible.

## Exceptions to internal/external classification

**Key point:** A camera connected over USB is not always treated as "external". Also, when it reconnects with the same camera identifier within the same process, it keeps its previous ID and classification.

**Reason:** Some cameras, such as a UVC camera built into a laptop, are reported as external even though they are fixed to the device. A code comment states the intent that the location can be specified in a configuration file to correct this.

In the table below, classification based on configuration applies to a new camera, that is, a camera that has never been registered successfully in this process.

| Situation | Result |
| --- | --- |
| Reported as external and there is no configuration entry. | Registration is attempted as external. |
| Reported as external, but the configuration specifies front or back. | Classified as internal and registration is attempted. |
| Internal candidate, but there is no configuration file or matching entry. | Not registered, and there is no notification. |
| The configuration file content is invalid. | Internal initialization is aborted and neither internal nor external cameras are registered. The module `init` returns success (0), so this does not show up as an error code. Check for the `HAL configuration file is not valid` log. |

**When the device-reported location differs from the configuration:** If the device reports front or back and the configuration value differs, the value reported by the device is used, not the configuration. In this case, check for the `Camera location does not match configuration file` warning log. The configuration value takes precedence when the device reports external.

**Notifications on reconnection**

- A camera classified as internal does not increase the reported camera count again.
- If there is a callback and re-registration succeeds, an internal camera also sends a `PRESENT` notification.
- It has not been confirmed whether the camera identifier stays the same when connected to a different port.

**Cautions**

- A new camera with no location information at all is treated as an internal candidate.
- Removing an internal camera does not send a `NOT_PRESENT` notification, and the reported camera count does not decrease.

### Classification at camera registration

A previously seen camera is not reclassified, and even when registration is attempted, there is no notification if initialization fails.

> Classification at camera registration  
> Adapter · Check camera identifier  
> Config file not invalid  
> Seen identifier  
> New identifier  
> Adapter · Retry with previous  
> ID and class  
> Seen camera  
> Adapter · Check location and  
> config  
> New camera  
> Keep external  
> Classify as internal  
> No entry  
> Adapter · Try  
> external  
> registration  
> External location, no  
> configured location  
> Adapter · Try  
> internal  
> registration  
> Configured location  
> entry exists  
> Adapter · Do not  
> register  
> Internal candidate,  
> no config entry  
> A previously seen camera is not reclassified, and even when registration is  
> attempted, there is no notification if initialization fails.  
> v1 · Adapter · Check camera identifier  
> v1 → v2 · Seen identifier  
> v1 → v3 · New identifier  
> v2 · Adapter · Retry with previous ID and class  
> v3 · Adapter · Check location and config  
> v3 → v4 · Keep external  
> v3 → v5 · Classify as internal  
> v3 → v6 · No entry  
> v4 · Adapter · Try external registration  
> v5 · Adapter · Try internal registration  
> v6 · Adapter · Do not register

## First checks and next action

**First check when no notification arrives:** Check for the following logs.

- `Failed to temporarily acquire the camera`: The camera could not be acquired temporarily during registration.
- `Failed to initialize camera`: Camera initialization failed, so adding to the list and notification were skipped.
- `HAL configuration file is not valid`: The configuration file is invalid and internal initialization was aborted. Even then, the module `init` returns success (0).

**First check when opening fails:** Collect both the error code at the time of failure and the logs immediately before it.

| Result at the Android entry point | What to check first |
| --- | --- |
| `-EUSERS` | Check whether the camera is already open, whether another process is using it, or whether acquiring device resources failed. |
| `-ENODEV` | Check callback registration, the ID, and whether the camera was disconnected. |
| Any other value | Record the value as is and pass it to the development team. |

Do not conclude "another app is using it" from the value `-EUSERS` alone. Several causes are converted to the same value.

**Risks that must be reviewed before release**

- If an external camera is disconnected before the notification callback is registered, the code has a path that performs an invalid memory access.
- Safe shutdown when an open camera is disconnected is marked as remaining implementation work.

Both risks were judged by reading the code and were not reproduced by execution. Buffer ownership issues are covered in Chapter 12.

**Next action:** Ask the development team to run "connect, notify, open, disconnect, reconnect" once in that order on the target product. Ask them to record the camera identifier, HAL ID, and received notifications on each connection, and to keep error codes and logs as well. For the HAL ID to appear in the log, the HAL's Debug log must be enabled.

<a id="doc-6"></a>

For Vendors

# Conditions and Stop Criteria for Simultaneous Raw and Preview Capture

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You intend to promise the same stream combination that passed with one camera for a derivative product fitted with two cameras as well. On `imx8-isi`, increasing the number of cameras can lower the upper limit of streams available to one camera.

<details open>
<summary>Terms in this document: Raw, YUV, RGB, VC4 and 1 more</summary>

- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **YUV**: A way of representing image color as one brightness component and two color difference components.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d6-reader-guide"></a>Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Calculating the upper limits for the board configuration first makes it possible to filter out unsupported stream combinations before they are finalized as requirements. |
| Applicability conditions | The upper-limit rules concern `rkisp1` and `imx8-isi`, so you need to know the target board's platform, number of cameras, and pipe or path configuration. |
| Where to start | Write down the required number of streams and the acceptable ranges of formats and sizes, then ask the development team for the `validate()` and `configure()` results for that combination. |
| Success criteria | The configuration stage criteria are considered met if all required streams remain, formats and sizes are within the acceptable ranges, and `configure()` returns 0. |
| Next checks | If the criteria are not met, do not rely on a single status value; compare the entry count, formats, and sizes of the original request and the result to identify the condition under which they diverged. |

[Start with the relevant section](#d6-vendor-stream-limits)

## When you want Raw and preview together

Assume a product that receives Raw video and a processed-video preview from the same camera at once. The conclusion first: neither `rkisp1` nor `imx8-isi` can configure this combination. `imx8-isi` can return two candidate entries, but it either makes both entries Raw or changes the Raw entry to a processed format.

| Check | `rkisp1` | `imx8-isi` |
| --- | --- | --- |
| Stream limit for one camera | 2 if the self path exists, otherwise 1 | The smaller of 3 and the quotient of pipe count divided by camera count |
| Requested in `{Viewfinder, Raw}` order | No candidate (`nullptr`) | If the sensor supports both YUV and Bayer, the Raw entry changes to `YUYV` |
| Requested in `{Raw, Viewfinder}` order | No candidate (`nullptr`) | The preview entry's format and size are matched to the first Raw entry |
| Added directly, processed video first | The Raw entry is deleted | The Raw entry changes to `YUYV` |
| Added directly, Raw first | Only the one Raw entry remains | The format and size of all later entries are matched to Raw |
| Additional constraint | Each path accepts different formats and sizes | With 2 or more entries, input width is limited to 2048 |

The two-entry results for `imx8-isi` apply when the limit is 2 or more. If the limit is 1, a request with two roles yields `nullptr`, and a directly added second entry is truncated.

For `imx8-isi`, also check the following exceptions.

- If the sensor outputs only Raw, the candidate for the preview role is also Raw.
- If the sensor has no supported Bayer format, a request for the Raw role yields `nullptr`.
- If processed video is the first entry and the sensor cannot produce a compatible YUV/RGB output, the result is `Invalid`.
- If no suitable sensor size is found within the restricted width, the result is also `Invalid`.

If simultaneous reception is mandatory, these two configurations cannot meet the requirement. If it is not mandatory, you can consider alternating between a preview configuration and a Raw configuration. The switching time and the extent of screen interruption were not checked, so measure them on the board.

Run two kinds of tests on the board.

**Role request test**

1. Request `{Viewfinder, Raw}` and `{Raw, Viewfinder}` separately and record whether you received a candidate.
2. If you received a candidate, compare its entry count, formats, and sizes with the original request, entry by entry. The candidate has already been adjusted once, so even if calling `validate()` again gives `Valid`, this does not mean there was no adjustment.
3. If you get `nullptr`, move on to the direct-add test.

**Direct-add test**

1. Generate a candidate with one role.
2. Use `addConfiguration()` to add the entry from a candidate generated separately with the other role. Test both orders: processed video first and Raw first.
3. Record the entry count, formats, and sizes before and after `validate()`, and the returned status.
4. If the result meets the product requirements, call `configure()` and record the return value.

The function that generates candidates returns them without checking the result of its internal validation, so you must call `validate()` even if you did not change the candidate. `configure()` validates again, and if the result is not `Valid`, it rejects with `-EINVAL`.

### Order of the two kinds of tests run on the board

The direct-add test still proceeds even if the role-based request returns nullptr.

> Order of the two kinds of tests run on the board  
> Tester · A / Request role combinations in both orders  
> Camera is acquired  
> Candidate exists  
> Go to B  
> nullptr  
> Go to C  
> B / Compare candidate with original request, entry by entry  
> Candidate received  
> After comparison recorded  
> C / Directly add another entry to a single-role candidate  
> Role request results recorded  
> Each of the two orders  
> D / Call validate() on each configuration and compare  
> Entry added  
> Requirements met  
> Go to E  
> Invalid or requirements not met  
> Go to F  
> E / Call configure()  
> Result meets product requirements  
> Return value is not 0  
> F / Stop test for that configuration  
> Invalid, requirements not met, or configure() failed  
> The direct-add test still proceeds even if the role-based request returns  
> nullptr.  
> v1 · Tester · Request role combinations in both orders  
> v1 → v2 · Candidate exists  
> v1 → v3 · nullptr  
> v2 · Tester · Compare candidate with original request, entry by entry  
> v2 → v3 · After comparison recorded  
> v3 · Tester · Directly add another entry to a single-role candidate  
> v3 → v4 · Each of the two orders  
> v4 · Tester · Call validate() on each configuration and compare  
> v4 → v5 · Requirements met  
> v4 → v6 · Invalid or requirements not met  
> v5 · Tester · Call configure()  
> v5 → v6 · Return value is not 0  
> v6 · Tester · Stop test for that configuration

## <a id="d6-vendor-stream-limits"></a>How to calculate the limit for your board

The limit is not determined by the platform name alone, so first check how your board is configured.

`rkisp1` looks for an `rkisp1_selfpath` entry in the media graph provided by the kernel. If it exists, the limit is 2; otherwise it is 1.

`imx8-isi` performs integer division of the pipe count by the camera count, then assigns each camera the smaller of that value and 3. The fraction is discarded. The numbers below are assumptions to show the calculation, not the specification of any particular SoC.

| Pipes | Cameras | Limit per camera | Interpretation |
| --- | --- | --- | --- |
| 2 | 1 | 2 | One camera uses both |
| 2 | 2 | 1 | Each camera gets only one stream |
| 8 | 1 | 3 | Never exceeds 3, even with spare pipes |
| 8 | 3 | 2 | 6 are assigned and 2 are assigned to no camera |
| 2 | 3 | None | More cameras than pipes, so device matching fails |

Note that adding a camera can lower the limit of existing cameras. A combination that passed with one camera must be checked again on a product fitted with two cameras.

Also, being within the limit only means the count condition was passed. The configuration can still be rejected because of size and format. These limits are rules of the two handlers, not a limit of libcamera as a whole.

## When adding Raw and processed video together directly on Raspberry Pi

The Raspberry Pi handler does not delete a directly added Raw entry and processed-video entry merely because they are mixed. `rkisp1` deletes one side for the same input, so changing platforms changes the number of remaining streams.

| Check | `rkisp1` | Raspberry Pi (VC4, PiSP) |
| --- | --- | --- |
| 1 Raw and 1 processed video | Deletes the other kind, based on the kind of the first entry | Passes the count check and handles the two entries separately |
| Count exceeded | Truncates later entries and marks `Adjusted` | `Invalid` with 2 or more Raw or 3 or more processed video |
| Raw size and format | No Raw entry remains if processed video is first | May be changed to match the sensor format |

Passing the count check does not mean the configuration succeeds. If the sensor configuration does not fit or the device's format test fails, the result is `Invalid`. The size and format of processed video can also be adjusted.

VC4 and PiSP correct the Raw format differently. PiSP changes Raw to a 16-bit family format. So if the customer requirements specify the Raw bit depth and packing, compare them with the values after `validate()`.

The next action is to add Raw and processed video directly on the target board, then record the `validate()` status and the format and size of each entry.

## Distinguishing counts and defining stop conditions

The meaning of "two" or "four" depends on what is being counted.

| Value | What is counted | Example in an assumed product |
| --- | --- | --- |
| Role count | Uses initially wanted | Preview and Raw, 2 |
| Stream configuration count | Outputs remaining after adjustment | Can drop to 1 |
| Buffer count (`bufferCount`) | Buffers used for one stream | At least 4 on `rkisp1` |
| Request count | `Request` objects queued for capture | Decided by the application |

Having 4 buffers does not mean you can receive 4 streams. Queuing several requests does not add streams either.

After modifying a candidate or adding an entry, call `validate()` and compare the result with the original request. An adjusted result (`Adjusted`) means "it can be configured, but may differ from the request." `configure()` validates again, and if the result is not `Valid`, it rejects with `-EINVAL`.

For a product, we recommend stopping if any of the following applies.

1. No candidate was received, or the status is `Invalid`.
2. The stream configuration count is lower than required.
3. An entry that must be Raw changed to a processed format. The same applies if an entry that must be processed became Raw.
4. The size or format is outside the product's allowed range.
5. `configure()` returns a nonzero value.

Some adjustments can be acceptable, such as when only the buffer count increased, so do not decide from the status value alone; compare the original request and the result entry by entry.

Do not rely only on the verification tool `cam` and its `--strict-formats` option either. This option may not catch values already changed at the candidate generation stage.

The next action is to check your board's limit and fill in the product's allowed sizes and formats in the five conditions above.

### Configuration recheck during configure

In this hypothetical case, configure rechecks a configuration whose earlier adjustment was accepted, and gets Adjusted. Camera then rejects the request by returning -EINVAL to its caller. Adjusted from the first check is not itself a permanent failure. Valid on the recheck is only a precondition for applying the configuration and does not guarantee success.

> Configuration recheck during configure  
> UML / Sequence  
> Camera  
> Config  
> Call validate · Recheck when access is allowed  
> \[When the check makes an adjustment\]  
> Return Adjusted · Camera rejects its caller with  
> -EINVAL  
> In this hypothetical case, configure rechecks a configuration whose earlier  
> adjustment was accepted, and gets Adjusted. Camera then rejects the  
> request by returning -EINVAL to its caller. Adjusted from the first  
> check is not itself a permanent failure. Valid on the recheck is only a  
> precondition for applying the configuration and does not guarantee success.  
> v1 · Camera · Call validate  
> v1 → v2 · When the check makes an adjustment  
> v2 · Config · Return Adjusted

<a id="doc-7"></a>

For Vendors

# Sensor Support Conditions and Setup Failure Checks for New Boards

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The sensor supplier has shown a demo video and reported that the driver is ready. To decide on adoption, however, you need to determine what further materials to obtain beyond the fact that video is produced.

<details open>
<summary>Terms in this document: Raw, analog crop, binning, skipping, and 8 more</summary>

- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **analog crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- **binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- **skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **pixel rate**: The number of pixels per second used to calculate sensor output timing.
- **subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d7-reader-guide"></a>Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Checking the driver controls, per-sensor helper, tuning file, and actual modes separately can reveal preparation items that are easy to miss when an adoption decision is based on video output alone. |
| Applicability conditions | First confirm with the supplier whether the RAW sensor is handled as `CameraSensorRaw`, and define the target platform, libcamera version, and required resolution and frame rate. |
| Where to start | First, ask the driver supplier whether the six required controls, including `V4L2_CID_EXPOSURE`, and the region queries are supported, and what units the exposure values use. |
| Success criteria | Use the following as success criteria: on the target board, the returned output size and format match the request; the current analog crop readback and the binning/skipping confirmed from driver configuration data match the requirements; and the measured frame interval and image quality meet the defined requirements. |
| Next checks | If sensor initialization is rejected, send the log to the supplier and ask them to identify which control or region query is missing. |

[Start with the relevant section](#d7-vendor-driver-requirements)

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

## <a id="d7-vendor-driver-requirements"></a>When a driver that produces video is rejected during sensor initialization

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

<a id="doc-8"></a>

For Vendors

# State Checks and Retry Decisions After Path Setup Failures

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A required link may still be disabled even after path setup fails once and is retried. In this case, check the actual device state before increasing the retry count.

<details open>
<summary>Terms in this document: ISI, RGB, SKIP</summary>

- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d8-reader-guide"></a>Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Querying the actual link state and the format of each segment again reduces the chance of deciding whether to adopt a path while wrongly assuming that the settings have been restored. |
| Applicability conditions | You should be able to retain the log and return value of the failed step and check whether another camera uses the same media device. |
| Where to start | First, check that the links on the required path are enabled by querying the kernel again, for example with `media-ctl -p`. |
| Success criteria | After `configure` succeeds, all required links must be enabled, and the code, size, and color space read back from each pad must match the defined requirements. |
| Next checks | If the retry fails again, send the supplier a record comparing the queried link state with the libcamera `flags()` value, and ask them to confirm how the handler in use handles retries. |

[Start with the relevant section](#d8-vendor-retry-and-test-trust)

## Checking candidate paths, active routes and enabled links separately

The following is an illustrative configuration, not a real board. Assume a sensor is connected to a formatter, and the formatter's two source pads are connected to `crossbar` by link A and link B respectively. If only the route toward A is active from the sink pad reached by discovery, A is the only discovery candidate. That does not mean link A is enabled. Also, enabling link A and requesting a format does not guarantee that the device accepts that format unchanged.

You therefore need to check the following three values separately.

1. **Route state:** Check which sink pad and source pad are actively connected inside the device.
2. **Link state:** Check whether links between devices have the `MEDIA_LNK_FL_ENABLED` and `MEDIA_LNK_FL_IMMUTABLE` flags.
3. **Actual format:** Check the code, size and color space read back from each pad.

The first entry point is the one that `PipelineHandlerISI::match` calls, namely `MediaPipeline::init`. This function only records a path and does not change links or routes. Inactive routes are not always excluded from the candidates either. If no active route starting at the reached sink pad is obtained, all source pads become candidates. This applies when routing is not supported, when this sink pad has no active route, when opening or querying the device fails, and when a route has an invalid source pad number. The result is the same even if another sink pad has an active route. So do not judge that routes are correct merely because path discovery succeeded.

In ISI, device state is set at the following three separate points.

1. `match` records the path and builds the routing table to apply to `crossbar`. At this point it does not write the table to the `crossbar` device.
2. When the handler is first acquired, `acquireDevice` applies the table with `setRouting`. If `setRouting` fails, camera acquisition also fails. If a camera is already acquired, it is not applied again.
3. `configure` enables links with `initLinks`, then sets the sensor format and propagates it.

Therefore, read and judge the `crossbar` route after acquisition succeeds, and links and formats after `configure` succeeds. A link being disabled before `configure` is not by itself grounds for judging it a defect.

Color space requirements must be verified separately. Common format propagation compares only code and size, so it passes even when the color space differs. If a color space is required, read it for each pad with `ActiveFormat` and compare. If the driver returns `V4L2_COLORSPACE_DEFAULT`, `colorSpace` becomes `std::nullopt`. If an unknown code carries a non-default color space, a warning is logged and it is converted on the assumption of RGB encoding.

### Candidates by route query result

Illustrative configuration. Candidate selection is independent of whether links are enabled.

> Candidates by route query result  
> MediaPipeline · Query formatter active routes  
> Formatter reached via a sink pad  
> Only A active  
> No active route obtained for this sink  
> MediaPipeline · Only link A  
> selected as candidate  
> Only A-side active route obtained  
> for reached sink pad  
> MediaPipeline · Expand both  
> links A and B as candidates  
> No active route obtained for  
> reached sink pad  
> Illustrative configuration. Candidate selection is independent of whether  
> links are enabled.  
> v1 · MediaPipeline · Query formatter active routes  
> v1 → v2 · Only A active  
> v1 → v3 · No active route obtained for this sink  
> v2 · MediaPipeline · Only link A selected as candidate  
> v3 · MediaPipeline · Expand both links A and B as candidates

## <a id="d8-vendor-retry-and-test-trust"></a>What to check before retrying after a failure

In the illustrative configuration, assume the sensor-side link was enabled but the failure occurred at the `crossbar`-side link. `MediaPipeline::initLinks` returns an error without disabling the link it enabled earlier. When format propagation fails, too, no handling that reverts already applied settings is visible. Failure does not mean restoration to the original state.

`MediaLink::flags()` returns the value libcamera has stored, without querying the device again. This value is updated when `setEnabled` succeeds. Checking only `flags()` therefore cannot reveal device state changed by another party.

Before retrying, check in the following order.

1. Identify the failed step from the logs and return values.
2. Check the actual link state by a method that queries the kernel again, such as `media-ctl -p`. Query routes and active formats again from the device as well.
3. Compare the queried link state with the `flags()` values.
4. Check how the handler you use treats links on retry.

`MediaPipeline::initLinks` skips links recorded as enabled in the cache. So if the cache says enabled but the device is disabled, it is inferred that retrying `initLinks` alone will not enable that link again.

A measure to consider in this case is the `rkisp1` approach: disable all modifiable links with `disableLinks` to bring device state and cache into agreement, then enable the required links again. However, `disableLinks` applies to the whole media device, so first check whether another camera is using the same media device. `simple` sets up the path while disabling competing links, so the state left behind differs between handlers.

When `Camera::configure` fails, the camera state is not updated. Even if the previous state was Configured, this does not mean the hardware returned to the previous configuration.

Read the provided test results as follows.

- `color-space` is `OK`. However, it only checks conversion between `ColorSpace` and strings and does not check format negotiation between pads.
- `media_device_link_test` is SKIP 77. Changing link flags was not verified in this run.
- `test_formats` is also SKIP 77. Size adjustment was not verified in this run.

Real camera hardware was not verified either. On your own board, include enable failure, inactive routes, and formats that differ only in color space as separate test items.

### Check order before retrying

A recommended inspection order, not a recovery procedure that the code performs automatically.

> Check order before retrying  
> UML / Activity  
> Developer · Check failed step and return  
> value  
> Configure call fails  
> \[Re-query device\]  
> Developer · Re-query links, routes and  
> formats from kernel  
> Failed step identified  
> \[Compare cache\]  
> Developer · Compare queried link state with  
> flags() cache  
> Actual device state known  
> \[Review recovery method\]  
> Developer · Check how handler resets links  
> Cache/device agreement known  
> A recommended inspection order, not a recovery procedure that the code  
> performs automatically.  
> v1 · Developer · Check failed step and return value  
> v1 → v2 · Re-query device  
> v2 · Developer · Re-query links, routes and formats from kernel  
> v2 → v3 · Compare cache  
> v3 · Developer · Compare queried link state with flags() cache  
> v3 → v4 · Review recovery method  
> v4 · Developer · Check how handler resets links

<a id="doc-9"></a>

For Developers

# CameraManager List Creation and Acquisition Failure Paths

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You may be asked to modify the acquisition code because `Failed to create camera session` appears. This message alone does not indicate whether the failure occurred during selection, acquisition, or configuration.

<details open>
<summary>Terms in this document: CameraManager, ID, UVC, DEBUG, and 2 more</summary>

- **CameraManager**: The entry point through which a program first talks to libcamera. It finds devices, manages the camera list and works on a dedicated thread.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d9-reader-guide"></a>Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Selecting a camera object and acquiring the selected object are separate steps, so the different failure messages let you narrow down where execution stopped. |
| Code to open first | First check the order in `CameraSession` in which an object is selected by number or ID and then `acquire()` is called. |
| Example change | If the request is to add an error number to the acquisition failure message, check whether the code that prints `Failed to acquire camera …` also records the return value of `acquire()`. |
| Scope of impact | Even if the error number is printed, `-EBUSY` is used both for state rejection and for a handler's acquisition failure, so you still need to check the surrounding logs for the cause. |
| Regression tests | As a proposed test, verify that running `cam -c 1` with an empty list produces `Camera 1 not found`, and that when acquisition is rejected, the failure message includes the return value. |

[Start with the relevant section](#d9-selection-acquire-fork)

## How an empty snapshot is produced

An empty list from `cam -l` means that `cameras()` returned an empty vector. This function does not search for devices again; it only **copies the current list** while holding a lock.

### Output path for an empty camera list

> Output path for an empty camera list  
> UML / Activity  
> CamApp · Camera manager startup  
> Successful start call during initialization  
> \[Successful startup and list  
> option set\]  
> CamApp · List heading output  
> Printed by run when listing is requested  
> \[List query after the heading\]  
> CameraManager · Current camera list copy  
> Locked cameras copy without new device discovery  
> \[No entries in the copy\]  
> CamApp · Empty list traversal end  
> Heading only, with no camera entries  
> A cam -l run with successful manager startup and an empty copied list.  
> Only the heading remains, and this path alone does not identify why the  
> list is empty.  
> v1 · CamApp · Camera manager startup  
> v1 → v2 · Successful startup and list option set  
> v2 · CamApp · List heading output  
> v2 → v3 · List query after the heading  
> v3 · CameraManager · Current camera list copy  
> v3 → v4 · No entries in the copy  
> v4 · CamApp · Empty list traversal end

With no entries, the loop does not run even once, so only the header remains. If `start()` fails, execution does not reach `run()` and an error is printed instead.

The reason the list can be empty even though `start()` succeeded lies in the success condition of initialization. `init()` returns `-ENODEV` if it cannot create an enumerator or if `enumerate()` fails. By contrast, `createPipelineHandlers()`, which matches the handlers, has no return value, so `init()` returns 0 even if not a single camera is created.

| Possible branch | Effect on the list |
| --- | --- |
| There is no suitable device, or it cannot be read and is skipped. | A handler has nothing to match. |
| In udev enumeration, a device is waiting for its dependent nodes. | It is not there yet at the time of the query and may be added later. |
| The configured handler list lacks the required name. | That handler is not tried. |
| `match()` returns `false`. | No camera is created in that attempt. |
| The camera is removed before the query. | It is not included in the copy. |

This table does not cover every cause. An empty list alone does not tell you which branch was taken.

There is one more caveat for the UVC handler. If initialization of a candidate device fails and `match()` returns `false`, the loop for the `uvcvideo` factory ends. Later UVC candidates are therefore not tried in that call.

### Boundaries up to an empty list

Even when startup succeeds, the list is empty if no camera has been registered. This diagram shows the code path; it does not indicate which cause made the list empty in the measured run.

> Startup wait and enumeration  
> 01 CamApp caller thread · Call start()  
> Always  
> Calling thread waits  
> Start manager thread  
> 02 CamApp caller thread ·  
> Begin waiting  
> Always  
> 03 manager thread · Create  
> enumerator, scan  
> Always  
> Check condition  
> Enumeration succeeded,  
> factory available  
> Enumeration failed or no  
> factory  
> 07 CamApp caller  
> thread · End wait,  
> read status\_  
> Continuation  
> 04 manager thread ·  
> Repeat match()  
> attempts  
> Continuation  
> 06 manager thread ·  
> Set, unlock, then  
> notify  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 01 CamApp caller thread · Call start()  
> v1 → v2 · Calling thread waits  
> v1 → v3 · Start manager thread  
> v2 · 02 CamApp caller thread · Begin waiting  
> v3 · 03 manager thread · Create enumerator, scan  
> v2 → v4 · Check condition  
> v3 → v5 · Enumeration succeeded, factory available  
> v3 → v6 · Enumeration failed or no factory  
> v4 · 07 CamApp caller thread · End wait, read status\_  
> v5 · 04 manager thread · Repeat match() attempts  
> v6 · 06 manager thread · Set, unlock, then notify

> Handler matching and registration  
> 04 manager thread · A / Repeat match() attempts  
> Scan OK, factory exists  
> Register camera  
> (optional)  
> Go to B  
> Returns without  
> registering, next attempt  
> remains  
> Back to A  
> false, no factory  
> remaining (possibly with  
> no registration)  
> Go to C  
> 05 pipeline handler · B / Register camera  
> Configured, unique ID, 0+  
> Additional registration  
> Back to B  
> match() returns, next  
> attempt remains  
> Back to A  
> false, no factory  
> remaining  
> Go to C  
> 06 manager thread · C / Set, unlock, then notify  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 04 manager thread · Repeat match() attempts  
> v1 → v2 · Register camera (optional)  
> v1 → v1 · Returns without registering, next attempt remains  
> v1 → v3 · false, no factory remaining (possibly with no registration)  
> v2 · 05 pipeline handler · Register camera  
> v2 → v2 · Additional registration  
> v2 → v1 · match() returns, next attempt remains  
> v2 → v3 · false, no factory remaining  
> v3 · 06 manager thread · Set, unlock, then notify

> Initialization result handling  
> 06 manager thread · Set, unlock, then notify  
> Fail -ENODEV, success 0  
> Completion condition met  
> Initialization failed  
> Initialization succeeded  
> 07 CamApp caller  
> thread · End wait,  
> read status\_  
> initialized\_ is true  
> 08 manager thread ·  
> Notify, cleanup(),  
> exit  
> Continuation  
> 14 manager thread ·  
> Notify, then run  
> exec()  
> Continuation  
> status is negative  
> Success, -l specified  
> Success, -l not specified  
> (after the rest of run())  
> 09 CamApp caller  
> thread · Call  
> exit() and wait()  
> Continuation  
> 11 CamApp caller  
> thread · Print  
> list heading  
> Continuation  
> 15 CamApp caller  
> thread · stop():  
> exit(), wait()  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 06 manager thread · Set, unlock, then notify  
> v1 → v2 · Completion condition met  
> v1 → v3 · Initialization failed  
> v1 → v4 · Initialization succeeded  
> v2 · 07 CamApp caller thread · End wait, read status\_  
> v3 · 08 manager thread · Notify, cleanup(), exit  
> v4 · 14 manager thread · Notify, then run exec()  
> v2 → v5 · status is negative  
> v2 → v6 · Success, -l specified  
> v2 → v7 · Success, -l not specified (after the rest of run())  
> v5 · 09 CamApp caller thread · Call exit() and wait()  
> v6 · 11 CamApp caller thread · Print list heading  
> v7 · 15 CamApp caller thread · stop(): exit(), wait()

> Initialization failure path  
> 08 manager thread · Notify,  
> cleanup(), exit  
> Init failed, has scanner  
> 09 CamApp caller thread ·  
> Call exit() and wait()  
> Read status is negative  
> Manager thread terminates  
> Return after wait completes  
> 10 CamApp caller thread · Print error and fail  
> start() returns nonzero  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 08 manager thread · Notify, cleanup(), exit  
> v2 · 09 CamApp caller thread · Call exit() and wait()  
> v1 → v3 · Manager thread terminates  
> v2 → v3 · Return after wait completes  
> v3 · 10 CamApp caller thread · Print error and fail

> Camera list output  
> UML / Activity  
> 11 CamApp caller thread · Print list heading  
> Init OK, -l given  
> \[Request list\]  
> 12 CamApp caller thread · Get cameras() copy  
> -l given  
> \[Iterate over copy\]  
> 13 CamApp caller thread · Print each number,  
> name  
> Zero times if empty  
> \[After the rest of run()\]  
> 15 CamApp caller thread · stop(): exit(),  
> wait()  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 11 CamApp caller thread · Print list heading  
> v1 → v2 · Request list  
> v2 · 12 CamApp caller thread · Get cameras() copy  
> v2 → v3 · Iterate over copy  
> v3 · 13 CamApp caller thread · Print each number, name  
> v3 → v4 · After the rest of run()  
> v4 · 15 CamApp caller thread · stop(): exit(), wait()

> Run and shutdown after success  
> 14 manager thread · Notify,  
> then run exec()  
> Initialization succeeded  
> 15 CamApp caller thread ·  
> stop(): exit(), wait()  
> Init OK, run() done  
> exec() ends  
> Exit request  
> 16 manager thread · End exec(), clean, exit  
> Exit request received  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 14 manager thread · Notify, then run exec()  
> v2 · 15 CamApp caller thread · stop(): exit(), wait()  
> v1 → v3 · exec() ends  
> v2 → v3 · Exit request  
> v3 · 16 manager thread · End exec(), clean, exit

## Initialization notification and query timing

The thread that calls `start()` and the manager thread that initializes devices are different. So that the calling thread does not read the list too early, `start()` **waits for the notification that initialization is complete.**

### Initialization completion notification

> Initialization completion notification  
> UML / Sequence  
> Caller  
> Manager  
> Manager thread start · Then a locked completion  
> check, with a conditional wait if incomplete  
> \[Initialization finished and result published\]  
> Initialization completion notice · Result and  
> completion flag published under lock,  
> notification after unlock  
> The caller uses a lock and condition variable to check initialization  
> completion, then reads the result once complete. Neither  
> notification-before-wait ordering nor wake-up timing is guaranteed. A  
> negative result leads to a manager-thread exit request, a wait and an error  
> return; otherwise the return value is zero.  
> v1 · Caller · Manager thread start  
> v1 → v2 · Initialization finished and result published  
> v2 · Manager · Initialization completion notice

It is not a problem if the notification happens before the wait. The waiting side checks the value of `initialized_` as its condition, not the notification itself, and this value is protected by `mutex_`.

`registerCamera()` calls `addCamera()` directly on the manager thread. A camera registered successfully during the initial matching is therefore in the list before `start()` returns. A duplicate ID is the exception: an error is logged and the camera is not added to the list.

However, success of `start()` does not mean that "all devices are ready". A device that becomes ready late can be matched again later on the manager thread. A program that must not miss added devices should therefore also consider the `cameraAdded` notification. The code that handles this notification must not perform work that blocks for a long time.

## Registered handlers and an empty list

The DEBUG log showed two handler names, yet there was not a single camera.

```
Found registered pipeline handler 'uvcvideo'
Found registered pipeline handler 'vimc'
Available cameras:
```

This is not a contradiction. `Found registered` records that **a factory that can be tried was found**, and it is logged before `match()` is called. This message is printed on the path where no preferred handler list is configured.

### Factory discovery versus camera registration

> Factory discovery versus camera registration  
> UML / Activity  
> CameraManager · Registered UVC factory  
> discovery  
> Candidate found, camera presence not yet  
> established  
> \[Handler created and match called\]  
> UVC handler · Device acquisition and data  
> initialization  
> Both succeed while match is running  
> \[Acquisition and initialization  
> succeeded\]  
> UVC handler · Camera registration request  
> Added to the manager list in this new-ID example  
> \[Remaining setup after the  
> registration request\]  
> UVC handler · Successful match return  
> Returns true after hotplug setup  
> A successful UVC example on the path without a preferred list. Factory  
> discovery, camera registration and match success are separate facts. Device  
> acquisition or data initialization failure returns false before  
> registration is attempted. A duplicate ID is not added to the list, so  
> match success alone does not prove successful registration.  
> v1 · CameraManager · Registered UVC factory discovery  
> v1 → v2 · Handler created and match called  
> v2 · UVC handler · Device acquisition and data initialization  
> v2 → v3 · Acquisition and initialization succeeded  
> v3 · UVC handler · Camera registration request  
> v3 → v4 · Remaining setup after the registration request  
> v4 · UVC handler · Successful match return

The supplied output had no `matched` line reporting a successful match and no `Adding camera` line reporting that a camera was added. However, this log does not reveal why `match()` did not succeed. The `No IPA found` warning printed alongside has not been proven to be the cause of the empty list either.

Read the measured data with the following distinctions:

| Item | Result checked |
| --- | --- |
| Run 1: list query with DEBUG enabled | 2 handlers logged, empty list, exit code 0 |
| Run 2: `cam -c 1` | `Camera 1 not found`, exit code 1 |
| Separate API observation | `start()` was 0, `cameras().size()` was 0, `stop()` returned |

The build condition recorded for the API observation was `uvcvideo`, while the DEBUG log also includes `vimc`. Do not combine the two records as results from the same build. The fact that `vimc` was registered does not mean that a `vimc` device was tested either.

## <a id="d9-selection-acquire-fork"></a>Camera selection and acquisition failure

`CameraSession` **first selects a camera object, and acquires it only after selecting it.** The two stages have different failure messages.

Selection proceeds in this order:

1. If the entire input is a number greater than 0, it is interpreted as a 1-based index and looked up in the `cameras()` copy.
2. If it is not found, `get()` is called with the same string as an ID.
3. If there is still no camera, `Camera … not found` is printed and the constructor ends.

The measured run of `cam -c 1` is exactly case 3. The list was empty, so there was no number 1, and there was no camera with the ID `1` either. **Because `acquire()` was not called,** the accompanying `Failed to create camera session` must not be used as evidence of an acquisition failure. In execution order the cause message comes first, but collecting `cerr` and `cout` together can make the order appear changed. It did appear changed in the measured run too.

If `acquire()` returns a nonzero value after the object is found, `Failed to acquire camera …` is printed. `cam` does not include the error number in this message, so check the surrounding cause messages in the full output as well.

| Point of rejection | Return value | Log that helps distinguish it |
| --- | --- | --- |
| Disconnected camera | `-ENODEV` | This check leaves no log of its own. |
| Camera whose state is not `Available` | `-EBUSY` | Of the form `Camera in … state trying … requiring state Available` |
| Acquisition failure in the handler | `-EBUSY` | `Pipeline handler in use by another process` |

Do not take the last message literally. If the handler returns `false`, this message is logged whatever the reason. For UVC, this covers not only a failure to lock the device but also a failure to open the video device. The opening process includes opening the device, querying its capabilities, and checking the V4L2 version and streaming support. Therefore **`-EBUSY` alone cannot establish that another process holds the camera.** These failures were not reproduced this time.

The number is not a fixed identifier. When devices are added or removed, the same number can refer to a different camera. Also, having obtained an object from the list does not guarantee that a later acquisition will succeed.

### Where selection failure and acquisition failure diverge

The measured cam -c 1 run ended in the 'no object' branch. The acquisition branch is a code path and was not executed.

> Camera selection and acquire call  
> 01 CameraSession · Find by number or ID  
> Try ID if number fails  
> No object  
> Object present  
> 02 CameraSession · Print not  
> found, return  
> Not found; no acquire()  
> 03 CameraSession · Call  
> acquire()  
> Camera object found  
> Session creation failed (no object to  
> release)  
> Start checks  
> 13 CamApp · Print error,  
> -EINVAL  
> Continuation  
> 04 Camera · Check connection,  
> state  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 01 CameraSession · Find by number or ID  
> v1 → v2 · No object  
> v1 → v3 · Object present  
> v2 · 02 CameraSession · Print not found, return  
> v3 · 03 CameraSession · Call acquire()  
> v2 → v5 · Session creation failed (no object to release)  
> v3 → v4 · Start checks  
> v5 · 13 CamApp · Print error, -EINVAL  
> v4 · 04 Camera · Check connection, state

> State check and device acquisition  
> 04 Camera · A / Check connection, state  
> Always  
> Rejected by checks  
> Go to D  
> Checks passed  
> Go to B  
> 05 PipelineHandler · B / Lock media devices  
> Checks OK, useCount\_==0  
> Locking failed  
> Go to E  
> Locking succeeded or existing user  
> present  
> Go to C  
> 06 PipelineHandler · C / Call acquireDevice()  
> Locked or useCount\_\>0  
> Failure, useCount\_==0  
> Go to E  
> Failure, useCount\_\>0  
> Go to D  
> Success  
> Go to F  
> 09 CameraSession · D / Print failure, return  
> Continuation  
> 07 PipelineHandler · E / Unlock media devices  
> Continuation  
> 08 PipelineHandler · F / ++useCount\_, return true  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 04 Camera · Check connection, state  
> v1 → v4 · Rejected by checks  
> v1 → v2 · Checks passed  
> v2 · 05 PipelineHandler · Lock media devices  
> v2 → v5 · Locking failed  
> v2 → v3 · Locking succeeded or existing user present  
> v3 · 06 PipelineHandler · Call acquireDevice()  
> v3 → v5 · Failure, useCount\_==0  
> v3 → v4 · Failure, useCount\_\>0  
> v3 → v6 · Success  
> v4 · 09 CameraSession · Print failure, return  
> v5 · 07 PipelineHandler · Unlock media devices  
> v6 · 08 PipelineHandler · ++useCount\_, return true

> Acquisition result handling  
> 07 PipelineHandler · Unlock  
> media devices  
> Lock fail/acq fail at 0  
> 08 PipelineHandler ·  
> ++useCount\_, return true  
> acquireDevice() succeeds  
> Return false  
> Return true  
> 09 CameraSession · Print  
> failure, return  
> Link/state/handler fail  
> 10 Camera · Set Acquired,  
> return 0  
> Handler acquire succeeds  
> Session creation failed  
> Acquisition succeeded  
> 13 CamApp · Print error,  
> -EINVAL  
> Continuation  
> 11 CameraSession · Create,  
> apply, validate  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 07 PipelineHandler · Unlock media devices  
> v2 · 08 PipelineHandler · ++useCount\_, return true  
> v1 → v3 · Return false  
> v2 → v4 · Return true  
> v3 · 09 CameraSession · Print failure, return  
> v4 · 10 Camera · Set Acquired, return 0  
> v3 → v6 · Session creation failed  
> v4 → v5 · Acquisition succeeded  
> v6 · 13 CamApp · Print error, -EINVAL  
> v5 · 11 CameraSession · Create, apply, validate

> Configuration and session validity  
> 11 CameraSession · A / Create, apply, validate  
> Acquisition succeeded  
> Configuration failed  
> Go to B  
> Configuration succeeded  
> Go to D  
> 12 CameraSession · B / Print config fail, return  
> Create/apply/check fails  
> Session creation failed  
> 13 CamApp · C / Print error, -EINVAL  
> Session is not valid  
> Destroy if camera\_ is present  
> Go to E  
> 14 CamApp · D / Print cam0, continue  
> Session is valid  
> Execution finishes and the session is destroyed  
> 15 CameraSession dtor · E / release(): by state  
> Has camera\_; Running fails  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 11 CameraSession · Create, apply, validate  
> v1 → v2 · Configuration failed  
> v1 → v4 · Configuration succeeded  
> v2 · 12 CameraSession · Print config fail, return  
> v2 → v3 · Session creation failed  
> v3 · 13 CamApp · Print error, -EINVAL  
> v3 → v5 · Destroy if camera\_ is present  
> v4 · 14 CamApp · Print cam0, continue  
> v4 → v5 · Execution finishes and the session is destroyed  
> v5 · 15 CameraSession dtor · release(): by state

## Right of use and responsibility for release

Three stages can be called "holding" something, so do not mix them up.

| Stage | What it does |
| --- | --- |
| `MediaDevice::acquire()` | During matching, a handler claims the device so that it is excluded from other handlers' searches. |
| `MediaDevice::lock()` | When a camera is acquired, locks the device to prevent overlap with other libcamera instances. It does not wait and returns success or failure immediately. |
| `Camera::acquire()` | If the lock above and the handler's work succeed, changes the camera state to `Acquired`. |

`Camera::acquire()` hands the work to the handler's thread and waits for the result. If it is already on that thread, it runs the work directly. The official description "non-blocking" is interpreted to mean that it does not wait for another holder to let go.

The handler locks the device for its first user and increments the use count on each success. On release, it unlocks only for the last user. If the first acquisition fails partway, the lock is undone. Within the same process, cameras of one handler can be acquired together.

Check the responsibilities for release and shutdown in the following order. The identically named `Camera::stop()` stops capture on one camera, and `CameraManager::stop()` shuts down the manager.

1. If the camera is running (`Running`), the program code that controls capture first calls `Camera::stop()` and checks that the return value is 0.
2. The party that acquired successfully calls `release()` and checks the return value. Releasing a camera that is `Running` is rejected with `-EBUSY`.
3. Drop the camera references that the program holds.
4. After all cameras have been returned to the manager, call `CameraManager::stop()`.

The caller must synchronize `Camera::stop()` and `release()` so that they do not overlap with other functions that affect the camera state.

`Camera::stop()` called in `Running` waits until the handler's stop work finishes. Pending requests are cancelled and completed with an error status, and the camera becomes `Configured`. If the camera is not running, it returns 0 before checking for disconnection and does nothing. A return value of 0 alone therefore does not show that this call stopped capture. The function comment also lists `-EACCES` for the case where the camera is not running, but the implementation that was checked returns 0.

When an error is returned, do not treat the call as successful. If `Camera::stop()` failed, do not consider the capture stop complete, and if `release()` failed, do not consider the camera released. The function comment specifies `-ENODEV` as the error of `Camera::stop()` for a disconnected camera. As described above, however, 0 is returned first when the camera is not running. The state check in `release()` is passed an argument that allows disconnection, but this does not mean that it also allows release in `Running`. How the camera state changes on disconnection was not checked this time.

In `cam`, in the normal flow, `CameraSession::stop()` calls `Camera::stop()`. After that, the destructor of `CameraSession` calls `release()`. The session is a local object in `run()`, so it is cleaned up before `CameraManager::stop()`.

However, do not take the error handling of `cam` as the standard for ordinary programs. Even if `Camera::stop()` fails, `cam` only prints a message and continues cleaning up resources, and it does not check the return value of `release()`. Also, if starting one session fails and `run()` returns early, the `CameraSession::stop()` calls for the sessions started earlier are skipped. An ordinary program should stop the already started cameras on such failure paths too and check each return value.

This destructor calls `release()` based on whether there is a camera object, not on whether acquisition succeeded. In the `Available` state, where the camera was not acquired, it returns 0 and finishes. In a program where several users share the same `Camera` object, however, it is safer to design it so that a party whose acquisition failed does not call release. This is a recommendation based on the code structure, not a reproduced problem. The behavior when several threads acquire the same object concurrently was not checked this time either.

`CameraManager::stop()` asks the manager thread to exit and waits for it. That thread clears the list, processes deferred object deletions and then removes the enumerator. After `CameraManager::stop()`, do not use a camera through any remaining reference.

### From capture stop to access release

> From capture stop to access release  
> UML / State machine  
> Running  
> Camera · Capture stop initiation / Stop call on a  
> running camera  
> Stopping  
> Camera · Capture stop completion \[Handler stop  
> operation returned\] / Handler stop complete with no  
> pending requests  
> Configured  
> Camera · Camera access release \[Release requested by  
> the caller\] / State change after handler release during  
> release  
> Available  
> Normal stop of a running camera followed by release. The caller must  
> synchronize stop and release with other functions that affect the camera  
> state. Stop on a non-running camera returns zero without a transition.  
> Release while running is rejected with -EBUSY. Disconnection and error  
> paths are omitted.  
> v1 · Camera · Capture stop initiation  
> v1 → v2 · Handler stop operation returned  
> v2 · Camera · Capture stop completion  
> v2 → v3 · Release requested by the caller  
> v3 · Camera · Camera access release

<a id="doc-10"></a>

For Developers

# Tracing Factory Registration, match() Loops and Device Release

Review copy

English translation · human review pending. Review states below refer to the Korean source.

In this situation, a code review has pointed out that matching of the same device may repeat if all camera IDs are rejected as duplicates. This possibility is inferred from static analysis and has not been reproduced on a real device.

<details open>
<summary>Terms in this document: match, ID, ISP, DW100, and 3 more</summary>

- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **DW100**: The model name of a hardware unit used to correct image shapes that a lens has bent or distorted.
- **dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **vimc**: A virtual media driver used for testing without a physical camera.

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d10-reader-guide"></a>Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | The handler holds a weak reference to the camera, so no ownership cycle is created, and when the last reference to the handler is gone, its destructor releases the device claim. |
| Code to open first | Check the loop condition for `match()` in `pipelineFactoryMatch()`, then open the duplicate ID handling in `registerCamera()` and `addCamera()`. |
| Example change | If the requirement is that `match()` must return `false` when every registration is rejected, review how to propagate the registration result, which is `void`, from `addCamera()` to `createCamera()`. |
| Scope of impact | Changing the return type of the registration function also requires checking the call sites in other handlers. If the loop ends with `false`, later devices of the same type are not attempted in that loop. |
| Regression tests | As a proposed test, give duplicate IDs to a fake handler that acquires a media device, then verify that the `match()` call terminates in finite time and the device is released. |

[Start with the relevant section](#d10-duplicate-camera-id)

## Factory registration

The trace starts before `match()`, because "who can create a handler" is decided first.

1. `REGISTER_PIPELINE_HANDLER` declares a static `PipelineHandlerFactory` object.
2. The `PipelineHandlerFactoryBase` constructor calls `registerType()`.
3. `registerType()` appends the factory to the end of the `factories()` list.
4. Later, `create()` creates a new handler with `createInstance()`, attaches the factory name, and returns it as a shared pointer.

The `create()` step does not call `match()`.

The `factories()` list is a function-local static variable, so it is initialized on first use. However, this does not guarantee the registration order **between** factories. Name collisions are not checked either.

Placing device-specific processing in handlers follows the design intent of separating common parts from device-specific parts.

### Factory registration and later lookup

> Factory registration and later lookup  
> UML / Activity  
> Static factory · Request self-registration  
> When the static object is constructed  
> \[Base constructor runs\]  
> Registration function · Append to the  
> factory list  
> Stored at the end of the list  
> \[Later manager initialization with  
> a preferred list\]  
> Manager · Look up a factory by name  
> Uses a name from the preferred list  
> \[Matching name found\]  
> Factory · Create a new handler  
> Returns a shared reference carrying the factory  
> name  
> This path uses a preferred list and finds a factory with a matching name.  
> Without that list, registered factories are iterated without a name lookup.  
> Creation does not perform device matching, and registration does not check  
> for duplicate names.  
> v1 · Static factory · Request self-registration  
> v1 → v2 · Base constructor runs  
> v2 · Registration function · Append to the factory list  
> v2 → v3 · Later manager initialization with a preferred list  
> v3 · Manager · Look up a factory by name  
> v3 → v4 · Matching name found  
> v4 · Factory · Create a new handler

## Factory selection order

`CameraManager::Private::init()` creates the `IPAManager` and the enumerator and enumerates devices. If creation or enumeration fails, it returns `-ENODEV`. On success, it calls `createPipelineHandlers()` and then connects the `devicesAdded` signal to that same function. `init()` returns 0 even if no matching succeeds.

The fork in `createPipelineHandlers()` is whether `pipelines_match_list` has a value.

- **If it has a value**, `getFactoryByName()` is called in list order. Names that are not found are skipped, and the function returns when the list is finished.
- **If it has no value**, all are tried in `factories()` order.

The value is built by `GlobalConfiguration`. It looks for the user configuration file first, then the global candidates, and then overrides the result with the non-empty environment variable split on commas. A missing file moves the search to the next candidate, but an open error, parse error, or version mismatch ends the search.

When `devicesAdded` fires, the process is performed again from factory selection.

### Factory selection

When repeated matching ends, the next name or next factory is tried. The path with a list does not fall back to the all-factories path.

> Factory selection  
> Manager · Check list value  
> Enumeration OK  
> Present  
> A / Name lookup  
> List value set  
> Absent  
> B / Pick by reg. order  
> No list value  
> Not found  
> Found  
> In order  
> Skip name  
> Factory not found  
> Names left  
> Back to A  
> Repeated matching  
> Factory present  
> Names left  
> Back to A  
> Factories left  
> Back to B  
> No names left  
> Nothing left  
> Return  
> No items left  
> When repeated matching ends, the next name or next factory is tried. The  
> path with a list does not fall back to the all-factories path.  
> v1 · Manager · Check list value  
> v1 → v2 · Present  
> v2 · Manager · Name lookup  
> v1 → v3 · Absent  
> v3 · Manager · Pick by reg. order  
> v2 → v5 · Not found  
> v2 → v4 · Found  
> v3 → v4 · In order  
> v5 · Manager · Skip name  
> v5 → v2 · Names left  
> v4 · Manager · Repeated matching  
> v4 → v2 · Names left  
> v4 → v3 · Factories left  
> v5 → v6 · No names left  
> v4 → v6 · Nothing left  
> v6 · Manager · Return

## Repeated matching

`pipelineFactoryMatch()` repeats **creating a new handler and calling `match()`** for one factory. On `true` it tries once more, and it ends at the first `false`.

The typical flow is as follows.

1. The first handler reserves a device, registers a camera, and returns `true`.
2. The same factory creates a second handler.
3. The search skips the reserved device.
4. If no device remains, the result is `false` and the repetition ends.

The reason for repeating is written in a source comment. If there are several devices for the same pipeline, the intent is to create one handler per device to handle them.

There are two pitfalls. There is no upper limit on the number of iterations, so a handler that keeps returning `true` never lets the loop end. Also, if initialization of the first candidate fails and yields `false`, a later device of the same type is not tried in this round.

### Repetition and exit

There is no upper limit on the number of iterations.

> Repetition and exit  
> Factory · A / Create new handler  
> Factory selected  
> Call  
> handler · B / match decision  
> Created  
> true  
> Go to C  
> false  
> Go to D  
> Manager · C / Success log  
> true  
> Try again  
> Back to A  
> Manager · D / End repetition  
> false  
> There is no upper limit on the number of iterations.  
> v1 · Factory · Create new handler  
> v1 → v2 · Call  
> v2 · handler · match decision  
> v2 → v3 · true  
> v2 → v4 · false  
> v3 · Manager · Success log  
> v3 → v1 · Try again  
> v4 · Manager · End repetition

## Device search conditions

The handler's `match()` calls `DeviceEnumerator::search()` via `acquireMediaDevice()`. `search()` skips devices that are `busy()` without checking them, and returns the first matching device.

`DeviceMatch::match()` decides in the following order.

1. If the driver name differs, the result is `false`.
2. For each specified exact name, it looks for an entity with a device node. Same-named entities without a node are skipped and the search continues.
3. For each regular expression, it examines the entities in turn. A partial match counts as a match.
4. If everything passes, the result is `true`.

If there are no entity conditions at all, an equal driver name is enough to pass.

**Here is a puzzle.** If two matching entities have the same composition and differ only in order, is the result the same? With regular expressions, it can differ.

| Order of entities matching the regex | Result |
| --- | --- |
| No node, has node | Passed |
| Has node, no node | Fail |
| Only no node | Fail |
| Has node, has node | Fail |

The cause is the order of checks. Whether a valid match has already been found is checked **before the node check**. So even if the second match has no node, it becomes a duplicate match error. This table was derived from the source and was not tested by execution.

### Device decision

If there are no more candidates, the search result is nullptr.

> Device decision  
> Enumerator · Check  
> reservation  
> Candidate exists  
> Reserved  
> Unreserved  
> DeviceMatch · Compare driver  
> Not reserved  
> Mismatch  
> Match  
> DeviceMatch · Check entities  
> Driver equal  
> Not met  
> Met  
> Enumerator · Return device  
> All conditions met  
> Enumerator · Next candidate  
> Reserved or mismatch  
> If there are no more candidates, the search result is nullptr.  
> v1 · Enumerator · Check reservation  
> v1 → v5 · Reserved  
> v1 → v2 · Unreserved  
> v2 · DeviceMatch · Compare driver  
> v2 → v5 · Mismatch  
> v2 → v3 · Match  
> v3 · DeviceMatch · Check entities  
> v3 → v5 · Not met  
> v3 → v4 · Met  
> v4 · Enumerator · Return device  
> v5 · Enumerator · Next candidate

## Reservation and locking

There are two stages with similar names that differ from each other.

| Stage | When | What it does |
| --- | --- | --- |
| Reservation `MediaDevice::acquire()` | During matching | Opens the device and marks the object as reserved. |
| Lock `MediaDevice::lock()` | During camera acquisition | Takes an inter-process lock with `lockf`. |

`busy()` reads only the reservation mark. So `search()` does not check locks held by other processes.

`acquireMediaDevice()` returns `nullptr` both when the search fails and when the reservation fails. If reservation fails, it does not search again for the next candidate. Only successfully reserved devices are kept in the list of the handler, and the handler destructor calls `release()`.

`Camera::acquire()` calls `PipelineHandler::acquire()`.

- If `useCount_` is 0, all devices of the handler are locked. If any one fails, the locks are released and `false` is returned.
- `acquireDevice()` must succeed for `useCount_` to increase. A failure on first use releases the lock; if already in use, the lock is kept.
- When the application calls `Camera::release()`, `PipelineHandler::release()` runs only for an acquired camera. Only the last release, where `useCount_` was 1, releases the locks, and the reservation is retained. On a running camera, `Camera::release()` returns `-EBUSY`. The reservation is freed by `MediaDevice::release()` in the handler destructor.

The `-EBUSY` from `Camera::acquire()` does not determine the cause. The same value can result from failing the camera state check or from a `acquireDevice()` failure.

### Camera acquisition

If it fails on first use, the locks are released; if already in use, the existing locks are kept.

> Camera acquisition  
> handler · A / Check use count  
> State check passed  
> First use  
> Go to B  
> In use  
> Go to C  
> B / Device lock  
> Use count 0  
> Success  
> Go to C  
> Failure  
> Go to E  
> C / acquireDevice  
> Locked or in use  
> Success  
> Go to D  
> Failure  
> Go to E  
> D / Increment use count  
> Success  
> E / Return failure  
> Lock or preparation failed  
> If it fails on first use, the locks are released; if already in use, the  
> existing locks are kept.  
> v1 · handler · Check use count  
> v1 → v2 · First use  
> v1 → v3 · In use  
> v2 · handler · Device lock  
> v2 → v3 · Success  
> v2 → v5 · Failure  
> v3 · handler · acquireDevice  
> v3 → v4 · Success  
> v3 → v5 · Failure  
> v4 · handler · Increment use count  
> v5 · handler · Return failure

## RkISP1 branches

Reading `PipelineHandlerRkISP1::match()` shows that the condition for `true` is narrower than "a device was found".

| Order | Condition | Result |
| --- | --- | --- |
| 1 | An rkisp1 device with the required entities cannot be reserved. | `false` |
| 2 | There is no hardware revision. | Error log, then `false` |
| 3 | Opening ISP, stats, or params, or initializing the main path, fails. | `false` |
| 4 | A self path exists but its initialization fails. | `false` |
| 5 | `createCamera()` is called for each sensor entity. | `true` if any one returns 0 |

The **absence** of a self path is not a failure. The DW100 dewarper is not a required condition either.

`createCamera()` returns a non-zero value if initializing the path to the sensor, creating the sensor object, or loading the IPA fails. If querying the supported params blocks fails, it logs an error and continues with default values. If it reaches the end, it creates a `Camera` with the ID of the sensor, calls `registerCamera()`, and returns 0.

Success of just one of two sensors still yields `true`. If there is no sensor entity or all of them fail, the result is `false`. If the result is `false` after reservation, the handler releases the device as it is destroyed.

Note that the comment on `match()` seems to permit releasing explicitly on failure, while the comment on `acquireMediaDevice()` says not to release explicitly. RkISP1 leaves it to the destructor.

### RkISP1 decision

Common initialization includes checking the revision, opening nodes, and initializing paths.

> RkISP1 decision  
> RkISP1 · Device reservation  
> Call match  
> Failure  
> Success  
> Common initialization  
> Reservation succeeded  
> Failure  
> Success  
> Create per sensor  
> Initialization succeeded  
> No success  
> One or more  
> Return true  
> At least 1 creation succeeded  
> Return false  
> Failure condition  
> Common initialization includes checking the revision, opening nodes, and  
> initializing paths.  
> v1 · RkISP1 · Device reservation  
> v1 → v5 · Failure  
> v1 → v2 · Success  
> v2 · RkISP1 · Common initialization  
> v2 → v5 · Failure  
> v2 → v3 · Success  
> v3 · RkISP1 · Create per sensor  
> v3 → v5 · No success  
> v3 → v4 · One or more  
> v4 · RkISP1 · Return true  
> v5 · RkISP1 · Return false

## <a id="d10-duplicate-camera-id"></a>Camera registration and duplicate IDs

`registerCamera()` operates in the following order.

1. Adds a weak reference to the camera to the list of the handler.
2. If there are devices, collects the capture video node numbers and puts them in the `SystemDevices` property. Virtual handlers with no device skip this step.
3. Calls `addCamera()`.

`addCamera()` takes a lock on the manager thread and compares IDs. If there is a duplicate, it only logs an error and returns. For a new ID, it stores the camera in the list, releases the lock, and emits the `cameraAdded` signal.

The return type is `void`, so the handler cannot know about a rejection. Even when rejected, `createCamera()` returns 0 and `match()` can be `true`.

A rejected camera was created on the manager thread, so when its last reference disappears it is deleted immediately without deferred deletion, and its handler reference is dropped with it.

**One mystery remains.** If all cameras of a handler are rejected, no camera holds on to that handler. It then releases the device at the end of the iteration, and the next handler can reserve the same device again. This process could repeat endlessly. This is **static inference** and was not reproduced on a real device. The result may differ if a derived handler keeps another strong reference.

### Duplicate ID branch

Neither branch reports the result to the handler.

> Duplicate ID branch  
> Manager · Compare ID  
> Call registerCamera  
> New ID  
> Duplicate  
> Manager · Store and signal  
> New ID  
> Manager · Error log  
> Duplicate ID  
> Return  
> Return  
> handler · Proceed, result unknown  
> No return value  
> Neither branch reports the result to the handler.  
> v1 · Manager · Compare ID  
> v1 → v2 · New ID  
> v1 → v3 · Duplicate  
> v2 · Manager · Store and signal  
> v3 · Manager · Error log  
> v2 → v4 · Return  
> v3 → v4 · Return  
> v4 · handler · Proceed, result unknown

### Call and return for a duplicate ID

> Call and return for a duplicate ID  
> UML / Sequence  
> Handler  
> Manager  
> Call camera registration · ID matches a  
> registered camera  
> \[Same ID found in the list\]  
> Return without storing · Logs an error and  
> returns no value  
> This is a direct function call on the manager thread. The manager neither  
> stores the duplicate camera nor emits an addition signal. With no return  
> value, the handler cannot learn of the rejection from this call's return.  
> v1 · Handler · Call camera registration  
> v1 → v2 · Same ID found in the list  
> v2 · Manager · Return without storing

## Object lifetime and deferred deletion

Finding out who keeps the handler alive explains its lifetime.

| Owner | Target | Reference type |
| --- | --- | --- |
| Local variable in `pipelineFactoryMatch()` | handler | Strong reference, for one iteration |
| `CameraManager::Private` | `Camera` | Strong reference |
| Application | `Camera` | A retained shared pointer is a strong reference |
| `Camera::Private` | handler | Strong reference |
| handler | `Camera` | Weak reference |
| handler | Reserved `MediaDevice` | Strong reference |
| Enumerator | `MediaDevice` | Strong reference |

The handler records cameras weakly, so no ownership cycle forms between the two. When the last camera is deleted and the last reference to the handler disappears, the destructor releases the reservation.

The deleter of `Camera` deletes immediately if the current thread is the owning thread of the camera, and otherwise uses `deleteLater()`.

`cleanup()` disconnects `devicesAdded`, clears the camera list, processes pending deferred deletions, and then releases the enumerator. The event loop is not running at this point, so deferred deletions must be processed explicitly. Cameras with remaining external references are not deleted even by this procedure.

When a device is disconnected, `disconnect()` moves the weak reference list into a local vector and then iterates over it. According to the comment, this is to avoid accessing the member again, since the handler may be destroyed during iteration. Disconnection handling is covered in detail in the next chapter.

### Deletion path

If another camera still holds the same handler, the device is not returned.

> Deletion path  
> Deleter · Check thread  
> Last camera reference released  
> Same  
> Different  
> Deleter · Delete immediately  
> Owning thread  
> Deleter · Schedule deletion  
> Other thread  
> Delete  
> Process scheduled deletion  
> Camera · Release handler reference  
> Object deleted  
> If last  
> handler · Return device  
> Last handler reference  
> If another camera still holds the same handler, the device is not returned.  
> v1 · Deleter · Check thread  
> v1 → v2 · Same  
> v1 → v3 · Different  
> v2 · Deleter · Delete immediately  
> v3 · Deleter · Schedule deletion  
> v2 → v4 · Delete  
> v3 → v4 · Process scheduled deletion  
> v4 · Camera · Release handler reference  
> v4 → v5 · If last  
> v5 · handler · Return device

### From last reference to device return

> From last reference to device return  
> UML / Activity  
> Handler · Claim the device  
> Obtained during device matching  
> \[Manager stops after camera  
> registration\]  
> Manager · Drop the camera reference  
> Last reference because none remain outside  
> \[No strong reference remains\]  
> Camera deleter · Delete the camera  
> Immediate on its own thread, deferred otherwise  
> \[Last strong handler reference  
> disappears\]  
> Handler · Destroy the handler  
> Follows release of the camera's strong reference  
> \[Claimed devices are cleaned up\]  
> Handler · Return the claimed device  
> The destructor closes the device  
> This is a normal example with one camera and no external references. The  
> manager and application strongly hold the camera, the camera holds the  
> handler, and the handler holds the claimed device. The handler tracks the  
> camera weakly. A remaining application reference delays deletion and device  
> return even after the manager stops. The device object can remain until the  
> enumerator is released.  
> v1 · Handler · Claim the device  
> v1 → v2 · Manager stops after camera registration  
> v2 · Manager · Drop the camera reference  
> v2 → v3 · No strong reference remains  
> v3 · Camera deleter · Delete the camera  
> v3 → v4 · Last strong handler reference disappears  
> v4 · Handler · Destroy the handler  
> v4 → v5 · Claimed devices are cleaned up  
> v5 · Handler · Return the claimed device

## Test coverage

Let us separate "there is a test" from "that risk was verified".

| Test | What it checks | What it does not check | This run |
| --- | --- | --- | --- |
| `CameraIdTest` | Registering the same ID once and three times still yields one camera. | Device reservation, `SystemDevices`, re-reservation of a real device | Passed |
| Initialization in `MediaDeviceTest` | Enumeration and vimc search | Within the provided code, reservation, locking, release | Not run |
| `HotplugTest` | Arrival of disconnect and reconnect signals | Handler destruction, device release | Not run |

The fake handler in `CameraIdTest` uses no media device and returns `false` once the requested count is reached. So passing this test does not disprove the possibility of infinite repetition.

`HotplugTest` is skipped without the uvcvideo driver or root privileges.

If tests are added next, we recommend covering regex entity order, lock contention, and duplicate IDs in a handler that holds a device.

<a id="doc-11"></a>

For Developers

# CameraHalManager notification and open flows with failure causes

Review copy

English translation · human review pending. Review states below refer to the Korean source.

While designing a test that repeatedly connects and disconnects, you will encounter a sequence in which the external camera is removed before the callback is registered. According to the code, this sequence can lead not only to a missed notification but also to invalid memory access.

<details open>
<summary>Terms in this document: ID, API, PRESENT, EXTERNAL, and 6 more</summary>

- **ID**: A name or number assigned to distinguish one particular item from others.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- **EXTERNAL**: A facing value indicating that a camera is classified as attached outside the device rather than on its front or back.
- **EBUSY**: In this Android open path, EBUSY is the lower-layer error for a camera that is not in the Available state or for a failed PipelineHandler acquisition.
- **HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- **EUSERS**: EUSERS is what the Android open entry point returns in place of EBUSY, and it does not prove that another process is using the camera.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d11-reader-guide"></a>Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | `CameraHalManager` handles IDs and notifications, `Camera` handles usage rights and disconnection state, and `CameraDevice` handles the actual opening, so you can trace a failure by separating the layer in which it occurred. |
| Code to open first | Open `cameraRemoved` of `CameraHalManager` first, then check `setCallbacks` and `open`. |
| Example change | If removal must also be safe when there is no callback, review both the `callbacks_` null check before the `NOT_PRESENT` call and the `callbacks_` assignment that occurs before `mutex_` is acquired. |
| Scope of impact | Even if a null check is added, the risk of deleting `CameraDevice` without checking whether it is open remains, so object lifetime must be reviewed separately. |
| Regression tests | Add a test that connects and then removes an external camera before callback registration and then registers the callback, with the expected result being no invalid memory access and no `PRESENT` for that camera. |

[Start with the relevant section](#d11-dev-removal-branches)

## Starting classes and functions

**Key point:** The notification signals belong to the core API, while `PRESENT`, `NOT_PRESENT`, and integer IDs belong to libcamera's Android adapter.

| Class | Functions to read first | Role |
| --- | --- | --- |
| `CameraManager::Private` | `addCamera`, `removeCamera` | Changes the list, then emits the `cameraAdded` and `cameraRemoved` signals. |
| `CameraHalManager` | `cameraAdded`, `cameraRemoved`, `setCallbacks`, `open` | Assigns IDs and reports status to Android. |
| `CameraDevice` | `initialize`, `open`, `close` | Prepares static information and handles the real open. |
| `Camera` | `acquire`, `release`, `disconnect` | Manages usage rights and the disconnected state. |
| `PipelineHandler` | `acquire`, `release`, `disconnect` | Handles device locking and disconnection notices. |

**Representative flow:** Follow the order of callback registration, external camera connection, notification, opening, and removal. The sections below explain the branches in this order one by one.

The Android adapter description in this chapter is the result of static cross-checking. No Android build or hardware execution was performed.

## Camera addition and PRESENT

**Key point:** `cameraAdded`, when initialization and list registration succeed and `callbacks_` exists, sends `PRESENT`.

1. `addCamera` checks for a duplicate ID string and adds the camera to the list.
2. It releases the lock, then emits the `cameraAdded` signal.
3. `CameraHalManager` determines the classification, creates a `CameraDevice`, and calls `initialize`.
4. On success, it is added to `cameras_`.
5. If `callbacks_` exists, `PRESENT` is sent.

**Cautions**

- The notification at this point has no ID condition. So an internal camera added after callback registration also receives `PRESENT`.
- Without a callback, the camera stays in the list and only the notification is not sent.
- If initialization fails, there is neither list registration nor notification.

### From addition to PRESENT

The notification at addition time has no condition that the ID be 1000 or higher.

> From addition to PRESENT  
> CameraManager · Add to list, then signal  
> No duplicate ID  
> cameraAdded  
> CameraHalManager · Classify and initialize  
> Required config satisfied  
> Success  
> Failure  
> CameraHalManager · Register  
> in cameras\_  
> Init succeeds  
> CameraHalManager · Return  
> without notification  
> Init fails  
> Callback exists  
> No callback  
> CameraHalManager · Call  
> PRESENT  
> callbacks\_ exists  
> CameraHalManager · Keep  
> registration only  
> No callbacks\_  
> The notification at addition time has no condition that the ID be 1000 or  
> higher.  
> v1 · CameraManager · Add to list, then signal  
> v1 → v2 · cameraAdded  
> v2 · CameraHalManager · Classify and initialize  
> v2 → v3 · Success  
> v2 → v4 · Failure  
> v3 · CameraHalManager · Register in cameras\_  
> v4 · CameraHalManager · Return without notification  
> v3 → v5 · Callback exists  
> v3 → v6 · No callback  
> v5 · CameraHalManager · Call PRESENT  
> v6 · CameraHalManager · Keep registration only

## Re-notification at callback registration

**Key point:** `setCallbacks` re-sends `PRESENT` only for cameras already in the list whose ID is 1000 or higher.

**Reason:** According to the code comment, internal cameras are assumed to already exist when the Android framework loads the module. External cameras can be discovered before the callback, so they are notified explicitly.

**Example:** If you plug in an external camera first and register the callback later, the notification arrives within the registering call.

**Cautions**

- `callbacks_` assignment, relative to taking `mutex_`, happens **before**. Overlap with add, remove, or open on another thread makes the access unsynchronized.
- If it overlaps with add processing, `PRESENT` for the same camera may be sent twice. Do not assume "exactly once".
- Registering the callback again can repeat the external notifications.

The two items about races are static inference and were not reproduced. Whether the framework serializes the calls has not been checked.

### Re-notification at registration

Callbacks are stored before the lock is taken.

> Re-notification at registration  
> Framework · setCallbacks call  
> Prepare module for use  
> Entry  
> CameraHalManager · Store callbacks\_  
> Before lock  
> Lock acquired  
> CameraHalManager · Iterate list  
> Acquire mutex\_  
> External  
> Internal  
> CameraHalManager · Resend  
> PRESENT  
> ID 1000 or higher  
> CameraHalManager · Skip  
> resend  
> ID below 1000  
> Callbacks are stored before the lock is taken.  
> v1 · Framework · setCallbacks call  
> v1 → v2 · Entry  
> v2 · CameraHalManager · Store callbacks\_  
> v2 → v3 · Lock acquired  
> v3 · CameraHalManager · Iterate list  
> v3 → v4 · External  
> v3 → v5 · Internal  
> v4 · CameraHalManager · Resend PRESENT  
> v5 · CameraHalManager · Skip resend

## <a id="d11-dev-removal-branches"></a>Branches of removal notification

**Key point:** Removing an external camera in the list while there is no callback dereferences a null pointer. The notification is not simply dropped.

**Removal order**

1. `Camera::disconnect` changes a running state to `Configured`, marks the camera as disconnected, then emits the `disconnected` signal.
2. `removeCamera` deletes it from the manager's list and emits the `cameraRemoved` signal.
3. The adapter looks it up in its own list. If it is absent, it returns immediately.
4. If the ID is 1000 or higher, it calls `NOT_PRESENT` without a null check on the callback.
5. It deletes the `CameraDevice`.

**Cautions**

- If the ID is below 1000, it is deleted without calling the callback.
- Removal before callback registration cannot be considered safe. The actual symptom and whether it occurs on Android have not been checked.
- It deletes without checking whether the camera is open or running. There is a risk that the device structure passed to the framework, and its `priv` pointer, point to a deleted object.
- Removal can also intervene after `open` releases the lock and before the entry point uses the returned object.

On a disconnected `Camera`, a new `acquire` call gives `-ENODEV`. However, `release` is allowed even in the disconnected state. So do not generalize that "all calls fail after disconnection". Handling of pending requests is marked as remaining work.

### Adapter removal branch

It does not check whether the camera is open or running before deletion.

> Adapter removal branch  
> CameraHalManager · Search list  
> cameraRemoved received  
> Not registered  
> Return immediately  
> Not in list  
> Internal  
> Delete without notification  
> ID below 1000  
> Callback exists  
> NOT_PRESENT, then delete  
> External, callbacks set  
> No callback  
> Null dereference  
> External, no callbacks  
> It does not check whether the camera is open or running before deletion.  
> v1 · CameraHalManager · Search list  
> v1 → v2 · Not registered  
> v2 · CameraHalManager · Return immediately  
> v1 → v3 · Internal  
> v3 · CameraHalManager · Delete without notification  
> v1 → v4 · Callback exists  
> v4 · CameraHalManager · NOT_PRESENT, then delete  
> v1 → v5 · No callback  
> v5 · CameraHalManager · Null dereference

## Temporary acquisition and real open

**Key point:** `acquire` is also called when a camera is registered, but this is not an open.

| Item | Call site | Behavior after acquisition |
| --- | --- | --- |
| Temporary acquisition for initialization | Capability information initialization reached from `initialize` | Builds the stream configuration and static metadata, then calls `release`. |
| Real open | `CameraDevice::open` | Fills in the device structure and keeps usage rights until `close`. |

**Reason:** Building static information requires brief access to the device, and that information is queried before opening.

**Example:** If another process has the device locked at registration time, temporary acquisition fails. In this case the camera is not registered and there is no `PRESENT`.

**Cautions**

- Even if temporary acquisition succeeded, usage rights may not be obtainable at a later open.
- `close` calls `stop` and then `release`. The case where the object is deleted first falls under the removal risk above.

### Temporary acquisition and opening

The acquisition made during registration is released, and the camera is acquired again on open.

> Temporary acquisition and opening  
> CameraDevice · Temporary acquire  
> During registration  
> Success  
> Failure  
> Initialize capabilities ·  
> release after info creation  
> Acquisition succeeded  
> CameraHalManager · Abort  
> registration  
> Acquisition failed  
> Later open  
> CameraDevice · acquire in open  
> Open request after registration  
> Success  
> Failure  
> CameraDevice · Keep  
> acquisition  
> Acquisition succeeded  
> CameraDevice · Return error  
> Acquisition failed  
> The acquisition made during registration is released, and the camera is  
> acquired again on open.  
> v1 · CameraDevice · Temporary acquire  
> v1 → v2 · Success  
> v1 → v3 · Failure  
> v2 · Initialize capabilities · release after info creation  
> v3 · CameraHalManager · Abort registration  
> v2 → v4 · Later open  
> v4 · CameraDevice · acquire in open  
> v4 → v5 · Success  
> v4 → v6 · Failure  
> v5 · CameraDevice · Keep acquisition  
> v6 · CameraDevice · Return error

## Precedence of ID, configuration, and facing

**Key point:** ID classification and facing determination are separate steps.

**ID classification**

1. If the same ID string has been seen, the previous integer ID and classification are reused.
2. A new camera whose `Location` is External is an external candidate; anything else (including a missing property) is an internal candidate.
3. If a new external candidate has a configuration entry that specifies facing, it is changed to internal.
4. Internal cameras require a configuration file and an entry. External cameras can do without them.
5. Internal cameras are numbered from 0, external cameras from 1000.

**Facing and orientation**

| Condition | Result |
| --- | --- |
| `Location` is Front or Back | The property takes precedence. If it differs from the configuration, only a warning is logged. |
| `Location` is External | The configured facing is used; if none, EXTERNAL. |
| No `Location` | The configured value is used. |
| `Rotation` present | Uses `(360 - 값) % 360`. |
| No `Rotation` | The configured value is used; 0 if there is no configuration. |

**Cautions**

- The configuration accepts only front and back as location, and rotation must be at least 0 and less than 360. If any one is violated, the whole file is invalid.
- A configuration file that exists but cannot be opened is treated like a missing file.
- An external camera without a configuration entry also leaves an error log saying it is "not described in the configuration". Do not judge from this log alone that registration failed.
- The ID mapping exists only in process memory and remains after removal. It is not guaranteed to be the same after a port change or restart.
- If initialization of a new camera fails, the mapping and counts are not updated.

### Order of ID selection

A candidate number is stored as a new mapping only if initialization succeeds.

> Order of ID selection  
> CameraHalManager · Look up ID string  
> Camera added  
> Seen before  
> First seen  
> CameraHalManager · Reuse  
> previous ID  
> Existing entry  
> CameraHalManager · Check  
> location and config  
> New camera  
> From 1000  
> From 0  
> CameraHalManager · External  
> number candidate  
> External location, no config  
> CameraHalManager · Internal  
> number candidate  
> Otherwise, or config specified  
> A candidate number is stored as a new mapping only if initialization  
> succeeds.  
> v1 · CameraHalManager · Look up ID string  
> v1 → v2 · Seen before  
> v1 → v3 · First seen  
> v2 · CameraHalManager · Reuse previous ID  
> v3 · CameraHalManager · Check location and config  
> v3 → v4 · From 1000  
> v3 → v5 · From 0  
> v4 · CameraHalManager · External number candidate  
> v5 · CameraHalManager · Internal number candidate

## Locking and reentrancy risks

**Key point:** The adapter waits for work on another thread, or calls framework callbacks, while holding `mutex_`.

**Possible deadlock**

1. `open` takes `mutex_`.
2. `Camera::acquire` sends a blocking call to the `CameraManager` thread and waits for completion.
3. If that thread, in `cameraAdded` or `cameraRemoved`, is waiting for the same `mutex_`, they wait for each other.

Temporary acquisition during registration already runs on the `CameraManager` thread, so the blocking call becomes a direct call.

**Reentrancy risk**

The add, remove, and re-notification callbacks are called inside the lock. `mutex_` is not a recursive lock, so it is unsafe for a callback to call `open` or `getCameraInfo` synchronously on the same thread.

**Caution:** Both risks are static inference. They were not reproduced, and whether the framework actually reenters synchronously was not checked.

### Ordering that can deadlock

This is a possibility identified by static reasoning, not a reproduced result.

> Ordering that can deadlock  
> Calling thread · Acquire mutex\_  
> Enter open  
> Events overlap  
> Open continues  
> CameraManager thread · Wait  
> for mutex\_  
> Addition or removal overlaps open  
> Calling thread · Wait in  
> blocking acquire  
> Other thread  
> Lock not released  
> No response  
> Two threads · Mutual wait  
> Both conditions above hold at once  
> This is a possibility identified by static reasoning, not a reproduced  
> result.  
> v1 · Calling thread · Acquire mutex\_  
> v1 → v2 · Events overlap  
> v1 → v3 · Open continues  
> v2 · CameraManager thread · Wait for mutex\_  
> v3 · Calling thread · Wait in blocking acquire  
> v2 → v4 · Lock not released  
> v3 → v4 · No response  
> v4 · Two threads · Mutual wait

## How return values change across layers

**Key point:** Causes in lower layers are merged or discarded as they propagate upward.

| Layer | Condition | Return |
| --- | --- | --- |
| `CameraHalManager::open` | No callback or no such ID | `-ENODEV` |
| `Camera::acquire` | Disconnected | `-ENODEV` |
| `Camera::acquire` | Not in the Available state | `-EBUSY` |
| `PipelineHandler::acquire` | Device lock failure or `acquireDevice` failure | `false`, `-EBUSY` at the upper level |
| Android open entry point | `-EBUSY` | `-EUSERS` |
| Android open entry point | Other errors | Passed through as is |

**Scope of exclusivity**

- The handler's first acquisition locks all related media devices. Locking fails if a file descriptor is invalid or `lockf` fails.
- Within the same process, `useCount_` is shared, and the last `release` unlocks.
- Even if the log says "in use by another process", it may be an `acquireDevice` failure.

**Cautions**

- When opening fails, `*device` is not written, and there is no notification withdrawal or retry.
- `hal_init` discards the initialization return value and always returns 0. Configuration errors and startup failures must be checked in the logs.
- The open entry point does not check the `atoi` result, so a non-numeric name can be interpreted as 0.

### Camera open returning -EBUSY

A case where Manager returns -EBUSY to HAL. HAL passes it to its caller as -EUSERS, while other errors are passed through unchanged.

> Camera open returning -EBUSY  
> UML / Sequence  
> HAL  
> Manager  
> Request camera open · Passes camera ID and  
> module  
> \[Device open yields -EBUSY\]  
> Return -EBUSY · HAL maps it to -EUSERS for  
> its caller; other errors stay unchanged  
> A case where Manager returns -EBUSY to HAL. HAL passes it to its  
> caller as -EUSERS, while other errors are passed through unchanged.  
> v1 · HAL · Request camera open  
> v1 → v2 · Device open yields -EBUSY  
> v2 · Manager · Return -EBUSY

## Test scope and remaining checks

**Key point:** All tests in this WSL environment were skipped. They did not pass.

| Test | Scope it is meant to check | Result this time |
| --- | --- | --- |
| `hotplug-cameras` | Checks that, after UVC is unbound and bound, the `CameraManager` removal and addition signals are each received within 1000ms. | SKIP(77) because `uvcvideo` was not loaded. |
| `statemachine` | Checks camera state transitions and calls in invalid states. | SKIP(77) because there was no device. |

Neither test verifies the adapter's `PRESENT` notification, ID classification, missing callbacks, concurrency, or removal of an open device.

**Integration tests to add first**

1. External camera addition and removal before callback registration
2. Classification by configuration and ID on reconnection
3. Return values on open failure
4. Race between open and removal
5. Removal of an open device

**Next action:** `cameraRemoved`: in the `NOT_PRESENT` call, first check the internal code for a `callbacks_` null check.

<a id="doc-12"></a>

For Developers

# Candidate Generation, Validation Order, and Stream Assignment Failures

Review copy

English translation · human review pending. Review states below refer to the Korean source.

If you directly pass two processed streams and one Raw stream to `rkisp1`, the result may retain only one processed stream. This is because entries exceeding the number of paths are truncated first, and Raw is handled afterward.

<details open>
<summary>Terms in this document: Raw, pipeline handler, dewarper, crossbar, and 6 more</summary>

- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **YUV**: A way of representing image color as one brightness component and two color difference components.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **media bus code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d12-reader-guide"></a>Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Separating candidate generation, adjustment by `validate()`, and revalidation by `configure()` helps narrow down the stage at which the request was changed or rejected. |
| Code to open first | Open `validate()` of `rkisp1` first, then follow the order of truncating entries that exceed the number of paths, handling Raw, and assigning paths. |
| Example change | If the priority of retained entries needs to change, review the order of truncation and Raw handling, and also check the number of paths with and without `rkisp1_selfpath`. |
| Scope of impact | Changing the cleanup order can change which entries remain in a configuration you created or modified yourself, and how the main and self paths are assigned. Role requests that exceed the number of paths, and mixed-role requests that include Raw, are rejected with `nullptr`, so do not use candidate acceptance by `cam` as the means of verifying this change. |
| Regression tests | If the current behavior is to be kept, test on a device with two paths whether `[YUV, Raw, YUV]` leaves one `YUV` and `[Raw, YUV]` leaves one Raw. |

[Start with the relevant section](#d12-dev-rkisp1-paths)

## The order in which candidates are generated and selected

What `generateConfiguration()` returns is not a finalized configuration but a candidate that serves as a starting point. Generating a candidate from roles, editing the configuration directly, and validating with `validate()` then applying with `configure()` are separate steps.

The public function of `Camera` first checks the camera state, and if the role count exceeds `streams().size()`, it returns `nullptr`. It then calls the pipeline handler. So this check runs before the limit check inside the handler. Given an empty role list, `rkisp1` and `imx8-isi` return an empty configuration, which is not a failure.

`rkisp1` and `imx8-isi` call `validate()` internally after generating a candidate and discard the returned status. So the object you get back may already reflect adjustments, and an `Invalid` object may be returned.

`cam` tries candidates in the following order.

1. If there is at least one stream option, it tries only the single role list built from those options. An entry with no role or a wrong role becomes `Viewfinder`.
2. If there are no stream options at all, it first tries one `Viewfinder`, and if that fails, one `Raw`. It does not request both roles together.
3. It accepts a configuration if one exists and its entry count equals the role count. Formats and sizes are not compared at this step.
4. It applies the orientation and stream options, then calls `validate()`.
5. It stops on `Invalid`. On `Adjusted`, it stops only if `--strict-formats` is set.

Specifying only a size still counts as having a stream option, so `Raw` is not retried. If you need Raw, specify `raw` directly in the role.

Adjustments already applied by the handler's internal `validate()` may not reappear as `Adjusted` in step 5. So passing `--strict-formats` does not mean the request was accepted as is. Compare each entry's `pixelFormat` and `size` with the original request. For example, on `imx8-isi`, a candidate whose Raw changed to `YUYV`, or one with Raw in a processed role, can be accepted if the entry count matches.

When built with support for the screen output option `--display`, `cam` allows only one `Viewfinder` stream when this option is used.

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

## Judging directly added configurations and revalidation in configure

`addConfiguration()` appends an entry to the list without any check. A combination for which a role request yields no candidate can still be built directly, and the judgment happens in `validate()`.

When you add a Raw entry directly to a preview candidate, the results differ as follows.

| Condition | The added Raw entry |
| --- | --- |
| `rkisp1`, first entry is processed video | Removed |
| `imx8-isi`, camera has 1 stream | Truncated because it exceeds the limit |
| `imx8-isi`, 2 or more streams and first entry is processed video | Changed to `YUYV` |
| `imx8-isi`, 2 or more streams and first entry is Raw | Matched to the first entry's Raw format and size |

On `imx8-isi`, the preview candidate of a Bayer-only sensor can be Raw, so check the first entry's `pixelFormat` before adding. With two entries, the width limit drops to 2048, and if there is no suitable sensor size, the result is `Invalid`.

When building a configuration directly, we recommend the following order.

1. Save the entry count, formats, sizes, and buffer counts of the original request separately. `validate()` modifies the object in place.
2. Call `validate()` and stop on `Invalid`.
3. Compare the result with the saved request to decide whether to accept it.
4. Run `validate()` again on the accepted object and confirm it is `Valid`.
5. Call `configure()` on the acquired camera and check the return value.

`configure()` checks the state, clears the `Stream` association of every entry, and then calls `validate()` again. Only `Valid` passes here, and `Adjusted` also yields `-EINVAL`. libcamera's handler writing guide explains that `validate()` must not trust its input. The revalidation in `configure()` can be interpreted in the same spirit, but the guide does not directly state the reason for revalidating.

| Failure point | Result | What to check |
| --- | --- | --- |
| Camera disconnected | `-ENODEV` | Device state |
| Not yet acquired or a disallowed state | `-EACCES` | Whether `acquire()` was called |
| Revalidation result is not `Valid` | `-EINVAL` | Compare whether the object changed |
| Handler's `configure` fails | The handler's error value | Handler log and device state |
| Handler does not associate a `Stream` | Logs `Fatal` | Handler implementation error |

The active stream list and the `Configured` state are updated after the handler succeeds. However, what settings remain in the hardware when the handler fails partway was not checked. Both handlers judge an empty configuration `Invalid`.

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

## <a id="d12-dev-rkisp1-paths"></a>Assigning the main and self paths in rkisp1

In `rkisp1`, entry order does not directly become the path. When generating candidates from roles, the first entry is built against the main path and the second against the self path, but `validate()` decides the final assignment again.

There are 2 usable paths if the `rkisp1_selfpath` entity exists, and 1 (the main path) otherwise. A comment in `configure()` states that the i.MX8MP has only one path. However, the code that calculates the limit checks for the presence of this entity, not the SoC revision.

`createCamera()` registers two stream pointers, main and self, on the camera even without a self path. So a `streams()` size of 2 does not mean you can receive two streams together.

Where a role request is rejected, and what is logged, depends on the role count and path count. The table below is for requests that passed the camera state check.

| Request | Where it is rejected first | `rkisp1` log |
| --- | --- | --- |
| One path and two roles | The path count check in `rkisp1`'s `generateConfiguration()` | `Too many stream roles requested` |
| Two paths, one Raw and one other role | The Raw role check in the same function | `Can't capture both raw and processed streams` |
| Three or more roles | The stream count check in `Camera::generateConfiguration()` | None, because the handler is not called |

All three cases return `nullptr`. For example, a `[Viewfinder, Raw]` request leaves the Raw mixing log on a device with two paths, but on a device with one path it is caught by the path count check first. Neither returns an adjusted candidate, so the Raw cleanup rule below applies to configurations you build or modify directly.

`validate()` first cleans up the list.

1. An empty configuration or a wrong sensor configuration is `Invalid`. Only sensor bit depths of 8, 10, and 12 are accepted.
2. Entries beyond the path count are truncated from the end and marked `Adjusted`. With one path, only the first entry remains.
3. If the first remaining entry is Raw, only that one is kept; otherwise all Raw entries are deleted.

Note that truncation comes before Raw cleanup. With two paths, if you pass `[YUV, Raw, YUV]`, the third is truncated first and Raw is deleted, leaving only one `YUV`. If you pass `[Raw, YUV]`, only Raw remains.

It then decides the evaluation order. If there are two entries and the first fits both paths, evaluation starts with the second entry, because the first can also be handled on the remaining path. If both entries fit either path, the second gets the main path and the first gets the self path.

Each entry is tried in the order main without adjustment, self without adjustment, main with adjustment, self with adjustment; without a self path, only the main path is tried. If every remaining path rejects it, the result is `Invalid`. No code backtracks on an earlier assignment to search again.

An entry with a buffer count below 4 does not pass the no-adjustment attempt; in the adjustment attempt it is raised to 4 and becomes `Adjusted`. Processed video using the dewarper is judged slightly differently: the no-adjustment attempt allows path adjustment and rejects when the dewarper output is adjusted.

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

## imx8-isi pipe distribution and unsupportable combinations

Before checking combinations, `imx8-isi` first fixes the per-camera limit at device matching time.

The integer quotient of the pipe count divided by the camera count is each camera's share, and `ISICameraData` takes the smaller of this value and `kNumStreams` (3) and creates that many `streams_`. It gives each camera a non-overlapping starting position for crossbar outputs and registers the routing. If there are more cameras than pipes, matching fails.

When generating candidates from roles, if a processed video configuration cannot be made, for example because the sensor provides no YUV family code, a Raw configuration is inserted even for the `StillCapture`, `Viewfinder`, and `VideoRecording` roles. Check the `pixelFormat` of the candidate you receive.

`validate()` truncates entries beyond the limit and marks `Adjusted`, then selects the validation method from the format of the first remaining entry. So changing the entry order changes the result.

| Item | First entry is Raw (`validateRaw`) | First entry is processed video (`validateYuv`) |
| --- | --- | --- |
| First entry check | Adjusted to a supported Raw format; `Invalid` if there is no corresponding code | `Invalid` if the sensor has no suitable YUV or RGB code |
| Format of other entries | All take the first entry's Raw format | Raw and unsupported formats become `YUYV`; supported processed formats are kept |
| Size | The first entry's size is fitted to the limit, then all are set to the same size | Each entry is fitted to the limit separately |

If any value changes, the result is `Adjusted`. Streams are associated in entry order.

With two or more entries, the input width limit becomes 2048. Size limits apply to width and height separately, so requesting a large size may reduce only the width and leave the height unchanged. Check the aspect ratio too.

The sensor size is chosen among the media bus codes that match the first entry's format. The first size found in the list that is at least the width and height of the largest request and within the width limit is selected. If two streams are requested and all sensor output widths exceed 2048, there is no suitable size and the result is `Invalid`.

Applying the 2048 limit to "two or more entries" is based on the i.MX8MP, which has 2 channels, and remains in the code as a to-do comment. Do not generalize the same conclusion to SoCs with more channels.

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

## Request queue and buffer count

The number of requests handled after stream configuration is a value separate from the number of streams.

The application can queue as many `Request` objects as it wants. The pipeline handler holds requests in a waiting queue and sends them to the device in queued order as they become ready. Once the requests in the device reach `maxQueuedRequestsDevice_`, the rest wait. If the request at the front is not ready, later requests do not overtake it. A request that fails preparation or delivery to the device is cancelled.

`rkisp1` sets this limit to 4. The minimum buffer count is also 4, but the two constants have different roles.

| Value | `rkisp1` | `imx8-isi` |
| --- | --- | --- |
| Limit on requests sent to the device at once | 4 | Not set separately in the constructor; the default was not checked |
| Per-stream `bufferCount` | Candidates are made with 4; smaller values are raised to 4 | Candidates are made with 4. Processed video validation has no minimum check |

`imx8-isi` uses each stream's `bufferCount` as is when exporting and importing buffers. `start()` starts the active streams in turn; if one fails partway, this function returns an error without rolling back the streams started earlier. Whether the caller cleans up was not checked, so an error injection test is needed.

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

## How does Raspberry Pi validation judge a Raw mix?

One directly added Raw and one processed video both pass the count checks of VC4 and PiSP. Within the code examined, no entry is deleted, which differs from `rkisp1`, which deletes Raw. However, the Raw size and format may be changed to fit the sensor format and platform constraints, in which case the result is `Adjusted`. If the device's format test then fails, it is `Invalid`.

The judgment goes through the common `validate()` and the platform-specific `platformValidate()` that it calls.

1. If the configuration is empty or the sensor configuration is wrong, the result is `Invalid`.
2. Entries are split into a Raw list and an output list, and each list is sorted from the largest size.
3. A sensor format is chosen. If there is no explicit sensor configuration and there is a Raw entry, the Raw bit depth and size become the basis. If the bit depth or size of an explicit sensor configuration differs from the selected result, the result is `Invalid`.
4. The VC4 or PiSP count check and Raw adjustment are performed.
5. The Raw and processed video formats are tried on the device, and changed values are applied to the configuration.

Because of step 3, adding a Raw entry can change the basis for choosing the sensor format. The detailed rules for sensor configuration are covered in the next chapter.

The path that generates candidates from roles also differs from `rkisp1` and `imx8-isi`. Raspberry Pi's `generateConfiguration()` does not call `validate()` before returning a candidate. So even if two `[Viewfinder, Raw]` candidate entries come back, they have not passed the platform checks. The application must call `validate()`.

The initial buffer count also differs by role: `Raw` is 2, `StillCapture` is 1, and `VideoRecording` and `Viewfinder` are 4.

The VC4 code comment says one Raw "or" two processed videos, but the count check condition itself does not reject a mix of 1 Raw and processed video. The later part of processed video adjustment was not checked for either platform.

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

## Does cam create requests and reuse them?

`cam` creates `nbuffers` requests, the minimum of the allocated buffer counts across streams, and reuses completed requests. Each request holds the buffer of the same index from each stream. The surplus buffers of a stream with more buffers are not placed in these requests.

The startup order is as follows.

1. Allocate buffers for each stream and determine `nbuffers`.
2. Create requests and add buffers to them. If there is a sink, map the buffers.
3. Start the sink, then start the camera.
4. Queue the requests. On failure here, stop the camera and the sink.

After completion, it judges in the following order.

| Order | Condition | Behavior |
| --- | --- | --- |
| 1 | The request was cancelled | Neither processes nor requeues it |
| 2 | The capture limit was already reached | Returns immediately |
| 3 | There is a sink | Passes the request to it and records whether the sink holds it |
| 4 | Incrementing the completion count reaches the limit | Sends `captureDone` and returns |
| 5 | The sink holds the request | Returns, and attempts requeuing in `sinkRelease()` |
| 6 | Otherwise | Attempts requeuing after `reuse(Request::ReuseBuffers)` |

Requests held by the sink are also counted as completed. So `captureDone` is sent even if the sink holds the last request.

`queueCount_` and `captureCount_` are different values. Once the number of queuings reaches the limit, `queueRequest()` queues nothing and returns 0, also when called from `sinkRelease()`. So if the limit is smaller than `nbuffers`, some requests are not queued, but this is not an error. A limit of 0 captures until the user stops it.

The return value on requeuing is not checked. `queueCount_` is also incremented before knowing whether delivery to the device succeeded. When investigating a shrinking number of requests, check these two points.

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

## When buffer delivery fails partway on imx8-isi

`imx8-isi` queues the buffers of one request to the per-stream pipes in turn and returns immediately on the first failure. This function has no code to take back the buffers queued earlier.

According to the common handler's description, a request that fails delivery to the device is cancelled. However, when buffers already in the device are returned could not be confirmed. An error injection test that fails delivery for the second of two streams is needed.

Normal completion arrives per buffer. `bufferReady()` finds the request the buffer belongs to and signals request completion once the last buffer is done. So the arrival of one stream's buffer alone does not finish the request.

The pipe is found from the following values.

| Value | Meaning |
| --- | --- |
| `xbarSourceOffset_` | The starting position: the number of previously registered cameras multiplied by the streams per camera |
| `pipeIndex()` | The stream's index plus the starting position |

Crossbar routing applies the paths of all cameras together at device acquisition when the use count is 0. If this application fails, acquisition fails. So a product using two cameras must check simultaneous capture in addition to the results of testing one at a time.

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

## Test coverage so far and the next action

The platform behavior in this chapter was established by reading code, not verified by execution. The three related tests run with Meson on WSL were all SKIP (exit value 77), and no hardware test was done.

| Test | Checks written | Not covered |
| --- | --- | --- |
| `configuration_default` | One `VideoRecording` and an empty role list | Multiple streams and Raw mixing |
| `configuration_set` | Rejection before acquisition, doubled size setting, `0x0` rejection | Per-platform limits |
| `camera_reconfigure` | 10 single-stream reconfigurations and file descriptor count | Path assignment and pipe distribution |

These three tests target `vimc`. So even if they passed, they would not guarantee the behavior of `rkisp1` or `imx8-isi`. Also consider that `camera_reconfigure` does not check the return value of `startAndStop()`.

The `camera-sensor` test likewise checks the `vimc` sensor's codes, sizes, resolution, and `getFormat()` selection, and does not cover the pipeline's stream judgment.

The capture tests in `lc-compliance` were only checked in code and not executed.

1. They test four single roles and four two-role combinations. `[Viewfinder, Raw]` and three-role combinations are not in the list.
2. With request counts of 1, 2, 3, 5, 8, and 89, they test capture, repeated start and stop, and stop with requests outstanding.
3. If no candidate is received, the result is SKIP. SKIP does not mean support was confirmed.
4. The candidate's entry count must equal the role count. The buffer counts are set to the largest value among the streams. So this buffer policy differs from `cam`.

The next action is to request `[Viewfinder, Raw]` on one target board and record whether there is a candidate, the entry count, formats, and sizes. Then build the same combination directly and compare the `validate()` and `configure()` results. For a product with two cameras, also check simultaneous completion of two sessions.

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

<a id="doc-13"></a>

For Developers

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

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d13-reader-guide"></a>Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Examining the pipeline handler's format selection separately from the sensor implementation's format application lets you isolate problems in the selection rules from problems in configuring the device. |
| Code to open first | Open `CameraSensorRaw::applyConfiguration` first, then check `CameraSensorLegacy::applyConfiguration`, which operates in the same order. |
| Example change | If a returned code or size that differs from the request must be treated as a failure, compare the results after `setFormat` in the two application functions, and also decide whether to allow changes in Bayer order caused by flip. |
| Scope of impact | By the time the new error is returned, the flip and sensor format may already have changed, and the RkISP1 link changes or Raspberry Pi buffer release have also been executed earlier. |
| Regression tests | Create a test case in which the driver returns a different size, verify that the new error is returned, and check the remaining device state. Also test that the case returning the same size as requested continues to succeed. |

[Start with the relevant section](#d13-developer-sensor-apply-configuration)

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

## <a id="d13-developer-sensor-apply-configuration"></a>How is SensorConfiguration applied?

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

<a id="doc-14"></a>

For Developers

# Tracing Route Lookup, Link Activation, and Format Propagation Calls

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Suppose you are assigned a problem in which all links are enabled but camera configuration fails at the format stage. In this case, you need to check not only the segment where the error occurred but also the settings already changed before it.

<details open>
<summary>Terms in this document: ISI, media graph, CSC, subdev, and 2 more</summary>

- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **media graph**: A graph showing how the devices, pads and links that make up a camera are connected.
- **CSC**: Color space conversion. Here it relates to the flag that requests a color space setting on a source pad.
- **subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- **vimc**: A virtual media driver used for testing without a physical camera.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the [Glossary](#doc-2).

</details>

## <a id="d14-reader-guide"></a>Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | `imx8-isi` separates `initLinks`, which enables links, from `MediaPipeline::configure`, which propagates formats, so you can trace the failed stage separately. |
| Code to open first | Open `PipelineHandlerISI::configure` first and follow the call order of `initLinks`, `sensor->setFormat`, and `MediaPipeline::configure`. |
| Example change | If you receive a requirement to treat a color space difference as a failure as well, review both the condition in `MediaPipeline::configure`, which compares only the code and size, and the flow in which the color space of the last link is reused in the ISI sink pad request. |
| Scope of impact | Changing the comparison condition in the common propagation may also affect `rkisp1`, and because `simple` performs its comparison separately in `setupFormats`, you need to check separately whether it requires the same policy. |
| Regression tests | The proposed check uses an input for the second and last link with the same code and size but a different color space, and verifies that `-EINVAL` is returned, that there is no recovery handling for the enabled links and adjusted formats, and that the previous list in `enabledStreams_` is retained. Also verify that the operation continues to succeed when the color spaces match. |

[Start with the relevant section](#d14-dev-format-propagation-and-color-space)

## How active routes affect candidates and call order

As an illustrative configuration, place a sensor, a formatter and `crossbar` in sequence, and assume the formatter has two source pads. Path selection, route application and format negotiation run at different times. In `imx8-isi`, `match` calls `MediaPipeline::init` for each sensor to record a path. On camera acquisition, `acquireDevice` applies the `crossbar` route, and after that `configure` enables links and then propagates formats.

`imx8-isi` uses `MediaPipeline::init`, which does not look at a link's `ENABLED` flag and does not change link state. So a disabled link is not removed from the candidates, and being a candidate does not mean a link is enabled.

Discovery is breadth-first, so it finds the path with the fewest devices. The starting sensor has no incoming sink pad, so all its source pads are examined. From the next device on, `routedSourcePads` checks the active routes of the incoming sink pad.

| Route situation | Discovery candidates |
| --- | --- |
| Only the A side active | Link A only |
| Both sides inactive | Both A and B |
| Device open or route query fails | Both A and B |
| Streams not supported | Both A and B |
| Route has an invalid source pad number | Collected results discarded; both A and B |

If a route exists but points to the wrong side, only that side is explored. If the target is then not reached, `-ENOLINK` is returned and the discarded candidates are not examined again. `match` skips that sensor. Comparison uses only the sink pad number and the `ACTIVE` flag, not stream numbers. When two paths have the same number of devices, the parent recorded first remains. The order of candidates narrowed by routes follows the order of the routing table.

Discovery ends on reaching `crossbar`, so the routes of `crossbar` itself are not used for candidate selection. After discovery succeeds, `match` adds active route entries for `crossbar` to `routing_`.

In `match` this table is only collected. It is applied to the device in `acquireDevice`, which calls `crossbar_->setRouting` when this handler currently has no acquired cameras (when `useCount()` is 0). If application fails, `acquireDevice` returns `false` and acquisition fails, so it cannot proceed to `configure`. If a camera is already acquired, the routes are not applied again and `true` is returned.

If routes at the discovery stage are absent or wrong, the candidates differ. If discovery fails, the camera for that sensor is not registered, so no acquisition or `configure` follows for that camera.

Two more points need care. First, inferring from the source, if the same device enters the queue twice through different sink pads, a parent combination that is not connected by an actual route may be recorded. This was not reproduced. Second, in `simple`, `routedSourcePads` on meeting an invalid source pad only logs a warning and adds a null pointer to the list. Its behavior differs from the common implementation, and the later effect could not be confirmed because the body of the discovery was not provided.

### imx8-isi discovery, acquisition and configuration order

Call order through the first acquisition in the illustrative configuration, not a measured execution record.

> imx8-isi discovery, acquisition and configuration order  
> UML / Activity  
> PipelineHandlerISI · Discover and record  
> path in match  
> Sensor processed  
> \[Camera acquisition request\]  
> PipelineHandlerISI · Apply crossbar route  
> in acquireDevice  
> No acquired cameras  
> \[Acquisition succeeds\]  
> MediaPipeline · Enable links with initLinks  
> configure called after successful acquisition  
> \[Success\]  
> CameraSensor · Set sensor format  
> Link enabling succeeds  
> \[Success\]  
> MediaPipeline · Propagate format from first  
> link  
> Sensor setup succeeds  
> Call order through the first acquisition in the illustrative configuration,  
> not a measured execution record.  
> v1 · PipelineHandlerISI · Discover and record path in match  
> v1 → v2 · Camera acquisition request  
> v2 · PipelineHandlerISI · Apply crossbar route in acquireDevice  
> v2 → v3 · Acquisition succeeds  
> v3 · MediaPipeline · Enable links with initLinks  
> v3 → v4 · Success  
> v4 · CameraSensor · Set sensor format  
> v4 → v5 · Success  
> v5 · MediaPipeline · Propagate format from first link

## Callers that enable links and the state after the first failure

The path in the illustrative configuration has a first link from the sensor to the formatter and a second link from the formatter to `crossbar`. When `PipelineHandlerISI::configure` calls `initLinks`, links are processed in order starting from the sensor side.

Links already recorded as enabled are skipped. For a disabled link, `setEnabled` is called, and the cached flag is updated only if the kernel request in `MediaDevice::setupLink` succeeds. If the request fails, `-errno` is returned and that link's flag is unchanged. If the second link fails, the first stays enabled, later links are not attempted, and sensor format setup is not entered. This function does not disable competing links.

Other handlers use a different order.

- **`rkisp1`:** `configure` calls the handler's `initLinks`. This function disables all modifiable links with `disableLinks`, enables the sensor path, then activates only the path (main path or self path) corresponding to the streams in the configuration. The self path is considered only when the device has one. A later failure does not restore the previous link configuration. A failure partway through disabling leaves only some links disabled. For an unknown stream, `-EINVAL` is returned after links have been changed.
- **`simple`:** calls, during initialization and in `configure`, the function `setupLinks`. For each device, it disables enabled links other than the incoming one and enables the incoming link. `IMMUTABLE` links are not disabled, and on devices that support routing only the sink and source pads of the path are cleaned up. Because links of the next segment can be temporarily disabled, we infer that a failure in between can leave the path broken.

The statement in the path discovery section that 'discovery does not change link state' applies to `MediaPipeline::init`. `simple` calls `setupLinks` during initialization, so do not apply that statement to the whole of `simple` initialization.

When checking actual link state after a failure, do not rely on cached flags alone; query the device again. The order below is a proposed inspection procedure and was not run on a real device.

1. Identify the failed link in the error log.
2. Query the current state with a tool that reads the kernel's media graph afresh, such as `media-ctl -p`.
3. Check `ENABLED` in path order starting from the sensor-side link, and also check other links that should be disabled.

### When the second link fails

A failure case in the illustrative configuration. No automatic recovery step is visible.

> When the second link fails  
> UML / Activity  
> MediaPipeline · First link enabled  
> successfully  
> First link was disabled  
> \[Next link\]  
> MediaPipeline · Second link enabling fails  
> Kernel request returns error  
> \[Stop immediately\]  
> PipelineHandlerISI · Return error, first  
> link left enabled  
> initLinks fails  
> A failure case in the illustrative configuration. No automatic recovery  
> step is visible.  
> v1 · MediaPipeline · First link enabled successfully  
> v1 → v2 · Next link  
> v2 · MediaPipeline · Second link enabling fails  
> v2 → v3 · Stop immediately  
> v3 · PipelineHandlerISI · Return error, first link left enabled

## <a id="d14-dev-format-propagation-and-color-space"></a>Propagating and comparing formats from the first link

In the illustrative configuration, even if the sensor can produce the requested size, the formatter can adjust it to another size. A format-setting function succeeding and the requested format being applied are different things.

`imx8-isi` first calls `sensor->setFormat` and then runs `MediaPipeline::configure`. At the first link, the sensor setup result is requested as is on the sink pad. At later links, the source pad format is read with `getFormat` and requested on the opposite sink pad with `setFormat`. Calls that pass only a pad number are delegated to stream 0, and the default is `ActiveFormat`.

The returned value is compared with the request as follows.

- If the code or size differs, `-EINVAL` is returned. At that point the adjusted format is already applied to that sink pad, and settings of earlier segments also remain.
- If only the color space differs, it proceeds without error. If there is a next link, the color space value is overwritten when the next source pad is read. The color space returned at the last link is not overwritten and remains in `format`, and `imx8-isi` reuses this value as the request for the first ISI sink pad setup.

`setFormat` puts `colorSpace` into the kernel request only when it has a value, and sets the CSC flag only for source pads. Sink pad requests therefore do not carry this flag. If the value read is `V4L2_COLORSPACE_DEFAULT`, `colorSpace` is left empty. The design reason for excluding color space from the comparison cannot be confirmed from the provided material.

`simple` has `setupFormats`, which also compares only code and size. However, it uses the `whence` passed as an argument, and skips subdev format setup and comparison when the sink is a video node with `MEDIA_ENT_F_IO_V4L`. `configure` calls this function, after `setupLinks`, with `ActiveFormat`.

After common propagation, `imx8-isi` sets the same `format` variable in turn on all ISI sink pads belonging to the camera. Adjustment results are not compared in this segment, so a value changed by an earlier pipe becomes the request for the next pipe. No value comparison is visible in the subsequent ISI source pad and capture setup either.

### Two outcomes of format comparison

The first link uses the sensor setup result as the request. If there is no next link, the returned color space remains in format and is used in imx8-isi's ISI sink pad setup request.

> Two outcomes of format comparison  
> MediaPipeline · Set format on sink pad  
> setFormat call succeeds  
> Match  
> Mismatch  
> MediaPipeline · Allow color  
> space difference and continue  
> Code and size both match  
> MediaPipeline · Leave  
> adjusted format, return  
> EINVAL  
> Code or size differs  
> The first link uses the sensor setup result as the request. If there is no  
> next link, the returned color space remains in format and is used in  
> imx8-isi's ISI sink pad setup request.  
> v1 · MediaPipeline · Set format on sink pad  
> v1 → v2 · Match  
> v1 → v3 · Mismatch  
> v2 · MediaPipeline · Allow color space difference and continue  
> v3 · MediaPipeline · Leave adjusted format, return EINVAL

## State after failure, traced in two callers

If the second link in the illustrative configuration fails because the size was adjusted, the enabled links, the sensor configuration, formats of earlier segments and the adjusted sink format can remain. No handling that reverts them is visible in the provided code. Check the remaining software state separately for each caller.

**The `imx8-isi` caller** clears `enabledStreams_` after all ISI sink setup has finished.

| Failure point | `enabledStreams_` |
| --- | --- |
| From link enabling through ISI sink setup | Previous list remains |
| During the per-stream setup loop | Empty, or only successful streams remain |

**The `simple` caller** calls `setupLinks` then `setupFormats` and returns on a negative result. If `setupFormats` fails, links have already been set up, and the later updates of `ScalerCropMaximum` and `scalerCrop_` are not reached.

`setupFormats` configures the sensor first, so a failure during `ActiveFormat` propagation can leave the sensor configuration and formats of earlier segments. If the code and size comparison failed, the adjusted sink format also remains. No recovery handling is visible in the provided code.

`rkisp1`, which uses the same common propagation, also needs care. After link setup it updates `isRaw_` and `usesDewarper_` and configures the sensor, so these values are not reverted even if `pipe_.configure` fails.

The upper-level `Camera::configure` ends immediately when the handler returns failure. `activeStreams_`, each stream's `configuration_` and the camera state are not updated. In contrast, the stream pointers in the configuration passed by the caller were cleared early in the call and then went through validation, so do not assume they hold their original values. The behavior of calling `start` after a failure, and whether the kernel retains the formats, were not confirmed.

### Order in which failure reaches upper callers

Not updating state is different from restoring the hardware.

> Order in which failure reaches upper callers  
> UML / Activity  
> MediaPipeline · Return format mismatch error  
> Code or size differs  
> \[Propagate error\]  
> PipelineHandlerISI · Return with previous  
> stream list kept  
> Common propagation fails  
> \[Propagate error\]  
> Camera · Return without updating camera  
> state  
> Handler returns error  
> Not updating state is different from restoring the hardware.  
> v1 · MediaPipeline · Return format mismatch error  
> v1 → v2 · Propagate error  
> v2 · PipelineHandlerISI · Return with previous stream list kept  
> v2 → v3 · Propagate error  
> v3 · Camera · Return without updating camera state

## What the tests cover

Distinguish the checks written in test code from the checks actually executed. The inactive routes and color space differences of the illustrative configuration are not targets of the tests below.

| Test | What the code is meant to check | Provided execution result |
| --- | --- | --- |
| `color-space` | Conversion between `ColorSpace` and strings | `OK` |
| `media_device_link_test` | Enabling and disabling vimc links, disabling all, refusal to disable an `IMMUTABLE` link | SKIP 77 |
| `test_formats` | Pad errors of the vimc Scaler and adjustment of unrealistic sizes | SKIP 77 |

SKIP 77 is not a pass. The execution record does not give the reason for skipping. The provided tests do not call the `MediaPipeline` methods `init`, `initLinks` and `configure`. So changes in candidates due to routes, the state after a link enable failure, and the result of handling formats that differ only in color space were confirmed by reading code. They are not results verified on real camera hardware.
