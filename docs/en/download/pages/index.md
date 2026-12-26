# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

libcamera is an open source library for working with structurally complex cameras on Linux, Android, and ChromeOS. By reading this document, you can check the criteria for judging whether a camera device can be adopted and is supported, or follow the code to narrow down the cause of a problem.

<details open>
<summary>Terms in this document: libcamera, Sensor, Kernel, pipeline handler, and 10 others</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Android framework**: The system code in Android that sits between apps and the HAL. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **CPU**: A CPU is the central processing unit that executes program instructions in a computer. In this context, IPA is needed only on platforms where the host CPU controls the ISP, which is the image processing unit.
- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- **SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.

Other terms can be found in the Glossary.

</details>

## What the product does

A program that wants to use a camera asks libcamera for the camera list and receives it. It then picks one camera and obtains the right to use it. This step is called acquiring.

After acquiring the camera, the program sets up the video it will receive and requests capture. One frame is complete when one requested image has finished processing and returned to the program.

This work is complex because several pieces of hardware must be controlled together. For example, a Sensor receives light and outputs image data, and a receiver interprets the signal sent by the Sensor. The `ISP` is a processing unit that turns raw Sensor data into usable images.

The design goal of libcamera is to hide these hardware differences and give programs a consistent way to use cameras.

However, this does not mean that every device is supported. Support depends on conditions specific to each device. For example, there are the following conditions.

- Kernel driver: code in the central part of the operating system that operates the hardware.
- pipeline handler: code inside libcamera that takes care of the processing specific to each kind of device. It is called a handler for short.
- Build configuration: the settings chosen when libcamera was built.

## What a program can do

The following features are provided to programs that use libcamera.

- Check which cameras are on the system. If the Kernel device supports it, you are also notified when a camera is connected or disconnected.
- Only one process, meaning one running program, can use a given camera at a time.
- Receive several video outputs from one camera at the same time. Each one of these outputs is called a stream.
- Specify capture settings for each frame.
- Query which features the camera supports.
- It uses `3A` algorithms. `3A` refers to auto exposure, auto white balance, and auto focus.

There are also paths that connect without calling libcamera directly.

- `GStreamer`: used in a framework that builds processing by connecting steps such as video capture and transmission.
- `V4L2` compatibility layer: used by existing programs that used `V4L2`, the Linux Kernel interface for video devices.
- `Android Camera HAL`: used in the layer that links Android system code and the camera implementation.

The above is the intent and scope stated by the project. You must check the possible stream combinations and settings for each device.

## Parts that make up the product

libcamera divides the responsibilities for camera management, device-specific processing, and image algorithms. This structure is intended to separate the parts that differ between devices from the common parts.

The parts connect as follows.

1. `CameraManager` is the entry point through which a program first uses libcamera, and it manages the camera list.
2. A `pipeline handler` finds the devices it is responsible for and configures them as a camera. Finding the devices to be responsible for is called matching.
3. The program requests acquisition, configuration, and capture through the `Camera` it picked from the list.
4. A device's pipeline, that is, the path along which image data is processed through several pieces of hardware, is set up and run by the `pipeline handler`.
5. On platforms that need it, the `IPA` controls the `ISP` with algorithms such as `3A`. Platform is a term that refers to the chip, board, and drivers together.

The table below lets you look up responsibilities by component name. The left column is the component, and the right column is that component's responsibility.

| Component | Responsibility |
| --- | --- |
| `CameraManager` | Enumerates and manages cameras, and reports connection and disconnection if the kernel device supports it. |
| `Camera` | It provides the API (the point of contact through which a program requests features) used to acquire, configure, and capture from individual cameras. |
| `pipeline handler` | Matches devices, and handles configuration and execution of the device-specific pipeline. |
| `IPA` | On platforms that need it, uses algorithms such as `3A` to control the `ISP`. |

Not every request passes through all four components in order. In particular, `IPA` is needed only on platforms where the CPU, the computer's central processing unit, controls the `ISP`. A Sensor with a built-in `ISP` is not controlled by the `IPA` module.

## First things to try: installation and first run

You can follow along if you know how to run commands in a terminal. The steps below are based on Debian/Ubuntu.

1. Install the following packages.
2. Compiler: `g++` or `clang`
3. Build tools: `meson` (1.0.1 or later), `ninja-build`, `pkg-config`
4. Packages required for libcamera: `libyaml-dev`, `python3-yaml`, `python3-ply`, `python3-jinja2`
5. Package required for the test program `cam`: `libevent-dev`
6. Use `git clone` to get the https://gitlab.freedesktop.org/camera/libcamera.git repository, then move into the downloaded `libcamera` folder.
7. Configure the build.

```
meson setup build
```

1. Build and install.

```
ninja -C build install
```

1. Check the camera list. `cam` is a command-line program for testing libcamera.

```
cam -l
```

Only `Available cameras:` may appear, with no entries. This output alone cannot establish the cause or that the camera is unsupported.

For your first success, check the following three things in turn and use the recorded state as your baseline. Splitting it into steps lets you tell how far you got.

1. A camera entry appears in the output of `cam -l`.
2. Acquiring that camera succeeds.
3. One frame is completed.

## Chapters for customer teams

To judge whether to adopt a device or whether it is supported, read the customer-use chapters below. The customer-use chapters cover the conditions for judgment and what to do on failure. The developer chapters on the same topics trace the code execution order and causes of failure.

If you have a candidate device for adoption, you must first classify where that device falls within the supported scope.

- When the camera list is empty, so you cannot tell whether it is supported: You can classify the scope of support and judge the conditions for a first success. You can also decide the next action according to the observed result.
- When you want to adopt a handler made by a vendor: You can judge the success conditions for adoption and what to check when a device is not recognized. You can also judge when devices are released.
- When you want to decide whether to offer external cameras: You can judge how external and internal cameras are classified on Android and the scope of concurrent use. You can also check what to do when opening fails after a camera notification is received.
- When you need to receive both raw images and images for on-screen display: You can judge whether the target board supports this combination and the conditions for stopping the integration. The original data from the Sensor is called Raw.
- When you want to bring up a new Sensor on a new board: You can judge what material you need to obtain in addition to video output. You can also judge which items remain to be checked before deciding on adoption.
- When setting up the path from the Sensor to the video input device fails: You can judge the conditions for treating the configuration result as normal and what to check before retrying. You can also judge how far the test results can be trusted.

## Chapters for developers

To narrow down a cause by following the code, read the developer chapters below.

- When the camera list is empty or acquisition fails: You can trace the order in which the list is built and the right to use a camera is obtained. You can also check where the responsibility for releasing that right lies.
- When you need to know how a handler finds and uses devices: You can trace the process from handler registration and creation through to acquiring and releasing devices. You can also check what happens when the ID, the name that identifies a camera, is duplicated.
- When there is a problem with the notification or opening of an external camera on Android: You can trace the order of camera registration, notification, opening, and removal. You can also check the state after a failure and the risks of concurrent execution.
- When configuring or allocating the requested video output fails: You can trace the order in which configuration candidates are generated and validated, and the hardware-specific rules for assigning outputs. You can also check the processing order of capture requests.
- When the image size and data representation cannot be applied to the Sensor: You can trace the order of selection and application for each Platform and the state that remains after a failure. You can also check the requirements for a new Sensor.
- When Format configuration fails after the links between devices are enabled: You can trace the call order that finds the data path, enables the links, and then matches the formats. A Format is the image size and the way the data is represented. You can also check the state that remains after a failure.

## Basis of this document

This document is based on public libcamera v0.8.0, commit `9b18b442`. It is an unofficial AI-generated SDD, that is, a design document that organizes the structure and behavior of the software. You must verify support and behavior on actual devices in the product where you will apply it.
