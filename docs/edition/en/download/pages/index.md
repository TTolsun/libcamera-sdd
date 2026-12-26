# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

This document is an unofficial, AI-generated SDD based on public libcamera. The descriptions are pinned to libcamera v0.8.0, commit `9b18b442`. You can read it if you know how to run commands in a terminal.

<details open>
<summary>Terms in this document: libcamera, AI, SDD, Sensor, and 19 more</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- **SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **media link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **CPU**: A CPU is the central processing unit that executes program instructions in a computer. In this context, IPA is needed only on platforms where the host CPU controls the ISP, which is the image processing unit.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **CameraManager**: The entry point through which a program first talks to libcamera. It finds devices, manages the camera list and works on a dedicated thread.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **Exit code**: The number a program returns when it ends. Usually, 0 means it ended without an error.
- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **color space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the Glossary.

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

- How should you interpret a device missing from the support table, or an empty camera list?
- What should you check if there is no attempt record for the delivered vendor handler?
- What should count as passing for external camera hotplug support?
- Can you promise the same stream combination when more cameras are added?
- What materials, besides a demo video, should you obtain to adopt a new sensor?
- What device state should be checked before retrying path setup?

## Developer code navigation

On Debian/Ubuntu, install `g++` or `clang`, `meson` (1.0.1 or later), `ninja-build`, `pkg-config`, `libyaml-dev`, `python3-yaml`, `python3-ply`, `python3-jinja2`, and `libevent-dev` for `cam`. In the `libcamera` source obtained with `git clone`, run `meson setup build` and `ninja -C build install`, then check the list with `cam -l`.

- At which stage should you start tracing a camera session creation failure?
- Will matching of the same device repeat if all camera IDs are duplicates?
- What is at risk if an external camera is removed before the callback is registered?
- If some of the requested streams disappear, which processing sequence should you examine?
- Where should you look first if applying succeeds but the sensor format differs?
- If format setup fails after the links are enabled, what has already changed?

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
