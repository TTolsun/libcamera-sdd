# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

libcamera is an open source library for working with structurally complex cameras on Linux, Android, and ChromeOS. By reading this document, you can check the criteria for judging whether a camera device can be adopted and is supported, or follow the code to narrow down the cause of a problem.

<details open>
<summary>Terms in this document: libcamera, Sensor, Kernel, pipeline handler, and 22 others</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Android framework**: The system code in Android that sits between apps and the HAL. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **CPU**: A CPU is the central processing unit that executes program instructions in a computer. In this context, IPA is needed only on platforms where the host CPU controls the ISP, which is the image processing unit.
- **Buffer**: Memory that holds the data of one captured image. The app and the camera take turns using it.
- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **CameraManager**: The entry point through which a program first talks to libcamera. It finds devices, manages the camera list and works on a dedicated thread.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **Request**: A unit of work that holds the buffers and control values for capture and is queued to the camera.
- **FrameBuffer**: An object that has both the layout of the planes holding a frame and the completion metadata.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **media link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **dmabuf**: a Linux buffer object that shares the same memory between a device and a process through a file descriptor.
- **Fence**: An object that wraps, as an fd, the ready signal announcing that earlier work has finished.
- **Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- **SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.

Other terms can be found in the Glossary.

</details>

## Hardware abstraction and support conditions

A camera with a complex structure can produce images only when several pieces of hardware are controlled together. For example, the Sensor receives light and outputs image data, and the receiver interprets the signal sent by the Sensor. The `ISP` is a processing unit that turns raw Sensor data into usable images.

The arrangement of this hardware differs from device to device, so device-specific processing is often needed. libcamera is designed to hide the differences in hardware and give programs that use cameras a consistent way to use them. This page calls such programs apps.

For example, an app that wants to receive one image follows this order.

1. Request the list of cameras from libcamera and receive it.
2. Choose one camera and obtain the right to use it. This step is called acquisition.
3. Decide the settings for the images to receive and request a capture.
4. Receive the requested image when it comes back after processing has finished. This state is described as one frame being completed.

However, this does not mean that every device is supported. Support depends on conditions specific to each device. For example, there are the following conditions.

- Kernel driver: code in the central part of the operating system that operates the hardware.
- pipeline handler: code inside libcamera that takes care of the processing specific to each kind of device. It is called a handler for short.
- Build configuration: settings chosen at build time. The build is the process that turns source code into executables and libraries.

## Application features and integration paths

Apps that use libcamera get the following features.

- Check which cameras are on the system. If the Kernel device supports it, you are also notified when a camera is connected or disconnected.
- Only one Process, that is, one running program, uses a given camera at a time.
- Receive several image outputs at the same time from one camera, within the limits the system allows. Each of these outputs is called a stream.
- Specify capture settings for each image. How far they can be applied depends on the capabilities of the hardware and the software beneath it.
- Query which features the camera supports.
- It uses `3A` algorithms. `3A` refers to auto exposure, auto white balance, and auto focus.

There are also paths that connect without calling libcamera directly.

- `GStreamer`: used in this framework, where you connect processing stages, such as receiving video and transmitting it.
- `V4L2` compatibility layer: used by existing apps that used `V4L2`, the Linux Kernel interface for video devices.
- `Android Camera HAL`: used in the layer that links Android system code and the camera implementation.

The above is the intent and scope stated by the project. You must check the possible stream combinations and settings for each device.

## Camera management, device handling and image algorithms

libcamera divides the responsibilities for camera management, device-specific processing, and image algorithms. This structure is intended to separate the parts that differ between devices from the common parts.

The parts connect as follows.

1. `CameraManager` is the entry point through which an app first uses libcamera. It manages the camera list and, if the Kernel device supports it, reports connection and disconnection.
2. A `pipeline handler` finds the devices it is responsible for and configures them as a camera. Finding the devices to be responsible for is called matching.
3. The app requests acquisition, configuration, and capture through the `Camera` it chose from the list. A `Camera` represents one camera and provides the API, the point of contact through which the app requests features.
4. The path along which image data is processed through several pieces of hardware is called a pipeline. The `pipeline handler` configures and runs this path.
5. On a Platform that needs it, the `IPA` controls the `ISP` with algorithms such as `3A`. An `IPA` is a module of image processing algorithms that calculates image quality settings, and Platform is a term that refers to the chip, board, and drivers together.

Not every request passes through all of the components above. In particular, `IPA` is needed only on a Platform where the CPU, the central processing unit of the computer, controls the `ISP`. A Sensor with a built-in `ISP` is not controlled by an `IPA` module.

### Camera control and image data architecture

When the first frame is missing, you need to narrow down where progress stopped between the app and the camera hardware. The diagram below separates the control path that carries commands from the data result that places an image in a buffer.

> Camera control and image data architecture  
> Control  
> Optional  
> Image data  
> App  
> Requests and receives  
> CameraManager  
> Lists and finds cameras  
> Camera  
> Configure and capture API  
> Pipeline Handler  
> Runs device-specific work  
> IPA  
> Optional image algorithms  
> V4L2 driver  
> Kernel device control  
> Camera hardware  
> Produces image data  
> FrameBuffer  
> Memory for image data  
> lists cameras  
> configure and capture  
> delegates  
> optional link  
> V4L2 control  
> drives  
> captured image  
> DMA lets a device exchange data with memory without the CPU copying  
> each piece. The image arrow into the buffer shows only the result. It  
> does not imply direct DMA or zero-copy.  
> v1 · App  
> v2 · CameraManager  
> v3 · Camera  
> v4 · Pipeline Handler  
> v5 · IPA  
> v6 · V4L2 driver  
> v7 · Camera hardware  
> v8 · FrameBuffer  
> v1 → v2 · lists cameras  
> v1 → v3 · configure and capture  
> v3 → v4 · delegates  
> v4 → v5 · optional link  
> v4 → v6 · V4L2 control  
> v6 → v7 · drives  
> v7 → v8 · captured image

The app uses only the library's public API, the Pipeline Handler inside the library deals with device differences, and the kernel controls the device below. An IPA is needed only with an ISP (image processor) controlled by the host CPU, so missing IPA activity alone does not indicate a fault. Start at the first entry point, CameraManager, to check camera lookup, then check Camera acquisition, configuration and buffer submission. Read only the parts that cover the stage where progress stopped.

### UVC single-frame request and completion

UVC (USB Video Class) is a standard for video devices such as USB cameras. This normal case follows an app sending a Request, a capture request with one unfenced buffer, to the single stream of a running UVC camera. When the first frame is missing, treat request acceptance, device submission, buffer retrieval and request completion as separate checkpoints.

> UVC single-frame request and completion  
> Buffer link  
> Control  
> Image data  
> Notification  
> 1  
> App  
> Request  
> attaches a buffer  
> 2  
> App  
> Camera  
> queues the request  
> 3  
> Camera  
> Pipeline Handler  
> hands off asynchronously  
> 4  
> Pipeline Handler  
> V4L2 driver  
> queues the buffer  
> 5  
> Camera hardware  
> FrameBuffer  
> image ends up in buffer  
> 6  
> V4L2 driver  
> Pipeline Handler  
> dequeue, then bufferReady  
> 7  
> Pipeline Handler  
> Camera  
> completes the request  
> 8  
> Camera  
> App  
> signals completion  
> This diagram summarizes the normal path for one buffer without a fence.  
> A fence is a synchronization signal that tells when a buffer may be used.  
> DMA lets a device exchange data with memory without the CPU copying  
> each piece. The image arrow does not imply direct DMA. The completion  
> arrows do not imply direct function calls.  
> v1 → v2 v1 v2 · attaches a buffer · App · Request  
> v1 → v3 v3 · queues the request · Camera  
> v3 → v4 v4 · hands off asynchronously · Pipeline Handler  
> v4 → v5 v5 · queues the buffer · V4L2 driver  
> v6 → v7 v6 v7 · image ends up in buffer · Camera hardware · FrameBuffer  
> v5 → v4 · dequeue, then bufferReady  
> v4 → v3 · completes the request  
> v3 → v1 · signals completion

A return value of 0 from queueRequest means asynchronous processing was handed off, not that device submission or capture succeeded. The bufferCompleted and requestCompleted signals differ, and even after notification the app must check the Request status and the FrameBuffer metadata status for cancellation or errors.

Without a notification, check request preparation and buffer submission, then whether V4L2VideoDevice retrieved the processed buffer by dequeue. Next, check whether V4L2VideoDevice relayed that buffer to the UVC Pipeline Handler through the bufferReady signal. Resubmitting a completed Request requires it to be Pending again with a usable buffer.

Use the table below to find chapters for your area.

| Component | For Vendors | For Developers |
| --- | --- | --- |
| CameraManager | First support check | Camera listing and acquisition |
| Pipeline Handler | Vendor handler adoption | Handler matching and acquisition |
| CameraManager | External camera notification and opening | Camera notification and opening |
| Camera | Concurrent stream combinations | Stream candidate validation |
| Camera hardware | New sensor conditions | Sensor format selection and application |
| V4L2 driver | Path setup and retries | Link activation and format propagation |
| FrameBuffer | dmabuf supply and reclamation | Buffer handling |
| FrameBuffer | Dividing fence responsibilities | Fence ownership and reclamation |

## Installation and first-frame verification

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

Detailed acquisition and frame completion checks

## Adoption and support decisions for customers

To judge whether to adopt a device or whether it is supported, read the customer-facing chapters below. The customer-facing chapters focus on decision conditions and on what to do when something fails. The developer chapters on the same topics trace the order in which the code runs and the causes of failure.

If you have a candidate device for adoption, you first need to classify where it falls within the supported scope. So if you are responsible for a candidate device, read The chapter on the camera list and the supported scope in the list below first.

- When the camera list is empty, so you cannot tell whether it is supported: You can classify the scope of support and judge the conditions for a first success. You can also decide the next action according to the observed result.
- When you want to adopt a handler made by a vendor: You can judge the success conditions for adoption and what to check when a device is not recognized. You can also judge when devices are released.
- When you want to decide whether to offer external cameras: You can judge how external and internal cameras are classified on Android and the scope of concurrent use. You can also check what to do when opening fails after a camera notification is received.
- When you need to receive both raw images and images for on-screen display: You can judge whether the target board supports this combination and the conditions for stopping the integration. The original data from the Sensor is called Raw.
- When you want to bring up a new Sensor on a new board: You can judge what material you need to obtain in addition to video output. You can also judge which items remain to be checked before deciding on adoption.
- When setting up the path from the Sensor to the video input device fails: You can judge the conditions for treating the configuration result as normal and what to check before retrying. You can also judge how far the test results can be trusted.
- When setting acceptance conditions for the case where the first frame does not arrive: covers cameras that use UVC, a communication standard for video devices such as USB webcams. You can determine the acceptance conditions for a Buffer, which is the memory that holds one image, the responsibility for reclaiming it after a failure, and the actual values to request from the supplier.
- When the signal that the image memory may be used does not arrive in time: You can determine who must clean up the fence that serves as this ready signal, and the conditions under which the image memory can be used again after a capture request is cancelled because of a timeout.

## Execution and failure tracing for developers

To narrow down a cause by following the code, read the developer chapters below.

- When the camera list is empty or acquisition fails: You can trace the order in which the list is built and the right to use a camera is obtained. You can also check where the responsibility for releasing that right lies.
- When you need to know how a handler finds and uses devices: you can trace the path from handler registration and creation, through claiming and using a device, to returning it. You can also check what happens when a camera ID, the name that identifies a camera, is duplicated.
- When there is a problem with the notification or opening of an external camera on Android: You can trace the order of camera registration, notification, opening, and removal. You can also check the state after a failure and the risks of concurrent execution.
- When configuring or allocating the requested video output fails: You can trace the order in which configuration candidates are generated and validated, and the hardware-specific rules for assigning outputs. You can also check the processing order of capture requests.
- When the image size and data representation cannot be applied to the Sensor: You can trace the order of selection and application for each Platform and the state that remains after a failure. You can also check the requirements for a new Sensor.
- When Format configuration fails after the links between devices are enabled: You can trace the call order that finds the data path, enables the links, and then matches the formats. A Format is the image size and the way the data is represented. You can also check the state that remains after a failure.
- When buffer handling fails on a UVC camera: you can trace the call order for preparing memory to hold images, handing it to the device, and getting it back. You can also check the cause of failure at each step and the state that remains after a failure.
- When registration of image memory is rejected, or a capture request waiting for the ready signal is cancelled: You can trace the order of registering, waiting on, and reclaiming the fence that signals that earlier work has finished using the memory, and check who must clean up for each outcome.

## Source version and verification limits

This document is based on public libcamera v0.8.0, commit `9b18b442`. It is an unofficial AI-generated SDD, that is, a design document that organizes the structure and behavior of the software. You must verify support and behavior on actual devices in the product where you will apply it.
