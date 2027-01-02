# Camera HAL SDD · Whole document

32 pages

- **Source site**: [https://ttolsun.github.io/libcamera-sdd/en/](https://ttolsun.github.io/libcamera-sdd/en/)

This copy reflects the documentation at export time. Automated checks do not imply human approval.

## Contents

1. Getting started

   1. [Document guide](#doc-1)
   2. [Glossary](#doc-2)
2. For Vendors

   1. [Product Structure and First Frame](#doc-3)
   2. [Handlers and IPA for new boards](#doc-4)
   3. [New Sensor Integration and Tuning](#doc-5)
   4. [Output Combinations and Stream Configuration](#doc-6)
   5. [External Buffers and Fences](#doc-7)
   6. [Request Processing, Stop and Recovery](#doc-8)
   7. [Android Camera Notification and Opening](#doc-9)
   8. [Connecting Existing V4L2 Applications to libcamera](#doc-10)
3. For Developers

   1. [Camera Discovery and the First Frame](#doc-11)
   2. [Handler Selection and Device Claiming](#doc-12)
   3. [Connection Notifications and the Right to Use a Camera](#doc-13)
   4. [Configuration Precedence and Reproducible Latency Measurement](#doc-14)
   5. [Build Choices and a Code Index for Change Responsibility](#doc-15)
   6. [Stream Candidates and Path Assignment](#doc-16)
   7. [Sensor Mode Selection and Application](#doc-17)
   8. [Media Links and Format Propagation](#doc-18)
   9. [Buffer allocation and registration](#doc-19)
   10. [Fence waiting and reclamation](#doc-20)
   11. [Request submission and completion](#doc-21)
   12. [Capture Completion and File Output in cam](#doc-22)
   13. [Request cancellation and reuse](#doc-23)
   14. [Request Validity after Reconfiguration Failure](#doc-24)
   15. [Per-File Buffer Control and the Shared Request Pool in the Compatibility Layer](#doc-25)
   16. [Android Request Descriptors and Per-Stream Result Lifetimes](#doc-26)
   17. [IPA Module Loading and the Isolation Boundary](#doc-27)
   18. [Sensor Control Delays and Frame History](#doc-28)
   19. [Joining ISP Statistics and Parameters with Request Completion](#doc-29)
   20. [Auto Exposure Value Decisions and Transitions](#doc-30)
   21. [GStreamer Caps and Stream Renegotiation](#doc-31)
   22. [Lifetime of Memory Held by GStreamer Samples](#doc-32)

<a id="doc-1"></a>

Getting started

# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Even when camera hardware differs, an app can request a photo through the consistent interface provided by libcamera. Using libcamera's public examples, this document follows camera discovery and configuration through the return of a processed frame to the app, explaining what to check along the way.

Customer developers can start from the feature they want to implement to find what the product provides by default and what they need to handle. New developers can follow the flow of a single Frame to learn why responsibilities are divided as they are.

## Hardware abstraction and support conditions

A camera with a complex structure can produce images only when several pieces of hardware are controlled together. For example, the Sensor receives light and outputs image data, and the receiver interprets the signal sent by the Sensor. The `ISP` is a processing unit that turns raw Sensor data into usable images.

Hardware configurations differ between devices, so device-specific processing is often needed. libcamera hides these differences and gives apps that use cameras a consistent way to access them.

For example, an app that wants to receive one image follows this order.

1. Request the list of cameras from libcamera and receive it.
2. Choose one camera and obtain the right to use it. This step is called acquisition.
3. Decide the settings for the images to receive and request a capture.
4. Receive the requested image when it comes back after processing has finished. This state is described as one frame being completed.

However, this does not mean that every device is supported. Support depends on conditions specific to each device. For example, there are the following conditions.

- Kernel driver: code in the central part of the operating system that operates the hardware.
- pipeline handler: code inside libcamera that takes care of the processing specific to each kind of device. It is called a handler for short.
- Build configuration: settings chosen at build time. The build is the process that turns source code into executables and libraries.

## <a id="d1-key-features"></a>Application features and integration paths

Apps that use libcamera get the following features.

- Check which cameras are on the system. If the Kernel device supports it, you are also notified when a camera is connected or disconnected.
- Only one process uses a given camera at a time.
- Receive several image outputs at the same time from one camera, within the limits the system allows. Each of these outputs is called a stream.
- Specify capture settings for each image. How far they can be applied depends on the capabilities of the hardware and the software beneath it.
- Query which features the camera supports.
- `3A` refers to automatic exposure, automatic white balance, and autofocus. Support for each feature varies by platform and camera.

There are also paths that connect without calling libcamera directly.

- `GStreamer`: used in this framework, where you connect processing stages, such as receiving video and transmitting it.
- `V4L2` compatibility layer: used by existing apps that used `V4L2`, the Linux Kernel interface for video devices.
- `Android Camera HAL`: used in the layer that links Android system code and the camera implementation.

The above is the intent and scope stated by the project. You must check the possible stream combinations and settings for each device.

## <a id="d1-architecture"></a>Camera management, device handling and image algorithms

libcamera divides the responsibilities for camera management, device-specific processing, and image algorithms. This structure is intended to separate the parts that differ between devices from the common parts.

The parts connect as follows.

1. `CameraManager` is the entry point through which an app first uses libcamera. It manages the camera list and, if the Kernel device supports it, reports connection and disconnection.
2. A `pipeline handler` finds the devices it is responsible for and configures them as a camera. Finding the devices to be responsible for is called matching.
3. The app requests acquisition, configuration, and capture through the `Camera` it chose from the list. A `Camera` represents one camera and provides the API, the point of contact through which the app requests features.
4. The path along which image data is processed through several pieces of hardware is called a pipeline. The `pipeline handler` configures and runs this path.
5. On a Platform that needs it, the `IPA` controls the `ISP` with algorithms such as `3A`. An `IPA` is a module of image processing algorithms that calculates image quality settings, and Platform is a term that refers to the chip, board, and drivers together.

Not every request passes through all of the components above. In particular, `IPA` is needed only on a Platform where the CPU, the central processing unit of the computer, controls the `ISP`. A Sensor with a built-in `ISP` is not controlled by an `IPA` module.

### <a id="d1-fig-stack"></a>Connection Paths from Apps to Cameras

When first connecting to a camera, you may be unsure which interface to use. Which path to libcamera should you choose for an existing app?

> Connection Paths from Apps to Cameras  
> Control  
> Optional  
> User space · App-specific entry route options  
> Kernel space  
> C++ app  
> Python app  
> V4L2 app  
> GStreamer  
> app  
> Android  
> framework  
> Python  
> bindings  
> V4L2 compat  
> GStreamer  
> elem  
> Android HAL  
> libcamera  
> Media Device  
> Video Device  
> V4L2 Subdev  
> Uses public  
> C++ API  
> Uses Python  
> bindings  
> Connects to  
> public API  
> Accesses video  
> devices  
> Routes  
> compatible  
> access  
> Uses capture  
> element  
> Connects  
> camera capture  
> Uses camera  
> HAL  
> Connects  
> camera  
> management  
> Controls media devices  
> Controls video devices  
> Controls subdevices  
> The diagram shows possible paths. It does not imply that every component  
> is installed. The upper V4L2 compatibility layer and the lower kernel  
> driver interfaces sit at different boundaries.  
> v1 · C++ app  
> v3 · Python app  
> v5 · V4L2 app  
> v7 · GStreamer app  
> v9 · Android framework  
> v4 · Python bindings  
> v6 · V4L2 compat  
> v8 · GStreamer elem  
> v10 · Android HAL  
> v2 · libcamera  
> v11 · Media Device  
> v12 · Video Device  
> v13 · V4L2 Subdev  
> v1 → v2 · Uses public C++ API  
> v3 → v4 · Uses Python bindings  
> v4 → v2 · Connects to public API  
> v5 → v6 · Accesses video devices  
> v6 → v2 · Routes compatible access  
> v7 → v8 · Uses capture element  
> v8 → v2 · Connects camera capture  
> v9 → v10 · Uses camera HAL  
> v10 → v2 · Connects camera management  
> v2 → v11 · Controls media devices  
> v2 → v12 · Controls video devices  
> v2 → v13 · Controls subdevices

For a C++ app, start with the public C++ interface. For a Python app, check `CameraManager` in the optional Python bindings.

To use the V4L2 compatibility layer with an existing Video4Linux2 video app, install the compatibility shared library and load it through `LD_PRELOAD` when starting the target process.

The compatibility layer aims to support functionality at the level of UVC cameras used for video conferencing, where possible, so it does not guarantee every V4L2 feature or app behavior. The compatibility layer compares device numbers with the SystemDevices property of each Camera and selects the first match, so take care with mappings when multiple cameras share a node.

GStreamer apps use a capture element, while the Android camera framework uses the Android HAL, a hardware abstraction layer.

Below libcamera, devices are controlled across the user-space and kernel boundary through the Media Controller, V4L2 Video Device, and V4L2 Subdev interfaces.

### <a id="d1-fig-architecture"></a>Public API and Device Responsibilities

A camera may appear in the list without delivering its first frame. Which component handles device-specific behavior behind the public interface?

> Public API and Device Responsibilities  
> Control  
> Optional  
> API, core & isolation  
> Devices and connections  
> App  
> Public API  
> `CameraManager`  
> Camera  
> Manager thread  
> IPA manager  
> IPA process  
> isolation  
> Common core  
> Pipeline Handler  
> Support classes  
> V4L2 driver  
> IPA  
> Uses camera features  
> Manages camera list  
> Accesses config and  
> capture  
> Starts manager  
> thread  
> Creates device  
> handler  
> Handles common  
> processing  
> Delegates device  
> handling  
> Uses shared support  
> Controls kernel devices  
> Integrates image algorithm  
> Initializes IPA  
> manager  
> Signature + forced  
> isolation set mode  
> The arrows show responsibilities and conditional connections, not  
> necessarily direct calls.  
> v1 · App  
> v2 · Public API  
> v3 · `CameraManager`  
> v4 · Camera  
> v5 · Manager thread  
> v11 · IPA manager  
> v12 · IPA process isolation  
> v7 · Common core  
> v6 · Pipeline Handler  
> v8 · Support classes  
> v9 · V4L2 driver  
> v10 · IPA  
> v1 → v2 · Uses camera features  
> v2 → v3 · Manages camera list  
> v2 → v4 · Accesses config and capture  
> v3 → v5 · Starts manager thread  
> v3 → v6 · Creates device handler  
> v4 → v7 · Handles common processing  
> v7 → v6 · Delegates device handling  
> v6 → v8 · Uses shared support  
> v6 → v9 · Controls kernel devices  
> v6 → v10 · Integrates image algorithm  
> v3 → v11 · Initializes IPA manager  
> v11 → v12 · Signature + forced isolation set mode

The common core delegates processing to a device-specific `PipelineHandler`, while support classes help with common tasks such as kernel interfaces and buffer management. `CameraManager` handles initialization and events on a separate thread. IPA, which implements image processing algorithms, is integrated when a host-controlled image processing device is needed.

`IPAManager::createIPA` selects a thread in the same process when forced isolation is disabled and the module signature is valid. If isolation is forced, the public key is missing, or signature verification fails, it selects isolation in a separate process, which requires inter-process communication, or IPC; IPA creation fails if the proxy cannot be loaded.

First, examine `CameraManager::start`, which starts the manager, and `CameraManager::cameras`, which retrieves the camera list. Then follow how an individual Camera is configured and requests are submitted.

### <a id="d1-fig-objects"></a>Configuration and Request Lifetimes

After creating a capture request, you may be unsure which buffers to keep and for how long. What do configurations, streams, and requests reference?

> Configuration and Request Lifetimes  
> Control  
> Buffer link  
> Optional  
> Statistics and metadata  
> Camera and Configuration  
> `CameraManager`  
> Camera  
> Shared camera reference  
> Camera  
> Camera config  
> Generates config candidate  
> Camera config  
> Stream config  
> Contains stream configs  
> Stream config  
> Stream  
> Links applied stream  
> Camera  
> Stream  
> Provides camera stream  
> Camera  
> Camera props  
> Static for camera lifetime  
> Camera  
> Control list  
> Provides supported controls  
> Requests and Buffers  
> Camera  
> Request  
> Creates caller-owned request  
> Request  
> Stream  
> Attaches buffer per stream  
> Request  
> `FrameBuffer`  
> References until completion  
> Buffer allocator  
> `FrameBuffer`  
> Optionally allocates buffers  
> Request  
> Metadata  
> Provides request results  
> Stream capability information may be insufficient. The diagram does not  
> show every state transition.  
> v1 → v2 v1 v2 · Shared camera reference · `CameraManager` · Camera  
> v2 → v3 v3 · Generates config candidate · Camera config  
> v3 → v4 v4 · Contains stream configs · Stream config  
> v4 → v5 v5 · Links applied stream · Stream  
> v2 → v5 · Provides camera stream  
> v2 → v6 v6 · Static for camera lifetime · Camera props  
> v2 → v7 v7 · Provides supported controls · Control list  
> v2 → v8 v8 · Creates caller-owned request · Request  
> v8 → v5 · Attaches buffer per stream  
> v8 → v9 v9 · References until completion · `FrameBuffer`  
> v10 → v9 v10 · Optionally allocates buffers · Buffer allocator  
> v8 → v11 v11 · Provides request results · Metadata

Call `Camera::generateConfiguration` on a Camera obtained through `CameraManager::cameras`. Validate the `StreamConfiguration` entries in the `CameraConfiguration`, then inspect the applied Stream objects.

The caller owns the Request returned by `Camera::createRequest`. `Request::addBuffer` attaches at most one `FrameBuffer` reference to each Stream. Keep the buffers alive until the request completes.

`FrameBufferAllocator` is optional, and its allocated buffers become invalid when the corresponding stream is freed or the allocator is destroyed.

A Camera's Controls and Properties describe what the camera supports, while a Request's Controls and metadata contain values specific to that request. ScalerCropMaximum is valid only after a successful configuration and may change when the configuration changes, so it must be checked again. A `FrameBuffer`'s `FrameMetadata` is valid from buffer completion until the buffer is reused or deleted.

Return cameras before stopping `CameraManager`. After it stops, do not assume its resources remain valid.

### <a id="d1-fig-discovery"></a>From Camera Discovery to Capture Start

A device may appear in the camera list without delivering its first frame. How can you tell how far it progressed after discovery?

> From Camera Discovery to Capture Start  
> Control  
> Buffer link  
> Notification  
> 1  
> `CameraManager`  
> Device discovery  
> Starts device discovery  
> 2  
> Device discovery  
> Handler matching  
> Tries handler matching  
> 3  
> Handler matching  
> Camera register  
> Registers matching camera  
> 4  
> Camera register  
> Exclusive access  
> Acquires exclusive access  
> 5  
> Exclusive access  
> Config candidate  
> Generates stream config  
> 6  
> Config candidate  
> Config validation  
> Checks and adjusts config  
> Config validation  
> Check failure  
> `Invalid` candidate  
> 7  
> Config validation  
> Apply config  
> Applies valid config  
> 8  
> Apply config  
> Buffer setup  
> Prepares active buffers  
> 9  
> Buffer setup  
> Start capture  
> Start capture  
> Start capture  
> Check failure  
> Returns start failure  
> The diagram alone cannot establish the complete state after configuration  
> fails.  
> v1 → v2 v1 v2 · Starts device discovery · `CameraManager` · Device discovery  
> v2 → v3 v3 · Tries handler matching · Handler matching  
> v3 → v4 v4 · Registers matching camera · Camera register  
> v4 → v5 v5 · Acquires exclusive access · Exclusive access  
> v5 → v6 v6 · Generates stream config · Config candidate  
> v6 → v7 v7 · Checks and adjusts config · Config validation  
> v7 → v11 v11 · `Invalid` candidate · Check failure  
> v7 → v8 v8 · Applies valid config · Apply config  
> v8 → v9 v9 · Prepares active buffers · Buffer setup  
> v9 → v10 v10 · Start capture · Start capture  
> v10 → v11 · Returns start failure

`CameraManager::start` enumerates devices, and `PipelineHandler` matches and registers them.

`Camera::acquire` acquires a camera exclusively. Acquisition can fail if another user has already acquired it or if a camera served by the same handler is in use by another libcamera instance, so appearing in the list does not guarantee the right to use it.

If a preferred handler list exists, only the handlers in that list are tried in order, so an empty list or unknown names also affect discovery.

After creating a candidate with `Camera::generateConfiguration`, check the result returned by `CameraConfiguration::validate`.

`Valid` means it is valid without changes, `Adjusted` means it is valid after adjustment, and `Invalid` means it cannot be adjusted. With `Adjusted`, values may change or streams may be removed, so check whether the result meets the app's needs.

Then check the return values of `Camera::configure`, buffer preparation, and `Camera::start` in sequence.

`Camera::configure` accepts only a fully valid configuration, and even a configuration that passes validation can fail when applied. For example, validation for UVC, the USB video device standard, limits the configuration to one stream and briefly opens the device to test the format if needed, so discovery or candidate generation alone does not guarantee successful configuration.

When a request is submitted, `Camera::queueRequest` checks the camera that created it, its pending state, the original control map, its buffers, and the active streams.

### <a id="d1-fig-frame"></a>UVC single-frame request and completion

UVC (USB Video Class) is a standard for video devices such as USB cameras. Follow a normal case in which an app sends a Request, a capture request with one unfenced buffer, to the single stream of a running UVC camera.

When the first frame is missing, treat request acceptance, device submission, buffer retrieval and request completion as separate checkpoints.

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
> `FrameBuffer`  
> image ends up in buffer  
> 6  
> V4L2 driver  
> Pipeline Handler  
> dequeue, then `bufferReady`  
> 7  
> Pipeline Handler  
> Camera  
> completes the request  
> 8  
> Camera  
> App  
> signals completion  
> The image arrow does not imply direct DMA, and the completion arrows do  
> not imply direct function calls. DMA lets a device exchange data with  
> memory without the CPU copying each piece.  
> v1 → v2 v1 v2 · attaches a buffer · App · Request  
> v1 → v3 v3 · queues the request · Camera  
> v3 → v4 v4 · hands off asynchronously · Pipeline Handler  
> v4 → v5 v5 · queues the buffer · V4L2 driver  
> v6 → v7 v6 v7 · image ends up in buffer · Camera hardware · `FrameBuffer`  
> v5 → v4 · dequeue, then `bufferReady`  
> v4 → v3 · completes the request  
> v3 → v1 · signals completion

A return value of 0 from `queueRequest` means the request has been handed off for asynchronous processing. It does not mean the request was submitted to the device or that capture succeeded.

`bufferCompleted` signals buffer completion, while `requestCompleted` signals request completion. Even after receiving a notification, the app must check the Request status and the `FrameBuffer` metadata status for cancellation or errors.

If no notification arrives, check request preparation and buffer submission, then check whether `V4L2VideoDevice` received the processed buffer back through dequeue and relayed it to the UVC Pipeline Handler through the `bufferReady` signal.

To resubmit a completed Request, it must be restored to the `Pending` state and supplied with the buffers to use.

A fence is a synchronization signal that indicates when a buffer is ready for use. If the request at the front of the queue is not ready, `PipelineHandler::doQueueRequests` makes even ready requests behind it wait. Waiting alone does not mean cancellation. However, if preparation fails because a fence is not signaled correctly or a timeout occurs, the request is cancelled.

If a fence remains in a `FrameBuffer` after preparation fails, retrieve it with `FrameBuffer::releaseFence` and handle it appropriately before reusing the buffer. Cancelled requests also receive completion notifications, so check their status.

`ReuseBuffers` in `Request::reuse` retains existing buffer associations but does not reuse fences. If using fences, do not use this option. Add the required buffers and fences again.

### RKISP1 Non-RAW Control Feedback

Even when an image appears, its brightness or color may differ from expectations. In the RKISP1 non-RAW path, where the sensor signal passes through the CSI receiver and an image buffer is received without a separate distortion correction unit, how do image statistics lead to the next controls?

> RKISP1 Non-RAW Control Feedback  
> Optional  
> Image data  
> Statistics and metadata  
> Control  
> Notification  
> Images and Statistics  
> Sensor  
> CSI receiver  
> Sensor signal if receiver  
> connected  
> CSI receiver  
> Image processor  
> ISP input if receiver  
> connected  
> Image processor  
> `FrameBuffer`  
> Processed image output  
> Image processor  
> Image statistics  
> Non-RAW image statistics  
> Image statistics  
> IPA  
> Passes statistics  
> Algorithms and Controls  
> Request  
> IPA  
> Passes request controls  
> IPA  
> Processing params  
> Calculates processing values  
> Processing params  
> Image processor  
> Handler queues buffer  
> IPA  
> Delayed controls  
> Queues sensor controls  
> Delayed controls  
> Sensor  
> Applies controls with delay  
> IPA  
> Request metadata  
> Reports processing metadata  
> Request metadata  
> Request  
> Merges into request result  
> Queueing a non-RAW parameter buffer alone does not reveal when settings  
> reach the hardware.  
> v1 → v2 v1 v2 · Sensor signal if receiver connected · Sensor · CSI receiver  
> v2 → v3 v3 · ISP input if receiver connected · Image processor  
> v3 → v4 v4 · Processed image output · `FrameBuffer`  
> v3 → v5 v5 · Non-RAW image statistics · Image statistics  
> v5 → v6 v6 · Passes statistics · IPA  
> v7 → v6 v7 · Passes request controls · Request  
> v6 → v8 v8 · Calculates processing values · Processing params  
> v8 → v3 · Handler queues buffer  
> v6 → v9 v9 · Queues sensor controls · Delayed controls  
> v9 → v1 · Applies controls with delay  
> v6 → v10 v10 · Reports processing metadata · Request metadata  
> v10 → v7 · Merges into request result

On the non-RAW path, the statistics buffer's `bufferReady` signal is connected to `PipelineHandlerRkISP1::statBufferReady`. That function passes the statistics buffer and sensor control history to `IPARkISP1::processStats` in the IPA.

`IPARkISP1::processStats` runs the active algorithms and then passes sensor controls and metadata through the setSensorControls and metadataReady signals.

DelayedControls applies controls taking sensor-specific delays and frame starts into account. However, `IPARkISP1::setControls` has an outstanding issue stating that frame numbers may be inaccurate, so the exact frame on which a control takes effect cannot be determined with certainty.

Request completion requires all request buffers, metadata processing, and recovery of non-RAW parameters.

If a statistics buffer is cancelled, metadata processing is marked complete. In the RAW path, sensor control history is passed to processStats without a statistics buffer only if the image buffer was not cancelled; if the image buffer is cancelled, metadata processing is marked complete.

In `PipelineHandlerRkISP1::initLinks`, check the path from the sensor to the image signal processor, or ISP, and whether a connected CSI receiver exists.

The feature support table lists automatic gain control statistics and automatic white balance as supported on RK3399 and RK3288. But the table alone cannot guarantee automatic exposure behavior for a particular camera or support for every automatic control feature.

Use the table below to find chapters for your area.

| Component | For Vendors | For Developers |
| --- | --- | --- |
| `CameraManager` | [First support check](#doc-3) | [Camera listing and acquisition](#doc-11) |
| Pipeline Handler | [Vendor handler adoption](#doc-4) | [Handler matching and acquisition](#doc-12) |
| IPA | [Vendor IPA implementation and deployment](#d4-vendor-ipa) | [Threaded or isolated proxy decision from signature verification](#d27-proxy-decision) |
| `CameraManager` | [External camera notification and opening](#doc-9) | [Camera notification and opening](#doc-13) |
| Camera | [Concurrent stream combinations](#doc-6) | [Stream candidate validation](#doc-16) |
| Camera hardware | [New sensor conditions](#doc-5) | [Sensor format selection and application](#doc-17) |
| V4L2 driver | [Path setup and retries](#d4-vendor-path-overview) | [Link activation and format propagation](#doc-18) |
| `FrameBuffer` | [dmabuf supply and reclamation](#doc-7) | [Buffer handling](#doc-19) |
| `FrameBuffer` | [Dividing fence responsibilities](#d7-vendor-fence-responsibility) | [Fence ownership and reclamation](#doc-20) |
| Request | [Request capacity and ordering](#doc-8) | [Request queue completion flow](#doc-21) |
| Request | [Restart reclaim verdict](#d8-restart-case) | [Cancel and reuse tracing](#doc-23) |
| Camera | [Switch failure recovery criteria](#d8-preview-switch) | [Reconfiguration failure trace](#doc-24) |

## Installation and first-frame verification

You can follow along if you know how to run commands in a terminal. The steps below are based on Debian/Ubuntu.

1. Install the following packages.
2. Compiler: `g++` or `clang`
3. Build tools: `meson` (1.0.1 or later), `ninja-build`, `pkg-config`
4. Packages required for libcamera: `libyaml-dev`, `python3-yaml`, `python3-ply`, `python3-jinja2`
5. Package required for the test program `cam`: `libevent-dev`
6. Clone the https://gitlab.freedesktop.org/camera/libcamera.git repository with `git clone`, then move into the cloned `libcamera` directory. In the newly cloned directory, run `git switch --detach 9b18b4427c28a51ceb895f92847adc5f60cfbdfd` to switch to the commit used as the basis for this document.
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

Find the target camera number with `cam -l`. For camera 1, look for `Using camera … as cam0` from `cam -c 1`. This confirms acquisition and session setup. Run `cam -c 1 --capture=1` and look for a completion line containing `seq:` and `bytesused:`. A capture start message alone does not confirm completion. Record the three results separately.

1. A camera entry appears in the output of `cam -l`.
2. Acquiring that camera succeeds.
3. One frame is completed.

[Detailed acquisition and frame completion checks](#d3-first-success-boundaries)

## Paths starting from the feature to implement

Customer developers should first check the boundary between default behavior and board-specific extensions in Product structure and first frame. Then choose the feature you need.

To connect a device, read the Pipeline Handler and Sensor topics. To match video output and Memory, read the Stream configuration and external Buffer topics. To integrate with your product platform, read the request handling and Android camera topics. You do not need to read every chapter in order.

- [Product Structure and First Frame](#doc-3) — Understand what libcamera provides by default and check the success criteria for the first Frame on a new board.
- [New boards, handlers, and IPA](#doc-4) — This chapter covers when a handler is tried and registers cameras on a new board, and what to check when implementing and deploying a vendor IPA.
- [Sensor connection and tuning](#doc-5) — Find the information a Sensor Driver must provide and where to implement gain conversion.
- [Output combinations and Streams](#doc-6) — Determine whether the output combination your product needs passes validation and application.
- [External Buffers and Fences](#doc-7) — Connect external Buffers and decide Fence responsibilities and how to reclaim them after expiry.
- [Request handling and recovery](#doc-8) — Distinguish acceptance from completion and define the conditions for resuming after a stop or configuration failure.
- [Android notification and opening](#doc-9) — Test connection notification and successful opening separately on Android and decide how to handle failures.
- [V4L2 App Connection](#doc-10) — Covers the call sites to check first, the normal sequence, release, and error checks when connecting an existing V4L2 application through libcamerify.

## Path following the flow of a single Frame

If you are new to the project, we recommend following a single Frame. Start with camera discovery and the first frame, look at Stream candidates and path assignment, then continue through Buffer allocation and registration to Request submission and completion to get the overall flow.

Read the remaining chapters when you have questions about a point in this flow or need to deal with stopping and errors.

[Camera discovery](#doc-11) → [Stream candidates and paths](#doc-16) → [Buffer allocation and registration](#doc-19) → [Request submission and completion](#doc-21)

- [Camera discovery](#doc-11) — Follow how the camera manager starts and cameras are registered, then learn how to retrieve the list.
- [Handler selection](#doc-12) — Understand why Handler creation repeats or ends depending on the return value of `match()`.
- [Connection notification and acquisition](#doc-13) — Understand why adding, opening, and removing a camera are separate stages on Android.
- [Settings and latency measurement](#doc-14) — In public libcamera, check the configuration candidates and actual consumers, then compare latency using the same input and measurement interval.
- [Build, contribution, and code index](#doc-15) — Follow a configuration change through build choices, code responsibility, regression tests, and human review.
- [Stream candidates and paths](#doc-16) — Find the branches where configuration candidates are validated and applied, and where they are rejected.
- [Sensor modes](#doc-17) — Learn who chooses the Sensor Format and where to check what was actually applied.
- [Media Links and Formats](#doc-18) — Trace the state left on the device when configuration fails partway.
- [Buffer allocation and registration](#doc-19) — Follow how a Buffer holding one image moves from allocation to return.
- [Fence waiting and reclamation](#doc-20) — Determine who owns and must clean up a Fence depending on the outcome.
- [Request submission and completion](#doc-21) — Distinguish Request acceptance from completion and understand the order of completion notifications.
- [cam calls and file output](#doc-22) — Follow the call order and buffer return in cam to find where file save failures become visible.
- [Request cancellation and reuse](#doc-23) — Check who is responsible for cancellation on stop and the conditions for reusing a Request.
- [Reconfiguration failure](#doc-24) — Distinguish passing internal checks from Object validity after applying a configuration fails.
- [Per-file control and shared pool](#doc-25) — Follows file objects, ownership, and pool creation and release to explain the state left behind after partial failures.
- [Android requests and results](#doc-26) — Follow who is responsible for buffers and fences from completion of the libcamera request until delivery of the Android result.
- [IPA module selection and isolation](#doc-27) — Follows RkISP1 to trace IPA module selection, the proxy decision and failure returns.
- [Control delays](#doc-28) — Explains how sensor control values are queued, written and read back per frame, and the limits of that process.
- [ISP completion conditions](#doc-29) — Trace, callback by callback, the completion conditions that remain after the image is finished.
- [Auto Exposure Value Decisions](#doc-30) — Follow one RkISP1 Request to trace the sources of exposure and gain and the conditions for auto and manual transitions.
- [GStreamer renegotiation](#doc-31) — Explains the flow and failure points as libcamerasrc converts caps into stream configurations and continues through renegotiation and request submission.
- [GStreamer sample lifetime](#doc-32) — Follow the references from a sample to the allocator and distinguish frame reuse from memory release.

## Source version and verification limits

This document is based on public libcamera v0.8.0, commit `9b18b442`. It is an unofficial AI-generated SDD, that is, a design document that organizes the structure and behavior of the software. You must verify support and behavior on actual devices in the product where you will apply it.

<a id="doc-2"></a>

Getting started

# Glossary

Review copy

English translation · human review pending. Review states below refer to the Korean source.

**A collection of the meanings of the abbreviations and domain terms that appear in the documents.**

Click an underlined term in the body text to see its meaning right there. You can also search by term name in the document search.

Shortcuts: [A](#d2-term-abi) · [B](#d2-term-bayer-pattern) · [C](#d2-term-cache) · [D](#d2-term-d-phy) · [E](#d2-term-eacces) · [F](#d2-term-facing) · [G](#d2-term-범용-handler) · [H](#d2-term-hal) · [I](#d2-term-id) · [J](#d2-term-jea) · [K](#d2-term-커널) · [L](#d2-term-lc-compliance) · [M](#d2-term-매크로) · [N](#d2-term-ndebug) · [O](#d2-term-object) · [P](#d2-term-packing) · [Q](#d2-term-qbuf) · [R](#d2-term-raw) · [S](#d2-term-s_fmt) · [T](#d2-term-스레드) · [U](#d2-term-udev) · [V](#d2-term-v4l2) · [W](#d2-term-weak-reference) · [X](#d2-term-xdg_config_home) · [Y](#d2-term-yuv)

- <a id="d2-term-abi"></a>**ABI**: Application Binary Interface: the binary-level contract for function calls, data layout and symbol names between compiled programs and libraries.
- <a id="d2-term-acquisition-acquire"></a>**Acquisition (acquire)**: The stage in which you obtain the right to use a camera chosen from the list. A camera that is visible in the list has not thereby been acquired.
- <a id="d2-term-active-route"></a>**Active Route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- <a id="d2-term-activeformat"></a>**ActiveFormat**: This option makes a V4L2 Subdevice Format query or update target the active state. It reads or changes the active Format instead of the trial state selected by TryFormat.  
  Related · [TryFormat](#d2-term-tryformat) · [Format](#d2-term-형식)  
  Code · `V4L2Subdevice::setFormat`
- <a id="d2-term-adapter"></a>**Adapter**: A component that connects different interfaces or components so they can work together.
- <a id="d2-term-af"></a>**AF**: AF, short for Auto Focus, is the function that automatically adjusts focus so that the subject appears sharp.
- <a id="d2-term-agc"></a>**AGC**: An automatic exposure algorithm that sets the exposure time and sensor gain to match the scene brightness.
- <a id="d2-term-ai"></a>**AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- <a id="d2-term-algorithm"></a>**Algorithm**: A procedure for solving a problem or calculating a result. A libcamera image algorithm may calculate image quality settings suited to capture conditions.
- <a id="d2-term-analog-crop"></a>**Analog Crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- <a id="d2-term-android-프레임워크"></a>**Android Framework**: The system code that sits between apps and the HAL on Android. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- <a id="d2-term-api"></a>**API**: A defined interface through which a program requests and uses the functions of other software.
- <a id="d2-term-application"></a>**Application**: A program that performs tasks for a user. A camera application can capture or process images.
- <a id="d2-term-argument"></a>**Argument**: A value passed to a function when it is called.
- <a id="d2-term-assert"></a>**ASSERT**: A debug assertion macro that logs a Fatal message and aborts the process when its condition is false, but does not evaluate the condition in builds that define NDEBUG.  
  Related · [NDEBUG](#d2-term-ndebug) · [LOG](#d2-term-log)
- <a id="d2-term-awb"></a>**AWB**: AWB, short for Auto White Balance, is the function that automatically adjusts the white balance to suit the color of the lighting.
- <a id="d2-term-bayer-pattern"></a>**Bayer Pattern**: The order in which red, green, and blue pixels are arranged in a RAW sensor.
- <a id="d2-term-bgr888"></a>**BGR888**: A libcamera pixel format name that represents each pixel with 8 bits each of blue, green and red. The order in the name is the reverse of the byte order in memory, so it corresponds to the RGB format in GStreamer.
- <a id="d2-term-bind"></a>**bind**: Connecting a device to a Kernel driver. The Hotplug test uses this operation instead of physically plugging the camera back in.
- <a id="d2-term-binning"></a>**Binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- <a id="d2-term-bit-depth"></a>**Bit Depth**: The number of bits used to represent one pixel value.
- <a id="d2-term-bridge"></a>**Bridge**: An intermediate device placed between the Sensor and the video receiver that carries video data from one to the other. In Raspberry Pi configurations, several of them may be chained.
- <a id="d2-term-버퍼"></a>**Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.  
  Related · [FrameBuffer](#d2-term-framebuffer) · [Fence](#d2-term-fence)  
  Code · `FrameBufferAllocator::allocate`
- <a id="d2-term-buffer-cache"></a>**Buffer Cache**: A data structure that records the association between a V4L2 buffer index and a dmabuf, and whether it is in use.
- <a id="d2-term-buffercount"></a>**bufferCount**: A configuration value giving the number of buffers to use for one stream.
- <a id="d2-term-byte"></a>**Byte**: A unit used to express data size or position. In a buffer, a plane's starting position or length can be expressed in bytes.
- <a id="d2-term-cache"></a>**Cache**: A place where information is kept for convenient reuse or lookup. A Buffer Cache records the dmabuf and usage status associated with each device buffer index.
- <a id="d2-term-callback"></a>**Callback**: A function registered in advance to be called when a state change occurs.
- <a id="d2-term-camera-list-snapshot"></a>**Camera List (Snapshot)**: A copy of the list as it was at the moment `cameras()` was called. It is like a photograph: if devices are added or removed later, the copy you already received does not change.
- <a id="d2-term-cameraconfiguration"></a>**CameraConfiguration**: CameraConfiguration holds StreamConfiguration objects in order and validates them together. If CameraConfiguration::validate returns Adjusted, check what changed before applying the configuration.  
  Related · [StreamConfiguration](#d2-term-streamconfiguration) · [CameraConfigured](#d2-term-cameraconfigured)  
  Code · `CameraConfiguration::validate`
- <a id="d2-term-cameraconfigured"></a>**CameraConfigured**: This internal state indicates that the Camera is configured and can be started. start proceeds from this state, and the Camera returns to it after stopping from the running state.  
  Related · [CameraRunning](#d2-term-camerarunning) · [CameraConfiguration](#d2-term-cameraconfiguration)  
  Code · `Camera::start`
- <a id="d2-term-cameramanager"></a>**CameraManager**: CameraManager is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.  
  Related · [CameraSession](#d2-term-camerasession) · [Pipeline Handler](#d2-term-pipeline-handler)  
  Code · `CameraManager::start`
- <a id="d2-term-camerarunning"></a>**CameraRunning**: This internal state indicates that the Camera's Pipeline has started. The Camera enters it when the Pipeline starts successfully during start, and stop begins the stopping procedure.  
  Related · [Capture](#d2-term-capture) · [Request](#d2-term-request)  
  Code · `Camera::start`
- <a id="d2-term-camerasensorhelper"></a>**CameraSensorHelper**: A component that converts between a sensor-specific gain code and the actual gain multiplier.
- <a id="d2-term-camerasession"></a>**CameraSession**: CameraSession is the Object in the cam program that selects, acquires, and configures one camera. Selection and acquisition can fail at different stages, so check the error Message to see which step failed.  
  Related · [CameraManager](#d2-term-cameramanager) · [Request](#d2-term-request)  
  Code · `CameraSession::start`
- <a id="d2-term-camerastopping"></a>**CameraStopping**: This internal state indicates that a running Camera is being stopped. Once the Pipeline's stop operation finishes, the state changes to CameraConfigured.  
  Related · [CameraRunning](#d2-term-camerarunning) · [CameraConfigured](#d2-term-cameraconfigured)  
  Code · `Camera::stop`
- <a id="d2-term-candidate-path"></a>**Candidate Path**: A connection examined during path discovery. It does not mean the link is enabled or that data is flowing.
- <a id="d2-term-capture"></a>**Capture**: The act of receiving image data from a camera or similar device.
- <a id="d2-term-channel"></a>**Channel**: A path or unit used to distinguish, transmit, or process data.
- <a id="d2-term-class"></a>**Class**: A program construct that defines the data and behavior of objects.
- <a id="d2-term-color-space"></a>**Color Space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- <a id="d2-term-경쟁-링크"></a>**Competing Link**: Other links that are connected to devices on the path to be used but are not used by that path. Some devices cannot enable several links together, so these links must be disabled first.
- <a id="d2-term-constant"></a>**Constant**: A value used as fixed data that does not change.
- <a id="d2-term-constructor"></a>**Constructor**: A special function used to initialize an object when it is created.
- <a id="d2-term-control"></a>**Control**: A value used to represent or adjust camera behavior or capture settings.
- <a id="d2-term-controllist"></a>**ControlList**: This list associates Controls exposed by an object with their values. For a Request, use Controls supported by its Camera; adding unsupported entries results in undefined behavior.  
  Related · [Control](#d2-term-control) · [Request](#d2-term-request)  
  Code · `Request::controls`
- <a id="d2-term-cpu"></a>**CPU**: A CPU (central processing unit) is the processor that executes a computer program's instructions, and in this context IPA is needed only on platforms where the host CPU controls the image signal processor (ISP).
- <a id="d2-term-crossbar"></a>**Crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- <a id="d2-term-csc"></a>**CSC**: Color space conversion. Here it relates to the flag that requests a color space setting on a source pad.
- <a id="d2-term-csi"></a>**CSI**: CSI is a camera serial interface that carries video signals from a camera sensor to a receiver.
- <a id="d2-term-d-phy"></a>**D-PHY**: A physical layer standard for exchanging video signals between a camera and a chip. It is one of several physical layers defined by MIPI.
- <a id="d2-term-deadlock"></a>**Deadlock**: A state in which two or more execution flows each wait for the other's work to finish and cannot proceed.
- <a id="d2-term-debug"></a>**DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- <a id="d2-term-전용-handler"></a>**Dedicated Handler**: A pipeline handler made separately for a specific hardware platform. It is listed with its target platform in the support list of the official documentation.
- <a id="d2-term-deferred-deletion"></a>**Deferred Deletion**: A method that does not delete an object immediately, but requests that its owning thread delete it later.
- <a id="d2-term-delayedcontrols"></a>**DelayedControls**: This Class helps handle Sensor Controls whose effects are delayed. It considers control delays and Frame starts when managing the relationship between settings and Frames.  
  Related · [Control](#d2-term-control) · [Frame](#d2-term-frame)  
  Code · `DelayedControls`
- <a id="d2-term-의존-노드"></a>**Dependency Node**: A device node that must be ready before a media device is used. Each component of a media device may have a corresponding node, and if any node does not exist yet, libcamera postpones adding that media device.
- <a id="d2-term-descriptor"></a>**Descriptor**: A value or structure used to describe an object or resource, or to refer to a resource.
- <a id="d2-term-destructor"></a>**Destructor**: A special function used for cleanup when an object's lifetime ends.
- <a id="d2-term-device-lock"></a>**Device Lock**: A lock taken while a camera is in use to prevent other libcamera processes from using it. It is effective among participants that follow the same scheme.
- <a id="d2-term-device-node"></a>**Device Node**: A device access point provided by the operating system so that an entity can be opened and used.
- <a id="d2-term-devicematch"></a>**DeviceMatch**: A search condition that describes the wanted media device by driver name and entity conditions.
- <a id="d2-term-dewarper"></a>**Dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- <a id="d2-term-digital-crop"></a>**Digital Crop**: Digital Crop selects a portion of image data.
- <a id="d2-term-dma"></a>**DMA**: Direct Memory Access: a way for devices to transfer data to or from memory with minimal CPU involvement. The CPU debayer measurement includes DMA synchronization.
- <a id="d2-term-dmabuf"></a>**DMA-BUF**: A dmabuf is a Linux Buffer Object that lets devices and Processes share the same Memory through a File Descriptor. Distinguish between exporting a Buffer created by a device and importing an existing dmabuf.  
  Related · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [File Descriptor](#d2-term-파일-디스크립터)  
  Code · `FrameBuffer::Plane`
- <a id="d2-term-dng"></a>**DNG**: Digital Negative: a TIFF-based raw image file format published by Adobe that stores raw sensor data and the metadata needed to interpret it.
- <a id="d2-term-dqbuf"></a>**DQBUF**: DQBUF is the call an app uses to get back information about a finished video buffer.
- <a id="d2-term-driver"></a>**Driver**: Software that controls a hardware device in the operating system. libcamera requests or registers buffers with drivers to exchange data with video devices.
- <a id="d2-term-dup"></a>**dup**: dup is a call that creates a new fd referring to the same already open item.
- <a id="d2-term-dw100"></a>**DW100**: The model name of a hardware unit used to correct image shapes that a lens has bent or distorted.
- <a id="d2-term-eacces"></a>**EACCES**: Camera::queueRequest returns -EACCES without queuing the Request when the camera is not in the Running state. It checks for disconnection first, however, and returns -ENODEV if the camera is disconnected.  
  Related · [ENODEV](#d2-term-enodev) · [CameraRunning](#d2-term-camerarunning)  
  Code · `Camera::queueRequest`
- <a id="d2-term-eagain"></a>**EAGAIN**: EAGAIN is an error that DQBUF can return on a nonblocking device when no frame is ready yet.
- <a id="d2-term-ebusy"></a>**EBUSY**: EBUSY is an error returned when a request cannot be handled in the current state. In the Android camera open path, it is passed up from a lower layer when the camera is not in the Available state or PipelineHandler fails to acquire the camera. In the V4L2 compatibility layer, for example, it can be returned when a file without buffer control calls QBUF, when S_FMT is called while a file with higher priority exists, or when REQBUFS with count 0 is called while mappings or streaming remain.
- <a id="d2-term-eexist"></a>**EEXIST**: An error code used to reject an operation because an item already exists.
- <a id="d2-term-egl"></a>**EGL**: An interface connecting graphics processing with the display environment. Here it relates to the GPU debayer path; actual use must be verified even when EGL is supported.
- <a id="d2-term-einval"></a>**EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- <a id="d2-term-elf"></a>**ELF**: Short for Executable and Linkable Format, the file format Linux uses for executables and shared objects. Before running an IPA module, libcamera reads the ipaModuleInfo symbol from this format to check its identification data.
- <a id="d2-term-encoded"></a>**ENCODED**: A GstVideoFormat value for compressed video whose pixel layout is not directly described. In this chapter, no video pool for copying is created for an ENCODED format, even if the strides differ.
- <a id="d2-term-enobufs"></a>**ENOBUFS**: An error code meaning that there is not enough buffer space. In the request submission step of this chapter, it is returned as a negative value when a buffer cannot be obtained from a pool and the request is not submitted. Completed request processing also uses it to mean that there is no further completed request ready to process.
- <a id="d2-term-enodev"></a>**ENODEV**: In Camera::queueRequest, -ENODEV is returned when the camera is disconnected. The function checks for disconnection before checking the Running state, so first check the camera connection when you receive this error.  
  Related · [EACCES](#d2-term-eacces) · [Hotplug](#d2-term-hotplug)  
  Code · `Camera::queueRequest`
- <a id="d2-term-enoent"></a>**ENOENT**: ENOENT is an error code indicating that something required could not be found or obtained. It is returned when a request has no matching buffer, when there is no buffer cache or free buffer index, and when RkISP1CameraData::loadIPA receives no IPA proxy.
- <a id="d2-term-enolink"></a>**ENOLINK**: The negative error value that `MediaPipeline::init` returns when it finds no path to the target device.
- <a id="d2-term-enomem"></a>**ENOMEM**: An error code indicating that the required memory or buffers could not be obtained.
- <a id="d2-term-enotty"></a>**ENOTTY**: ENOTTY is the error the compatibility layer returns for an ioctl request it does not support.
- <a id="d2-term-enuminput"></a>**ENUMINPUT**: In this compatibility layer, ENUMINPUT (VIDIOC_ENUMINPUT) reports only one input, at index 0, with the camera type (V4L2_INPUT_TYPE_CAMERA) and the QUERYCAP card value as its name, and fails with EINVAL for any other index.
- <a id="d2-term-환경-변수"></a>**Environment Variable**: A setting passed to a program as a name and a value when the program is run.
- <a id="d2-term-error"></a>**ERROR**: The ERROR flag marks a returned buffer whose frame has an error and should not be used as a good result.
- <a id="d2-term-eshutdown"></a>**ESHUTDOWN**: An error code indicating that an operation was requested on a target that is stopping.
- <a id="d2-term-eusers"></a>**EUSERS**: EUSERS is what the Android open entry point returns in place of EBUSY, and it does not prove that another process is using the camera.
- <a id="d2-term-이벤트-루프"></a>**Event Loop**: An Event Loop repeatedly takes and processes Events and Messages arriving on a Thread. Deferred deletions assigned to that Thread are not processed automatically while its Event Loop is stopped, so check the shutdown order.  
  Related · [Thread](#d2-term-스레드) · [Deferred Deletion](#d2-term-deferred-deletion)  
  Code · `Thread::exec`
- <a id="d2-term-eventfd"></a>**eventfd**: A Linux fd that produces a read event when a value is written to it. Tests use it as a stand-in for a fence.
- <a id="d2-term-exdev"></a>**EXDEV**: EXDEV is an error code indicating here that a Request was submitted to a Camera other than the one that created it.  
  Related · [Request](#d2-term-request) · [EACCES](#d2-term-eacces)  
  Code · `Camera::queueRequest`
- <a id="d2-term-종료-코드"></a>**Exit Code**: A number that a program returns when it ends. Usually, 0 means that it finished without an error.
- <a id="d2-term-expbuf"></a>**EXPBUF**: EXPBUF is a call that asks for a separate fd so a video buffer can be shared with another component.
- <a id="d2-term-export"></a>**Export**: The operation that exports buffers created by the device as dmabufs so that they can be used elsewhere.
- <a id="d2-term-external"></a>**EXTERNAL**: A facing value indicating that a camera is classified as attached outside the device rather than on its front or back.
- <a id="d2-term-facing"></a>**Facing**: A value indicating whether a camera is reported as front, back, or external.
- <a id="d2-term-factory"></a>**Factory**: An object responsible for creating other objects. In libcamera, registered factories are used to create Pipeline Handlers for devices.
- <a id="d2-term-factory-registration"></a>**Factory Registration**: The state of being on the roster of handlers that can be created. Being on the roster does not mean that a device for the handler has been found.
- <a id="d2-term-fd"></a>**fd**: An fd is a number a program uses to refer to an open file or device.
- <a id="d2-term-fence"></a>**Fence**: A Fence is an Object that wraps a File Descriptor carrying a signal that earlier work has finished. Request::addBuffer() can return -EEXIST when a Fence is already present, so check for one before registering the Buffer again.  
  Related · [ReuseBuffers](#d2-term-reusebuffers) · [FrameBuffer](#d2-term-framebuffer)  
  Code · `Request::addBuffer`
- <a id="d2-term-화각"></a>**Field of View**: Field of View is the extent of the scene a camera captures at one time. The same output size can cover a different area of the scene if a different part of the Sensor is read, so do not judge the captured view by Resolution alone.  
  Related · [Digital Crop](#d2-term-digital-crop) · [Sensor](#d2-term-센서)  
  Code · `SensorConfiguration`
- <a id="d2-term-파일-디스크립터"></a>**File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.  
  Related · [DMA-BUF](#d2-term-dmabuf) · [Fence](#d2-term-fence)  
  Code · `UniqueFD`
- <a id="d2-term-flag"></a>**Flag**: A value or indicator that represents a state or selection.
- <a id="d2-term-flip"></a>**Flip**: Flipping the image horizontally or vertically. Depending on the sensor, this can change the Bayer order.
- <a id="d2-term-형식"></a>**Format**: The size and data representation that must match when devices exchange images. The formats of two connected pads must match before images can flow between them.
- <a id="d2-term-포매터"></a>**Formatter**: A device that adjusts the format of pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- <a id="d2-term-fourcc"></a>**FourCC**: A code that identifies a pixel format with four characters.
- <a id="d2-term-frame"></a>**Frame**: A single image captured by a camera. A sequence of frames forms video.
- <a id="d2-term-frame-completion"></a>**Frame Completion**: The state in which one requested image has finished processing and has been returned to the program.
- <a id="d2-term-frame-length"></a>**Frame Length**: The total length of one frame, in lines. It is the sum of the output height and VBLANK.
- <a id="d2-term-frame-rate"></a>**Frame Rate**: The number of frames captured or delivered per second.
- <a id="d2-term-framebuffer"></a>**FrameBuffer**: A FrameBuffer records the layout of the memory regions (Planes) for one image and the results of capture (Metadata). Check the storage layout and capture result separately: they describe different things.  
  Related · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [FrameMetadata](#d2-term-framemetadata) · [Fence](#d2-term-fence)  
  Code · `FrameBuffer::planes`
- <a id="d2-term-framebuffer-plane"></a>**FrameBuffer::Plane**: FrameBuffer::Plane describes the storage region for one Plane of a Frame using a dmabuf File Descriptor, an Offset, and a Length. When multiple Planes share a dmabuf, their Offsets must differ and the regions defined by their Offsets and Lengths must not overlap.  
  Related · [FrameMetadata::Plane](#d2-term-framemetadata-plane) · [DMA-BUF](#d2-term-dmabuf)  
  Code · `FrameBuffer::planes`
- <a id="d2-term-framebufferallocator"></a>**FrameBufferAllocator**: An optional allocator that creates buffers through the camera when it is difficult for the application to obtain buffers elsewhere.
- <a id="d2-term-framecancelled"></a>**FrameCancelled**: This FrameMetadata status indicates that capture stopped before the Frame completed. The image data and all Metadata fields except status are invalid.  
  Related · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)  
  Code · `FrameMetadata`
- <a id="d2-term-frameerror"></a>**FrameError**: This FrameMetadata status indicates that Frame data is partly or fully corrupted, missing, or otherwise invalid. The status, sequence, and timestamp fields are valid, but other Metadata fields may be invalid.  
  Related · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)  
  Code · `FrameMetadata`
- <a id="d2-term-framemetadata"></a>**FrameMetadata**: FrameMetadata holds a Buffer's completion status, sequence number, timestamp, and Bytes used per Plane. Do not judge a Frame's validity from the Request status alone; check the FrameMetadata status too.  
  Related · [FrameSuccess](#d2-term-framesuccess) · [FrameError](#d2-term-frameerror) · [FrameCancelled](#d2-term-framecancelled) · [FrameStartup](#d2-term-framestartup)  
  Code · `FrameBuffer::metadata`
- <a id="d2-term-framemetadata-plane"></a>**FrameMetadata::Plane**: The bytesused field in FrameMetadata::Plane counts the Bytes occupied by a Plane's data, including Line Padding, and can vary between Frames in a compressed Format. Distinguish it from FrameBuffer::Plane, which describes the storage region, and check both whether the field is valid for the FrameMetadata status and whether the FrameBuffer has been reused or deleted.  
  Related · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [FrameMetadata](#d2-term-framemetadata)  
  Code · `FrameMetadata::planes`
- <a id="d2-term-framestartup"></a>**FrameStartup**: This FrameMetadata status indicates that the Frame was captured while the IPA was in a cold-start or reset phase. All Metadata fields are valid, but applications are advised not to consume the Frame because of its image quality.  
  Related · [FrameMetadata](#d2-term-framemetadata) · [IPA](#d2-term-ipa)  
  Code · `FrameMetadata`
- <a id="d2-term-framesuccess"></a>**FrameSuccess**: This FrameMetadata status indicates that the Frame was captured successfully and contains valid data. All FrameMetadata fields are valid in this state.  
  Related · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)  
  Code · `FrameMetadata`
- <a id="d2-term-framework"></a>**Framework**: A foundation that provides common functionality and structure for building or running software.
- <a id="d2-term-function"></a>**Function**: A named block of code that performs a specific task.
- <a id="d2-term-범용-handler"></a>**Generic Handler**: A pipeline handler that is not for one specific platform, but handles multiple devices that can be treated in the same way, such as USB cameras.
- <a id="d2-term-globalconfiguration"></a>**GlobalConfiguration**: This component reads and manages global libcamera settings, looking for a configuration file in the user location first. It uses only the first file found without merging, and a nonempty Environment Variable for a particular setting can override the file's value.  
  Related · [Environment Variable](#d2-term-환경-변수) · [Preferred Pipeline List](#d2-term-preferred-pipeline-list)  
  Code · `GlobalConfiguration`
- <a id="d2-term-gpu"></a>**GPU**: Graphics Processing Unit: a device that processes many pieces of data in parallel, such as image data. It can perform debayering here, but a gpu setting alone does not prove it was used.
- <a id="d2-term-graph"></a>**Graph**: A structure representing elements and the connections between them.
- <a id="d2-term-hal"></a>**HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- <a id="d2-term-handler"></a>**Handler**: An object responsible for handling a particular device or task. For example, a Pipeline Handler handles device-specific camera operations.
- <a id="d2-term-hardware"></a>**Hardware**: The physical devices that make up a computer or camera.
- <a id="d2-term-하드웨어-리비전"></a>**Hardware Revision**: A value that indicates the hardware version. It is read from the media device, and the format of the value differs from driver to driver.
- <a id="d2-term-hblank"></a>**HBLANK**: The horizontal blanking added after the visible pixels in one line.
- <a id="d2-term-home"></a>**HOME**: An environment variable containing the user's home directory path. Here, HOME/.config is used to look for user configuration when XDG_CONFIG_HOME is undefined.
- <a id="d2-term-hotplug"></a>**Hotplug**: Connecting or disconnecting a device while the system is running.
- <a id="d2-term-id"></a>**ID**: A name or number assigned to distinguish one particular item from others.
- <a id="d2-term-immutable-link"></a>**Immutable Link**: A link whose enabled state cannot be changed from user space.  
  Related · [MEDIA_LNK_FL_ENABLED](#d2-term-media_lnk_fl_enabled)
- <a id="d2-term-import"></a>**Import**: The operation that prepares buffer management so that the device can receive and use existing dmabufs.
- <a id="d2-term-index"></a>**Index**: A number used to identify an item among others. A Buffer Cache uses device buffer indices to manage associated dmabufs and usage status.
- <a id="d2-term-info"></a>**INFO**: A log level for general operational information. Here, Benchmark:INFO specifies the INFO level for the Benchmark category; unlike HOME, it is not an environment variable containing a directory path.
- <a id="d2-term-상속"></a>**Inheritance**: A C++ method of creating a new class that inherits the functionality of an existing class.
- <a id="d2-term-inode"></a>**inode**: A number that identifies a file object. It is used when comparing whether different fds refer to the same object.
- <a id="d2-term-instance"></a>**Instance**: An individual occurrence of a program or object created to run or be used. Multiple libcamera instances may try to access the same device, so device access rights are checked.
- <a id="d2-term-interface"></a>**Interface**: A defined boundary through which components use functions or exchange information.
- <a id="d2-term-내부-pipe"></a>**Internal Pipe**: In RkISP1, the set of devices and links that video data passes through from the Sensor to the ISP. The pipeline handler propagates the Format set on the Sensor along this path to the ISP.
- <a id="d2-term-ioctl"></a>**ioctl**: ioctl is a call a program uses to send setup or control requests to a device.
- <a id="d2-term-ipa"></a>**IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- <a id="d2-term-ipu3"></a>**IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- <a id="d2-term-ipu6"></a>**IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- <a id="d2-term-isi"></a>**ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- <a id="d2-term-isi-채널"></a>**ISI Channel**: A hardware unit inside the ISI that processes video input. The ISI on i.MX8MP has two of them.
- <a id="d2-term-isp"></a>**ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- <a id="d2-term-jea"></a>**JEA**: The CrOS path that EncoderJea uses for JPEG encoding in ChromeOS builds. EncoderJea calls cros::JpegCompressor.
- <a id="d2-term-jpeg"></a>**JPEG**: A compressed image format. In this chapter, it is the still-image output that post-processing encodes from a captured source into the Android destination buffer.
- <a id="d2-term-커널"></a>**Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- <a id="d2-term-lc-compliance"></a>**lc-compliance**: A libcamera command-line program that tests whether a camera behaves as libcamera expects.
- <a id="d2-term-libcamera"></a>**libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- <a id="d2-term-libcamera_log_levels"></a>**LIBCAMERA_LOG_LEVELS**: This Environment Variable sets libcamera Log levels by category. Specifying categories and levels lets you select detailed Logs for troubleshooting.  
  Related · [Environment Variable](#d2-term-환경-변수) · [DEBUG](#d2-term-debug)
- <a id="d2-term-libcamerify"></a>**libcamerify**: libcamerify is a script that runs an app with the V4L2 compatibility layer preloaded.
- <a id="d2-term-library"></a>**Library**: Software that provides reusable functionality to other programs.
- <a id="d2-term-line-length"></a>**Line Length**: The length of one line as processed by the sensor, in pixels. It is the sum of the output width and HBLANK.
- <a id="d2-term-linux"></a>**Linux**: An operating system kernel that manages a computer's devices and resources.
- <a id="d2-term-lockf"></a>**lockf**: A function that places or releases a lock on a file or device. libcamera uses it to prevent multiple libcamera instances from using the same media device together.
- <a id="d2-term-log"></a>**LOG**: A macro that records a message at a given severity, where Fatal severity aborts the process regardless of whether NDEBUG is defined, unlike a debug assertion.  
  Related · [ASSERT](#d2-term-assert) · [NDEBUG](#d2-term-ndebug)
- <a id="d2-term-매크로"></a>**Macro**: A name that expands into tokens according to its definition during preprocessing. Macros are used in C and C++ and can represent values or code fragments, or accept arguments.
- <a id="d2-term-main-path-self-path"></a>**Main Path / Self Path**: The two output paths of the rkisp1 ISP; the formats and sizes each can accept may differ.
- <a id="d2-term-mapping"></a>**Mapping**: Connecting a Buffer so that a program or an output device can use it. For example, when cam saves to a file, it maps the Buffer to a memory address of the program so that its contents can be read.
- <a id="d2-term-match"></a>**match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- <a id="d2-term-media-bus-code"></a>**Media Bus Code**: A value representing the data format exchanged between a sensor and hardware blocks.
- <a id="d2-term-media-device"></a>**Media Device**: A Linux device that exposes media components and their connections.
- <a id="d2-term-media-entity"></a>**Media Entity**: A building block of the graph of a media device.
- <a id="d2-term-media-graph"></a>**Media Graph**: A graph showing how the devices, pads and links that make up a camera are connected.
- <a id="d2-term-media-link"></a>**Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- <a id="d2-term-media_lnk_fl_enabled"></a>**MEDIA_LNK_FL_ENABLED**: This Flag indicates that a Media Link is enabled. It can be checked when configuring an image path to see whether the Link is active.  
  Related · [Media Link](#d2-term-media-link) · [Flag](#d2-term-flag)  
  Code · `MediaLink::setEnabled`
- <a id="d2-term-mediadevice"></a>**MediaDevice**: An object that represents one kernel media device inside libcamera.
- <a id="d2-term-memory"></a>**Memory**: Space where programs and devices store data and values needed for their work. Video buffer memory holds image data and can be shared between devices and processes through dmabuf.
- <a id="d2-term-meson"></a>**Meson**: A build tool that configures how source code is turned into executables and libraries. libcamera uses this tool to build and to run tests.
- <a id="d2-term-message"></a>**Message**: Information passed between programs or components.
- <a id="d2-term-metadata"></a>**Metadata**: Information associated with image data, rather than the image data itself. It can include capture time or a frame's processing status.
- <a id="d2-term-mipi"></a>**MIPI**: An industry organization that defines connection standards between components of mobile devices, such as cameras and displays. The name is also used to refer to the standards it defines.
- <a id="d2-term-mmap"></a>**MMAP**: A memory method that uses buffers allocated by the V4L2 driver.
- <a id="d2-term-mode"></a>**Mode**: A set of conditions or a way in which a device or program operates.
- <a id="d2-term-module"></a>**Module**: A software component organized around a particular function.
- <a id="d2-term-mutex"></a>**Mutex**: A synchronization mechanism that prevents multiple threads from accessing a protected resource simultaneously.
- <a id="d2-term-ndebug"></a>**NDEBUG**: A build macro that, when defined, disables ASSERT debug checks but does not disable the Fatal abort behavior of LOG.  
  Related · [ASSERT](#d2-term-assert) · [LOG](#d2-term-log)
- <a id="d2-term-node"></a>**Node**: An element in a graph of connections. A device node can also mean an operating system access point for a device.
- <a id="d2-term-not_present"></a>**NOT_PRESENT**: A status value that tells the framework a camera is gone.
- <a id="d2-term-null"></a>**null**: An expression indicating the absence of a value or reference.
- <a id="d2-term-nv12"></a>**NV12**: This YUV 4:2:0 Pixel Format divides luminance and interleaved Cb and Cr chroma into two logical Planes. Chroma is subsampled horizontally and vertically, and the Planes' storage arrangement in the actual Buffer must be checked separately.  
  Related · [Pixel Format](#d2-term-pixel-format) · [YUV](#d2-term-yuv)  
  Code · `StreamConfiguration`
- <a id="d2-term-nxp"></a>**NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- <a id="d2-term-object"></a>**Object**: A program component that combines data with operations on that data. For example, a video device object represents a V4L2 video device.
- <a id="d2-term-offset"></a>**Offset**: The distance from a reference position to a particular position, usually expressed in bytes for a buffer.
- <a id="d2-term-ok"></a>**OK**: The Android result buffer status CAMERA3_BUFFER_STATUS_OK. It means the adapter recorded the buffer as successful, not that its data is guaranteed to be intact.
- <a id="d2-term-open-source"></a>**Open Source**: An approach that makes source code available for use and modification under a license.
- <a id="d2-term-packing"></a>**Packing**: The way pixel values are stored in memory. There is a method that stores bits contiguously without gaps, a method that stores them compressed, and a method that does not pack them together. Even with the same bit depth, the data layout differs if this method differs.
- <a id="d2-term-pad"></a>**Pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- <a id="d2-term-parameter"></a>**Parameter**: A value that describes an operating condition or setting.
- <a id="d2-term-params"></a>**params**: A device node that passes processing settings to the ISP of RkISP1.
- <a id="d2-term-params-block"></a>**Params Block**: A group of processing settings passed to the ISP of RkISP1, divided by function. The kinds of groups the driver supports can differ.
- <a id="d2-term-pipe"></a>**Pipe**: A channel that carries data from one place to another.
- <a id="d2-term-pipeline"></a>**Pipeline**: The flow of image data from a sensor through devices that process and deliver it. In libcamera, a Pipeline Handler manages this flow for a particular device.
- <a id="d2-term-pipeline-handler"></a>**Pipeline Handler**: A Pipeline Handler is an Object responsible for device-specific processing. For example, PipelineHandlerUVC handles UVC cameras, so start with the Handler for the device you are investigating.  
  Related · [Factory Registration](#d2-term-factory-registration) · [REGISTER_PIPELINE_HANDLER](#d2-term-register_pipeline_handler)  
  Code · `PipelineHandler::match`
- <a id="d2-term-pisp"></a>**PiSP**: The name of the image processing hardware used in Raspberry Pi 5. libcamera handles it with a pipeline handler separate from the one for the VC4 family.
- <a id="d2-term-pixel"></a>**Pixel**: A small unit of an image that represents color or brightness at a position.
- <a id="d2-term-pixel-array"></a>**Pixel Array**: The grid of all pixels placed on the sensor. It also includes pixels that are not used for the image.
- <a id="d2-term-pixel-format"></a>**Pixel Format**: A Pixel Format describes how an image's Pixel values are represented as data. It affects how color components are arranged in Buffer Planes, so do not assume a Memory layout from the image size alone.  
  Related · [YUYV](#d2-term-yuyv) · [NV12](#d2-term-nv12)  
  Code · `StreamConfiguration`
- <a id="d2-term-pixel-rate"></a>**Pixel Rate**: The number of pixels per second used to calculate sensor output timing.
- <a id="d2-term-plane"></a>**Plane**: One memory region that holds part of the data of a single image frame. A Format that stores brightness and color in separate regions has more than one plane.
- <a id="d2-term-플랫폼"></a>**Platform**: A term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- <a id="d2-term-pointer"></a>**Pointer**: A value that points to an object in memory. A null Stream pointer, for example, points to no object.
- <a id="d2-term-ppm"></a>**PPM**: Portable Pixmap: a simple color image file format that stores RGB pixel values after a short text header.
- <a id="d2-term-preferred-pipeline-list"></a>**Preferred Pipeline List**: A setting that defines the names and order of the handlers to try. If it has a value, handlers outside the list are not tried.
- <a id="d2-term-present"></a>**PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- <a id="d2-term-프로세스"></a>**Process**: A single running program. If you run the same program twice, there are also two processes.
- <a id="d2-term-qbuf"></a>**QBUF**: A V4L2 operation that queues a Buffer, which the compatibility layer attaches to a Request and either submits immediately or holds until streaming starts.  
  Related · [V4L2](#d2-term-v4l2) · [STREAMON](#d2-term-streamon)
- <a id="d2-term-querybuf"></a>**QUERYBUF**: QUERYBUF is a call that reports a buffer's length, offset, and state.
- <a id="d2-term-querycap"></a>**QUERYCAP**: QUERYCAP is a call that reports a device's driver name and capabilities.
- <a id="d2-term-queryctrl"></a>**QUERYCTRL**: QUERYCTRL (VIDIOC_QUERYCTRL) is the V4L2 ioctl for querying control information, but it is not on this compatibility layer's supported list, so calling it on a camera fd opened through the layer fails with ENOTTY.
- <a id="d2-term-queue"></a>**Queue**: A collection of items waiting to be processed. For example, a buffer queued to a device can be used to process image data.
- <a id="d2-term-queueing"></a>**Queueing**: The act of placing an item in a queue for processing.
- <a id="d2-term-raw"></a>**RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- <a id="d2-term-reentrancy"></a>**Reentrancy**: Reentrancy occurs when execution enters the same Function or another Function of the same Object before an earlier operation has finished. For example, if CameraHalManager calls a Callback while holding a Mutex and the Callback calls open or getCameraInfo on the same Manager, it can deadlock while waiting for that Mutex.  
  Related · [Mutex](#d2-term-mutex) · [Deadlock](#d2-term-deadlock) · [Callback](#d2-term-callback)  
  Code · `CameraHalManager::open`
- <a id="d2-term-register"></a>**Register**: A small hardware storage location that holds a device setting or status value.
- <a id="d2-term-register_pipeline_handler"></a>**REGISTER_PIPELINE_HANDLER**: This Macro registers a Pipeline Handler implementation with libcamera. Registering a new implementation adds its creation Factory to the list.  
  Related · [Pipeline Handler](#d2-term-pipeline-handler) · [Factory Registration](#d2-term-factory-registration)  
  Code · `PipelineHandler`
- <a id="d2-term-정규식"></a>**Regular Expression**: A notation that uses symbols to describe the shape of the strings you want to find.
- <a id="d2-term-release-release"></a>**Release (release)**: The stage in which the acquired right of use is handed back.
- <a id="d2-term-reqbufs"></a>**REQBUFS**: REQBUFS is a call that requests video buffers, or asks to release them when the count is zero.
- <a id="d2-term-request"></a>**Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.  
  Related · [Stream](#d2-term-stream) · [FrameBuffer](#d2-term-framebuffer) · [RequestComplete](#d2-term-requestcomplete) · [RequestCancelled](#d2-term-requestcancelled)  
  Code · `Camera::queueRequest`
- <a id="d2-term-requestcancelled"></a>**RequestCancelled**: This status indicates that a Request completed after being cancelled because capture stopped. If any associated Buffer was cancelled, the completed Request receives this status instead of RequestComplete.  
  Related · [RequestComplete](#d2-term-requestcomplete) · [FrameCancelled](#d2-term-framecancelled)  
  Code · `Request::status`
- <a id="d2-term-requestcomplete"></a>**RequestComplete**: This status indicates that Request processing completed without a cancelled Buffer. It does not guarantee valid image data, so the status of each Frame must be checked.  
  Related · [FrameMetadata](#d2-term-framemetadata) · [FrameError](#d2-term-frameerror)  
  Code · `Request::status`
- <a id="d2-term-requeueing"></a>**Requeueing**: The act of placing a processed item back in a queue for reuse.
- <a id="d2-term-resizer"></a>**Resizer**: A device on an output path of RkISP1 that crops or resizes the video sent by the ISP. It sits in front of the video node that receives the video. Some chips, such as i.MX8MP, do not support cropping here.
- <a id="d2-term-resolution"></a>**Resolution**: The width and height of an image expressed in pixels.
- <a id="d2-term-자원-비용"></a>**Resource Cost**: An estimate, from 0 to 100, of how much of the shared hardware is taken up when a camera is used. A larger value means more use. The HAL reports it for each camera. If the sum for cameras that are not reported as conflicting devices is 100 or less, Android considers that they can be opened at the same time.
- <a id="d2-term-reusebuffers"></a>**ReuseBuffers**: This option retains Buffers previously added with addBuffer() when reusing a Request. Fences are not reused and may remain attached to Buffers after cancellation, so this option should not be used when Fences are used.  
  Related · [Request](#d2-term-request) · [Fence](#d2-term-fence)  
  Code · `Request::reuse`
- <a id="d2-term-rgb"></a>**RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- <a id="d2-term-rk3399"></a>**RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- <a id="d2-term-rkisp1"></a>**RkISP1**: The name of the ISP found in, for example, some Rockchip chips, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- <a id="d2-term-root-권한"></a>**Root Privileges**: The highest administrator privilege on Linux, which can change every setting and device on the system.
- <a id="d2-term-route"></a>**Route**: A configuration that connects a stream on a sink pad to a stream on a source pad within a subdevice. A route configured for use is called an active route.
- <a id="d2-term-s_fmt"></a>**S_FMT**: A V4L2 operation that sets the video format, which the compatibility layer checks and then applies through the Camera configure() function.  
  Related · [V4L2](#d2-term-v4l2) · [Format](#d2-term-형식)
- <a id="d2-term-scalercropmaximum"></a>**ScalerCropMaximum**: This Camera property describes the maximum rectangle in the Sensor's active pixel array that can be used for controls::ScalerCrop. It is valid only after successful Camera configuration and may change when a new configuration is applied.  
  Related · [Digital Crop](#d2-term-digital-crop) · [Sensor](#d2-term-센서)  
  Code · `properties::ScalerCropMaximum`
- <a id="d2-term-sdd"></a>**SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.
- <a id="d2-term-보안-실행-환경"></a>**Secure Execution Environment**: A state in which Linux restricts some features for security, such as when an executable runs with higher privileges than the user who ran it. In this state, libcamera may not read some environment variables. In environments that do not check for this state, such as Android, it reads them as usual.
- <a id="d2-term-selection-api"></a>**Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- <a id="d2-term-센서"></a>**Sensor**: A component that receives light, converts it into pixel values, and outputs image data.  
  Related · [SensorTimestamp](#d2-term-sensortimestamp) · [SensorConfiguration](#d2-term-sensorconfiguration)
- <a id="d2-term-sensorconfiguration"></a>**SensorConfiguration**: A set of settings with which an application specifies the sensor's bit depth, crop, downscaling method, and output size.  
  Related · [Sensor](#d2-term-센서) · [ScalerCropMaximum](#d2-term-scalercropmaximum)
- <a id="d2-term-sensortimestamp"></a>**SensorTimestamp**: This value is returned in Metadata and represents the time when the first row of the Sensor's active pixel array is exposed. It is expressed in nanoseconds since system boot, and may be invalid if copied from the timestamp of a cancelled Buffer.  
  Related · [Metadata](#d2-term-metadata) · [Sensor](#d2-term-센서)  
  Code · `Request::metadata`
- <a id="d2-term-공유-포인터"></a>**Shared Pointer**: A Shared Pointer is a C++ tool for sharing ownership of an Object. The Object remains alive while a shared owner exists, and its deleter runs when the last owner is gone, so check for retained Shared Pointers if an Object lives longer than expected.  
  Related · [Weak Reference](#d2-term-weak-reference) · [std::unique_ptr](#d2-term-std-unique_ptr)  
  Code · `std::shared_ptr`
- <a id="d2-term-signal"></a>**Signal**: A mechanism that notifies connected slots when an event occurs.
- <a id="d2-term-sink"></a>**Sink**: The receiving side of data flow. In a media graph, a sink pad is a connection point where data enters.
- <a id="d2-term-sink-pad"></a>**Sink Pad**: A connection point where image data enters a device. A Link connects an upstream device's Source Pad to a downstream device's Sink Pad.
- <a id="d2-term-skip"></a>**SKIP**: If a test result is marked skipped (SKIP), it is neither a pass nor a failure. Do not use a skipped test as verification evidence for any behavior.
- <a id="d2-term-skipping"></a>**Skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- <a id="d2-term-slot"></a>**Slot**: A function or action called when a connected signal is emitted.
- <a id="d2-term-soc"></a>**SoC**: A component that brings several functions, such as a processor, an ISP, and video input devices, together on a single chip. It is short for System on Chip.
- <a id="d2-term-software"></a>**Software**: Programs that run on hardware to perform tasks.
- <a id="d2-term-source-pad"></a>**Source Pad**: A connection point where image data leaves a device. A Link can carry data from it to the next device's Sink Pad.
- <a id="d2-term-stats"></a>**stats**: A device node that receives the image statistics produced by the ISP of RkISP1. The IPA looks at these statistics and calculates the next setting values.
- <a id="d2-term-std-move"></a>**std::move**: A cast that turns an object into one that can be moved from. It does not perform the move by itself.
- <a id="d2-term-std-unique_ptr"></a>**std::unique_ptr**: A C++ smart pointer that solely owns one object.
- <a id="d2-term-stream"></a>**Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.  
  Related · [StreamConfiguration](#d2-term-streamconfiguration) · [Request](#d2-term-request)  
  Code · `Camera::generateConfiguration`
- <a id="d2-term-streamconfiguration"></a>**StreamConfiguration**: This structure holds configuration parameters for one video Stream. Its Pixel Format, size, stride, frameSize, and bufferCount help identify the applied settings and required Buffer configuration.  
  Related · [Stream](#d2-term-stream) · [CameraConfiguration](#d2-term-cameraconfiguration)  
  Code · `StreamConfiguration`
- <a id="d2-term-streaming"></a>**Streaming**: The continuous transfer of data, such as video.
- <a id="d2-term-streamoff"></a>**STREAMOFF**: STREAMOFF is a call that asks video streaming to stop.
- <a id="d2-term-streamon"></a>**STREAMON**: A V4L2 operation that starts video streaming, for which the compatibility layer starts the Camera and then submits pending Requests.  
  Related · [QBUF](#d2-term-qbuf) · [Request](#d2-term-request)
- <a id="d2-term-streamrole"></a>**StreamRole**: A value stating the intended use, such as preview, recording, still image, or Raw.  
  Related · [StreamConfiguration](#d2-term-streamconfiguration)
- <a id="d2-term-stride"></a>**Stride**: The number of bytes in memory from the start of one image line to the start of the next.
- <a id="d2-term-struct"></a>**Struct**: A data type that groups related values together.
- <a id="d2-term-subdev"></a>**subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- <a id="d2-term-subdev-stream"></a>**Subdev Stream**: A unit that distinguishes a data flow passing through one pad of a subdev. It refers to a pad number and a stream number together.
- <a id="d2-term-sync_file"></a>**sync_file**: This is how the Linux Kernel passes a fence as an fd.
- <a id="d2-term-systemdevices"></a>**SystemDevices**: This property contains the major and minor numbers of system devices used by a Camera. The V4L2 compatibility layer uses these numbers to map Device Nodes to Cameras, and multiple Cameras may report the same device.  
  Related · [Device Node](#d2-term-device-node) · [V4L2](#d2-term-v4l2)  
  Code · `CameraManager`
- <a id="d2-term-스레드"></a>**Thread**: A flow of execution within a process that runs tasks in order. One process can have several of them.
- <a id="d2-term-tiff"></a>**TIFF**: Tag Image File Format: a file format that stores image data and its properties in a tagged structure and serves as the basis for DNG.
- <a id="d2-term-timeout"></a>**Timeout**: The situation in which a set waiting time passes and expires.
- <a id="d2-term-transform"></a>**Transform**: A transform to apply to the image orientation, such as rotation or flipping.
- <a id="d2-term-tryformat"></a>**TryFormat**: A configuration mode that tries which format a subdev accepts without changing the active state.  
  Related · [ActiveFormat](#d2-term-activeformat)
- <a id="d2-term-tuning-file"></a>**Tuning File**: A file containing values that tune image processing for a particular sensor and platform.
- <a id="d2-term-udev"></a>**udev**: A system component on Linux that detects when devices are connected or disconnected and manages the nodes used to access them. libcamera uses it to find devices and to be notified of changes.
- <a id="d2-term-unbind"></a>**unbind**: Disconnecting a device from its Kernel driver. The Hotplug test uses this operation instead of physically unplugging the camera.
- <a id="d2-term-uniquefd"></a>**UniqueFD**: An object that solely owns one fd and closes it when destroyed.
- <a id="d2-term-usb"></a>**USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- <a id="d2-term-userptr"></a>**USERPTR**: USERPTR is a method that uses app-provided memory for video buffers, and this compatibility layer does not support it.
- <a id="d2-term-uvc"></a>**UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- <a id="d2-term-v4l2"></a>**V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.  
  Related · [V4L2 Control](#d2-term-v4l2-control) · [Device Node](#d2-term-device-node)
- <a id="d2-term-v4l2-control"></a>**V4L2 Control**: A V4L2 item for reading or changing a driver setting such as exposure or gain.
- <a id="d2-term-v4l2_colorspace_default"></a>**V4L2_COLORSPACE_DEFAULT**: This V4L2 value represents a default Color Space. When a Subdevice returns it, libcamera represents the Color Space as unspecified.  
  Related · [V4L2](#d2-term-v4l2) · [Color Space](#d2-term-color-space)  
  Code · `V4L2Subdevice::getFormat`
- <a id="d2-term-variable"></a>**Variable**: A named location used to store and refer to a value in a program.
- <a id="d2-term-vblank"></a>**VBLANK**: The vertical blanking added after the visible lines in one frame.
- <a id="d2-term-vc4"></a>**VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- <a id="d2-term-video-node"></a>**Video Node**: A V4L2 device node that a program opens to exchange video data.
- <a id="d2-term-vimc"></a>**vimc**: A virtual media driver used for testing without a physical camera.
- <a id="d2-term-virtual-function"></a>**Virtual Function**: A function declared in a base class whose behavior can be overridden in a derived class.
- <a id="d2-term-weak-reference"></a>**Weak Reference**: A Weak Reference points to an Object without extending its lifetime. The Object can disappear when no strong references remain, so do not assume it is still alive merely because a Weak Reference exists.  
  Related · [Shared Pointer](#d2-term-공유-포인터)  
  Code · `std::weak_ptr`
- <a id="d2-term-xdg_config_home"></a>**XDG_CONFIG_HOME**: This Environment Variable specifies the user's configuration directory. If it is present, libcamera uses its value as the user configuration location; otherwise, it derives the location from HOME.  
  Related · [Environment Variable](#d2-term-환경-변수) · [libcamera](#d2-term-libcamera)  
  Code · `GlobalConfiguration::load`
- <a id="d2-term-yuv"></a>**YUV**: A way of representing image color as one brightness component and two color difference components.
- <a id="d2-term-yuyv"></a>**YUYV**: This YUV 4:2:2 Pixel Format stores luminance and chroma together in one logical Plane, with each pair of Pixels sharing a chroma pair. Because Pixels are grouped in pairs, the final group of an odd-width image needs a padded luminance sample.  
  Related · [Pixel Format](#d2-term-pixel-format) · [YUV](#d2-term-yuv)

<a id="doc-3"></a>

For Vendors

# Product Structure and First Frame

Review copy

English translation · human review pending. Review states below refer to the Korean source.

An app uses libcamera to find and acquire a camera, configure streams, and submit Requests to receive video. A Pipeline Handler handles device-specific processing. `CameraSensorHelper` and tuning files support sensor-specific gain conversion and image quality tuning.

For a new board, rather than building everything from scratch, first check whether an existing Handler and Sensor support can cover the target device, then extend whatever is missing.

`CameraManager` maintains the camera list. If it is empty, check the kernel driver and device permissions. Check which handlers were built and whether `pipelines_match_list` restricts which ones run. A nonempty list excludes even built-in handlers that it does not name.

For the first run, check the list with cam -l, attempt acquisition and default configuration with cam -c 1, and then check for the completion line of a single frame with cam -c 1 `--capture=1`.

The first completion line shows only that one Request was processed without being cancelled, so check image content, on-screen display, and continuous capture separately.

[From Camera Discovery to Capture Start · Camera register](#d1-fig-discovery) · [cam -l startup and list results](#d3-fig-empty-list-verdict)

- [New boards, handlers, and IPA](#doc-4) — This chapter covers when a handler is tried and registers cameras on a new board, and what to check when implementing and deploying a vendor IPA.
- [Sensor connection and tuning](#doc-5) — Find the information a Sensor Driver must provide and where to implement gain conversion.
- [Output combinations and Streams](#doc-6) — Determine whether the output combination your product needs passes validation and application.
- [External Buffers and Fences](#doc-7) — Connect external Buffers and decide Fence responsibilities and how to reclaim them after expiry.
- [Request handling and recovery](#doc-8) — Distinguish acceptance from completion and define the conditions for resuming after a stop or configuration failure.
- [Android notification and opening](#doc-9) — Test connection notification and successful opening separately on Android and decide how to handle failures.
- [V4L2 App Connection](#doc-10) — Covers the call sites to check first, the normal sequence, release, and error checks when connecting an existing V4L2 application through libcamerify.

[Camera discovery](#doc-11)

## Roles of cam, camera manager and handlers

libcamera is an open source library for working with cameras on Linux, Android, and other platforms. It provides an API, a common interface through which programs request functionality. The kernel, the core of the operating system, controls the hardware through device-specific drivers.

In libcamera, a pipeline handler handles device-specific processing. Below, it is called a handler. The step in which it finds a device to manage and tries to set up a camera is called matching.

`cam` is a command-line program for querying and testing cameras with libcamera. `cam` first starts the camera manager (`CameraManager`), which discovers devices and manages the camera list. `cam` then retrieves and prints the list as it stands at the time of the query.

If a camera appears in the list, select that camera and acquire it. Acquisition is the step of obtaining the right to use the camera. Then configure how to receive images, and receive frames. A frame is a single image.

### Camera Discovery Responsibilities

> Camera Discovery Responsibilities  
> Responsibility  
> Responsibility  
> handler  
> Camera manager  
> cam  
> Starts and lists cameras  
> Handles each device  
> The connections show the division of responsibilities described here  
> rather than call order.  
> v3 · handler  
> v2 · Camera manager  
> v1 · cam  
> v1 → v2 · Starts and lists cameras  
> v2 → v3 · Handles each device

## <a id="d3-first-success-boundaries"></a>Success criteria for listing, acquisition and frames

Here, you judge whether you have reached first success. First success means the following: **At least one camera appears in the list, acquisition succeeds, and one frame is completed**. Success in an earlier step does not guarantee success in the next step, so the three steps must be recorded separately.

After acquiring the camera, configure the session to receive video from it. This creates default settings for a stream, an output through which the camera sends video.

The columns of the table below are, in order, the step, the command to run, and the sign of success. In the command, `-c 1` means that camera number 1 is selected, and `--capture=1` means that 1 frame is captured.

| Stage | How to check | Success signal |
| --- | --- | --- |
| 1. List | `cam -l` | A numbered camera entry |
| 2. Acquisition | `cam -c 1` | Successful acquisition |
| 3. Frame | `cam -c 1 --capture=1` | Completion line for 1 frame |

If the list is empty, do not proceed to the capture stage.

### Messages separating acquisition from configuration failure

`cam -c 1` selects a camera and then attempts acquisition and default configuration. When you use the API directly in a program, success means that the acquisition function `acquire()` returns 0. `cam` has no message that reports only a successful acquisition, so use the following messages to tell them apart.

- `Using camera … as cam0` means that both acquisition and session configuration succeeded. `cam0` is the name that `cam` gives to the camera it selected first.
- `Failed to get default stream configuration` means that acquisition succeeded and session configuration failed. In this case, record step 2 split as "acquisition succeeded, configuration failed".

`Using camera …` is printed when the object that holds the configuration is ready. This output does not mean that the configuration was applied to the camera or that a frame was received.

`CameraSession` in the diagram below is an object that `cam` creates to select, acquire, and configure one camera. An ID is a name or number that distinguishes one camera from among several.

### cam -c 1 selection, acquisition and configuration

These are branches selected according to a condition, not concurrent execution.

> cam -c 1 selection, acquisition and configuration  
> CameraSession · Lookup by number or ID  
> ID if number lookup fails  
> No object  
> Object found  
> CameraSession · Selection  
> failure message  
> `acquire()` not called  
> CameraSession · Call to  
> `acquire()`  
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
> v1 · CameraSession · Lookup by number or ID  
> v1 → v2 · No object  
> v1 → v3 · Object found  
> v2 · CameraSession · Selection failure message  
> v3 · CameraSession · Call to `acquire()`  
> v3 → v4 · Acquisition failed  
> v3 → v5 · Acquired, config failed  
> v3 → v6 · Acquired, config succeeded  
> v4 · CameraSession · Acquire failure message  
> v5 · CameraSession · Config failure message  
> v6 · CamApp · Using camera message

### Completion line for a captured frame

In capture, you put a unit of work called a request into the camera. A request holds a Buffer, which is memory for holding video, and setting values.

In step 3, run `cam -c 1 --capture=1` and check that a completion line appears. A completion line has the following form.

```
<seconds>.<6-digit microseconds> (<fps> fps) cam0-stream0 seq: <6-digit number> bytesused: <byte count>
```

The number of bytes follows `bytesused:`. A plane is one of the memory regions that the data of a single image is divided into. If there are several planes, the byte counts are separated by `/`.

`cam0: Capture 1 frames` is a notice that capture has started, so do not count it as a completion line. Do not count a cancelled request (`RequestCancelled`) as a completed frame either.

Capture can fail to start even if session configuration succeeds. A completion line may also fail to appear even after capture has started. Record these two cases according to the observed results. If the start message is not followed by a completion line, record the wait time. Check application logs for acceptance of the request, then look for its completion notification and check for cancellation.

### Limits of completion and failure messages

The first completion line shows only that 1 request completed without being cancelled and that `cam` processed it. It does not show whether the image content is correct. It also does not show whether saving to a file, displaying on screen, or continuous capture succeeded. The code that produces this output does not check the buffer's error status either.

`Failed to create camera session` alone does not tell you which step failed: selection, acquisition, or configuration. Therefore, you also need to check the surrounding cause messages in the full output.

In execution order, the cause message comes first. However, `cam` sends messages through two output streams, `cerr` and `cout`. If you collect the two streams together, the order may appear to be different.

## Documented handler coverage by device

Here we determine **whether there is a handler to take on the target device**. libcamera leaves the processing that differs between devices to a handler, so check this first when you evaluate adoption.

A Dedicated handler is a handler made separately for a specific hardware platform. A platform refers collectively to the chip and board that will use the camera, and the drivers that run on them. A Generic handler takes charge of multiple devices that can be handled in the same way.

Find the name of your target device in the table below. The first column is the category, the second column is the targets listed in the official documentation, and the third column is the judgment.

The English names in the second column refer to companies, chips, boards, image processing hardware, and so on. For example, IPU3 and IPU6 are hardware that processes camera image signals on some Intel platforms. USB Video Class is a standard that defines how video devices such as webcams communicate with a computer over a USB connection. `uvcvideo` and `simple` in parentheses are the names of the processing that is responsible for the corresponding target.

| Category | Targets listed in the official documentation | Judgment |
| --- | --- | --- |
| Dedicated handler | Arm Mali-C55, Intel IPU3, NXP i.MX8MP, Raspberry Pi 3·4·Zero, Rockchip RK3399 | Verify on the actual device. |
| Generic handler | USB Video Class cameras (`uvcvideo`), i.MX7, IPU6 and Allwinner Sun6i (`simple`) | Verify on the actual device. |
| Not listed | Targets not named above | **Further verification** is required. |

Even if the name of a candidate device for adoption does not appear in the table, do not rule it out right away. Classify such a device as one that needs further checking.

To confirm whether a device is supported, you need to check the following conditions together. A build is the process of turning source code into executables and libraries, or the result of that process.

1. Check that the target device and its kernel driver are present on the system.
2. Check that your build includes the corresponding handler.
3. Check whether there is a setting (`pipelines_match_list`) that restricts which handlers are tried. If this setting has a value, handlers outside the list are not tried.
4. Check that the account running the program can access the device.

Being listed in the documentation does not guarantee that a particular device works. `vimc` is a virtual driver used for testing without a real camera, so keep it separate from product support targets. Success with `vimc` does not prove that real hardware is supported. Success through libcamerify applies to that compatibility path; separately verify native direct acquisition and the first frame in the product.

## Empty list versus unsupported device

An empty `cam -l` list alone **does not establish that the device is unsupported**.

To check, run `cam -l`, which requests the camera list. If all is normal, numbered camera entries appear under the heading `Available cameras:`. If the list is empty, there are no entries under the heading, as follows.

```
Available cameras:
```

The example above is the list portion, without the log lines.

In this example the manager started and the program exited with code 0. No cameras were registered at the time of the query.

`CamApp` in the figure below is the part that takes care of running the `cam` program. The calling thread is the flow of execution that requests the start and the query. `start()` is the function that starts the camera manager.

### <a id="d3-fig-empty-list-verdict"></a>cam -l startup and list results

These are conditional branches, not concurrent execution. The list can be empty even when startup succeeds, and this diagram does not show why it is empty.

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

Check the device connection, then compare the handlers included in the build with those actually tried. · [Compare exit codes and camera IDs](#d4-same-exit-code)

## Follow-up actions by observed output

Here, you decide what to do next according to the output you observed.

First, check the list again while recording detailed logs. `LIBCAMERA_LOG_LEVELS` in the command below is a value that sets the log level of libcamera. `DEBUG` is a level that records even internal behavior in detail so that you can find the cause.

```
LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l
```

Find what you observed in the table's left column and follow the action in the right column. Press Ctrl-C to stop `cam`.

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
| `Failed to start camera session` is printed. Check the full output, before and after this message, for cause messages such as `Can't allocate buffers`, `Can't create request`, `Can't set buffer for request`, `Failed to start capture`, and `Can't queue request`. | Record it as "acquisition and session configuration succeeded, stage 3 failed", and preserve the full output including the cause messages. |
| After `cam0: Capture 1 frames` is printed, the program does not finish and no completion line appears, or you press Ctrl-C and `Exiting` is printed. | Record it as "frame not completed", together with the waiting time chosen by the tester. Do not regard exit code 0 after ending with Ctrl-C as success. |
| A completion line containing `seq:` and `bytesused:` is printed. | Record it as completion of one frame. A cancelled request does not count as a frame completion. |

When you ask about support, send the following materials with your inquiry.

- Command run
- Full output
- Exit code
- Device model
- Handlers included in the build

The order of checks above is a suggestion for narrowing down the cause. It is not a table for determining the cause.

## <a id="d3-vendor-save-test"></a>Integration language, version, and save test

When choosing the integration language, also pin the libcamera version to be used. The declared version of the examined source is 0.8.0, and ABI and API compatibility between releases is not guaranteed.

Run each save test in a new folder whose name does not collide with an earlier one. The command below does not run the capture if the folder cannot be created. Choose the camera number and folder name to suit the target environment.

mkdir cam-save-test-01 && cam -c 1 `--capture=1` `--file=cam-save-test-01/frame-`#.bin

Do not judge a pass from the completion line and exit code alone. Check that the error output has no messages about opening, writing or size, that a file was created for each stream, and that its size matches the sum of the bytesused values of its planes. Finally, interpret the file with the configured resolution and pixel format and check the content. If any item does not match, record it as a save failure and investigate the cause.

| Integration method | Confirmed facts | Decision to make |
| --- | --- | --- |
| C++ | libcamera is built with C++20 | Version pinning, plus rebuild and revalidation on upgrade |
| Python | Bindings are a work in progress and the API may change; completed Requests are received through eventfd and get_ready_requests | Version pinning, plus completion handling and save verification |

[cam calls and file output](#doc-22)

## <a id="d3-vendor-latency-test"></a>Fixed settings and latency acceptance tests

For the first-frame test, the customer should define the measurement start and end, number of repetitions, and product acceptance criteria before testing. For example, the interval can run from the app's capture start request to the app's observation of the first successful frame. Record both timestamps in the app using the same clock, and do not count cancelled or error frames as the first successful frame.

Verify the target product's configuration and actual processing path, then repeat under the same conditions. Do not treat public libcamera results alone as a substitute for internal HAL validation or interpret libcamera as setting product acceptance values. For details on configuration selection and measurement boundaries, refer to the developer document Configuration Precedence and Reproducible Latency Measurement.

| Test item | Record and assessment |
| --- | --- |
| Fixed conditions | Record the product and build, camera, resolution, format, frame rate, input scene, exposure, buffer count, power, and temperature conditions. |
| Configuration check | Record the selected configuration file, relevant environment variables, and evidence used to verify application. |
| Actual path | Verify the requested processing method and actual CPU or EGL path separately. If either cannot be verified, record it as unverified. |
| Measurement interval | Define the app start point and first successful frame observation point, and record the clock and measurement method. |
| Failure separation | Record the counts and causes of configuration errors, cancellations, frame errors, and processing failures separately from successful measurements. |
| Repetition and assessment | Measure the predetermined number of times, retain individual and summary values, and compare them with the product acceptance criteria set by the customer. |

[Settings and latency measurement](#doc-14)

## <a id="d3-vendor-build-impact"></a>Product Version and Build Choices and Change Impact

First, pin the libcamera version, full commit, product patches, and Meson options for the product whose first frame you will check. Record the handlers and IPAs actually included according to the configuration summary and compare them with the contents of the product image. The customer should define product-specific acceptance criteria in advance and compare actual test results against them. If a required check fails or remains unverified, hold adoption, resolve the cause, and retest. This is the customer's product adoption decision, not libcamera policy.

To check whether a product change is reflected in the public project, check commit ancestry on the target public branch and compare patch equivalence when commits differ, as with cherry-picks. To check whether a public change is applied to the product, separately examine the product baseline commit's ancestry and product patches. In both directions, inspect later changes and reverts, and record the result as unverified if the evidence is inconclusive.

| Change | Product action |
| --- | --- |
| API change | Modify and rebuild affected application source, then run tests for the first frame and changed behavior. |
| ABI change | Rebuild affected binaries against the new library, then test linking and execution. |
| Behavior change with API and ABI preserved | Determine whether rebuilding is necessary for the product configuration, then run tests for the first frame and changed behavior. |

[Build, contribution, and code index](#doc-15)

<a id="doc-4"></a>

For Vendors

# Handlers and IPA for new boards

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A pipeline handler manages device-specific control. An image processing algorithm module, or `IPA`, performs image quality calculations. For example, the RkISP1 IPA uses image statistics to calculate exposure. If an existing handler can manage the new board's device, try that handler. If none can, implement and register a class derived from `PipelineHandler`.

To see whether libcamera tried the handler included in the build, first run `LIBCAMERA_LOG_LEVELS=Camera:DEBUG cam -l` in the current environment. Save the log and camera list together, and record the preferred list with `printenv LIBCAMERA_PIPELINES_MATCH_LIST` before changing any settings.

`Found listed` identifies a candidate from the preferred list and `Found registered` one from the full registry. Neither proves camera registration. If the name is missing, check the build and preferred list. If present, check device matching and camera registration next. If names collide, check which implementation the first matching factory creates.

If an existing Handler can take on the target device, set the names and order to try with `LIBCAMERA_PIPELINES_MATCH_LIST` or `pipelines_match_list` in the configuration file. When a list is present, Handlers not on it are not tried.

If no handler can take the device on, implement `match()` in a class derived from libcamera's `PipelineHandler` and register it with `REGISTER_PIPELINE_HANDLER`.

`match()` must find and acquire the required Media Device and return `true` if camera setup succeeds, or `false` if there is nothing more to take on or setup fails. After a `true` result, matching is tried again with a new Handler object.

Even if the target handler logs `matched`, look for the expected camera ID in the `cam -l` output. Matching a device and registering its camera with the manager are separate outcomes. If several handlers match, read the camera ID and the name after `for pipeline handler` on the same `Adding camera` log line.

[From Camera Discovery to Capture Start · Handler matching](#d1-fig-discovery) · [Factory iteration by list presence and return value](#d4-fig-preferred-list)

[Handler selection](#doc-12) · [Media Links and Formats](#doc-18)

## Vendor handler registration and return conditions

Here, you determine whether the vendor handler can be a candidate for an attempt and whether `match()` returns correctly.

A vendor handler must inherit from `PipelineHandler` and be registered with a name using `REGISTER_PIPELINE_HANDLER` to be considered for matching. Registration adds a factory that creates the handler to the list.

### Build inclusion, registration name and camera ID checks

Check the table below in order from the top. The middle column is what to check. The last column is the symptom you see, or the related behavior, when that item has a problem.

| Check order | What to check | Related views and behavior |
| --- | --- | --- |
| 1 | Check that the handler is included in the build. | The name does not appear in the `Found registered` logs even when run without a list. |
| 2 | Check that the registered name does not collide with another handler. | Name lookup picks only the first matching factory. |
| 3 | If you use a preference list, check that the same name is in it. | It is passed over with no attempt log. |
| 4 | Check the `matched` log and the camera ID. | It may have been tried, but no device met the conditions or initialization failed. |

The code does not check whether names collide, so the vendor must manage this.

### The true and false return contract of match()

The vendor's `match()` must do work that matches its return value. This is because the manager keeps creating a new handler and repeating the call until `false` is returned.

To succeed and return `true`, the handler must acquire the devices it needs, then create and register a camera. Then a new handler from the same factory tries again.

If the handler could not create a camera, it must return `false`. The loop then ends, and the handler returns the devices it acquired as it is destroyed.

### True returns that can prolong retries indefinitely

- If it returns `true` without reserving a device, the next handler may return `true` again under the same conditions.
- If it returns `true` without creating a camera, the handler releases the device as it is destroyed, so the next handler can reserve the same device again.
- The same symptom can also occur if all registered cameras are rejected because of a duplicate ID.

### Failure and success returns in the RkISP1 handler

`PipelineHandlerRkISP1::match` first acquires a matching device, checks its hardware revision, and initializes the device nodes and output paths. It returns `false` if any of these steps fails. After initialization, it attempts to create a camera for each connected sensor and returns `true` if it creates at least one.

## <a id="d4-vendor-ipa"></a>Vendor IPA implementation and deployment

An IPA calculates settings such as exposure and colour from image statistics. Reuse an existing module if its name and version match the handler and it meets the hardware, sensor and image quality requirements. For a sensor change, check the sensor helper and tuning file first. Implement or adapt the handler’s IPA interface if no compatible module exists or a required calculation is missing.

For reuse, check gain conversion and tuning data for the sensor. Measure exposure and colour against product criteria on a repeatable scene. Isolation requires an executable worker and permission to create user and network namespaces. After initialization and registration, check result signals and completion for each request. Completion alone proves neither frame alignment between image and statistics nor metadata accuracy. · [Checking gain conversion and tuning files](#d5-vendor-helper-tuning)

### Identification and entry point a vendor IPA module provides

A vendor must export `ipaModuleInfo` and `ipaCreate` with C linkage from the IPA shared object. `ipaModuleInfo` holds the module API version, handler version and name. In the RkISP1 example, the API version is IPA_MODULE_API_VERSION, which is 1, the handler version is 1 and the name is `rkisp1`.

`ipaCreate` must create and return an object that implements `ipa::rkisp1::IPARkISP1Interface`. This interface is generated from `rkisp1.mojom`, and IPARkISP1 is the implementation class to use as a reference.

Implement setup and execution in init, configure, start and stop, buffer mapping and unmapping in mapBuffers and unmapBuffers, and frame processing in `queueRequest`, computeParams and processStats. Results go back to the handler through the paramsComputed, setSensorControls and metadataReady signals.

| Connection point | Work for existing or new interfaces |
| --- | --- |
| Interface and generated targets | For an existing interface, implement the one in its mojom. Define a new one in a mojom. For a new handler, in either case, register the handler name and mojom file in pipeline_ipa_mojom_mapping in the IPA header meson.build. |
| IPA build selection | Map the handler to the IPA name in supported_ipas in the top IPA source meson.build. Also add a new IPA name to the ipas choices in meson_options.txt and make sure the build selects it. |
| Module install and signing targets | In the new module meson.build, install a shared_module to ipa_install_dir and add its name to ipa_names. When ipa_sign_module is `true`, add a signing custom_target too. ipa_names feeds the post-install re-signing list. |
| IPA request in the handler | Specify the proxy class as the template argument of createIPA, and pass the minimum version, then the maximum version. The module name must equal the value of `name()` for the proxy class. The overload that takes an IPA name as its first argument is deprecated and must not be used in new handlers. The example `RkISP1CameraData::loadIPA` uses `ipa::rkisp1::IPAProxyRkISP1` as the template argument and passes a minimum version of 1 and a maximum version of 1. |
| Signal connection order | First check for a missing proxy, then connect the event interface signals and call init. RkISP1 connects setSensorControls, paramsComputed and metadataReady. |

### Module installation and selection path

The RkISP1 Meson build installs `ipa_rkisp1.so` in `libdir/libcamera/ipa`, where libdir is the installation library directory. Selection is based on the name and version in `ipaModuleInfo`, not on the file name.

If your product sets `ipa.module_paths`, those paths come before the install location. An old module with the same name and version left there is selected instead of the new installation, so check the paths on the target device.

### Signing and worker setup

If signature verification succeeds, the IPA runs in the same process using a separate thread. If the signature is missing or verification fails, it is isolated in a separate process. It is also isolated when `ipa.force_isolation` is `true`, and a build without signature verification support always isolates it regardless of this setting.

The libcamera library embeds the public key that corresponds to the private key of its build, so a module passes verification only when signed with that same private key. Place the signature file next to the installed module, as in `ipa_rkisp1.so.sign`. Automatic re-signing after installation applies only to modules built as part of that libcamera build. A module built separately outside the tree is not signed automatically, and it is isolated if it has no matching signature.

If you use isolation, you must also deploy the `rkisp1_ipa_proxy` worker with execute permission. An installed run searches `ipa.proxy_paths` first and then IPA_PROXY_DIR. The code does not check licenses, so verify license conditions through a separate procedure.

Applies to modules built as part of a Meson build in which ipa_sign_module is `true`.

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

### Selection results and failure signs to check on the target device

Record the selected module and execution mode on the target device, then verify IPA initialization and registration of the expected camera ID separately.

| Situation to judge | Acceptance evidence and next check |
| --- | --- |
| Missing entry point | Being in the module list does not confirm ipaCreate. Check that it is exported with C linkage, then look for an ipaCreate load error or the worker standard error, depending on the execution mode. |
| No matching module | createIPA returns `nullptr` without a dedicated log, and RkISP1 turns this into `-ENOENT`. Compare the ipaModuleInfo name and version and the module search paths. |
| Signature found versus verified | is signed only means the signature file was opened. If you expect threaded execution, confirm signature is valid in the Debug log. If it says not valid, recheck the installed signature. |
| Isolated worker requirements | Deploy an executable worker and confirm that the target allows new user and network namespaces. A LIBCAMERA_LOG_FILE other than syslog is unset for the worker, so capture its standard error. |
| Initialization versus registration | Do not accept on proxy creation or the worker successfully initialized log alone. Confirm that IPA init succeeded, and separately that the expected camera ID is registered. |

[Threaded or isolated proxy decision from signature verification](#d27-proxy-decision) · [Load and isolation log signals](#d27-ipa-diagnostics)

## <a id="d4-vendor-ipa-results"></a>Result obligations of a vendor IPA and completion checks

If a vendor IPA finishes its computation but does not emit the result signal, the Request may not complete. Check that, like the reference implementation IPARkISP1, it returns a result with the requested frame number on every normal path.

The tests below are items to perform at acceptance, not a record that they have already passed. Confirming the signal return and Request completion does not prove that the metadata values are accurate, that the image and statistics belong to the same frame, or that stopping is safe at every point in time.

| Situation | Return signal and frame | Test and limits of the verdict |
| --- | --- | --- |
| Non-RAW computeParams | paramsComputed and bytesused for the same frame | Check that it leads to buffer queuing; judge the accuracy of parameter values separately |
| Non-RAW processStats | metadataReady and metadata for the same frame | Check through to Request completion; judge metadata validity separately |
| RAW processStats | metadataReady and metadata for the same frame | Check that bufferId 0 is handled without a statistics buffer |
| Statistics buffer cancellation | No IPA call and no metadataReady | Do not pass IPA processing on RequestComplete alone |
| Injected missing result signal | Failure case with no normal return | Observe persistent `Pending` and stalled later notifications, and do not expect automatic recovery. Stopping while a Request remains can fail an assertion in a build with assertions enabled (inferred from the code, not observed on hardware), so run this in an isolated test environment where a process abort is acceptable. |
| Repeated capture | Record whether each request's frame is returned exactly once | Check for omissions and duplicates, but do not assume the handler detects every duplicate |

[ISP completion conditions](#doc-29)

## Attempt scope set by the preference list

Even if the build includes your handler, the manager skips it if the preference list excludes it. Check which list applies to your application.

The list is specified with the Environment variable `LIBCAMERA_PIPELINES_MATCH_LIST` or the `pipelines_match_list` item in the configuration file. If the Environment variable has a value, it takes priority over the list in the configuration file.

If a list is in effect, check that it contains the registered name of your handler. The manager tries registered names in list order and skips unknown names. Without a list, it considers all registered factories.

### <a id="d4-fig-preferred-list"></a>Factory iteration by list presence and return value

In either case, when `match()` returns `true`, the manager tries again with a new handler from the same factory. It moves on to the next candidate when `match()` returns `false`.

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

### Environment variable and configuration file lookup

Do not change any Environment variable, and check in the order below, in the same execution environment as the application.

1. Run `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` to see which method was used for the attempts. `Found listed` means that the attempts used the list, and `Found registered` means that the named factory was found in the full registry. This line precedes the matching attempt and proves neither that iteration finished nor that a camera was registered. If neither appears, check whether none of the names in the list are registered.
2. Run `printenv LIBCAMERA_PIPELINES_MATCH_LIST; echo $?` to see the state of the environment variable. If it is not set, the exit code is 1. If it is an empty string, an empty line is printed and the exit code is 0.
3. Check the user configuration file `$XDG_CONFIG_HOME/libcamera/configuration.yaml`. `XDG_CONFIG_HOME` is an environment variable that sets the location of the user configuration file. If this variable is not set, check `~/.config/libcamera/configuration.yaml`.
4. If there is no user configuration file, check the system configuration file. The user configuration file is also not read if `XDG_CONFIG_HOME` is an empty string.

The system configuration file location depends on the build's install location settings (`prefix`, `sysconfdir`, `datadir`). For example, a build using the `etc` and `share` directories under the install location searches first for `libcamera/configuration.yaml` under `etc`, then, if the file is absent, for `libcamera/configuration.yaml` under `share`.

If the first file exists, the search does not move on to the second file, even if opening or parsing fails or `version` is not 1.

To find the actual location, use the command below to query the generated configuration of the build that produced the libcamera used by the application. If the build directory is not `build`, you must change the path written in the command.

```
grep -E "LIBCAMERA_(SYSCONF|DATA)_DIR" build/config.h
```

First look for `configuration.yaml` under the printed `LIBCAMERA_SYSCONF_DIR`; if the file is absent, look for `configuration.yaml` under `LIBCAMERA_DATA_DIR`.

Write the configuration file in the format below.

```
version: 1
configuration:
  pipelines_match_list:
    - vimc
    - uvcvideo
```

### Factory attempts for each list state

In the table below, find and read the row that matches the current state. 'Action' is what the manager does, and 'Caution' is what is easy to miss when judging.

| Configuration state | Behavior | Caution |
| --- | --- | --- |
| No list value | All registered factories are tried. | Do not assume the registration order is part of the specification. |
| List value present | Tried in list order. | Factories outside the list are not tried. |
| Unknown name | Skipped. | There is no warning log. |
| Same name repeated | Tried again as many times as it is listed. | Duplicates are not removed. |
| Environment variable is an empty string | Does not override. | If the configuration file has a list, that list remains in effect. |

If the vendor handler is not within the range of attempts, check the spelling of the names in the list and the value of the Environment variable.

### Exceptions for typos, empty lists and secure execution

Even if every name has a typo, it does not fall back to trying all of them.

On the other hand, if the list in the configuration file is `[]`, with not even one name, and the Environment variable has no value, all registered factories are tried. Even in this case, if the Environment variable has a value, that value is followed.

If a user configuration file exists, the search does not move on to the system configuration file, even if parsing fails or `version` is not 1. In that case, check the `Configuration` error logs.

In a secure execution environment, environment variables may not be read. A secure execution environment is a state in which Linux restricts some features, for example when a program runs with higher privileges than the user who started it.

## <a id="d4-same-exit-code"></a>Pass criteria with exit code 0 and camera IDs

Two runs can try different handlers and both exit with code 0, even if one finds no cameras.

For board acceptance, record the exit code and **camera ID list** together and check for the expected ID. · [How startup can yield an empty list](#d11-empty-snapshot-path)

### Test commands for preference list values

The preference list can be specified with the Environment variable `LIBCAMERA_PIPELINES_MATCH_LIST`. An Environment variable is a setting passed as a name and a value when a program is run.

In the command below, `uvcvideo` is the handler for USB video class cameras, and `vimc` is the handler for a virtual media driver used to test without a real camera. `invalid` is a value for testing an unregistered name.

The left column of the table is the command to run, and the right column is the expected range of attempts. Run them in order from the top. The two handlers must be included in the build to be tried.

| Command | Expected range of attempts |
| --- | --- |
| `unset LIBCAMERA_PIPELINES_MATCH_LIST; LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | All registered handlers if the configuration file has no list |
| `LIBCAMERA_PIPELINES_MATCH_LIST=invalid LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | No attempt |
| `LIBCAMERA_PIPELINES_MATCH_LIST=invalid,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | `uvcvideo` |
| `LIBCAMERA_PIPELINES_MATCH_LIST=vimc,uvcvideo,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | Order: `vimc`, `uvcvideo`, `uvcvideo` |
| `LIBCAMERA_PIPELINES_MATCH_LIST= LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | The list in the configuration file if there is one; otherwise, all registered handlers |

### Failure verdict for missing matched logs

For each run, write down the `Found` log, the `matched` log, the list under `Available cameras:`, and the Exit code.

In a test expected to succeed, if the `matched` log never appears, interpret this as meaning that no `match()` succeeded, and do not judge it as a pass even if the exit code is 0. In a negative control using only invalid, no attempt is expected. Defer the verdict if log collection and filters cannot be verified.

### Configuration file state in test records

The range of attempts also varies with the list in the configuration file. So you must record the state of the configuration file together with the run results to compare them.

## <a id="d4-vendor-path-overview"></a>Active path verification

To judge the result as correct, the required links must be enabled. The format read back from each pad must also match the requirements. These values are determined at different times, so you must read each at the appropriate time.

If path setup fails once and you try again, a required link may still be disabled. So check the actual state of the device before increasing the number of retries.

[Connection elements and processing order from sensor to ISI](#d18-parts-and-connections)

## Candidate paths checked against actual device state

What you need to decide here is whether the result that a path was found also matches the actual device state.

### Candidate paths versus link activation

A successful path search alone does not show that the routes are set correctly. If the sink pad reached by the search has no active route, every source pad becomes a candidate, even when another sink pad has an active route.

[Sensor path search and active routes](#d18-dev-route-candidates-and-call-order)

### Board link and format test

For example, on a board with a formatter in the path, acquire and configure the camera, then query the routes, links, and each pad format from the device again and compare them with the intended values. Common format propagation compares only code and size, so the color space can differ from the requirement even when configuration succeeds. Fail the test if an unintended path is enabled or a format does not meet the requirement.

### Timing of ISI route, link and format setup

If applying the routing table fails, camera acquisition also fails. If there is already an acquired camera, the routing table is not applied again.

Therefore, read and judge the routes of `crossbar` after acquisition succeeds, and the links and formats after `configure` succeeds. A disabled link before `configure` is not by itself evidence of a defect.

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

### Route, link, and actual format criteria

The Kernel is the central part of the operating system and operates the hardware through drivers. A method that queries the Kernel again, such as `media-ctl -p`, can reveal the actual link state.

The `MEDIA_LNK_FL_ENABLED` flag indicates that the link is enabled; the `MEDIA_LNK_FL_IMMUTABLE` flag indicates that a program cannot change its enabled state.

A format contains a code, which is a value that indicates how the data is represented. A color space is information that defines things such as the color reference and the value range.

The first column of the table below is the value to check, and the second column is what to look for in that value.

| Values to check | What to look at |
| --- | --- |
| Route state | Sink pad and source pad that are actively connected inside a device |
| Link state | Two flags of a link between devices |
| Actual Format | Code, size, and color space read back from each pad |

The required path must be connected and the formats must match the requirements. If the result differs, do not judge it as correct, even if the path search succeeded.

### Color space omitted from format propagation checks

If there is a required color space, you must read and compare the format on each pad. What you read here is the format currently applied on the device, which the code refers to as `ActiveFormat`.

### Color space verification

If the color space is empty, or a warning shows that libcamera assumed RGB encoding for an unknown code, do not treat the required color space as confirmed; check the driver's support and the actual output.

[Code, size, and color space handling during format propagation](#d18-dev-format-propagation-and-color-space)

## Retry conditions and test coverage after setup failure

What you need to decide here is whether it is acceptable to retry the same settings as they are.

### Partially applied settings and cached link state

Links enabled and formats applied before failure can persist. Before retrying the same settings, compare the kernel’s report with the handler’s cached state.

[Settings left after configuration failure](#d18-dev-state-after-configure-failure)

libcamera keeps its own stored copy of the link state. This stored value is called the cache here. `flags()` returns the cached link state without querying the device again.

The cache is updated when libcamera succeeds in enabling or disabling a link. So checking only `flags()` cannot reveal a device state that another party has changed.

### Failure stage identification and device state requery

Check in the following order.

1. Identify the failed step from the log and the return value. For example, the handler in charge of the ISI leaves the log `Failed to set up pipe links` if it cannot enable a link.
2. Check the actual link state by a method that queries the kernel again, such as `media-ctl -p`. Query routes and active formats again from the device as well.
3. Compare the queried link state with the `flags()` values.
4. Check how the handler you use treats links on retry.

### Kernel query, cache check, recovery review

A recommended inspection order, not a recovery procedure that the code performs automatically.

In particular, check whether `flags()` marks a link as enabled while the kernel reports it disabled.

> Kernel query, cache check, recovery review  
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
> `flags()` cache  
> Actual device state known  
> \[Review recovery method\]  
> Developer · Check how handler resets links  
> Cache/device agreement known  
> v1 · Developer · Check failed step and return value  
> v1 → v2 · Re-query device  
> v2 · Developer · Re-query links, routes and formats from kernel  
> v2 → v3 · Compare cache  
> v3 · Developer · Compare queried link state with `flags()` cache  
> v3 → v4 · Review recovery method  
> v4 · Developer · Check how handler resets links

### Recovery from mismatched cached and device link states

`initLinks` skips links that are recorded as enabled in the cache. So if the cache says enabled but the device is disabled, retrying only `initLinks` may not enable that link again.

In this case, review the approach of the `rkisp1` handler. This handler is responsible for Rockchip's image processing device.

This method uses `disableLinks` to disable all changeable links, which brings the device state and the cache into agreement, and then enables the required links again.

However, `disableLinks` applies to the entire media device. A media device is a device through which the Kernel groups and manages related devices and their connections. Therefore, you must first check whether another camera is using the same media device.

### Test-specific coverage and unexecuted checks

Each test checks a different scope, so trust a test result only within that scope. For example, the `color-space` test checks only the conversion between color space values and strings. This test does not check the process of matching formats between pads.

If the required conditions are not met, a test may be unable to perform its check. Such a result must not be treated as a pass. For example, if `media_device_link_test`, which checks link flag changes, cannot perform its check, that behavior is unverified. The same applies to `test_formats`, which checks size adjustment.

On your own company's board, you should make each of the following three a separate test item.

- Activation failure
- Inactive route
- Format that differs only in color space

### Handler-specific residual state and limits of object state

A failed `configure()` can leave the camera marked `Configured`. That state alone cannot establish that the device has recovered its previous configuration.

<a id="doc-5"></a>

For Vendors

# New Sensor Integration and Tuning

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A sensor that produced images in another program may stop at initialization in libcamera. libcamera handles device-specific processing, so the app has less need to deal directly with driver differences, but libcamera reads exposure, gain, timing and region information from the driver as well as the image format. The customer must check that the driver provides the information required by the sensor implementation in use.

The checks depend on which implementation libcamera selects for the sensor. First distinguish `CameraSensorRaw` for RAW sensors from the legacy implementation, `CameraSensorLegacy`.

Run `LIBCAMERA_LOG_LEVELS=CameraSensor:DEBUG cam -l`. Find the line for your sensor and read the implementation name after `matched by`. If it says `matched by CameraSensorRaw`, use the RAW sensor checks below.

Initialization can fail before this success message appears. If you see `Failed to create sensor`, look for earlier errors for the same sensor. `CameraSensorRaw::match()` checks that a V4L2 subdevice registered as a camera sensor has one or two internal sink pads and one source pad. Even if these checks pass, `init()` can still fail.

`CameraSensorHelper` handles conversion between each sensor's gain code and the actual gain, so additional implementation is needed if the libcamera version you use does not include that model.

Image quality tuning is separate from gain conversion and is prepared with a tuning file suited to the target platform and sensor.

The current format selection in `CameraSensorRaw` does not reflect analog crop or downscaling factor requests. After initialization succeeds, measure the requested size, actual field of view, and frame interval on the board.

For boards using `CameraSensorRaw`, ask the driver supplier whether the driver can report CROP_BOUNDS (pixel array crop bounds), CROP_DEFAULT (default area), and CROP (current area), and supports six controls. These cover analogue gain, exposure, horizontal and vertical blanking, pixel rate, and orientation. Also confirm that exposure is expressed in image lines.

[From Camera Discovery to Capture Start · Apply config](#d1-fig-discovery) · [From request records to frame interval measurement](#d5-fig-vendor-device-comparison)

[Sensor modes](#doc-17)

## Missing driver information and sensor initialization failure

Check whether the driver provides the information libcamera needs to initialize the Sensor. Even if a driver has produced images with another program, it may not provide everything libcamera needs, because libcamera must read information beyond the Format.

The required information includes exposure, a setting for how long the sensor receives light, and gain, a setting for the factor by which the sensor signal is amplified.

Information about output timing is also needed. Horizontal blanking is the length added after the visible pixels in one line. Vertical blanking is the number of lines added after the visible lines in one image. The pixel rate is the number of pixels per second used in timing calculations.

The placement information is a value that tells where on the device the camera is mounted.

In the region information, the pixel array is the grid of all pixels on the sensor. The crop region is a rectangular area cut out of that grid for use.

RAW is Sensor data before it passes through an image processing unit. The implementation that handles RAW Sensors is `CameraSensorRaw`, and it requires the six controls below as a mandatory check. The left column of the table is the name of each control, and the right column is what that control is used for.

| control | Purpose |
| --- | --- |
| `V4L2_CID_ANALOGUE_GAIN` | Analogue gain |
| `V4L2_CID_EXPOSURE` | Exposure |
| `V4L2_CID_HBLANK` | Horizontal blanking |
| `V4L2_CID_VBLANK` | Vertical blanking |
| `V4L2_CID_PIXEL_RATE` | Pixel rate |
| `V4L2_CID_CAMERA_ORIENTATION` | Camera placement information |

If everything is normal, `CameraSensorRaw` reads the pixel array crop bounds, default area, and current area. Then, after checking all six controls, it proceeds with the next initialization.

If even one control is missing, an error is returned and the log reports that the kernel driver needs to be fixed. Initialization also stops if any of the three area queries fails.

### RAW sensor crop query and control checks

If the area query or mandatory control check fails, sensor initialization does not proceed.

> RAW sensor crop query and control checks  
> `CameraSensorRaw` · Query crop bounds, default, and current  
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
> v1 · `CameraSensorRaw` · Query crop bounds, default, and current  
> v1 → v2 · Query OK  
> v1 → v3 · Query failed  
> v2 · `CameraSensorRaw` · Check mandatory controls  
> v3 · `CameraSensorRaw` · Init failed  
> v2 → v4 · All present  
> v2 → v5 · Any missing  
> v4 · `CameraSensorRaw` · Continue init  
> v5 · `CameraSensorRaw` · Return error

Please confirm the following with the driver supplier.

- Which sensor implementation path is used
- Whether the six controls and region queries are supported
- What the unit of the exposure value is

The unit of the exposure value must be image lines, that is, a number of lines in the image. A driver that does not follow this produces wrong results. The check above only looks at whether the control exists and does not determine its unit. Therefore, passing the check does not mean that the value is correct.

If you need to flip the image vertically or horizontally, there is more to check. It must be possible to write values to the flip controls.

The arrangement of color pixels on a RAW Sensor is called the Bayer pattern. If flipping changes this pattern, the driver must report the change correctly.

There is a difference between the documentation and the implementation. The driver requirements document classifies `V4L2_CID_CAMERA_ORIENTATION` and the Selection API as optional requirements. The Selection API is an interface for querying or setting rectangular areas such as the crop. However, `CameraSensorRaw` checks more strictly than the document, as described above.

There is also another kind of Sensor implementation, called `CameraSensorLegacy`. If the driver has no orientation control, this implementation logs a warning and records an error in an internal variable, but does not return failure for that reason alone and does not set the Location property. If it cannot read the areas, it substitutes default values.

## <a id="d5-vendor-helper-tuning"></a>Sensor-specific gain conversion and platform-specific tuning

Brightness and image quality require preparation beyond the mandatory controls. Providing a control, interpreting its value correctly, and tuning image quality are separate tasks.

The control value for analogue gain is called the gain code, and its unit differs from Sensor to Sensor. For example, a code of 100 does not mean that the gain is 100 times.

`CameraSensorHelper` converts between a sensor’s gain code and its physical gain multiplier in both directions.

The tuning file must match the target platform’s image processing. Check it separately even if another platform supports the same sensor.

| Check item | Evidence to request from the supplier |
| --- | --- |
| helper | Whether the sensor model is registered, and the gain conversion rule |
| tuning | A file matching the target platform and sensor model |
| Image quality | Results evaluated under the target lighting and mode |

Check for the helper and the tuning file by Sensor model name in the libcamera version you will use. Even if the files exist, you must evaluate image quality on the target board.

[Vendor IPA implementation and deployment](#d4-vendor-ipa)

## Effective scope of sensor mode requests

This section explains whether you can assume that the requested sensor mode is selected as is.

An application can write conditions for the Sensor mode in a group of settings called `SensorConfiguration`. This is a method for applications that know the Sensor well. The items that can be written are as follows.

- bit depth: The number of bits that represent one pixel value.
- analog crop: Selecting which part of the Sensor's pixels to read out.
- binning: A method that reduces the image size by averaging or summing the values of adjacent pixels of the same color.
- skipping: A method that reduces the size by not reading some adjacent pixels and skipping over them.
- Output size: the width and height of the image that the sensor outputs.

Not all of the items you write are used in the actual selection. First, `isValid` of `SensorConfiguration` performs a basic check. This check looks at whether the bit depth, binning factors and skipping increments are non-zero and whether the output size is not empty.

Next, `applyConfiguration` of the Sensor implementation applies the configuration. Both `CameraSensorRaw` and `CameraSensorLegacy` select a Format with a matching bit depth after basic checks. They then look for a Format whose width and height exactly match the output size.

If there is a properly matching format, the sensor implementation attempts to set the flips and the format. If the basic checks fail or there is no matching format, it returns `-EINVAL`. This value is an error meaning that the passed value or request is invalid.

### Bit depth and size matching to apply format

Format selection matches the bit depth and output size, and does not reflect the analog crop or downscaling factors.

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

The analog crop is not checked. Binning and skipping are only checked for being nonzero, and they are not used when selecting a Format or applying it to the Sensor.

Therefore, modes with the same output size are not distinguished at this step, even if their crop or binning differs. A result where `isValid` is `true` also does not mean that the Sensor supports that combination.

So do not use the output size as the only acceptance criterion. Write the required Field of view, crop, and downscaling method in your requirements. The Field of view is the extent of the scene that the camera captures at once. Then ask the driver supplier for evidence about that mode.

If the application does not specify a Sensor configuration, the pipeline handler chooses the mode. The pipeline handler is a component that takes care of the processing for each kind of device, and the selection rules differ by Platform.

Raspberry Pi uses the largest RAW output as the reference. If there is no RAW output, it uses the default bit depth and the size of the largest output as the reference. The function that selects a Format based on this reference is `findBestFormat`.

RkISP1 is the name of an ISP, and of its driver, found in some Rockchip chips and other hardware. An ISP is a processing unit that turns raw Sensor data into usable images.

In libcamera, the pipeline handler of the same name is in charge of this ISP. This handler selects the Sensor Format after it assigns the paths through which images will be output.

## Differences between validation success and applied results

This section explains whether a result that passed configuration validation can be regarded as successfully applied.

`Camera` is the object that handles a camera in libcamera. Configuration handling has a `validate` step that validates the configuration. The step that applies the validated configuration is `configure`.

`configure` of `Camera` checks the access state and calls `validate`. The validation results include `Valid`, meaning valid as is, and `Adjusted`, meaning values were adjusted. If the result is not `Valid`, it returns `-EINVAL`, even in the case of `Adjusted`.

If it is `Valid`, it then calls `configure` of the pipeline handler. If this fails, that error value is passed on as is.

### Camera validation and pipeline apply errors

Even after validation passes, the pipeline apply stage can return a separate error.

> Camera validation and pipeline apply errors  
> Camera · Call validate  
> Access state check passed  
> `Valid`  
> Any other result  
> Camera · Call pipeline  
> configure  
> Result is `Valid`  
> Camera · Return `-EINVAL`  
> Result is not `Valid`  
> Apply failed  
> Camera · Return apply error  
> Pipeline fails  
> v1 · Camera · Call validate  
> v1 → v2 · `Valid`  
> v1 → v3 · Any other result  
> v2 · Camera · Call pipeline configure  
> v3 · Camera · Return `-EINVAL`  
> v2 → v4 · Apply failed  
> v4 · Camera · Return apply error

Even if a format test passes, application can fail while setting flip controls. If format application fails afterward, the changed flip values may remain, so check the state after failure on the target board as well.

A successful return also does not mean that the request and the result are the same. The driver may change the size and the format code before returning them. The format code is a value that indicates the data format.

`applyConfiguration`, which applies the Sensor configuration, returns success without comparing the returned values with the request again. The Bayer arrangement order may also change depending on flipping.

If it fails, use the log to determine at which stage it failed: `validate`, flip setting, or format setting. Even if it succeeds, compare the returned size and format with the requested values.

On some Platforms, side effects may remain after applying fails.

The RkISP1 pipeline handler configures the links before the Sensor. A link is a connection between one device and another. No code that reverts the links is visible in `configure`, so the changed links may remain if the Sensor step fails. If a failure occurs in the step that configures a video output path, the Sensor and ISP have already been configured.

Raspberry Pi releases the Buffers before it configures the Sensor. A Buffer is memory that holds the data of one image. It also clears the `External` mark that was attached to the video outputs. No code that restores these after a failure is visible, so the released and cleared state may remain.

## Frame time from blanking and pixel rate

This section explains whether modes with the same output size can be assumed to have the same frame rate.

A frame is a single image, and the frame time is the time it takes to output one image. The frame time is determined by the total length, which is the visible pixels plus the blanking, and by the pixel rate. The pixel rate is the one explained earlier.

The following are **assumed values** to show the calculation method, and are not the specifications or measurement results of any particular Sensor. The digital crop in the list means cutting out a part of the downscaled image again.

- analog crop: 3840×2160
- binning: 2 each horizontally and vertically
- skipping: 1 (no skipping)
- No separate digital crop is applied.
- Output size: 1920×1080
- Horizontal blanking: 280 pixels
- Vertical blanking: 45 lines
- pixel rate: 74,250,000 pixels per second

In this example, skipping and digital crop do not change the size. So the output size is the crop width and height, each divided by 2.

- Output width = 3840 ÷ 2 = 1920
- Output height = 2160 ÷ 2 = 1080
- Total line length = 1920 + 280 = 2200 pixels
- Total frame length = 1080 + 45 = 1125 lines
- Frame time = 2200 × 1125 ÷ 74,250,000 = about 0.03333 s (33.33 ms)
- Frame rate = about 30 fps

fps means the number of frames per second.

### Frame time for assumed crop and binning mode

This calculation assumes that there is no separate digital crop.

> Frame time for assumed crop and binning mode  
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
> v1 · Reviewer · Assume crop 3840×2160  
> v1 → v2 · Downscale  
> v2 · Reviewer · Compute output 1920×1080  
> v2 → v3 · Add padding  
> v3 · Reviewer · Compute total 2200×1125  
> v3 → v4 · Divide by pixel rate  
> v4 · Reviewer · Compute ≈33.33 ms

The time for one line is 2200 ÷ 74,250,000 seconds, or about 29.63 µs. In a driver that expresses exposure as a number of lines, this value is the basis for interpreting exposure time. Even with the same output size, the result differs if the blanking or pixel rate differs.

Therefore, read the current `V4L2_CID_HBLANK`, `V4L2_CID_VBLANK`, and `V4L2_CID_PIXEL_RATE` values from the actual device and calculate again.

Take care when reading the Sensor timing information that `CameraSensorRaw` creates. The total length range in this information is built from the minimum and maximum blanking values. It does not represent the blanking currently in effect.

## Measured checks of applied settings and frame time

This section explains what to check, and in what order, when the calculated frame time differs from the value on the actual device. Before doubting the formula, first check that the conditions used in the calculation were actually applied to the device.

1. Record the requested bit depth, crop, binning/skipping, and output size.
2. Record the output size and format code returned after application.
3. Read the current analog crop. Check binning/skipping separately in the driver configuration material.
4. Read the current horizontal and vertical blanking and the pixel rate, then recalculate the frame time.
5. Measure the interval between consecutive frames and compare it with the calculated value.

### <a id="d5-fig-vendor-device-comparison"></a>From request records to frame interval measurement

This is the order of comparison to perform during adoption.

Check the requested values and the applied format and regions, then recalculate using the current timing values. Measure the frame interval during video output and compare it with the calculation.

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

If there is a difference, please compare the records starting from the earlier stages. If the crop or the downscaling method differs from the request, the Field of view may change. If the blanking or the pixel rate differs, the frame time changes.

Also recording conditions that can affect the frame length, such as the exposure setting, helps narrow down the cause.

The `camera-sensor` test in libcamera cannot be used as evidence to confirm that the Sensor configuration is applied. This is because the test code has no `applyConfiguration` call. Therefore, confirm that the Sensor configuration is applied on the target board, following the order above.

## Scope of the supported sensor list

This section explains what you can conclude when a sensor name is in the support list.

The support list records the Sensors that libcamera supports, by manufacturer and model. It is not a list of integration results on a particular board.

In the table below, find the manufacturer in the left column, and find the model name of the sensor you want to adopt in the right column.

| Manufacturer | Models in the list |
| --- | --- |
| Sony | `IMX214`, `IMX219`, `IMX258`, `IMX283`, `IMX290`, `IMX296`, `IMX327`, `IMX335`, `IMX415`, `IMX462`, `IMX477`, `IMX519`, `IMX708` |
| Omnivision | `OV2685`, `OV2740`, `OV4689`, `OV5640`, `OV5647`, `OV5670`, `OV5675`, `OV5693`, `OV7251`, `OV8858`, `OV8865`, `OV9281`, `OV13858`, `OV64A40` |
| On-Semi | `AR0144`, `AR0521` |
| ST-Microelectronics | `VD56G3` |
| Galaxy Core | `GC05A2`, `GC08A3` |

According to the official description, it can be used on supported platforms if the physical connection is handled correctly. However, the description also says that integration work may be needed.

So even if a name is in the list, you cannot know the following three things.

- Desired sensor mode
- State of the tuning that adjusts image quality
- Whether it has been verified on the target platform

Even if you find the name in the list, check each of the five inspection items above.

The guidance says that Sensors not on the list can also be added if the Linux Kernel supports them. The amount of work required in that case must be checked separately.

## <a id="d5-vendor-control-delay"></a>Verifying sensor control delays in product tests

Sensor delay values are provided as sensorDelays in the entry for each sensor model in CameraSensorProperties. A value of N means that it takes effect from N frames after the frame in which it is written. If there is no entry or all four values are 0, exposure 2, gain 1, VBLANK 2 and HBLANK 2 are used and a warning is logged. These defaults are not verified values, and if only some are 0, the table values are used as they are. Of these, RkISP1 does not register HBLANK for delayed control.

Set the product’s delay limit. Keep lighting and other automatic controls fixed and change exposure or gain one at a time. Use the image buffer’s `sequence` to locate the brightness change. Measure the delay from the request and from the attempted sensor write separately.

If the delay precedes the write attempt, trace statistics processing and control delivery. If the frame count from the write to the brightness change repeatedly differs from the configured delay, confirm the write succeeded. When measurements agree with the sensor specification, set that model’s `exposureDelay` or `gainDelay` to the measured frame count and repeat the test under the same conditions. Do not use the product limit or the total delay from the request. On retest, compare the full request-to-brightness interval with the product limit.

On RkISP1, a value can be written only after `processStats` sends it for Request N. Use exposure and gain metadata only to check requested and calculated values. A timing difference between metadata and the image alone does not establish failure. On RPi, `rpi::ControlListSequence` identifies the Request treated as applied. It is not a sensor measurement.

Follow `frame N started`, `Queuing`, `Setting` and `Reading` in the `DelayedControls` DEBUG log. Use the nearest preceding `frame N started` entry for the device sequence of the write attempt. The `at` value is a history index. `Setting` records an attempt, not a successful write or a measurement. · [Mapping device sequences to control history](#d28-history-read)

| Test condition | Pass criterion | Observation limit |
| --- | --- | --- |
| Change either exposure or gain | Check that the sequence where brightness changes is within the allowed delay | RkISP1 exposure and gain metadata cannot identify the frame on which a value took effect |
| Consecutive requests | Check that no requested change is lost or further delayed | The control number frame\_ and the device sequence can differ |
| Dropped frames | Compare the brightness change per image sequence after the drop with the request time and the Setting log, and check that it is within the allowed delay | Waiting values may not be written |
| Restart after stop | From the first frame, compare brightness per image sequence with the request time and the Setting log | RkISP1 does not initialize the history again on restart |
| Mode reconfiguration | Repeat the delay judgment in the new mode | The previous history may remain |

[Control delays](#doc-28)

## <a id="d5-vendor-exposure-tests"></a>ISP Support Scope and Exposure and Gain Transition Tests

In the feature table, RK3399·RK3288 has Auto Gain Control Stats and AWB marked Supported, but AF marked Needs Development. Raspberry Pi 4 has AF marked Supported as well. These are platform-level marks and do not guarantee the behavior of a particular camera or product.

A product that uses the RkISP1 AGC path tests the target camera on the basis of the helper and tuning prepared earlier. If the camera has no tuning file, uncalibrated.yaml may be selected, so record the file actually read. Before testing, save from the Camera controls the options of both modes and the ranges of ExposureTime, AnalogueGain, and FrameDurationLimits.

Unless stated otherwise, run the tests below in a non-RAW configuration with Agc active. Keep the scene, lighting, and FrameDurationLimits fixed, and choose manual values within the advertised ranges and the frame duration. Record metadata for each Request.

| Test | Input | Observable acceptance boundary |
| --- | --- | --- |
| One side manual | With both modes Auto, change only ExposureTimeMode to Manual, supply ExposureTime, then change the lighting. Repeat with only gain manual. | The manual item must be Manual with a fixed value. Allow line conversion error for exposure time. The other item must stay Auto, and its value is not required to change. |
| Switch without values | With both modes Auto, change only the two modes to Manual and supply neither exposure nor gain. | Both modes must be Manual from the switching Request, and later Requests must keep the same values. A match with the metadata last received by the application is not required. |
| Return to auto | Capture manually with explicit values until several Requests have processed statistics, then change both modes to Auto. | Both modes must be Auto. Record the original last manual and first reported auto values and their differences. Compare them using predetermined line conversion and applicable gain code tolerances. Only for excess deviations, check the recommended starting point against the implementation. The first reported sample alone cannot prove a violation. |
| RAW manual | In a RAW session, check the advertised modes and supply ExposureTime and AnalogueGain. | Only Manual must be advertised. Metadata of Requests that are not cancelled must also show Manual and the supplied values, allowing line conversion error. |
| Measured response | In a RAW session, fix the lighting and exposure time and change only the gain within an unsaturated range. | Measured brightness of later images must follow the direction of the gain change. Set the allowed delay and error before testing. Matching metadata alone does not pass sensor application. |
| Absent metadata | A Request to be judged in the tests above has no AGC metadata. | Record the result as inconclusive and retest. Do not fill in values from an earlier Request or mark it as passed. |

[Auto Exposure Value Decisions](#doc-30)

<a id="doc-6"></a>

For Vendors

# Output Combinations and Stream Configuration

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When an app requests preview and RAW together, libcamera tries to build a configuration for both outputs. A null pointer (`nullptr`) means there is no candidate. Even with a candidate, validation may remove an output or change its format.

Stop if there is no candidate. Also stop if `validate()` returns `Invalid`, even if the entries look suitable. For `Adjusted`, check the resulting combination against product requirements.

Save the original request. Compare stream count, format and size in the `CameraConfiguration` before and after `validate()`. Check that both required outputs remain, then verify that `Camera::configure()` returns 0.

The current RkISP1 and imx8-isi configurations cannot receive processed video and RAW at the same time.

If the first stream is RAW, `RkISP1CameraConfiguration::validate()` keeps only that stream. If the first stream is processed, it removes the RAW entries. `ISICameraConfiguration::validate()` calls `validateRaw()` or `validateYuv()` according to the type of the first stream. This makes all streams either RAW or processed.

If this combination is essential, you need to examine the platform's internal code. The code that applies the configuration to the device is in `PipelineHandlerRkISP1::configure()` and `PipelineHandlerISI::configure()`. An application does not call these functions directly. They are the code you open when modifying the platform.

Do not assume that changing validation alone is enough. Also check the device's path support and the code that applies the configuration. Nor should you conclude that the desired combination is supported merely because the candidate has two entries or is within the stream limit.

[From Camera Discovery to Capture Start · Config validation](#d1-fig-discovery) · [Test paths by candidate and check results](#d6-fig-vendor-raw-and-preview)

[Stream candidates and paths](#doc-16)

## Configuration stages and checks for stream combinations

What is being determined is whether the desired video combination carries through to an actual camera configuration.

The raw data from the sensor goes through the ISP. The ISP is a processing unit that turns this data into a usable image through steps such as color correction. The image converted this way is the processed image, and the preview is received as a processed image.

Raw is sensor data before conversion to a processed image format. It uses the Bayer format, in which red, green, and blue pixels are arranged in a fixed order.

Receiving Raw and preview together requires two streams, one camera output for each.

You request a video combination from libcamera. libcamera is an open source library that handles cameras with complex structures.

Within libcamera, a pipeline handler takes care of the processing that differs for each kind of device. Below, it is also called a handler for short. `rkisp1` and `imx8-isi` are different handlers, so their results can differ even for the same request.

A request starts from a role. A role means the intended use. For example, `Viewfinder` is the preview role and `Raw` is the Raw role.

libcamera takes roles and creates a candidate configuration. The candidate holds configuration entries in order, one per stream, and each entry has a format and a size. If a candidate cannot be created, it returns the empty value `nullptr`.

Check the candidate with `validate()`. It adjusts the settings as needed and reports one of the following statuses.

- `Valid`: The configuration is valid.
- `Adjusted`: It can be configured, but it may differ from the request.
- `Invalid`: The configuration is not valid.

Finally, `configure()` applies the configuration to the camera. A return value of 0 indicates success; a negative value indicates failure.

If all is normal, every required stream remains. The Format and size are within the product's allowed range, and `configure()` returns 0.

Check in the following order.

1. Write down the original request.
2. Receive the candidate.
3. Compare the configuration before and after calling `validate()`.
4. Record the return value of `configure()`.

## Simultaneous Raw and preview restrictions on rkisp1 and imx8-isi

Here we determine whether Raw and preview can be received at once from the same camera. The conclusion is that neither `rkisp1` nor `imx8-isi` can configure this combination.

`imx8-isi` can return a candidate with two entries. However, it either makes both entries Raw or changes the Raw entry to a processed image format. So you must not conclude from the number of entries alone that simultaneous reception works.

### Output paths, ISI pipes, and video formats

The ISP of `rkisp1` has output paths called the main path and the self path. The self path may or may not be present, depending on the configuration.

ISI is a device in the i.MX8 family that receives video input and processes its size and Format. A pipe is a processing unit inside ISI that is connected to a Sensor input.

To add an entry to the candidate, use `addConfiguration()`. Below, this is called direct addition.

Among processed video formats, YUV represents color as one brightness value and two color differences, while RGB represents it as red, green, and blue.

`YUYV` is the name of one processed image format, and it is the format that Raw entries change to in the table.

### Adjustments by request order and addition method

The left column of the table is the situation to check, and the other two columns are the results from each handler. The order inside the braces is the order in which the roles are requested.

| Check | `rkisp1` | `imx8-isi` |
| --- | --- | --- |
| Stream limit for one camera | 2 if the self path exists, otherwise 1 | The smaller of 3 and the quotient of pipe count divided by camera count |
| Requested in `{Viewfinder, Raw}` order | No candidate (`nullptr`) | If the sensor supports both YUV and Bayer, the Raw entry changes to `YUYV` |
| Requested in `{Raw, Viewfinder}` order | No candidate (`nullptr`) | The preview entry's format and size are matched to the first Raw entry |
| Added directly, processed video first | The Raw entry is deleted | The Raw entry changes to `YUYV` |
| Added directly, Raw first | Only the one Raw entry remains | The format and size of all later entries are matched to Raw |
| Additional constraint | Each path accepts different formats and sizes | With 2 or more entries, input width is limited to 2048 |

### Board tests for role requests and direct additions

On the board, first test the role combination. Run the direct-addition test only if candidates are available for all required individual roles. If the results match the table above, the two streams cannot be received at the same time.

1. Request `{Viewfinder, Raw}` and `{Raw, Viewfinder}` separately and record whether you received a candidate.
2. If you received a candidate, compare the number of entries, Format, and size with the original request, entry by entry.
3. If the role combination request returns `nullptr`, check the candidate for each role.

The handler may already have adjusted the candidate. Even if the next validation returns `Valid`, compare both outputs with the original request. Even when the candidate for the two roles meets the requirements, check the return value of `configure()` and both outputs. Run a separate direct addition test with an independent configuration after safely stopping and reclaiming resources.

Regardless of the role combination request result, generate a candidate for each required individual role. If any candidate is `nullptr`, skip the direct-addition test. If all candidates are available, test in the following order.

1. Use the candidate for one role as the starting point.
2. Use `addConfiguration()` to add the entry from a candidate generated separately with the other role. Test both orders: processed video first and Raw first.
3. Record the entry count, formats, and sizes before and after `validate()`, and the returned status.
4. If the result meets the product requirements, call `configure()` and record the return value.

Run `validate()` even on an unchanged candidate. After the camera state check, `configure()` revalidates it and rejects any result other than `Valid` with `-EINVAL`. · [Revalidation of manually added entries](#d16-dev-configure-revalidation)

### <a id="d6-fig-vendor-raw-and-preview"></a>Test paths by candidate and check results

Even if the role combination request fails, candidates for each role can be tested in both orders by directly adding an entry from one candidate to the other. The diagram below explains this process.

If `validate()` returns `Invalid` or the result does not meet the requirements, stop testing that configuration.

> Test paths by candidate and check results  
> Tester · A / Request role combinations in both orders  
> Camera is acquired  
> Candidate exists  
> Go to B  
> `nullptr`  
> Go to C  
> B / Check candidate, meet original, then configure()  
> Candidate received  
> After comparison recorded  
> C / Add directly only if both single-role candidates exist  
> Role request results recorded  
> Each of the two orders  
> D / Call `validate()` on each configuration and compare  
> Entry added  
> Requirements met  
> Go to E  
> `Invalid` or requirements not met  
> Go to F  
> E / Call `configure()`  
> Result meets product requirements  
> Return value is not 0  
> F / Stop test for that configuration  
> `Invalid`, requirements not met, or `configure()` failed  
> v1 · Tester · Request role combinations in both orders  
> v1 → v2 · Candidate exists  
> v1 → v3 · `nullptr`  
> v2 · Tester · Check candidate, meet original, then configure()  
> v2 → v3 · After comparison recorded  
> v3 · Tester · Add directly only if both single-role candidates exist  
> v3 → v4 · Each of the two orders  
> v4 · Tester · Call `validate()` on each configuration and compare  
> v4 → v5 · Requirements met  
> v4 → v6 · `Invalid` or requirements not met  
> v5 · Tester · Call `configure()`  
> v5 → v6 · Return value is not 0  
> v6 · Tester · Stop test for that configuration

### Responses based on the need for simultaneous capture

If simultaneous reception is mandatory, these two setups cannot meet the requirement.

If it is not mandatory, you can consider alternating between setting the preview configuration and the Raw configuration. In that case, the switching time and the extent of the interruption on screen must be measured on the board.

### Stream limit and sensor output exceptions on imx8-isi

The two-entry results in the table are the results when the stream limit is 2 or more. If the limit is 1, a request with two roles becomes `nullptr`, and a directly added second entry is cut off.

You must also check the following cases.

- If the sensor outputs only Raw, the candidate for the preview role is also Raw.
- If the sensor has no supported Bayer format, a request for the Raw role yields `nullptr`.
- If processed video is the first entry and the sensor cannot produce a compatible YUV/RGB output, the result is `Invalid`.
- If no suitable sensor size is found within the restricted width, the result is also `Invalid`.

## Per-camera stream limits by board configuration

Check the maximum number of streams that one camera on the target board can receive.

The upper limit is not determined by the platform name alone, so you must check the board's setup first. Platform refers collectively to the chip, board, and drivers that use the camera. A driver is software that controls hardware.

### rkisp1 limit by self path availability

The Kernel is the central part of the operating system. The Kernel provides the connections between the devices that make up a camera as a media graph.

`rkisp1` checks whether this graph has a `rkisp1_selfpath` entry. If it does, the upper limit is 2; if not, it is 1.

### imx8-isi allocation by pipe and camera counts

`imx8-isi` divides the number of pipes by the number of cameras using integer division and discards the fractional part. It assigns to each camera the smaller of that value and 3.

Read the table below as follows: the assumptions in the two left columns lead to the upper limit in the third column. The last column is the meaning of that result. The numbers are assumptions that show the calculation method, not the specification of any particular chip.

In the table, matching is the step where a handler finds the devices it will take charge of and tries to assemble a camera.

| Pipes | Cameras | Limit per camera | Interpretation |
| --- | --- | --- | --- |
| 2 | 1 | 2 | One camera uses both |
| 2 | 2 | 1 | Each camera gets only one stream |
| 8 | 1 | 3 | Never exceeds 3, even with spare pipes |
| 8 | 3 | 2 | 6 are assigned and 2 are assigned to no camera |
| 2 | 3 | None | More cameras than pipes, so device matching fails |

### Scope of count checks and multi-camera retesting

Check whether the board has a self path, the number of pipes and the number of cameras, and apply them to the rule above.

If the number of streams needed is greater than the limit, that combination does not pass the count condition. A result within the limit only means that it passed the count condition. The configuration can still be rejected because of size and Format.

In `imx8-isi`, adding a camera can lower the upper limit of an existing camera. Therefore, a combination that passed a test with one camera must be checked again on a product fitted with two cameras.

These limits are rules of the two handlers, not limits of libcamera as a whole.

## Raw and processed stream mixing on Raspberry Pi

Check the result of directly adding a Raw entry and a processed image entry together on Raspberry Pi.

Raspberry Pi camera platforms are divided into the VC4 family and PiSP, depending on the image processing hardware. VC4 is a family of Broadcom image processing hardware found in some models. PiSP is the image processing hardware used in the Raspberry Pi 5.

The Raspberry Pi handler does not remove an entry just because you mixed one directly added Raw entry with one processed image entry. `rkisp1` removes one of the two for the same input. So the number of remaining streams differs when you change the platform.

In the table below, the left column is the situation to check, and the other two columns are the handling on each platform. `Adjusted` and `Invalid` are states reported by `validate()`.

| Check | `rkisp1` | Raspberry Pi (VC4, PiSP) |
| --- | --- | --- |
| 1 Raw and 1 processed video | Deletes the other kind, based on the kind of the first entry | Passes the count check and handles the two entries separately |
| Count exceeded | Truncates later entries and marks `Adjusted` | `Invalid` with 2 or more Raw or 3 or more processed video |
| Raw size and format | No Raw entry remains if processed video is first | May be changed to match the sensor format |

### Requested and resulting mixed configurations

On the target board, add Raw and processed images directly. Then record the `validate()` status and the format and size of each entry. Compare the recorded results with the original request, entry by entry.

### Raw adjustments and failure conditions on VC4 and PiSP

Passing the count check does not mean the configuration succeeds. If the sensor configuration does not fit or the device's format test fails, the result is `Invalid`. The size and format of processed video can also be adjusted.

VC4 and PiSP adjust the Raw format differently. PiSP changes Raw to a 16-bit family format.

A customer requirements document may specify the Raw bit depth and packing. Bit depth is the number of bits that represent one pixel value. Packing is the way pixel values are stored in memory. If the document includes these two, you must compare them with the values after `validate()`.

## Count meanings and adoption stop decisions

Decide whether to accept the result or stop applying it.

### Role, stream configuration, buffer, and Request counts

The meaning of "two" or "four" depends on what is being counted.

A `Request` is a unit of work that holds buffers and control values and is put into the camera's queue.

| Value | What is counted | Example in an assumed product |
| --- | --- | --- |
| Role count | Uses initially wanted | Preview and Raw, 2 |
| Stream configuration count | Outputs remaining after adjustment | Can drop to 1 |
| Buffer count (`bufferCount`) | Buffers used for one stream | At least 4 on `rkisp1` |
| Request count | `Request` queued for capture | Decided by the application |

Having 4 buffers does not mean you can receive 4 streams. Adding several `Request` objects does not increase the number of streams either.

### validate result comparison and configure revalidation

If `validate()` returns `Adjusted`, compare the changed entries with the original request to determine whether they meet the product requirements.

### Configuration adjustment and Adjusted result on recheck

When the first check returns `Adjusted`, the adjustment can be accepted. `Adjusted` from that first check is not itself a permanent failure.

Even if the app accepts the first adjustment, a second `Adjusted` during validation inside `configure()` makes that call return `-EINVAL`. The rejected item is the stream configuration. The app has not yet reached capture Request submission. `Valid` allows configuration to proceed, but you still need to check the return value to confirm that it succeeded.

If `configure()` fails, compare the return value with the Camera log for that call. The camera checks the connection and its state before it revalidates the stream configuration.

At this check, `-ENODEV` means the camera has disconnected. After reconnection, find the camera again and call `acquire()` on the new camera object. Do not retry on the disconnected object.

If `-EACCES` accompanies `state trying configure() requiring state between`, check the current state in that log entry. You can configure the camera only after acquiring it (`Acquired`) or after a successful configuration (`Configured`). If capture is running, wait for `stop()` to succeed and return the camera to `Configured` before retrying. Rejection at the state check precedes stream revalidation. Missing log messages alone do not identify the failing stage.

The error code `-EINVAL` alone does not identify the failing stage. In the Camera log for that call, `Can't configure camera with invalid configuration` indicates rejection during revalidation. If you see `configuring streams:`, validation passed. Check the handler logs that follow.

Rejection during revalidation occurs before device setup. Compare the adjusted values with the requested outputs again. If the handler failed during setup, do not assume the previous state was restored. For example, imx8-isi enables the connections along the image path (media links) before setting the sensor format. The links can remain enabled if setting the format fails.

Keep capture stopped. Locate the failing call in the log and read back the links and formats changed by earlier calls from the device. If they differ from the intended path, identify and correct the discrepancy before validating the configuration again. Prepare for capture only when `configure()` returns zero and all required outputs are still present.

> Configuration adjustment and `Adjusted` result on recheck  
> UML / Sequence  
> Camera  
> Config  
> Call validate · Recheck when access is allowed  
> \[When the check makes an adjustment\]  
> Return `Adjusted` · Camera rejects its caller with  
> `-EINVAL`  
> v1 · Camera · Call validate  
> v1 → v2 · When the check makes an adjustment  
> v2 · Config · Return `Adjusted`

### Stop criteria for stream results and configure failures

For a product, we recommend stopping if any of the following applies.

1. No candidate was received, or the status is `Invalid`.
2. The stream configuration count is lower than required.
3. An entry that should be Raw has changed to a processed image format, or an entry that should be in a processed image format has become Raw.
4. The size or format is outside the product's allowed range.
5. `configure()` returns a nonzero value.

Some adjustments can be acceptable, such as when only the number of buffers increases. So do not judge by a single status value. Compare the original request and the result item by item.

Next, check the upper limit of the board, and fill in the five conditions above with the sizes and Formats that the product allows.

### Limits of the --strict-formats check

`cam` is a libcamera verification tool. The `--strict-formats` option of this tool stops it from proceeding if `validate()` adjusts the configuration.

However, it may fail to catch values that had already changed at the candidate creation step. So you must not rely on this option alone.

## <a id="d6-vendor-gst-test"></a>GStreamer output combination and renegotiation tests

Specify the camera with camera-name, the purpose with stream-role on each source pad, and the output conditions with a caps filter after the pad. Use src\_%u request pads for additional outputs. Write format, width, height, colorimetry and framerate for each pad, and specify the same frame rate value for all pads.

Before testing, decide the range of adjustment the product will allow. Judge by the actual caps of each pad and the arrival of consecutive frames, not by the acceptance query or whether a call was made. In change tests, also confirm that the change method in use actually triggers renegotiation.

| Test | Pass criterion | Action on failure |
| --- | --- | --- |
| Initial output combination | Video with allowed caps keeps arriving on all pads | Record bus errors but also check whether the process stopped without any error, then reduce outputs one at a time to identify the failing combination and check that the configuration count is preserved after validate |
| Condition causing adjustment | Actual caps after the adjustment message are within the allowed range | If outside the range, treat the combination as unsupported or revise the requested values |
| Runtime change | New conditions are applied to all pads and video resumes | Take down the pipeline and build it again with a verified combination |
| Change to caps to be rejected | The product detects the error or video interruption and recovers | Recreate the pipeline if the set wait time is exceeded |

[GStreamer renegotiation](#doc-31)

<a id="doc-7"></a>

For Vendors

# External Buffers and Fences

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Before the camera writes to image memory (a buffer) still in use by a display, it must wait for a signal (a Fence) that the previous operation has finished. A Request groups the buffers for one capture. If only one of two Fences signals before timeout, the Request is cancelled, but the buffers differ in which Fence remains to reclaim.

The app can supply external buffers or use `FrameBufferAllocator`. Compare each memory region (plane) with the device format using its file descriptor (fd), starting offset and length. Plane counts alone cannot establish compatibility. Compare the count accepted by the handler with the actual allocation too. UVC fails with `-ENOMEM` if the driver allocates fewer buffers than requested.

Responsibility for a Fence moves to the buffer only when `Request::addBuffer()` returns 0 and the Fence is valid. Pass the Fence in a named variable and check both the return value and the state of the variable.

The 300 ms limit applies only to waiting for Fence signals. Capture and completion notification can take longer. After a timeout, wait for Request completion and call `releaseFence()` on each buffer. To register a buffer again before prior use ends, pass the valid Fence you retrieved along with it. Before writing to memory directly, the app must have the buffer back and confirm that prior use has ended.

[From Camera Discovery to Capture Start · Start capture](#d1-fig-discovery) · [Buffers and stream start needed for queuing](#d7-fig-vendor-first-frame)

[Buffer allocation and registration](#doc-19) · [Fence waiting and reclamation](#doc-20)

## Prerequisites and buffer responsibility for first-frame waiting

This section explains the conditions under which you can wait for the first frame after configuration succeeds, and who is responsible for the Buffers. A frame is a single captured video image.

### Stream configuration versus buffer memory

The app first sets the stream's resolution and pixel format.

Successful configuration means that the format, size, and buffer count have been decided. It does not mean that the memory for the image has been passed to the device, so the first frame may not arrive even if configuration succeeds.

`StreamConfiguration` holds the buffer count (`bufferCount`), byte interval between rows (`stride`), and frame size (`frameSize`).

A separate `FrameBuffer` points to the actual memory. Each plane that holds part of the image data has an fd identifying its memory, an offset specifying its start, and a length specifying its size.

### UVC slot preparation, stream start and buffer queuing

The `UVC handler` is in charge of UVC cameras. A handler is a libcamera component that does the processing suited to a type of device, and libcamera is a library for working with cameras.

To wait for the first frame, the following three steps must succeed in order.

1. Import slots are prepared. Importing lets the device receive and use buffers that already exist, and a slot is the place where such a buffer goes.
2. Start the stream. This is the step where the video device, which sends and receives video data, begins operating.
3. Queue registration. This step passes the `fd` of the previously secured buffer to the device so that the buffer waits for its turn to be filled with video.

`FrameBufferAllocator` is an optional allocator that an application can use to create buffers. Even when you use buffers created by this allocator, UVC only prepares the requested number of `DMABUF` slots at start. `DMABUF` is a method where the device receives and uses memory shared through an `fd`. Each buffer's `fd` is passed when the buffer is queued. So even if allocation and start succeed, a problem with a buffer itself can show up at queueing.

### <a id="d7-fig-vendor-first-frame"></a>Buffers and stream start needed for queuing

You can wait for the first frame only after buffer allocation and stream start are both in place, and queueing has also succeeded.

Buffers must be allocated, import slots prepared and the stream started successfully. Passing the fd and queuing must then succeed before the first frame can be awaited.

> Buffers and stream start needed for queuing  
> Application · A / Apply configuration  
> After camera acquired  
> Format finalized  
> Go to B  
> Configuration succeeded  
> Go to C  
> Buffer provider · B / Allocate buffers  
> Configuration succeeded  
> Buffer needed  
> Go to E  
> UVC handler · C / Prepare import slots  
> Camera start called  
> Success  
> video device · D / Start stream  
> Slot preparation succeeded  
> Success  
> UVC handler · E / Pass fd and queue  
> Request arrives after buffer allocation and start succeed  
> v1 · Application · Apply configuration  
> v1 → v2 · Format finalized  
> v1 → v3 · Configuration succeeded  
> v2 · Buffer provider · Allocate buffers  
> v2 → v5 · Buffer needed  
> v3 · UVC handler · Prepare import slots  
> v3 → v4 · Success  
> v4 · video device · Start stream  
> v4 → v5 · Success  
> v5 · UVC handler · Pass fd and queue

### Return values and error logs by stage

A request is a unit of work containing the buffers and control values used for capture. The application submits a request with `Camera::queueRequest`. The call passes the request to the handler and returns immediately, so a return value of 0 does not mean that queueing to the device succeeded.

Ask the supplier for the return values and error logs of allocation, import, start, and queueing. Each step must succeed before you can wait for the first frame. If there is a record of a failure, identify at which step it failed.

### Owners of buffer supply, deletion and reclamation

First settle the following three things with the supplier.

1. Decide who supplies the buffers. The application can provide buffers from an external device or an external allocator. When it has no way to obtain buffers, it can choose `FrameBufferAllocator`.
2. It determines who deletes the buffers. The application owns the buffers that the allocator created. A Buffer that has been queued and has not yet completed must not be deleted. The allocator's release function `free` does not check whether a Buffer is in use, so the application must enforce this itself.
3. Decide who reclaims external Buffers. This must be stated in the supplier-side contract.

## Plane layouts acceptable to the device

For an external buffer, compare the supplier’s plane layout with the plane count required by the device format. For example, if the buffer has two planes and the device expects one, the first offset must be zero and the second must equal the first length. Both fds must refer to the same memory object. If the device also expects two planes, the queue passes fds without offsets. Verify how the second plane is located.

### Contiguity by first offset, lengths and shared memory

Multiple planes can use the same `fd` and separate their positions with `offset`. The planes of `FrameBuffer` correspond to the color components of the pixel Format. The number of V4L2 planes that the device Format requires can differ from this. V4L2 is the interface through which programs on Linux work with video devices.

The table below is a simplified example of 640×480 video with a brightness component plane (0) and a color difference component plane (1). `offset` is the start position, `length` is the length, and the end position is the sum of the two. The unit is bytes.

| Layout | Plane | `fd` | `offset` | `length` | End position |
| --- | --- | --- | --- | --- | --- |
| Adjacent layout | 0 | 10 | 0 | 307200 | 307200 |
| Adjacent layout | 1 | 10 | 307200 | 153600 | 460800 |
| Layout with gaps | 0 | 10 | 0 | 307200 | 307200 |
| Layout with gaps | 1 | 10 | 311296 | 153600 | 464896 |

A contiguous layout starts at offset 0. Each subsequent offset equals the sum of the preceding lengths. The file descriptors must be identical or refer to the same memory object with the same inode.

A layout with adjacent planes meets these conditions, but a layout with a 4096-byte gap is non-contiguous. The result is stored in the buffer, and creation does not fail solely because the buffer is non-contiguous.

### Memory positions of planes and a gap within one fd

The connecting lines do not show processing order or time order. They show the order of memory positions within the same fd 10. Plane 1 ends at 464896. These values are illustrative examples and were not measured on a real device.

> Memory positions of planes and a gap within one fd  
> UML / Activity  
> Plane 0 · offset 0  
> length 307200  
> \[Adjacent in memory\]  
> Gap · offset 307200  
> length 4096  
> \[Adjacent in memory\]  
> Plane 1 · offset 311296  
> length 153600  
> v1 · Plane 0 · offset 0  
> v1 → v2 · Adjacent in memory  
> v2 · Gap · offset 307200  
> v2 → v3 · Adjacent in memory  
> v3 · Plane 1 · offset 311296

### V4L2 plane-count checks and offset forwarding limits

The next result depends on the number of V4L2 planes in the device format.

- If the device Format has one plane, a two-plane Buffer with a gap is rejected by the queue check with `-EINVAL` (an error that reports an invalid value or request).
- If the device Format has two planes, the counts are equal, so the contiguity check is not performed. However, the queuing code passes only `fd` to the device and does not pass `offset`.

Even when the check passes, verify that the driver locates the second plane correctly. · [How the code checks plane contiguity](#d19-dev-offset-contiguity)

### Vendor confirmation of plane values and offset support

Ask the supplier to confirm the following three things.

1. The actual values of `fd`, `offset`, and `length` for each plane
2. Plane count of the device Format
3. Whether a nonzero `offset` is supported

If the device Format has one plane and the Buffer has a gap, queuing is rejected. If there are two planes, decide only after also checking whether a nonzero `offset` is supported.

## Requested buffer count handling by handler

This section explains the criteria for deciding whether the requested number of buffers is used as is. The result depends on the handler responsible for the camera.

### RkISP1 minimum of four buffers

The number 4 is not a minimum that applies to all cameras. This value is `kRkISP1MinBufferCount` of RkISP1. RkISP1 is the name of the image processing unit built into some Rockchip chips, and of its driver.

The RkISP1 path internally uses parameter buffers, which hold processing settings, and statistics buffers, which hold image statistics. A comment in the code says that 4 pairs of these two buffers are needed for smooth operation without frame drops.

If you request 3 from RkISP1, configuration validation does not accept this as valid unchanged, and raises it to 4 when adjusting. A value of 4 or 5 is not adjusted by this condition. Generating the default configuration also sets 4.

### UVC requested count and driver allocation

In the UVC path, stream configuration validation resets `bufferCount` to 4. Stream start and frame buffer export use the validated and applied stream configuration value. This value must be distinguished from the number of buffers actually allocated by the driver. The results of requesting buffer slots from the device are as follows.

- If the driver allocates fewer than requested, it fails with `-ENOMEM` (an error meaning that buffers or memory could not be allocated).
- It passes if the driver allocates more than requested.

If import succeeds, space is created for the requested number of entries that map buffer indices to memory.

### Comparison with the vendor-supported count range

Ask the supplier to confirm the supported minimum and maximum counts and the number actually allocated. If fewer are allocated than requested, a `-ENOMEM` failure occurs, so compare the requested count with the supplier's supported range.

## Usability conditions for completed image data and metadata

This section explains the criteria for deciding whether the image and additional information of a completed buffer may be used. Receiving a completion notification does not mean that both can be used.

### Valid fields and image handling by status

A Buffer has the image and also metadata, which is the completion information. `status` is the completion status, `sequence` is the frame sequence number, and `timestamp` is the capture time. `bytesused` is the number of bytes that the data occupies in a plane.

Check `status` first. In the table below, depending on the state in the first column, you can trust only the values in the second column. The third column is how to handle the image.

| `status` | Usable values | Video processing |
| --- | --- | --- |
| `FrameSuccess` | All fields | Can be used. |
| `FrameError` | `status`, `sequence`, `timestamp` | It is not treated as a normal image. |
| `FrameCancelled` | `status` | Not used. |
| `FrameStartup` | All fields | It is recommended not to consume it. |

### Request completion versus buffer success

A Buffer with a normal image has `status` equal to `FrameSuccess`. For any other status, follow the handling method in the table.

Confirm with the supplier and the application owner that Buffer success is not judged only from the notification that the request has completed.

### Timestamp validity, metadata lifetime and bytesused scope

`SensorTimestamp` is the capture time stored in the request metadata. UVC fills this item with the buffer's `timestamp` without checking `status`. So do not assume a value is valid just because it is present. Check the buffer's `status` first, then use the value.

Buffer metadata is valid from the time the Buffer completes. It is no longer valid once the Buffer is reused in a new request or deleted.

`bytesused` includes the padding bytes added to each line of the image (line padding). In compressed formats, this value can differ from frame to frame.

## Residual state and buffer reclamation after failures

This section explains what remains at each failure point, and who must reclaim the buffers and when. The remaining state differs from point to point, so responsibility is also assigned per point.

### Cache, queue record and notification duties by failure point

The cache records the link between the device's Buffer numbers (indexes) and memory, and whether each is in use. `memoryType_` is the memory type value that the device object remembers. The queue record is the list of buffers that have entered the device queue.

`VIDIOC_QBUF` asks the driver to queue a buffer, and `queueBuffer` registers one buffer through that call. `streamOff` stops the device stream. `requestCompleted` is the request completion notification, and `FrameCancelled` is the status of a canceled buffer.

| Failure point | State that remains in UVC | Responsibilities to check |
| --- | --- | --- |
| Import: a cache already exists | The existing cache and `memoryType_` remain as they are. | Whoever created the existing cache must release it. |
| Import: count request fails | There is no cache, and `memoryType_` is `DMABUF`. | Retry conditions must be defined. |
| Stream start failed | It releases the cache and does not revert `memoryType_`. | You need to check whether the release request failed. |
| Queuing failure (`-EINVAL` from the plane check, `VIDIOC_QBUF` error, and so on) | `queueBuffer` returns a negative value. The index taken from the cache is returned, and the cache is kept. The common processing code cancels the request. | The application must reclaim the Buffers after it receives `requestCompleted`. |
| Stream stop failed | The cache is released, but if buffers remain in the queue, the queue record remains. `FrameCancelled` completion notifications for the remaining buffers are not raised by `streamOff`. | You must define the conditions for reclaiming Buffers without depending on completion notifications, and recovery procedures such as whether to reopen the device. Do not assume that reopening the device will recover it. |

### Leftover state on import/start/queue/stop

The four branches are different failures. They are not steps that happen in order.

> Leftover state on import/start/queue/stop  
> UVC buffer lifecycle · Identify failure point  
> Error occurred  
> Import  
> Return without release call;  
> existing cache or DMABUF  
> remains  
> Import failed  
> Start  
> Release cache, keep mode  
> Stream start failed  
> Queue  
> Return index, keep cache  
> Queueing failed  
> Stop  
> Cache released, queue records  
> remain, no cancel notification  
> Stop fails with buffers remaining  
> v1 · UVC buffer lifecycle · Identify failure point  
> v1 → v2 · Import  
> v2 · UVC buffer lifecycle · Return without release call; existing cache or DMABUF remains  
> v1 → v3 · Start  
> v3 · UVC buffer lifecycle · Release cache, keep mode  
> v1 → v4 · Queue  
> v4 · UVC buffer lifecycle · Return index, keep cache  
> v1 → v5 · Stop  
> v5 · UVC buffer lifecycle · Cache released, queue records remain, no cancel notification

### Buffer and request completion notices after queuing failure

A queuing failure cannot be detected from the return value of `Camera::queueRequest`. If the handler returns an error while putting a request into the device, the common processing code shared by all handlers cancels the request and sends notifications in the following order.

1. It changes the Buffers that are not yet completed to the cancelled state, and sends `bufferCompleted`, the Buffer completion notification, for each Buffer.
2. It sets the request status to `RequestCancelled`.
3. It sends `requestCompleted` after all previously submitted requests have finished. This is because request completions are delivered in the order of submission.

Therefore, even if you receive the buffer completion notification first, keep the request and the Buffer until you receive `requestCompleted` for that request. If an earlier request is still outstanding, the notification is delayed accordingly.

### streamOff cancellation scope and stop-failure recovery limits

Cancellation on a queuing failure differs from cancellation by `streamOff`: if queuing fails, the common processing code cancels that request even if the stream is not stopped, while `streamOff` directly cancels the buffers already queued in the device queue on stop.

UVC does not check or record the result of `streamOff`. Therefore, even if `Camera::stop`, which stops the camera, returns 0, this is not enough to conclude that the device stopped normally.

In addition, `Camera::stop` checks that no requests remain before it returns. If requests remain, it may not be able to return normally.

Reopening the device is not a recovery method with a guaranteed effect. Therefore, the acceptance procedure does not assume that reopening alone achieves recovery.

## Real-device records required for acceptance

This section explains the records to obtain from the supplier in order to make the acceptance decision. Knowing how the code behaves must be kept distinct from confirming the result on an actual device.

Request the following values as records from a real device.

1. The `fd`, `offset`, and `length` of each plane, and the number of planes in the device Format
2. The `bufferCount` requested in the configuration, the adjusted count, and the number allocated by the driver
3. Return values and error logs for allocation, import, start, queue registration, and stop
4. `status`, `sequence`, `timestamp`, and `bytesused` of the completed Buffer

If a failure is recorded, identify where it occurred and apply the previously assigned responsibility for reclaiming resources. If queue registration fails, reclaim the buffer after receiving `requestCompleted`.

If a test result is marked skipped (SKIP), it is neither a pass nor a failure. Do not use a skipped test as verification evidence for any behavior.

## <a id="d7-vendor-fence-responsibility"></a>Fence meaning and responsibility by outcome

Responsibility for cleaning up the fence is determined by the registration result and the signal result.

### Ownership relations of buffers, fences, and fds

A buffer is memory that holds image data, and a fence is a signal that indicates an earlier use has finished. The file descriptor wrapped by a fence is a number that identifies an operating system resource. One party must be responsible for cleanup so the descriptor is neither left open nor closed twice.

### Requests and buffer registration

A request is a unit of work that holds the buffers and control values used for capture and is queued to the camera. libcamera processes the request.

The application attaches a buffer to a request through a registration call and can pass a fence with it.

The registration function reports the result through its return value. `0` means success, and a negative number means failure.

### Fence handling on successful registration and signal arrival

In the normal case, the registration returns `0`, and the library waits for the fence signal. When the signal arrives, the library closes the fence.

The wait has a time limit, and expiry after that limit passes is called a timeout. When processing of a request ends, the library calls a function that the application registered in advance, which is called the request completion callback.

Reclaiming means taking out the fence left on the Buffer, so that the caller takes over responsibility for it. `releaseFence()` does this. If the Buffer has no fence, it returns null, a value that points to nothing.

### Fence responsibility by registration and signal outcome

At registration, record the return value and Fence validity. After completion, record the reclamation result for each buffer.

| When to check | Observation | Application action |
| --- | --- | --- |
| Registration | Return value `0` and a valid Fence | Keep the buffer until Request completion. The buffer owns the Fence, so do not close it separately. |
| Registration | Negative return value | The caller retains a Fence passed in a named variable. Reuse it or close it. |
| Completion | The buffer’s Fence signalled | The library removed and closed the Fence. Do not close it again. |
| Cancellation on timeout | The buffer’s Fence did not signal | Reclaim the Fence from the buffer after Request completion. Wait for previous access to end before reusing the memory. |

If all Fences signal, `releaseFence()` returns null for every buffer after completion. One null result cannot establish success for all buffers.

### Fences left with the caller after failed registration or invalidity

`std::move()` is a C++ expression that permits a move, but it does not move anything by itself. If you pass a named fence variable, the caller still owns that fence after registration fails. Even if registration succeeds, an invalid fence is not moved, so check both the return value and the fence's validity.

Even if the return value is `0`, a fence that is null or invalid is not moved to the buffer.

## Ownership contract based on registration return values

This explains the condition under which a registration call transfers ownership of the fence, that is, the responsibility for cleaning up the fence.

The buffer takes ownership of the fence only when `Request::addBuffer()` succeeds and the fence is valid. If registration fails, the caller can reuse or clean up the retained fence.

### Contract conditions for fence passing and buffer pointers

We recommend including the following conditions in the app integration rules.

- The caller keeps the fence in a named variable and then passes it on.
- The caller checks the return value and also checks whether the variable is empty.
- The buffer pointer must not be null. The implementation does not check whether the buffer is null.

### Rejection conditions for -EINVAL and -EEXIST

`-EINVAL` is the case where the stream pointer is null. The implementation checks only whether the stream is null.

`-EEXIST` is a value meaning that registration was rejected because of something that already exists. It is returned when a previous fence remains on the Buffer, or when the same stream already has a Buffer.

### Destruction of unmoved temporary fences

A temporary fence is one created directly at the call site, without being stored in a named variable. If a temporary fence is not moved, it is destroyed when that call statement ends, and if its fd was valid, the fd is closed with it.

The caller cannot obtain that fence again.

### Fence fate by result and passing form

This diagram shows an example of passing a valid fence. Responsibility for the fence depends on the return value and on how the fence was passed. Even if `Request::addBuffer()` returns 0, ownership of the fence is not transferred to the buffer if the fence is null or invalid.

> Fence fate by result and passing form  
> Application · Request valid Fence registration  
> Buffer and fence ready  
> Registration succeeds  
> Fails, held by name  
> Fails, passed as  
> temporary  
> Buffer · Own fence  
> Returns 0, fence  
> valid  
> Application · Keep  
> fence  
> Negative return,  
> named variable  
> Temporary object ·  
> Destroyed, fd  
> closed  
> Negative return,  
> temporary fence  
> v1 · Application · Request valid Fence registration  
> v1 → v2 · Registration succeeds  
> v1 → v3 · Fails, held by name  
> v1 → v4 · Fails, passed as temporary  
> v2 · Buffer · Own fence  
> v3 · Application · Keep fence  
> v4 · Temporary object · Destroyed, fd closed

### Fence validity check limited to the fd number

"`Valid`" only means that the fd number is 0 or greater. This check does not verify whether the fd is actually open or whether it is of a type that can be used as a fence.

Therefore, the side that creates the fence must guarantee that it passes an fd that is open and usable as a fence.

## Scope of signal waiting and timeout

Explains the intervals where the `300ms` time limit applies and where it does not apply.

When a request is queued to the camera, the library waits for the Buffer's fence signal before submitting the request to the device. Submitting to the device means handing the request to the camera device so that it is used for capture.

A pipeline handler is the part of the library responsible for the processing that differs for each kind of device. The pipeline handler applies `300ms` to this wait.

In the normal case, all signals arrive within the time limit, and the request becomes eligible for submission to the device.

| Item | Behavior |
| --- | --- |
| Start point | It is when the request enters the queue and starts preparing to wait. |
| Scope of application | There is one timer per request, not one per fence. |
| Some signals arrive | The timer is not restarted. |
| Request without a fence | Preparation finishes immediately, without a timer. |

### Device submission or cancellation by signal

A single timer for one request limits the wait for all fences.

> Device submission or cancellation by signal  
> Library · Start fence wait  
> Request with fences  
> All signals arrive  
> Some signals missing  
> Library · Eligible for device  
> submission  
> All signals within 300 ms  
> Library · Cancel request  
> 300 ms expired  
> v1 · Library · Start fence wait  
> v1 → v2 · All signals arrive  
> v1 → v3 · Some signals missing  
> v2 · Library · Eligible for device submission  
> v3 · Library · Cancel request

### Limits of the 300ms fence wait bound

`300ms` is the upper bound of the fence wait. It does not limit the device's capture time or the time until the request completion callback.

Completion callbacks follow the order in which requests were queued. A callback can therefore arrive later than the expiry time.

The library determines whether a fence has signaled by whether a notification has occurred that the fence's fd is readable. There is no processing that separately queries the error state of the fence.

The side that produces the signal must take responsibility for making the signal arrive within the time limit.

## <a id="d7-vendor-partial-signal"></a>Observed outcomes of partial signaling and expiry

This explains the state in which the request and Buffer end up when only some of the signals have arrived.

Take as an example a request in which a fence is attached to each of buffers A and B of two streams. In this case, the signal for A arrives within `300ms` and the signal for B does not arrive.

In this case, the whole request completes with `RequestCancelled`, which indicates a cancelled status. Even though A received its signal, it has not yet been submitted to the device, so it is cancelled as well. The same applies if the request has additional Buffers without a fence.

In the table below, the left column is the item to observe, and the other two columns are the results for each Buffer.

| Observed item | Buffer A | Buffer B |
| --- | --- | --- |
| Fence | Closed at signal time | Remains in the buffer |
| Buffer result | Cancellation | Cancellation |
| `releaseFence()` after completion | Null | Remaining fence |

### Differing fence states of two buffers

The two Buffers are cancelled together, but their remaining fences differ.

Consider A and B belonging to the same request, each with a valid fence. If A's signal is processed as a notification and its fence is released, but the 300 ms readiness timer expires while B is still waiting, both buffers are cancelled together.

If only A signals before timeout, reclamation after Request completion returns null for A and a Fence for B. The two buffers belong to the same Request but have different outcomes.

> Differing fence states of two buffers  
> Library · Close fence A  
> Only A signaled  
> 300 ms expired  
> Library · Cancel both buffers  
> Expired without B signal  
> Check buffer A  
> Check buffer B  
> Application · Reclaiming A  
> returns null  
> After request completion  
> Application · Reclaim fence B  
> After request completion  
> v1 · Library · Close fence A  
> v1 → v2 · 300 ms expired  
> v2 · Library · Cancel both buffers  
> v2 → v3 · Check buffer A  
> v2 → v4 · Check buffer B  
> v3 · Application · Reclaiming A returns null  
> v4 · Application · Reclaim fence B

### Fence signals versus buffer and request completion

A fence signal is not Buffer completion. The signal satisfies one of the readiness conditions for submission to the device.

The library sends a buffer completion notification when it finishes processing one buffer. When this notification arrives first, the request may still be in `RequestPending`, the state in which it is still being processed.

Therefore, the rule is that the fence is retrieved after the request completion callback.

### Unsignaled fences retained after camera stop cancellation

Even when waiting requests are cancelled because the camera is stopped, fences that have not signaled remain on the Buffer. Therefore, the reclaim procedure must not be placed only in timeout handling; it must also be placed in cancellation handling.

## Conditions for fence release and buffer re-registration

Who owns the Fence? An unsignalled Fence stays on the buffer. After the Request completes, the app takes responsibility for it with `releaseFence()`.

### Order of fence release and re-registration

1. Checks the cancellation status in the request completion callback.
2. The buffer pointer is kept separately.
3. `releaseFence()` is called on each Buffer. If the result is not null, responsibility for that fence passes to the caller.
4. Checks whether the earlier work has finished, or decides whether to pass the same fence again to the next registration.
5. Add the Buffer to a request whose corresponding stream is empty, and check the return value. In the normal case, `0` is returned.

### Ownership transfer of the remaining fence

> Ownership transfer of the remaining fence  
> UML / Activity  
> Application · Confirm cancel completion  
> Request completion callback  
> \[After completion\]  
> Application · Retrieve via releaseFence  
> Fence remains  
> \[Ownership acquired\]  
> Application · Decide handling  
> Review prior work state  
> \[Wait method settled\]  
> Application · Re-add to empty request  
> Decide buffer reuse  
> v1 · Application · Confirm cancel completion  
> v1 → v2 · After completion  
> v2 · Application · Retrieve via releaseFence  
> v2 → v3 · Ownership acquired  
> v3 · Application · Decide handling  
> v3 → v4 · Wait method settled  
> v4 · Application · Re-add to empty request

### Release, closing, and safety confirmation

| Behavior | Meaning |
| --- | --- |
| Reclaiming | Responsibility moves from the Buffer to the caller. The fd remains open. |
| Close | This cleans up the caller's fd. It is not an operation that sends a signal. |
| Safety check | Determines whether the earlier work has finished using the Buffer. |

**Clear the Request before adding the buffer again.** Use the default `reuse()` or create a fresh request. Avoid `ReuseBuffers` here because it bypasses Fence checks.

If prior access has ended, add the buffer without a Fence. Otherwise pass the reclaimed valid Fence with the buffer to `addBuffer()`. If this fails, a Fence passed from a named variable remains with the caller. Reuse it or close it.

Retrieving or closing the Fence does not end the previous operation. Successful registration does not give the app immediate write access. Before writing to the memory, check that the previous operation has finished and the app has the buffer back. · [Fence ownership by outcome](#d20-dev-ownership-results)

### Re-registration conditions rejected with -EEXIST

If re-registering a buffer fails with `-EEXIST`, check whether a previous fence remains on the buffer. Even after reclaiming the fence, the same error is returned if the request already has a buffer registered for the same stream.

### Reuse conditions for requests with fences

`reuse()` is a function that resets a request so that it can be used again without creating a new one. A request that uses fences either uses the default `reuse()`, which empties the Buffers, or is newly created.

`ReuseBuffers` is an option value that lets a request be used again while keeping the previously added Buffer. This approach does not go through the fence check, so the contract is that it is not used.

## <a id="d7-vendor-sample-retention"></a>GStreamer Sample Retention, Copy Choice, and Memory Reclamation Tests

The memory in this section is not a buffer imported from outside but a buffer allocated directly by libcamerasrc. First decide whether the product processes a sample briefly or retains it to read again later. Retaining the original for a long time reduces the frames available for reuse and can prevent new requests from being submitted.

For data to be retained for a long time, consider copying the pixels into separate memory owned by the app and then releasing the original sample. Creating only a new GstBuffer object while sharing the memory is not an independent copy. Check that the copy API in use creates separate memory.

Set the retention limit on the target device based on the number of buffers actually allocated to the stream and the processing delay. During streaming, the return of the last plane normally means only that the frame can be reused, not that its memory has been reclaimed. To measure reclamation, confirm that the NULL transition has completed and that the pool and source element have released their allocator references. Also confirm that all outstanding holders, including samples, buffers, and memory objects, have released their references, then compare usage with the baseline across repeated cycles. Choose an observation method whose validity has been confirmed on the target device, such as fd or dma-buf usage. The items below have not yet been verified on a device.

| Choice or test | What to observe | Pass criterion |
| --- | --- | --- |
| Retention limit | Record frame arrival while increasing the number of retained samples. | The required frame rate and latency must be met at the product limit. |
| Independent copy | Read the pixels of the copy after releasing the original. | The pixels must match the reference values and the original frame must be used again. |
| Last reference | Release the references one at a time after the NULL transition. | The remaining holders must be explainable and there must be no error during release. |
| Reclaiming | Confirm completion of the NULL transition, release of the pool and source allocator references, and release by all outstanding holders, including samples, buffers, and memory objects, then repeatedly compare usage at the pre-start baseline, during retention, and after release. | Usage measured after confirming these release conditions must be within the set baseline range and must not grow across repeated cycles. |

[GStreamer sample lifetime](#doc-32)

<a id="doc-8"></a>

For Vendors

# Request Processing, Stop and Recovery

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A Request groups settings and buffers for one capture. It may be cancelled again just after restart. Completion ends request processing. A Fence signalling the end of previous buffer use may still need to be reclaimed.

An application submits a Request with `Camera::queueRequest()` and receives the result through `requestCompleted`. Completion signals are emitted in acceptance order, but the execution order of callbacks on different threads is not guaranteed.

For products that use their own work Queue, we recommend storing the capture session number with each item to prevent late resubmission from a previous session.

A zero return from `queueRequest()` means acceptance. At completion require both `RequestComplete` and `FrameSuccess` on the intended buffer for a good image. On a cancelled request, ignore metadata other than status for a `FrameCancelled` buffer. At shutdown account for completion per request and Fence recovery per buffer.

If a configuration switch fails, keep capture stopped and choose the configuration to restore. With the camera still connected, wait for `configure()` to return 0, then prepare new buffers and Requests for the resulting streams. Submit them only after `start()` also returns 0.

[UVC single-frame request and completion · Request](#d1-fig-frame) · [Conditions for a Fifth Registration](#d8-fig-vendors-capacity)

[Request submission and completion](#doc-21) · [Request cancellation and reuse](#doc-23) · [Reconfiguration failure](#doc-24)

## Requests combining buffers and controls

A request groups the buffers used for a frame with the capture settings, called controls. Result information, called metadata, is also associated with the request. Unsupported controls must not be included.

## Capture results after request acceptance

A return value of 0 from `Camera::queueRequest()` means that the upper-level checks and request acceptance succeeded. Device registration and capture success must be checked separately. A request rejected by the upper-level checks does not enter the queue.

In UVC, if control processing, acquisition of a free buffer slot, or device registration fails, the common pipeline cancels the request and handles its completion. Emission of its completion signal may also be delayed if an earlier request is still pending.

RequestComplete means that the request completed without being cancelled. It does not guarantee that the image is valid. FrameSuccess in `FrameMetadata` indicates a valid frame, while FrameError indicates that the data is corrupted or invalid.

FrameStartup means capture succeeded, but the frame is in the image quality startup phase and is recommended for non-use. With `FrameCancelled`, `FrameMetadata` fields other than status are invalid, and the request becomes `RequestCancelled`.

### Two Outcomes After Acceptance

> Two Outcomes After Acceptance  
> Request Acceptance  
> `Camera::queueRequest()` returns 0 if the request passes  
> the upper-level checks.  
> 1  
> Accept  
> Register · Successful  
> Device Registration  
> If the device accepts the  
> buffer, wait for buffer  
> completion.  
> Register · Failed Device  
> Registration  
> If registration fails, the  
> common pipeline cancels the  
> request.  
> 2  
> Result Check  
> Check the request status and frame status separately  
> in the completion notification.  
> 3  
> Complete  
> A request accepted at the upper level subsequently succeeds or fails at  
> device registration.  
> v1 · Accept · Request Acceptance · `Camera::queueRequest()` returns 0 if the request passes the upper-level checks.  
> v2 v1 → v2 · Register · Successful Device Registration · If the device accepts the buffer, wait for buffer completion. · v1\>v2  
> v3 v1 → v3 · Register · Failed Device Registration · If registration fails, the common pipeline cancels the request. · v1\>v3  
> v4 · v2 → v4 · v3 → v4 · Complete · Result Check · Check the request status and frame status separately in the completion notification. · v2\>v4 · v3\>v4

## Completion signals in acceptance order

For each Request ID on one camera, log the return value of `queueRequest()`, the buffer completion time and the emission time of `requestCompleted`. Compare emission order with the acceptance order of calls that returned zero.

### Signal Emission When B Completes First

One camera accepts A then B and submits both without Fences. Even if B’s buffer and Request status finish first, the signal log must show A → B. Defer judgement if you only have callback times from different threads.

[Diagram of request completion signals when B finishes first](#d21-fig-developers-order)

## Buffer capacity and request limits

Queue depth is the number of requests that can be held or processed at the same time, and it must be specified for a particular queue. In a per-camera queue, later requests may wait because the request at the front is not ready or because the device submission limit has been reached.

The four buffers in the default UVC configuration and the common pipeline's limit of 32 device requests are different resources. The buffer count is not necessarily the request limit, and the limit does not mean that the actual device and driver will accept 32 registrations.

For example, if four requests using one buffer each are registered and all four slots are in use, registration of a fifth buffer may fail because no slot is free. A slot tracks a device buffer. The actual result depends on the configuration, driver, and which buffers have completed by that point.

### <a id="d8-fig-vendors-capacity"></a>Conditions for a Fifth Registration

If all four slots are still in use when registration of the fifth buffer is attempted, registration may fail because no slot is available. The common pipeline limit of 32 device requests does not mean that the actual device and driver will accept registration of 32 requests. The result depends on the configuration, the driver, and whether earlier requests have completed by then.

> Conditions for a Fifth Registration  
> Buffer Slot Preparation  
> Prepare device slots for the configured number of  
> buffers.  
> 1  
> Start  
> Four Buffer Registrations  
> The buffers for four requests are registered and  
> occupy the slots.  
> 2  
> Register  
> Fifth Registration  
> The fifth buffer registration fails if no slot is  
> free.  
> 3  
> Attempt  
> Failed Request Completion  
> The common pipeline cancels the request and handles  
> its completion notification.  
> 4  
> Result  
> This example assumes a UVC configuration with all four slots in use and  
> no buffers returned.  
> v1 · Start · Buffer Slot Preparation · Prepare device slots for the configured number of buffers.  
> v2 v1 → v2 · Register · Four Buffer Registrations · The buffers for four requests are registered and occupy the slots. · v1\>v2  
> v3 v2 → v3 · Attempt · Fifth Registration · The fifth buffer registration fails if no slot is free. · v2\>v3  
> v4 v3 → v4 · Result · Failed Request Completion · The common pipeline cancels the request and handles its completion notification. · v3\>v4

## Acceptance criteria for capacity and notification order

Define concurrent request capacity as the number of requests actually registered with and processed by the device under the required conditions. Define completion order separately as the order in which `requestCompleted` is emitted for the same camera. Do not confuse it with callback execution time.

Completion signals are emitted from the `CameraManager` thread. With the default connection, a slot connected to an Object runs immediately if it is in the same thread, or in the receiving object's event loop if it is in another thread. Ensure that pointers and references used for asynchronous delivery remain valid.

Callbacks running on the `CameraManager` thread must not block for long. Pass the following tests only when they demonstrate the product's specified capacity and order. If the conditions cannot be created or signal emission cannot be verified, mark the requirement pending.

| Input | Observation | Judgment |
| --- | --- | --- |
| Accept the required number of requests with valid buffers. | Record each request's device registration and buffer return times and its frame status to establish how many requests were registered concurrently and how they were processed. | Pass if the required number of requests is registered with the device concurrently, those requests are processed, and the frames meet the product's validity criteria. |
| Submit A and B in order and create conditions in which B completes first. | Record buffer completion, request status finalization, and completion signal emission separately. | Pass the order criterion if the request completion signals are emitted for A and then B. |
| Create conditions that cause registration to fail. | Record the acceptance return value, subsequent request status, and completion signal. | Pass the failure handling criterion if a failure after successful acceptance results in cancellation and a completion notification. |
| Reverse completion order or the required load conditions cannot be produced. | No signal emission record is available for those conditions. | Mark requirements that could not be observed as pending. |

## <a id="d8-restart-case"></a>Expected and observed results of immediate restart

Assume that on one camera, requests A and B are in the device, and request C is waiting for a fence, the signal that its buffer may be used. The user presses stop and then start right away, and the product reuses the returned requests as they are.

A and B return from the device, while C can be cancelled before reaching it. Even with all three notifications, check C’s buffer separately before reuse.

| Check target | Common expectation | Actual criterion |
| --- | --- | --- |
| Return of the stop call | Successful device stop | Separate check of device error records |
| Cancellation notification | Immediately reusable | Check of request reset and fence reclaim |
| Restart | Automatic return of previous requests | Explicit resubmission by the product |

## <a id="d8-stop"></a>Judging missed reclaim right after stop

For request reclaim, we recommend confirming that the completion notification, `requestCompleted`, is seen exactly once for each successfully submitted request. Rather than comparing only the accepted count with the notification count, match the request identifiers assigned by the product one by one to tell omissions from duplicates.

A request for which `queueRequest` returned an error directly was not accepted, so remove it from the list awaiting this notification. In contrast, keep a request that returned 0 as a target for checking the cancellation notification, even if device queuing fails later.

### Differences in reclaim results for three requests

Resetting C does not remove an unsignalled Fence from its buffer. Resubmitting with that buffer still attached can cause another timeout and cancellation.

To restart with the same configuration, check both the `stop()` result and device error logs. Account for each accepted request’s completion, reclaim remaining Fences and discard resubmission jobs from the previous run. Defer reuse if shutdown or recovery is uncertain. Prepare the requests again and resubmit only after `start()` returns zero.

Record the notification count per Request and the Fence retrieval result per buffer separately. When C completes, call `releaseFence()` on each of its buffers. `null` means no Fence remains on that buffer. If a Fence is returned, the app takes responsibility for it. Retrieval alone does not end prior use. In this test, confirm that prior use has ended before resubmitting the buffer. · [Test with only one of two Fences signalled](#d7-vendor-partial-signal)

> Differences in reclaim results for three requests  
> Different waiting locations  
> Unfinished UVC requests A and B are in the device; C  
> waits for an unsignalled fence.  
> 1  
> Pre-stop  
> Cancellation reclaim of A and B  
> When UVC stop succeeds, device buffers A and B are  
> cancelled and both requests are notified.  
> 2  
> Dev stop  
> Cancellation reclaim of C  
> C, never queued to the device, is also notified of  
> cancellation, but its buffer fence remains.  
> 3  
> Cleanup  
> Separate notification and fence checks  
> Confirm all three notifications, reclaim C's fence,  
> and confirm earlier buffer use has ended before reuse.  
> 4  
> Verdict  
> Assumes that the UVC device stop succeeds, A and B have not finished  
> before stop, and the fence of C has not been signalled.  
> v1 · Pre-stop · Different waiting locations · Unfinished UVC requests A and B are in the device; C waits for an unsignalled fence.  
> v2 v1 → v2 · Dev stop · Cancellation reclaim of A and B · When UVC stop succeeds, device buffers A and B are cancelled and both requests are notified. · v1\>v2  
> v3 v2 → v3 · Cleanup · Cancellation reclaim of C · C, never queued to the device, is also notified of cancellation, but its buffer fence remains. · v2\>v3  
> v4 v3 → v4 · Verdict · Separate notification and fence checks · Confirm all three notifications, reclaim C's fence, and confirm earlier buffer use has ended before reuse. · v3\>v4

## <a id="d8-repeat-verdict"></a>Repeated restart mixed with late follow-up work

If the product hands follow-up work of the completion notification to its own work queue, work from the previous capture can run after restart. Because the camera is running at that point, a validly reset previous request can be accepted into the new capture.

The sequence number returns to 0 after stop, so do not tell capture runs apart by sequence number alone.

Store the capture session ID when submitting the Request. Drop the work if its ID differs from the current session just before resubmission. Assigning the ID when the job runs would conceal stale work.

### Two ways of handling work from a previous run

> Two ways of handling work from a previous run  
> Holding of follow-up work  
> The product, having received the completion  
> notification, places the request resubmission work in  
> its own queue.  
> 1  
> Stopping  
> Start of a new capture run  
> The camera returns to the running state.  
> 2  
> Restart  
> No check · Resubmission by  
> previous work  
> If the other acceptance  
> conditions are met, a previous  
> request can be mixed into the  
> new capture.  
> Checked · Discarding of  
> previous work  
> The product detects the run  
> mismatch and reclaims  
> resources without  
> resubmission.  
> 3  
> Assumes that the product defers resubmission after notification to  
> separate work. This does not mean that libcamera provides a run check.  
> v1 · Stopping · Holding of follow-up work · The product, having received the completion notification, places the request resubmission work in its own queue.  
> v2 v1 → v2 · Restart · Start of a new capture run · The camera returns to the running state. · v1\>v2  
> v3 v2 → v3 · No check · Resubmission by previous work · If the other acceptance conditions are met, a previous request can be mixed into the new capture. · v2\>v3  
> v4 v2 → v4 · Checked · Discarding of previous work · The product detects the run mismatch and reclaims resources without resubmission. · v2\>v4

## <a id="d8-preview-switch"></a>Decisions remaining after the failure screen

Assume that a user stops preview A, selects configuration B, and the switch fails. Returning the screen to A may seem sufficient, but a failure return does not mean that the device has reverted to the A settings.

Under the public contract, a Stream remains valid until the next `configure()` or `release()` call, and this is not limited to successful calls. Therefore, no promise should be made that the Stream and Request objects of A remain usable after a failure.

Here, a Stream is a video output flow, and a Request is an object that bundles Buffers and settings to request capture.

## <a id="d8-validity"></a>Point at which request resumption is allowed

After a failed switch, do not probe recovery by submitting the old Request. Acceptance cannot confirm that the size, format and device state agree. · [State retained at each failure point](#d24-configure-failures)

### Product recovery branches after a switch failure

The product must first choose whether to recover by returning to A or retrying B. Assuming the Camera is connected and A has finished stopping, the recommendation in either case is to wait for a new `configure()` to return 0 and prepare Stream, Buffer, and Request objects again from its result before starting. Submit requests only after `start()` also returns 0.

Compare the output video with the size and format of the chosen configuration. This is a proposed product policy, not behavior that the library enforces in full.

> Product recovery branches after a switch failure  
> End of A capture  
> Check the return value of `stop()` and the retrieval  
> results of previous Request objects.  
> 1  
> Stop  
> B apply failure  
> Record the `configure()` error and hold capture  
> resumption.  
> 2  
> Switch  
> Success · New object setup  
> If `configure()` for the chosen  
> configuration, A or B,  
> returns 0, prepare Buffer and  
> Request objects with the  
> resulting Stream, then submit  
> after `start()` returns 0.  
> Failure · Capture kept  
> stopped  
> If `configure()` for the chosen  
> configuration or the following  
> `start()` fails, do not submit,  
> and hand over to the fault  
> response procedure.  
> 3  
> This proposed product policy assumes the Camera remains connected and  
> the process has not terminated.  
> v1 · Stop · End of A capture · Check the return value of `stop()` and the retrieval results of previous Request objects.  
> v2 v1 → v2 · Switch · B apply failure · Record the `configure()` error and hold capture resumption. · v1\>v2  
> v3 v2 → v3 · Success · New object setup · If `configure()` for the chosen configuration, A or B, returns 0, prepare Buffer and Request objects with the resulting Stream, then submit after `start()` returns 0. · v2\>v3  
> v4 v2 → v4 · Failure · Capture kept stopped · If `configure()` for the chosen configuration or the following `start()` fails, do not submit, and hand over to the fault response procedure. · v2\>v4

## Test execution that protects real devices

Separate tests that induce configuration failure from tests that misuse old Request objects. Do not resubmit old Buffer or Request objects on a real device; check this counterexample on a test double that does not reach hardware.

Before testing, obtain approval for the failure injection method and device protection conditions for the target product. Test revalidation rejection and device apply failure in the order shown in the diagram below.

State rejection is a separate test that calls `configure()` before A is stopped; confirm `-EACCES`, then stop A and end the test. Device disconnection is also a separate test; once `configure()` returns `-ENODEV`, record a halt without attempting reconfiguration on the same Camera.

Also check a device apply failure during the first configuration and a reconfiguration failure on a Camera with a history of success as separate cases.

### Test progression with protection conditions

> Test progression with protection conditions  
> Stop condition setup  
> Define device protection conditions and record items  
> before starting the test.  
> 1  
> Prepare  
> Normal A capture  
> Record A's Request completion and video format as  
> baseline values.  
> 2  
> Baseline  
> Induced B switch failure  
> Stop A, apply one selected failure point, and check  
> the return value.  
> 3  
> Failure  
> Apply new configuration  
> Prepare new objects only when `configure()` returns 0;  
> submit the new Request after `start()` returns 0.  
> 4  
> Recovery  
> Verify · New capture verdict  
> If `configure()` and `start()`  
> succeed, compare the new  
> Request completion status and  
> video size and format.  
> Verify · Stop on failure  
> If `configure()` or `start()`  
> fails, stop submission and  
> capture.  
> 5  
> Applies only to revalidation rejection and device apply failure on a  
> Camera that remains connected. Assumes an approved test environment  
> capable of injecting device failures, with no submission of old objects  
> to a real device.  
> v1 · Prepare · Stop condition setup · Define device protection conditions and record items before starting the test.  
> v2 v1 → v2 · Baseline · Normal A capture · Record A's Request completion and video format as baseline values. · v1\>v2  
> v3 v2 → v3 · Failure · Induced B switch failure · Stop A, apply one selected failure point, and check the return value. · v2\>v3  
> v4 v3 → v4 · Recovery · Apply new configuration · Prepare new objects only when `configure()` returns 0; submit the new Request after `start()` returns 0. · v3\>v4  
> v5 v4 → v5 · Verify · New capture verdict · If `configure()` and `start()` succeed, compare the new Request completion status and video size and format. · v4\>v5  
> v6 v4 → v6 · Verify · Stop on failure · If `configure()` or `start()` fails, stop submission and capture. · v4\>v6

## <a id="d8-vendor-android-results"></a>Acceptance tests for required Android outputs and JPEG error results

The Android adapter in public libcamera provides stream configuration, JPEG and NV12 post-processing, and result and error notification. Vendors must decide the output combinations and sizes required by the target product and verify them down to the actual data. The pass criteria here are proposals for acceptance testing and have not yet been verified on a real device.

Check the output configuration in `CameraDevice::configureStreams`. The JPEG implementation starts at the encoder selection in `PostProcessorJpeg::configure`, where ChromeOS builds use EncoderJea and other builds use EncoderLibJpeg. For the maximum JPEG size, check both `CameraDevice::maxJpegBufferSize` and jpegBufferSize of the target buffer backend.

For JPEG, verify the size information and the actual decoding result even when the buffer status is OK. In particular, do not assume that insufficient space in libjpeg is reported as a buffer error. The pass criteria for the flush test follow the camera3.h contract for device API 3.3, which this adapter declares. Under that contract, `flush()` must return only when no requests or buffers remain outstanding, and must return within 1000 ms. This is a requirement to verify by testing, not behavior that the current implementation guarantees.

| Test | Observed result | Pass criterion |
| --- | --- | --- |
| Output combinations required by the product | Configuration return value and buffer status per output | Every combination configures and the data of each output is correct. |
| Complex scene at maximum size and quality, including thumbnail | JPEG size, buffer capacity, decoding result | The data and the trailing size information fit within the buffer and the image decodes. |
| Induced JPEG space shortage | Buffer status, error notification, actual data | Corrupted or empty output is not delivered as OK. |
| Post-processing destination fence exceeding 300 ms | Buffer error, release_fence, result order | The error and fence of the affected buffer are delivered and acceptance order is preserved. |
| libcamera request failure | Request error, shutter, status of all buffers | A request error and errors for all buffers are delivered, with no shutter. |
| flush with concurrent request submission during post-processing | `flush()` return timing, per-request errors, buffer status and return count, release_fence | `flush()` returns within 1000 ms with no requests or buffers outstanding, and every output buffer has been returned exactly once, with none missing or duplicated. Requests in process at the time of the call either complete normally or end with errors matching the scope of the failure. Requests newly submitted after `flush()` starts and before it returns get a request error, with all output buffers returned in error. The release_fence of an error buffer is the received acquire fence if it was not waited on, or -1 if the wait has completed. |
| close and reconfiguration during post-processing | Crashes, memory access errors, shutdown time | No errors or hangs occur in repeated tests. |
| Repeated request failures and flush | Internal buffer count and memory usage | Neither keeps growing with the number of repetitions. |

[Android requests and results](#doc-26)

<a id="doc-9"></a>

For Vendors

# Android Camera Notification and Opening

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A `PRESENT` notification reports that an external camera is available. Opening it can still fail. After the adapter invokes the notification function (callback) registered by the framework, the device may be removed or another process may acquire it.

The Android HAL adapter reports PRESENT when camera registration succeeds and a callback exists. External cameras that were connected before callback registration and are still present are reported when the callback is registered. The adapter rechecks the callback, camera list and exclusive ownership at open time, so test notification reception and successful opening separately.

If an external camera's `PRESENT` notification is missing, check the HAL initialization log first. If the configuration file exists but is invalid, the HAL camera manager logs `HAL configuration file is not valid` and fails to initialize.

Once the HAL camera manager has initialized, check whether it has successfully registered the same libcamera ID in the current HAL process. How the manager classifies a reconnected camera depends on whether registration succeeded before.

A camera is new if registration has never succeeded, including when it reconnects after a failed first attempt. If libcamera reports an external camera, the manager treats it as external unless the HAL configuration sets `location` to `front` or `back`, which makes it internal. The manager also treats a camera as internal if libcamera reports no location or a location other than external. Registration of an internal camera requires a valid configuration file and a camera entry. A Front or Back Location property is used when present; if the Location property is absent, facing is required in the configuration. If the Rotation property is absent, rotation is required in the camera entry.

**A previously registered camera keeps its classification.** The adapter reuses the Android camera number stored for that libcamera ID. For example, if a camera registered as external reconnects with the same ID, the adapter tries to register it as external again without rechecking its classification against `location`.

If registration fails, look for `HAL configuration file is mandatory for internal cameras`, `HAL configuration entry for internal camera` or `Failed to initialize camera` in the log.

If opening fails, record the error code and define retry and user guidance in your product.

[Connection Paths from Apps to Cameras · Android HAL](#d1-fig-stack) · [Notification timing and open outcomes](#d9-fig-vendor-present-not-open)

[Connection notification and acquisition](#doc-13)

## Notification and opening structure for external cameras

The product must define whether it supports external cameras and the permitted concurrent use of the same or different cameras in the same or separate processes. Judge each combination by the open result, actual frames, whether existing capture continues, and the result of retrying after release. Hotplug means connecting or disconnecting a device while the product is running. If the requirements specify only hotplug support, define which behavior counts as a pass.

### Callback relationship between adapter and framework

In the HAL that connects the Android framework to the camera implementation, an adapter connects libcamera. When a callback is registered, it reports PRESENT for an added camera and NOT_PRESENT for a removed external camera. External cameras added before callback registration are reported as PRESENT when the callback is registered.

### From camera registration to exclusive acquisition

A camera identifier is the name libcamera uses to distinguish cameras. A HAL ID is the number the adapter assigns to a camera. Internal camera numbers start at 0, and external camera numbers start at 1000.

A connected camera is then used in the following order.

1. The adapter checks the camera and adds it to its own camera list. This is called registration.
2. The adapter sends the `PRESENT` notification.
3. The framework asks the adapter to use a camera. This request is the open.
4. The adapter checks the conditions at that moment again and obtains the right to use the camera alone. This right is exclusive access, and obtaining it is called acquisition.

In a normal connection of an external camera, both receipt of `PRESENT` and a successful open occur. Opening is a separate step from the notification, so it can fail even if the notification was received. Therefore, you must connect a camera on the target product and check each of the two results.

Cameras connected before the callbacks are registered are handled differently depending on whether they are external or internal. If an external camera remains in the list, the adapter reports `PRESENT` when the callbacks are registered. No notification is sent for internal cameras at this time. This is because internal cameras are considered to already exist when the Android framework loads the adapter.

## Internal and external classification by location and configuration

A camera is handled as external or internal depending on the conditions, with some exceptions. USB is a standard for connecting a computer and peripheral devices. A camera connected over USB is not always handled as external.

UVC is a standard that defines how video devices such as webcams communicate over USB. Some cameras are reported as external even though they are fixed to the device, such as a UVC camera built into a laptop. The code description states that the intent is to specify the location in the configuration file to correct such cases.

### New camera registration by location and configuration

A new camera is one that has not yet been successfully registered in the current process. An internal candidate is a camera being considered for registration as an internal camera; this includes a new camera with no location information at all.

A camera that has been registered successfully before is not classified again; registration is retried with the previous ID and classification.

In the table below, the 'Situation' column is the state of the device's report and of the configuration, and the 'Result' column is how the adapter handles it. Classification based on the configuration applies to new cameras. `init` in the table is the function called when the HAL module is initialized.

| Situation | Result |
| --- | --- |
| Reported as external and there is no configuration entry. | Registration is attempted as external. |
| Reported as external, but the configuration specifies front or back. | Classified as internal and registration is attempted. |
| Internal candidate, but there is no configuration file or matching entry. | Not registered, and there is no notification. |
| The configuration file content is invalid. | Internal initialization stops, so neither built-in nor external cameras are registered. |

Even if the configuration file is invalid, the module `init` returns success (0). The error code does not reveal this, so you must check for the `HAL configuration file is not valid` log.

### Registration paths by ID history, location

A previously seen camera is not reclassified, and even when registration is attempted, there is no notification if initialization fails.

> Registration paths by ID history, location  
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
> `Configured` location  
> entry exists  
> Adapter · Do not  
> register  
> Internal candidate,  
> no config entry  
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

### Location configuration and registration checks for internal cameras

If a camera is to be treated as built-in, check the location entry in the configuration file with the development team. Registration is normal if it matches the results in the table. If it differs or there is no notification, look for the cause in the configuration entry and the log.

### Precedence between reported and configured locations

If the device reports front or back and the configured value differs, the adapter uses the value reported by the device. The warning log left in this case is `Camera location does not match configuration file`. The configured value takes precedence when the device reports external.

### IDs, classification, and notifications on reconnection

If a camera reconnects with the same camera identifier within the same process, it keeps its previous ID and classification. If there is a callback and re-registration succeeds, a `PRESENT` notification is sent even for a built-in camera.

A camera classified as built-in does not increase the number of cameras reported by the adapter again, even when it reconnects. Removing a built-in camera does not send a `NOT_PRESENT` notification, and the reported number of cameras does not decrease either.

## PRESENT notification versus successful opening

`PRESENT` reports that the camera has been registered. Whether it can be opened depends on conditions at the time of the open request.

### Registration conditions for PRESENT delivery

Registration must succeed before a notification can be sent. During registration, the adapter briefly acquires the camera and reads its capability information. At this time, it also initializes the streams and metadata.

A stream is one output through which a camera delivers video. Metadata here is information that holds the characteristics of the camera.

If acquisition or initialization fails, the camera is not added to the list and there is no notification.

If a callback already exists at registration, it receives `PRESENT` immediately. An external camera registered before the callback receives `PRESENT` when the callback is registered, if the camera is still in the list. Therefore, the notification is not missed merely because the camera was connected first.

### Open-time checks of callback, camera list, and access

When the adapter receives an open request, it checks the following conditions again.

1. The notification callback must be registered.
2. The camera with the requested ID must still be in the list.
3. Exclusive use of the camera must be newly obtained at that time.

If any one of these conditions is not met after the notification is received, the adapter returns an error.

### <a id="d9-fig-vendor-present-not-open"></a>Notification timing and open outcomes

If acquisition or initialization fails during registration, there is no notification, and opening can still fail after a notification is received.

The diagram applies only if the external camera remains registered until `setCallbacks`. An open error is returned if the camera ID is no longer in the list or exclusive access cannot be acquired. If acquisition or initialization fails during registration, no notification is sent. If a previously registered external camera with an ID of 1000 or higher is removed before callback registration, `cameraRemoved` risks accessing the callback without a null check.

> Notification timing and open outcomes  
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

### Separate tests for notification and opening

Connect the camera on the target product, then try to open the same ID. Record `PRESENT` and the open result separately. Both must succeed for the test to pass.

If no notification arrives, check registration logs. If opening fails after notification, compare the error code with the connection and ownership state at that moment. · [Access during registration and opening](#d13-dev-temporary-acquire)

### Product behavior for open failures after notification

The product behavior must include the case where opening fails after the notification is received. The product must decide whether to retry and how to inform the user.

## Notification and opening failure diagnosis and release risks

This section explains what information to gather first when there is no notification or opening fails, and what risks to review before release.

### Registration logs for missing notifications

Check whether the following logs are present. Each log tells you at which stage registration stopped.

- `Failed to temporarily acquire the camera`: The camera could not be acquired temporarily during registration.
- `Failed to initialize camera`: Camera initialization failed, so adding to the list and notification were skipped.
- `HAL configuration file is not valid`: The configuration file is invalid and internal initialization was aborted. Even then, the module `init` returns success (0).

### Checks by open error code

Collect both the error code at the time of failure and the log just before it. The left column of the table below is the value the adapter returned for the open request, and the right column is what to check first.

| Result of the open request | What to check first |
| --- | --- |
| `-EUSERS` | Check whether the camera is already open, whether another process is using it, or whether acquiring device resources failed. |
| `-ENODEV` | Check callback registration, the ID, and whether the camera was disconnected. |
| Any other value | Record the value as is and pass it to the development team. |

Do not conclude from the value `-EUSERS` alone that another app is using the camera. This is because several causes are converted to the same value.

### Test records from connection through reconnection

Ask the development team to run connection, notification, open, disconnection, and reconnection once in that order on the target product, and to record the following items for each connection.

- Camera identifiers
- HAL ID
- Notification received
- Error codes and logs

For the HAL ID to appear in the log, you must enable the HAL's Debug log.

### Risks of removal before callback registration or during use

The following two risks must be reviewed before release.

- If an external camera is disconnected before the notification callback is registered, the code has a path that performs an invalid memory access.
- Safe shutdown when an open camera is disconnected is marked as remaining implementation work.

<a id="doc-10"></a>

For Vendors

# Connecting Existing V4L2 Applications to libcamera

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Suppose you want to connect a V4L2 capture application that already works well to a libcamera camera. `Running` it through libcamerify lets you try the application code as is. However, the way the application makes its calls must fall within what the compatibility layer supports.

[Connection Paths from Apps to Cameras](#d1-fig-stack) · [Capture Flow on One Original fd](#d10-fig-vendors-normal-capture-flow)

## Call Sites to Check First in the Application

Running the app with `libcamerify` lets the compatibility layer intercept the C library’s open and openat calls and their variants. `SystemDevices` lists the system device numbers associated with a camera. The opened node’s device number must be on that list to reach the camera.

If no camera matches, the real device is opened as is, and the libcamerify -d log shows a No camera found for message with the path. Code that duplicates an fd with dup2 or fcntl is not intercepted and should be avoided.

First look at the code where the application opens the device. If it is not connected, check the message and path in the libcamerify -d log.

The supported scope is single-planar VIDEO_CAPTURE, MMAP memory, and one Stream. An application that needs USERPTR, DMABUF input, multiplanar capture, or multiple Streams cannot be connected as is.

An ioctl that is not on the supported list, including control calls such as QUERYCTRL, G_CTRL, and S_CTRL, fails with ENOTTY. If you must have such features, consider an implementation that uses the libcamera API directly.

Compare the ioctl calls your application uses with the supported list below.

The compatibility layer is built when the meson v4l2 option is not disabled. The default is auto; to enable it explicitly, specify -Dv4l2=enabled.

After installation, run the application by placing its launch command after libcamerify -d. The -d option turns on compatibility layer logging.

A `QUERYCAP` driver of libcamera identifies the compatibility layer. Neither this result nor a successful `open` proves that the camera was acquired.

Cleanup depends on how far capture progressed. If you stopped after `QBUF` but before `STREAMON`, `STREAMOFF` alone leaves pending entries. Unmap the buffers and free them with a zero-count `REQBUFS` before configuring again.

Test the case where another process is using the camera only in a separate test process that can safely be terminated.

If the log shows Failed to acquire camera, make no further configuration calls, terminate the process, and start it again. Closing and reopening in the same process is not a way to recover, because the internal reference count goes wrong.

| Purpose | Supported ioctls, VIDIOC\_ prefix omitted |
| --- | --- |
| Device and input queries | QUERYCAP, ENUMINPUT, G_INPUT, S_INPUT |
| Priority | G_PRIORITY, S_PRIORITY |
| Format | ENUM_FMT, ENUM_FRAMESIZES, G_FMT, TRY_FMT, `S_FMT` |
| Buffer | `REQBUFS`, QUERYBUF, PREPARE_BUF, `QBUF`, `DQBUF`, EXPBUF |
| Stream and frame interval | `STREAMON`, `STREAMOFF`, G_PARM, S_PARM |

## Call Sequence for Normal Capture

Let us follow the sequence up to the point where the application receives one frame. It is safest to handle buffer setup, waiting, and release through the single original fd that was opened first.

After `S_FMT`, read back the returned format and size, because the requested values may be adjusted.

Pass buffers to `QBUF` in order starting from index 0. `DQBUF` does not pick out the buffer that actually completed but returns indexes in sequence. You must therefore queue the same indexes again in the order you received them. Changing the return order because some frame processing finishes later can make the returned index disagree with the image content, so also test that each index matches its image.

### <a id="d10-fig-vendors-normal-capture-flow"></a>Capture Flow on One Original fd

> Capture Flow on One Original fd  
> Device and format setup  
> Call open, QUERYCAP, format and size enumeration,  
> and `S_FMT` in that order.  
> 1  
> Prepare  
> MMAP buffer setup  
> After `REQBUFS`, call QUERYBUF and mmap for each  
> buffer, specifying PROT_READ and MAP_SHARED.  
> 2  
> Buffers  
> Buffer queuing and start  
> `QBUF` from index 0, then call `STREAMON`.  
> 3  
> Start  
> Frame reception and return  
> Repeat poll, `DQBUF`, frame processing, and `QBUF` of  
> the same index.  
> 4  
> Loop  
> Stop and resource release  
> Call `STREAMOFF`, every munmap, `REQBUFS` with count  
> 0, and close in that order.  
> 5  
> Teardown  
> This shows the case where every call succeeds, and the return value of  
> each step must be checked separately.  
> v1 · Prepare · Device and format setup · Call open, QUERYCAP, format and size enumeration, and `S_FMT` in that order.  
> v2 v1 → v2 · Buffers · MMAP buffer setup · After `REQBUFS`, call QUERYBUF and mmap for each buffer, specifying PROT_READ and MAP_SHARED. · v1\>v2  
> v3 v2 → v3 · Start · Buffer queuing and start · `QBUF` from index 0, then call `STREAMON`. · v2\>v3  
> v4 v3 → v4 · Loop · Frame reception and return · Repeat poll, `DQBUF`, frame processing, and `QBUF` of the same index. · v3\>v4  
> v5 v4 → v5 · Teardown · Stop and resource release · Call `STREAMOFF`, every munmap, `REQBUFS` with count 0, and close in that order. · v4\>v5

## <a id="d10-release-and-errors"></a>Returned count and Release Conditions

Even if `REQBUFS` requests four buffers, size arrays and loops from the returned `count`. Wait for downstream users to finish before requeuing with `QBUF` or releasing the buffer.

Match the failing call and its error code with the compatibility layer log. · [Buffer control by file object](#d25-buffer-ownership)

Test restart after stopping and resolution changes separately, using the app’s actual call sequence. If `STREAMON` fails on restart, do not retry it in a loop. Check each return value as you issue `STREAMOFF`, unmap every mapping with `munmap` and issue `REQBUFS` with count zero. For a successful restart, label the old image A and the new one B. The first `DQBUF` must use a current-run completion record and show B. An old record or A means failure. Withhold judgment if the record cannot be traced.

If the app stops before consuming all completions, the first `DQBUF` after reallocation may reflect a previous run. A smaller new `count` also risks an out-of-bounds access in an internal array.

**Restart test.** Keep the buffer count unchanged. Capture marker A before stopping, switch to marker B while stopped and keep B in view after restarting. Log the run and buffer index in the app and check the first image. Seeing B alone does not establish that the completion record is new.

In an instrumented compatibility layer, save the run ID at Request submission. In `requestComplete()`, tag the completion record with the saved ID, even if the callback runs after a restart. Trace which index each record updates in `updateBuffers()`. For the index returned by the first `DQBUF`, compare the run tag of the applied record with the current run. Pass if the runs match and the image shows B. Fail if the record is stale or the image shows A. Indices can be reused, so leave the result inconclusive if you cannot trace the record.

| Situation | Application action | Point to check |
| --- | --- | --- |
| `REQBUFS` success | QUERYBUF and mmap for the returned count | No reuse of the requested number as is |
| Failure of a `REQBUFS` that allocates buffers | Stop buffer ioctls and mmap on every fd opened for that camera and restart the process | No assumption that closing and reopening recovers |
| `EAGAIN` from `DQBUF` | Wait again with poll for a nonblocking fd | Blocking mode determined by the setting at open |
| ERROR flag | No use of that frame as a normal result | Distinction between `DQBUF` success and frame validity |
| EXPBUF fd handoff | Close the fd separately after the receiver finishes using it | Check of the fd value even when the return value is 0 |
| `STREAMON` failure | `STREAMOFF`, munmap, and `REQBUFS` with count 0 instead of repeating `STREAMON` | Return values of the release calls as well |
| Stop after `QBUF` only, before `STREAMON` | Release with `REQBUFS` count 0 and configure again before any new `QBUF` | `STREAMOFF` alone does not empty the pending list |
| Restart after stopping during capture | Set up again in this order: `STREAMOFF`, every munmap, `REQBUFS` with count 0, `S_FMT`, a new `REQBUFS`, QUERYBUF and mmap, `QBUF`, and `STREAMON` | `QBUF` right after the stop can fail with ENOMEM for cancelled buffers, and old completion records can remain even after setting up again, so test restart separately |
| Buffer release with count 0 | Request after `STREAMOFF` and every munmap | `EBUSY` while mappings or running state remain |
| Resolution change and reconfiguration | Call `STREAMOFF`, every munmap, `REQBUFS` with count 0, `S_FMT`, and a new `REQBUFS` in that order | `S_FMT` and `REQBUFS` with count above 0 do not guard against mappings or running state for you |

[Application features and integration paths](#d1-key-features) · [Per-file control and shared pool](#doc-25)

<a id="doc-11"></a>

For Developers

# Camera Discovery and the First Frame

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A program may start `CameraManager` successfully and still find the camera list empty. Even when a camera is listed, the app must check whether it can acquire it.

`CameraManager::start()` waits until the dedicated manager thread reports that it has enumerated the devices and finished initialization. In the meantime, each Pipeline Handler, which handles a kind of device, finds the devices it handles in `match()`, then creates and registers a Camera.

`CameraManager` manages the camera list while handlers configure their respective devices, giving the app a common entry point for finding and using a camera. A capture request then passes through the camera and handler for processing, and a completion signal returns to the app. · [Architecture and the path of a single frame](#d1-architecture)

The application gets a copy of the current list with `cameras()`, then acquires the right to use a camera with `acquire()`.

After acquisition, the app creates a candidate, sets the requested values and calls `validate()`. Stop on `Invalid`. For `Adjusted`, check whether the revised outputs meet the requirements. The `cam` option `--strict-formats` rejects adjustments too. Only a successful `configure()` establishes the device configuration.

Prepare image buffers for the configured streams. Call `createRequest()` to create a Request for one capture and `addBuffer()` to associate each stream with its buffer. Connect `requestCompleted` and submit with `queueRequest()` only after the camera’s `start()` succeeds. Do not submit if configuration or startup fails. If submission itself is rejected, do not wait for that request to complete.

At the first completion notification, check the Request status. Do not count `RequestCancelled` as a successful capture. For `RequestComplete`, inspect `FrameMetadata::status` on the image buffer you intend to use. Count that image as a good frame when its status is `FrameSuccess`.

Exclude `FrameStartup` images captured before quality settles and `FrameError` images with data errors. To continue, check for another accepted request. If none is pending, verify the camera is running and the buffer is available, then prepare and submit another request. Wait for completion only after acceptance. Do not resubmit a request cancelled during shutdown before restarting.

When finished, check that `stop()` returns zero before calling `release()`. If stopping fails, do not proceed to release. A zero return from `release()` confirms that ownership has been relinquished.

Start reading from `CameraManager::start()`. If the list is empty, examine the matching and registration stages that come before the query function.

[From Camera Discovery to Capture Start · Handler matching](#d1-fig-discovery) · [From UVC factory discovery to match success](#d11-view-registered-handler-paradox)

[Stream candidates and paths](#doc-16) → [Buffer allocation and registration](#doc-19) → [Request submission and completion](#doc-21)

[Product Structure and First Frame](#doc-3)

## Object relationships for camera discovery, registration, and use

`CameraManager` is the entry point object through which a program makes its first request to libcamera. libcamera is an open source library for handling cameras. This object finds devices and manages the camera list.

This work is done on a dedicated thread called the manager thread.

The enumerator is in charge of finding devices. An enumerator is an object that checks the devices in the system one by one and collects them.

Among the devices found, a media device is represented by an object called `MediaDevice`. A media device is the unit through which the Kernel reports how a video device is composed. The Kernel is the central part of the operating system.

A pipeline handler is an object that takes charge of the processing that differs for each kind of device. From here on, it is called a handler. For example, the `uvcvideo` handler takes charge of cameras that follow the USB video device standard (UVC).

A factory is an object that creates handler objects. A registered factory does not mean that a device for it to handle has been found.

When a handler finds a device to take charge of, it creates a `Camera` object and registers it in the manager's list. `Camera` is the object a program uses to work with one camera.

CamApp runs cam, while CameraSession selects and uses a single camera.

### Discovery and Registration Responsibilities

> Discovery and Registration Responsibilities  
> Responsibility  
> Responsibility  
> Camera  
> Enumerator  
> `CameraManager`  
> handler  
> creates  
> registers cameras with  
> delegates device discovery to  
> The connections show discovery and registration responsibilities rather  
> than call order.  
> v2 · Camera  
> v4 · Enumerator  
> v3 · `CameraManager`  
> v1 · handler  
> v1 → v2 · creates  
> v1 → v3 · registers cameras with  
> v3 → v4 · delegates device discovery to

## Normal flow from manager startup to shutdown

After starting the camera manager, the program selects a camera, acquires exclusive access, and prepares the output configuration if a camera selection option is specified. Appearing in the list does not guarantee that the camera can be acquired. If the capture option is present, the program starts capture and stops it when finished. It then releases access and shuts down the camera manager.

```
Start manager: wait until initialization finishes
List cameras: copy the current camera list
Select and acquire: choose by number or ID, then obtain the right to use it
Configure and capture: set output conditions and receive video
Clean up: stop capture, then return the right to use it
Shut down: stop the manager last
```

Here, an ID is a name that distinguishes one camera from other cameras.

## Initialization notification and list query timing

`start()` is the function that starts the manager. The thread that calls this function is different from the manager thread that initializes the devices.

So `start()` waits for a notification that initialization has finished. This is to keep the calling thread from reading the list too early.

### Notification between the calling and manager threads

When is initialization completion reported, and what does `CameraManager::start()` wait for before returning the result?

> Notification between the calling and manager threads  
> UML / Sequence  
> Caller  
> Manager  
> Manager thread start · Then a locked completion  
> check, with a conditional wait if incomplete  
> \[Initialization finished and result published\]  
> Initialization completion notice · Result and  
> completion flag published under lock,  
> notification after unlock  
> The order of notification and waiting, and the timing of wake-up, are not  
> guaranteed.  
> v1 · Caller · Manager thread start  
> v1 → v2 · Initialization finished and result published  
> v2 · Manager · Initialization completion notice

It is not a problem if the notification happens before the wait. This is because the waiting side checks a value called `initialized_` as its condition, not the notification itself. A lock object called `mutex_` protects this value.

If initialization returns a non-negative result, the caller returns zero; otherwise, it requests the manager thread to exit, waits for it, and returns the error.

The handler registers a camera with the `registerCamera()` function. This function directly calls `addCamera()`, which puts the camera into the list, on the manager Thread.

Therefore, a camera that is registered successfully during the initial matching enters the list before `start()` returns. Matching is the stage in which a handler finds the device it will be responsible for and tries to set up cameras.

If the ID duplicates that of an existing camera, an error is logged and the camera is not added to the list.

A successful `start()` does not mean that all devices are ready. A device that becomes ready late can be matched again later on the manager thread.

Therefore, a program that must not miss added devices should also consider the `cameraAdded` notification. With this notification, a function connected in advance is called when a camera is added. That function should not do work that blocks for a long time.

## <a id="d11-empty-snapshot-path"></a>Conditions for an empty camera list

`cameras()` copies the manager’s current list under lock. It does not start another device scan.

`cam -l` prints this snapshot.

### Empty-list output after successful startup

When the camera manager starts successfully, `CamApp` prints the list heading and then displays each item in the copied list.

> Empty-list output after successful startup  
> UML / Activity  
> CamApp · Camera manager startup  
> Successful start call during initialization  
> \[Successful startup and list  
> option set\]  
> CamApp · List heading output  
> Printed by run when listing is requested  
> \[List query after the heading\]  
> `CameraManager` · Current camera list copy  
> Locked cameras copy without new device discovery  
> \[No entries in the copy\]  
> CamApp · Empty list traversal end  
> Heading only, with no camera entries  
> This path alone does not reveal why the list is empty.  
> v1 · CamApp · Camera manager startup  
> v1 → v2 · Successful startup and list option set  
> v2 · CamApp · List heading output  
> v2 → v3 · List query after the heading  
> v3 · `CameraManager` · Current camera list copy  
> v3 → v4 · No entries in the copy  
> v4 · CamApp · Empty list traversal end

If there are no entries, the loop does not run even once, so only the header remains. In contrast, if `start()` fails, execution does not reach the `run()` function that prints the list, and an error is printed.

The list can be empty even when `start()` succeeds. The initialization function `init()` returns the negative error value `-ENODEV` if it cannot create the enumerator. It returns the same value if `enumerate()`, which checks the devices, fails. The diagram calls this check device enumeration.

In contrast, `createPipelineHandlers()`, which carries out handler matching, has no return value. So `init()` returns 0 even if not a single camera is created.

The manager Thread stores the result of `init()` in a value called `status_`, and sends the notification after releasing the lock. The calling Thread finishes waiting and reads this value.

### Camera list initialization, query, and shutdown flow

Trace the two paths separately in the diagram. Startup can fail, or it can succeed with no cameras registered. · [When matching stops for a factory](#d12-match-loop)

> Startup wait and device enumeration  
> 01 CamApp caller thread · Call `start()`  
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
> Repeat `match()`  
> attempts  
> Continuation  
> 06 manager thread ·  
> Set, unlock, then  
> notify  
> Continuation  
> Follow the link conditions and target event numbers, not the panel order.  
> v1 · 01 CamApp caller thread · Call `start()`  
> v1 → v2 · Calling thread waits  
> v1 → v3 · Start manager thread  
> v2 · 02 CamApp caller thread · Begin waiting  
> v3 · 03 manager thread · Create enumerator, scan  
> v2 → v4 · Check condition  
> v3 → v5 · Enumeration succeeded, factory available  
> v3 → v6 · Enumeration failed or no factory  
> v4 · 07 CamApp caller thread · End wait, read status\_  
> v5 · 04 manager thread · Repeat `match()` attempts  
> v6 · 06 manager thread · Set, unlock, then notify

The function that attempts matching is `match()`. The manager takes one factory, creates a new handler on each attempt, and calls this function. If `true` is returned, it creates yet another handler and tries again. If `false` is returned, it ends the loop for that factory.

> Handler matching and camera registration  
> 04 manager thread · A / Repeat `match()` attempts  
> Scan OK, factory exists  
> Register camera  
> (optional)  
> Go to B  
> Returns without  
> registering, next attempt  
> remains  
> Back to A  
> `false`, no factory  
> remaining (possibly with  
> no registration)  
> Go to C  
> 05 pipeline handler · B / Register camera  
> New camera, unique ID, 0+  
> Additional registration  
> Back to B  
> `match()` returns, next  
> attempt remains  
> Back to A  
> `false`, no factory  
> remaining  
> Go to C  
> 06 manager thread · C / Set, unlock, then notify  
> Continuation  
> v1 · 04 manager thread · Repeat `match()` attempts  
> v1 → v2 · Register camera (optional)  
> v1 → v1 · Returns without registering, next attempt remains  
> v1 → v3 · `false`, no factory remaining (possibly with no registration)  
> v2 · 05 pipeline handler · Register camera  
> v2 → v2 · Additional registration  
> v2 → v1 · `match()` returns, next attempt remains  
> v2 → v3 · `false`, no factory remaining  
> v3 · 06 manager thread · Set, unlock, then notify

After the notification, the manager thread behaves differently depending on the result. On success, it enters `exec()` and processes arriving messages. On failure, it runs `cleanup()` to clean up the list and the enumerator, then ends.

The calling thread calls `exit()` to request that the manager thread exit and `wait()` to wait for it to finish. It calls both inside `start()` if initialization fails and inside `CameraManager::stop()` during normal shutdown.

> Execution branches by initialization result  
> 06 manager thread · Set, unlock, then notify  
> Fail `-ENODEV`, success 0  
> Completion condition met  
> Initialization failed  
> Initialization succeeded  
> 07 CamApp caller  
> thread · End wait,  
> read status\_  
> initialized\_ is `true`  
> 08 manager thread ·  
> Notify, `cleanup()`,  
> exit  
> Continuation  
> 14 manager thread ·  
> Notify, then run  
> `exec()`  
> Continuation  
> status is negative  
> Success, -l specified  
> Success, -l not specified  
> (after the rest of `run()`)  
> 09 CamApp caller  
> thread · Call  
> `exit()` and `wait()`  
> Continuation  
> 11 CamApp caller  
> thread · Print  
> list heading  
> Continuation  
> 15 CamApp caller  
> thread · stop():  
> `exit()`, `wait()`  
> Continuation  
> v1 · 06 manager thread · Set, unlock, then notify  
> v1 → v2 · Completion condition met  
> v1 → v3 · Initialization failed  
> v1 → v4 · Initialization succeeded  
> v2 · 07 CamApp caller thread · End wait, read status\_  
> v3 · 08 manager thread · Notify, `cleanup()`, exit  
> v4 · 14 manager thread · Notify, then run `exec()`  
> v2 → v5 · status is negative  
> v2 → v6 · Success, -l specified  
> v2 → v7 · Success, -l not specified (after the rest of `run()`)  
> v5 · 09 CamApp caller thread · Call `exit()` and `wait()`  
> v6 · 11 CamApp caller thread · Print list heading  
> v7 · 15 CamApp caller thread · stop(): `exit()`, `wait()`

If initialization fails, the error is printed after confirming that the manager thread has ended.

> Thread exit and error output on init failure  
> 08 manager thread · Notify,  
> `cleanup()`, exit  
> Init failed, has scanner  
> 09 CamApp caller thread ·  
> Call `exit()` and `wait()`  
> Read status is negative  
> Manager thread terminates  
> Return after wait completes  
> 10 CamApp caller thread · Print error and fail  
> `start()` returns nonzero  
> v1 · 08 manager thread · Notify, `cleanup()`, exit  
> v2 · 09 CamApp caller thread · Call `exit()` and `wait()`  
> v1 → v3 · Manager thread terminates  
> v2 → v3 · Return after wait completes  
> v3 · 10 CamApp caller thread · Print error and fail

If it succeeds and `-l` was specified, it prints the number and name for each item of the copy.

> List copy and entry output  
> UML / Activity  
> 11 CamApp caller thread · Print list heading  
> Init OK, -l given  
> \[Request list\]  
> 12 CamApp caller thread · Get `cameras()` copy  
> -l given  
> \[Iterate over copy\]  
> 13 CamApp caller thread · Print each number,  
> name  
> Zero times if empty  
> \[After the rest of `run()`\]  
> 15 CamApp caller thread · stop(): `exit()`,  
> `wait()`  
> Continuation  
> v1 · 11 CamApp caller thread · Print list heading  
> v1 → v2 · Request list  
> v2 · 12 CamApp caller thread · Get `cameras()` copy  
> v2 → v3 · Iterate over copy  
> v3 · 13 CamApp caller thread · Print each number, name  
> v3 → v4 · After the rest of `run()`  
> v4 · 15 CamApp caller thread · stop(): `exit()`, `wait()`

When an exit request is received, `exec()` ends. The manager thread then runs `cleanup()` and terminates.

> Shutdown request handling in the manager thread  
> 14 manager thread · Notify,  
> then run `exec()`  
> Initialization succeeded  
> 15 CamApp caller thread ·  
> stop(): `exit()`, `wait()`  
> Init OK, `run()` done  
> `exec()` ends  
> Exit request  
> 16 manager thread · End `exec()`, clean, exit  
> Exit request received  
> v1 · 14 manager thread · Notify, then run `exec()`  
> v2 · 15 CamApp caller thread · stop(): `exit()`, `wait()`  
> v1 → v3 · `exec()` ends  
> v2 → v3 · Exit request  
> v3 · 16 manager thread · End `exec()`, clean, exit

The branches that lead to an empty list include the following. udev is a Linux system component that detects when devices are connected and disconnected, and libcamera uses it to find devices. A Dependency node is a device access point that must be ready before the media device can be used.

| Possible branch | Effect on the list |
| --- | --- |
| There is no suitable device, or it cannot be read and is skipped. | A handler has nothing to match. |
| In udev enumeration, a device is waiting for its dependent nodes. | It is not there yet at the time of the query and may be added later. |
| The configured handler list lacks the required name. | That handler is not tried. |
| `match()` returns `false`. | No camera is created in that attempt. |
| The camera is removed before the query. | It is not included in the copy. |

This table does not cover all causes. An empty list alone does not tell you which branch was taken.

There is one more caveat for the UVC handler. If initialization of a candidate device fails and `match()` returns `false`, the loop for the `uvcvideo` factory ends. Later UVC candidates are therefore not tried in that call.

## Handler factory discovery logs and an empty list

DEBUG is a log level that records the program's internal behavior in detail. Logs at this level may show handler names even though there is not a single camera.

```
Found registered pipeline handler 'uvcvideo'
Found registered pipeline handler 'vimc'
Available cameras:
```

This result is not a contradiction. `Found registered` is a record that a factory that can be tried was found, and it is logged before `match()` is called. This message is printed on the path where no preference list, which sets the names and order of the handlers to try, is configured.

### <a id="d11-view-registered-handler-paradox"></a>From UVC factory discovery to match success

For a camera to come into existence, several steps must succeed even after the factory is found. Inside `match()`, the UVC handler takes charge of the device, initializes the data, and then requests camera registration.

Finding the factory is separate from registering a camera. If device acquisition or initialization fails, `false` is returned before registration. A duplicate ID is not added to the list.

> From UVC factory discovery to match success  
> UML / Activity  
> `CameraManager` · Registered UVC factory  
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
> Returns `true` after hotplug setup  
> This is a successful UVC example on the path without a preferred list.  
> v1 · `CameraManager` · Registered UVC factory discovery  
> v1 → v2 · Handler created and match called  
> v2 · UVC handler · Device acquisition and data initialization  
> v2 → v3 · Acquisition and initialization succeeded  
> v3 · UVC handler · Camera registration request  
> v3 → v4 · Remaining setup after the registration request  
> v4 · UVC handler · Successful match return

If matching succeeds, a line containing `matched` is left. When a camera is added to the list, a line starting with `Adding camera` is left. Therefore, when investigating an empty list, you need to distinguish the `Found registered` line from these two lines.

The absence of the two lines alone does not tell you why `match()` did not succeed.

`vimc` is a virtual media driver used for testing without a real camera. A record that a factory with this name was found does not mean that a `vimc` device exists.

## <a id="d11-selection-acquire-fork"></a>Camera object selection and access acquisition failure

`CameraSession` first selects a camera object, and acquires it only after selecting it. The two stages have different failure messages.

Selection proceeds in this order:

1. If the entire input is a number greater than 0, it is interpreted as a 1-based index and looked up in the `cameras()` copy.
2. If it was not found, the same string is used as the ID to search with the `get()` function.
3. If there is still no camera, `Camera … not found` is printed and the constructor ends.

When the object is found, `acquire()` is called to obtain the right to use the camera. If the return value is nonzero, `Failed to acquire camera …` is printed.

```
If it parses as a number, look it up in the list copy
If not there, look up the same string as an ID
If still not there, end with selection failure
If found, try to acquire it
If acquisition fails, leave a failure message and end
```

`acquire()` first checks the camera's connection and state. If the checks pass, it hands the acquisition work to the handler.

For its first user, the handler locks the media devices and performs the preparation work specific to its type. On success, it increments the use count (`useCount_`) and returns `true`.

A failed first acquisition rolls back the lock. If the handler returns `true`, the camera enters `Acquired`. `CameraSession` creates a candidate, updates it with command-line options and validates it. Device configuration comes later, when the session starts and calls `configure()`.

If session creation fails, `CamApp` prints `Failed to create camera session` and returns `-EINVAL`. `-EINVAL` is an error value indicating that a value or request is not valid. On success, it prints the first camera under the name `cam0`.

The destructor of `CameraSession` calls `release()`, which gives back the right of use, if there is a camera object in `camera_`.

### Selection, acquisition, and configuration failure branches

The acquisition branch is a code path.

> Camera lookup and acquire call  
> 01 CameraSession · Find by number or ID  
> Try ID if number fails  
> No object  
> Object present  
> 02 CameraSession · Print not  
> found, return  
> Not found; no `acquire()`  
> 03 CameraSession · Call  
> `acquire()`  
> Camera object found  
> Session creation failed (no object to  
> release)  
> Start checks  
> 13 CamApp · Print error,  
> `-EINVAL`  
> Continuation  
> 04 Camera · Check connection,  
> state  
> Continuation  
> v1 · 01 CameraSession · Find by number or ID  
> v1 → v2 · No object  
> v1 → v3 · Object present  
> v2 · 02 CameraSession · Print not found, return  
> v3 · 03 CameraSession · Call `acquire()`  
> v2 → v5 · Session creation failed (no object to release)  
> v3 → v4 · Start checks  
> v5 · 13 CamApp · Print error, `-EINVAL`  
> v4 · 04 Camera · Check connection, state

> State checks and handler device acquisition  
> 04 Camera · A / Check connection, state  
> Always  
> Rejected by checks  
> Go to D  
> Checks passed  
> Go to B  
> 05 `PipelineHandler` · B / Lock media devices  
> Checks OK, `useCount_`==0  
> Locking failed  
> Go to E  
> Locking succeeded or existing user  
> present  
> Go to C  
> 06 `PipelineHandler` · C / Call `acquireDevice()`  
> Locked or `useCount_`\>0  
> Failure, `useCount_`==0  
> Go to E  
> Failure, `useCount_`\>0  
> Go to D  
> Success  
> Go to F  
> 09 CameraSession · D / Print failure, return  
> Continuation  
> 07 `PipelineHandler` · E / Unlock media devices  
> Continuation  
> 08 `PipelineHandler` · F / ++`useCount_`, return `true`  
> Continuation  
> v1 · 04 Camera · Check connection, state  
> v1 → v4 · Rejected by checks  
> v1 → v2 · Checks passed  
> v2 · 05 `PipelineHandler` · Lock media devices  
> v2 → v5 · Locking failed  
> v2 → v3 · Locking succeeded or existing user present  
> v3 · 06 `PipelineHandler` · Call `acquireDevice()`  
> v3 → v5 · Failure, `useCount_`==0  
> v3 → v4 · Failure, `useCount_`\>0  
> v3 → v6 · Success  
> v4 · 09 CameraSession · Print failure, return  
> v5 · 07 `PipelineHandler` · Unlock media devices  
> v6 · 08 `PipelineHandler` · ++`useCount_`, return `true`

> Follow-up processing by acquisition result  
> 07 `PipelineHandler` · Unlock  
> media devices  
> Lock fail/acq fail at 0  
> 08 `PipelineHandler` ·  
> ++`useCount_`, return `true`  
> `acquireDevice()` succeeds  
> Return `false`  
> Return `true`  
> 09 CameraSession · Print  
> failure, return  
> Link/state/handler fail  
> 10 Camera · Set Acquired,  
> return 0  
> Handler acquire succeeds  
> Session creation failed  
> Acquisition succeeded  
> 13 CamApp · Print error,  
> `-EINVAL`  
> Continuation  
> 11 CameraSession · Create,  
> edit, validate  
> Continuation  
> v1 · 07 `PipelineHandler` · Unlock media devices  
> v2 · 08 `PipelineHandler` · ++`useCount_`, return `true`  
> v1 → v3 · Return `false`  
> v2 → v4 · Return `true`  
> v3 · 09 CameraSession · Print failure, return  
> v4 · 10 Camera · Set Acquired, return 0  
> v3 → v6 · Session creation failed  
> v4 → v5 · Acquisition succeeded  
> v6 · 13 CamApp · Print error, `-EINVAL`  
> v5 · 11 CameraSession · Create, edit, validate

> Stream configuration results and session cleanup  
> 11 CameraSession · A / Create, edit, validate  
> Acquisition succeeded  
> Configuration failed  
> Go to B  
> Configuration succeeded  
> Go to D  
> 12 CameraSession · B / Print config fail, return  
> Create/edit/check fails  
> Session creation failed  
> 13 CamApp · C / Print error, `-EINVAL`  
> Session is not valid  
> Destroy if camera\_ is present  
> Go to E  
> 14 CamApp · D / Print cam0, continue  
> Session is valid  
> Execution finishes and the session is destroyed  
> 15 CameraSession dtor · E / release(): by state  
> Has camera\_; `Running` fails  
> v1 · 11 CameraSession · Create, edit, validate  
> v1 → v2 · Configuration failed  
> v1 → v4 · Configuration succeeded  
> v2 · 12 CameraSession · Print config fail, return  
> v2 → v3 · Session creation failed  
> v3 · 13 CamApp · Print error, `-EINVAL`  
> v3 → v5 · Destroy if camera\_ is present  
> v4 · 14 CamApp · Print cam0, continue  
> v4 → v5 · Execution finishes and the session is destroyed  
> v5 · 15 CameraSession dtor · release(): by state

The message `Failed to create camera session` alone does not tell whether the failure occurred at the selection, acquisition, or configuration stage.

For example, if the list is empty and there is also no camera whose ID is `1`, running `cam -c 1` ends at step 3 of the selection order. `acquire()` is not called, so do not use the accompanying `Failed to create camera session` as evidence that acquisition failed.

In execution order, the cause message comes first. However, if standard error output (`cerr`) and standard output (`cout`) are collected together, the order may appear changed.

`cam` does not include the error number in the acquisition failure message. Therefore, you need to check the surrounding cause messages in the full output as well.

The points where acquisition is refused are as follows. `Available` represents the state in which the camera has not yet been acquired. `-EBUSY` is an error value that tells the caller that it cannot acquire the camera.

| Point of rejection | Return value | Log that helps distinguish it |
| --- | --- | --- |
| Disconnected camera | `-ENODEV` | This check leaves no log of its own. |
| Camera whose state is not `Available` | `-EBUSY` | Of the form `Camera in … state trying … requiring state Available` |
| Acquisition failure in the handler | `-EBUSY` | `Pipeline handler in use by another process` |

The last message must not be taken literally. If the handler returns `false`, this message is left regardless of the reason.

In UVC, this covers not only a failure to lock the device but also a failure to open the video device. The open process includes opening the device and querying its capabilities. It also includes the version check and the streaming support check of V4L2, the Linux video device interface.

Therefore, `-EBUSY` alone cannot establish that another process has acquired the camera.

A number in the list is not a fixed identifier. When devices are added or removed, the same number can refer to a different camera. Also, even if you have already obtained an object from the list, a later successful acquisition is not guaranteed.

## Camera access stages and release responsibility

Three stages can each be called "occupancy", so do not mix them up.

| Stage | What it does |
| --- | --- |
| `MediaDevice::acquire()` | During matching, a handler claims the device so that it is excluded from other handlers' searches. |
| `MediaDevice::lock()` | When acquiring a camera, the device is locked so that it does not overlap with other libcamera instances. It returns success or failure immediately, without waiting. |
| `Camera::acquire()` | If the lock above and the handler's work succeed, changes the camera state to `Acquired`. |

`Camera::acquire()` hands the work to the handler's Thread and waits until the result is available. If it is already on that Thread, it runs the work immediately. The phrase "does not block" in this function's comment is interpreted to mean that it does not wait for an occupation to be released.

The handler increments the use count each time acquisition succeeds, and on release it unlocks only for the last user. Therefore, the cameras belonging to one handler can be acquired together within the same Process.

Some of the functions that deal with release and shutdown share the same name. `Camera::stop()` stops capture on one camera. `CameraManager::stop()` stops the manager.

The function that gives back the right of use is `release()`. Check the cleanup responsibilities in the following order.

1. If the camera is running capture (`Running`), the program code that controls capture first calls `Camera::stop()` and checks that the return value is 0.
2. The party that acquired successfully calls `release()` and checks the return value. Releasing a camera that is `Running` is rejected with `-EBUSY`.
3. Drop the camera references that the program holds.
4. After all cameras have been returned to the manager, call `CameraManager::stop()`.

### From capture stop to access release

`Camera::stop()`, called in `Running`, waits until the handler's stop work is finished.

> From capture stop to access release  
> UML / State machine  
> `Running`  
> Camera · Capture stop initiation / Stop call on a  
> running camera  
> Stopping  
> Camera · Capture stop completion \[Handler stop  
> operation returned\] / Handler stop complete with no  
> pending requests  
> `Configured`  
> Camera · Camera access release \[Release requested by  
> the caller\] / State change after handler release during  
> release  
> Available  
> The diagram shows normal stop and release of a running camera.  
> Disconnection and error paths are omitted.  
> v1 · Camera · Capture stop initiation  
> v1 → v2 · Handler stop operation returned  
> v2 · Camera · Capture stop completion  
> v2 → v3 · Release requested by the caller  
> v3 · Camera · Camera access release

A Request is a unit of work that holds the memory and settings used for capture and is put into the camera. When capture is stopped, pending Requests are cancelled and completed with an error status. After that, the camera becomes `Configured`, the state in which output configuration is complete.

In the normal flow of `cam`, `CameraSession::stop()` calls `Camera::stop()`, followed by the destructor of `CameraSession` calling `release()`. Because session is local to `run()`, it is cleaned up before `CameraManager::stop()`.

`CameraManager::stop()` asks the manager thread to exit and waits for it. That thread empties the list, processes the deferred object deletions, and then removes the enumerator. After calling this function, cameras must not be used through any remaining references.

The exceptions and cautions are as follows.

The caller must synchronize `Camera::stop()` and `release()` so that they do not overlap with other functions that affect the camera state.

If `Camera::stop()` is called on a camera that is not running, it returns 0 before checking for disconnection and does nothing. Therefore, a return value of 0 alone does not let you conclude that this call stopped capture. The function comment also lists a `-EACCES` error for when the camera is not running, but the implementation in this code returns 0.

If an error is returned, do not treat the operation as successful. If `Camera::stop()` failed, do not consider the capture stop complete. If `release()` failed, do not consider the camera released.

The function comment specifies `-ENODEV` as the error of `Camera::stop()` for a disconnected camera. However, if the camera is not running, 0 is returned first.

The state check in `release()` is passed an argument that allows disconnection. However, this does not mean that release from `Running` is also allowed.

Do not take the error handling of `cam` as the standard for general programs. Even if `Camera::stop()` fails, `cam` only prints a message and continues cleaning up resources. It does not check the return value of `release()`.

Also, if one session fails to start and `run()` returns early, the `CameraSession::stop()` calls for the sessions started earlier are skipped. A typical program should stop the cameras already started, even on such failure paths, and check each return value.

The destructor of `CameraSession` calls `release()` based on whether a camera object exists, not on whether acquisition succeeded. In the `Available` state, where the camera has not been acquired, it returns 0 and finishes.

However, in a program where several users share the same `Camera` object, it is safer to design it so that the side that failed to acquire does not call release.

## Checks for changing acquisition error logs

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Selecting a camera object and acquiring the selected object are separate steps, so the different failure messages let you narrow down where execution stopped. |
| Code to open first | First check the order in `CameraSession` in which an object is selected by number or ID and then `acquire()` is called. |
| Example change | If the request is to add an error number to the acquisition failure message, check whether the code that prints `Failed to acquire camera …` also records the return value of `acquire()`. |
| Scope of impact | Even if the error number is printed, `-EBUSY` is used both for state rejection and for a handler's acquisition failure, so you still need to check the surrounding logs for the cause. |
| Regression tests | As a proposed test, verify that running `cam -c 1` with an empty list produces `Camera 1 not found`, and that when acquisition is rejected, the failure message includes the return value. |

[Camera object selection and access acquisition failure](#d11-selection-acquire-fork)

[cam calls and file output](#doc-22)

[Settings and latency measurement](#doc-14)

[Build, contribution, and code index](#doc-15)

<a id="doc-12"></a>

For Developers

# Handler Selection and Device Claiming

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A pipeline handler connects the devices needed to capture images from a camera. The camera manager calls the handler’s `match()` method to find a set of devices the handler can manage.

A factory creates handlers. The manager calls `create()` on a factory registered with `REGISTER_PIPELINE_HANDLER` and then calls `match()` on the new handler. The handler claims the devices it needs and attempts to register cameras.

When `match()` returns `true`, the manager creates another handler from the same factory to look for another set of unclaimed devices. A return value of `false` ends the loop for that factory.

Claiming a device marks it as in use by a handler. The next handler skips devices for which `busy()` returns true. This claim is separate from the camera access an application obtains through `Camera::acquire()`.

A registered Camera keeps holding its Handler. However, if every registration is rejected because of a duplicate ID and no other strong reference exists, the devices may be released again, so check whether the same devices are being tried repeatedly.

[Public API and Device Responsibilities · Pipeline Handler](#d1-fig-architecture) · [Retry or exit based on the match() result](#d12-fig-match-loop)

[New boards, handlers, and IPA](#doc-4)

## Handler-related objects and processing flow

### Roles of the manager, enumerator and handler

In libcamera, `CameraManager` finds devices and manages the camera list. It is called the manager below and works on a dedicated thread.

The manager uses an enumerator. An enumerator is an object that examines the devices in the system and keeps them as a list.

The list contains media devices. `MediaDevice` represents one kernel media device within libcamera.

A media device consists of components called entities. Some entities have a device node. A device node is an access point that the operating system provides so that an entity can be opened and used.

The pipeline handler, called the handler below, is the object responsible for device-specific processing. A factory creates new handlers.

When the handler finds a device to take on, it creates a `Camera` object. The application uses the camera through this object.

### Normal flow of registration, use and release

1. The factory is registered in the factory list.
2. The manager enumerates devices. Enumeration is the task of examining the system's devices and making a list of them.
3. The manager selects a factory and creates a handler.
4. The handler finds a device and acquires it. Acquiring means leaving a mark that the device is in use.
5. The handler registers the camera with the manager.
6. The application acquires a camera, uses it, and releases it. To acquire means to obtain the right to use it.
7. As the cameras and the handler are deleted, the claim on the device is released.

## Factory registration

Factory registration means adding an object that can create a handler to a list. Being on the list does not mean that a device to manage has been found.

Who can create handlers is decided first, so registration comes before the step that finds devices.

1. A Macro declares a static factory object. A Macro is a C++ name that is replaced with predefined code before compilation, and the one used here is `REGISTER_PIPELINE_HANDLER`.
2. The base class of the factory calls the registration function in its constructor. The name of this class is `PipelineHandlerFactoryBase`.
3. The registration function `registerType()` appends the factory to the end of the list.
4. The `factories()` function returns this list.

The type of the declared object is `PipelineHandlerFactory`.

When a handler is needed later, the factory's `create()` function is called. The factory creates a new handler with its internal `createInstance()`, attaches the factory name, and returns it as a shared pointer.

`match()`, which finds devices, is not called during `create()`.

The factory list is a static variable inside a function, so it is initialized on first use. According to the source comment, this is so that it is initialized without depending on link order.

Placing device-specific processing in handlers follows the design intent of separating common parts from device-specific parts.

However, using a static variable does not guarantee the registration order **between** factories. Duplicate factory names are not checked either.

### Handler creation by registration and lookup

How the manager later looks up registered factories depends on the settings. Below, the setting value listing the names and order of the handlers to try is called the priority list.

If there is a priority list, factories are looked up by the names in the list. If there is no list, all factories are tried in registration order. The figure below shows only the path with a priority list.

> Handler creation by registration and lookup  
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
> Creation does not match devices, and registration does not check for  
> duplicate names.  
> v1 · Static factory · Request self-registration  
> v1 → v2 · Base constructor runs  
> v2 · Registration function · Append to the factory list  
> v2 → v3 · Later manager initialization with a preferred list  
> v3 · Manager · Look up a factory by name  
> v3 → v4 · Matching name found  
> v4 · Factory · Create a new handler

## Factory selection order

Factory selection means that the manager decides which factories to try and in what order.

The manager's initialization function, `CameraManager::Private::init()`, first creates an `IPAManager` object. An IPA is an image processing algorithm module that calculates image quality settings.

Next, it creates an enumerator and enumerates the devices. If creating the enumerator or enumerating fails, it returns the error value `-ENODEV`.

On success, it calls the `createPipelineHandlers()` function, which selects factories. After that, it connects the enumerator's signal to the same function. A signal is a notification that runs the functions connected to it, and the one connected here is `devicesAdded`. Therefore, when this signal is emitted, the process is performed again starting from factory selection.

The selection method depends on whether there is a priority list. The setting value that corresponds to the priority list is `pipelines_match_list`.

- **If it has a value**, factories matching the names are looked up in list order. The lookup function is `getFactoryByName()`. A name that is not found is skipped, and the function returns once the list is finished. Factories outside the list are not tried.
- **If it has no value**, all factories are tried in the order of the registration list.

GlobalConfiguration searches for the user configuration file and global candidates in order, then overrides the list with a nonempty environment variable. If a file is absent, it moves to the next candidate, but it stops searching on an open or parse error or a version mismatch.

After one factory is selected, the manager attempts matching. Matching is the step in which a handler finds the devices it will be responsible for and tries to set up cameras.

Repeated matching means repeatedly creating a new handler from the same factory and matching with it. When a match fails once, the repetition ends, and processing moves to the next name or the next factory.

### Attempt paths with or without a preference list

When repeated matching ends, the next name or next factory is tried. The path with a list does not fall back to the all-factories path.

> Attempt paths with or without a preference list  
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

`init()` returns 0 even if no matching succeeds.

## <a id="d12-match-loop"></a>Repeated matching with new handlers

The manager's `pipelineFactoryMatch()` function takes one factory and repeats matching. On each iteration, it **Create a new handler, and** attempts matching. If the result is `true`, it tries once more, and it stops at the first `false`.

Here, **success means that the handler matched**. Even if the log says `matched`, the manager can reject camera registration because of a duplicate ID. To check registration, look for the `cameraAdded` signal for the target ID and check the manager’s log for duplicate ID errors.

```
Repeat:
    Create a new handler with the factory
    Call the handler's match()
    If false, end the loop
    If true, record success and try again
```

The typical flow is as follows.

1. The first handler reserves a device, registers a camera, and returns `true`.
2. The same factory creates a second handler.
3. The second handler's search skips devices that are already acquired.
4. If no device remains, the result is `false` and the repetition ends.

According to the source comment, the loop repeats so that it can create one handler per device when there are several devices for the same pipeline.

### <a id="d12-fig-match-loop"></a>Retry or exit based on the match() result

The loop in the diagram creates a fresh handler to look for another device.

> Retry or exit based on the `match()` result  
> Factory · A / Create new handler  
> Factory selected  
> Call  
> handler · B / match decision  
> Created  
> `true`  
> Go to C  
> `false`  
> Go to D  
> Manager · C / Success log  
> `true`  
> Try again  
> Back to A  
> Manager · D / End repetition  
> `false`  
> v1 · Factory · Create new handler  
> v1 → v2 · Call  
> v2 · handler · match decision  
> v2 → v3 · `true`  
> v2 → v4 · `false`  
> v3 · Manager · Success log  
> v3 → v1 · Try again  
> v4 · Manager · End repetition

There is no iteration limit. If `match()` keeps returning `true`, the search never ends.

Also, if initialization of the first candidate fails and the result is `false`, the loop ends. Even if a device of the same kind comes later, this loop does not try it.

## Device search conditions

The `acquireMediaDevice()` function used by a handler's `match()` finds a device through `DeviceEnumerator::search()` and then attempts to acquire it. The search uses `busy()` to skip devices already acquired and returns the first device matching the DeviceMatch.

The driver name must match, and each entity specified by an exact name must have both a matching name and a device node. The `acquireMediaDevice()` function returns `nullptr` if there is no search candidate or acquisition fails after the search.

`DeviceMatch::match()` decides in the following order.

1. If the driver name differs, the result is `false`.
2. For each specified exact name, it looks for an entity that has a device node. An entity with the same name but no node is skipped, and the search continues.
3. For each regular expression, the entities are checked one by one. A match on only part of the name counts as a match.
4. If everything passes, the result is `true`.

### Branches for busy, driver and entity checks

If there are no more candidates, the search result is `nullptr`.

> Branches for busy, driver and entity checks  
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

If there is no entity condition at all, a matching driver name alone is enough to pass.

The regular expression check follows different rules from the exact name check. Here, a valid match is an entity whose name matches the regular expression and that has a device node. The following rules apply to each regular expression.

- Entities without a node that appear before a valid match is found are skipped.
- If there is no valid match to the end, it is `false`.
- If another entity with a matching name appears after a valid match has been found, it is a duplicate match error and the result is `false`.

The last rule applies even if the second entity has no node. This is because it checks **before the node check** whether a valid match has already been found. Therefore, even when the set of matching entities is the same, the result can differ depending on their order.

| Order of entities matching the regex | Result of this Regular expression check |
| --- | --- |
| No node, has node | Passed |
| Has node, no node | Fails with a duplicate match error |
| Only no node | Fails because there is no valid match |
| Has node, has node | Fails with a duplicate match error |

## Device reservation and process locking

Acquisition and locking have similar names but are different steps. Acquisition means marking a device as in use during matching. Locking prevents another process from using it when a camera is acquired.

The function in charge of acquisition is `MediaDevice::acquire()`. This function opens the device and leaves an acquired mark on the object.

The function in charge of locking is `MediaDevice::lock()`. This function places a lock between Processes. It uses the `lockf` function, which locks or unlocks a file or device.

### Device reservation during matching

`acquireMediaDevice()` acquires the device found by the search. Only a successfully acquired device is kept in the handler's device list. When the handler is destroyed, the destructor calls the device's `release()` to release the acquisition.

### Locking during camera acquisition

The lock is intended to prevent other libcamera processes from using the camera while it is in use. It is effective among participants that follow the same scheme.

When the application calls `Camera::acquire()`, it in turn calls `PipelineHandler::acquire()`. The handler records its use count (`useCount_`) and, after locking, calls `acquireDevice()` to prepare the individual camera.

```
If useCount_ is 0, lock all of the handler's devices
    If any one fails, release the locks and return false
Do the camera-specific preparation with acquireDevice()
    On success, increment useCount_
```

If `acquireDevice()` fails, `useCount_` is not incremented.

### Locking and camera preparation by use count

If it fails on first use, the locks are released; if already in use, the existing locks are kept.

> Locking and camera preparation by use count  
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

### Unlocking on the final camera release

When the application calls `Camera::release()`, `PipelineHandler::release()` runs only for an acquired camera. The lock is released only on the last release, where `useCount_` was 1. Even then, the claim is kept.

### Limits of lock checks and failure return values

`busy()`, which reads the claim mark, does not check the lock. Therefore, the device search does not check for locks held by other processes.

`acquireMediaDevice()` returns `nullptr` both when the search fails and when the acquisition fails. If the acquisition fails, it does not search again for the next candidate.

On a running camera, `Camera::release()` returns `-EBUSY`.

The `-EBUSY` returned by `Camera::acquire()` does not pin down the cause. The same value can result if the camera state check rejects the call or if `acquireDevice()` fails.

## RkISP1 match success conditions

`PipelineHandlerRkISP1` is the handler in charge of rkisp1 devices. This handler's `match()` does not return `true` just by finding a device; it must create at least one camera.

The terms needed for the content below are as follows.

- The ISP is a processing unit that turns raw data from the image sensor into usable video.
- stats is a device node that receives the image statistics produced by the ISP.
- params is a device node that passes processing settings to the ISP.
- The main path and the self path are the two output paths of the rkisp1 ISP.
- A sensor is a component that receives light and outputs video data.

The Hardware revision in step 2 is a value that indicates the version of the hardware.

| Order | Condition | Result |
| --- | --- | --- |
| 1 | An rkisp1 device with the required entities cannot be reserved. | `false` |
| 2 | There is no hardware revision. | Error log, then `false` |
| 3 | Opening the ISP, stats, or params node, or initializing the main path, fails. | `false` |
| 4 | A self path exists but its initialization fails. | `false` |
| 5 | `createCamera()` is called for each sensor entity. | `true` if any one returns 0 |

The last function in the table, `createCamera()`, creates the camera for one sensor. If it succeeds to the end, it creates a `Camera` that has the sensor's ID. An ID is a name or number that distinguishes a target. It then calls the `registerCamera()` function, which registers the camera, and returns 0.

### Common initialization and per-sensor creation outcomes

Common initialization includes checking the revision, opening nodes, and initializing paths.

> Common initialization and per-sensor creation outcomes  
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
> Return `true`  
> At least 1 creation succeeded  
> Return `false`  
> Failure condition  
> v1 · RkISP1 · Device reservation  
> v1 → v5 · Failure  
> v1 → v2 · Success  
> v2 · RkISP1 · Common initialization  
> v2 → v5 · Failure  
> v2 → v3 · Success  
> v3 · RkISP1 · Create per sensor  
> v3 → v5 · No success  
> v3 → v4 · One or more  
> v4 · RkISP1 · Return `true`  
> v5 · RkISP1 · Return `false`

A self path being **absence** is not a failure. DW100, the hardware that corrects warping in the video, is not a required condition either.

`createCamera()` returns a nonzero value if any one of the following fails.

- Initialization of the path to the sensor
- Sensor object creation
- IPA loading

In contrast, there is a query whose failure does not stop camera creation. `createCamera()` queries which params block types are supported. A params block is a group of the processing settings passed to the ISP, divided by function. If this query fails, it logs an error and continues camera creation using default values.

If even one of the two sensors succeeds, the result is `true`. If there is no sensor entity or all of them fail, the result is `false`. If the result is `false` after a device has been acquired, the handler returns the device as it is destroyed.

The comment on `match()` is written as if it allows releasing directly on failure. In contrast, the comment on `acquireMediaDevice()` says not to release directly. RkISP1 leaves the release to the destructor.

## <a id="d12-duplicate-camera-id"></a>Camera registration and duplicate IDs

Camera registration means adding a camera created by a handler to the lists of the handler and the manager. The handler's `registerCamera()` function works in the following order.

1. A weak reference to the camera is added to the handler's list. A weak reference is a reference that points to a target but does not extend the target's lifetime.
2. If there are devices occupied by the handler, it collects the device numbers of the video nodes. A video node is a device node that a program opens to exchange video data. Here, it collects only the capture nodes, from which the program receives video. It puts the collected numbers into the camera's `SystemDevices` property.
3. It calls the `addCamera()` function, which adds a camera to the manager.

A virtual handler with no claimed device skips step 2.

On the manager thread, `addCamera()` locks the mutex that protects the list and compares camera IDs. If the ID is new, it stores the camera in the list. After that, it unlocks the mutex and emits the `cameraAdded` signal.

### ID check and return without a result

Neither branch reports the result to the handler.

> ID check and return without a result  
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
> v1 · Manager · Compare ID  
> v1 → v2 · New ID  
> v1 → v3 · Duplicate  
> v2 · Manager · Store and signal  
> v3 · Manager · Error log  
> v2 → v4 · Return  
> v3 → v4 · Return  
> v4 · handler · Proceed, result unknown

### Rejected duplicate cameras and apparent success

If the ID is a duplicate, `addCamera()` only logs an error and returns. Registration rejection and device release are distinct events. Trace the last reference to the handler and its eventual destruction to find when the device becomes available.

> Rejected duplicate cameras and apparent success  
> UML / Sequence  
> Handler  
> Manager  
> Call camera registration · ID matches a  
> registered camera  
> \[Same ID found in the list\]  
> Return without storing · Logs an error and  
> returns no value  
> The call runs directly on the manager thread. A duplicate is neither  
> stored nor announced.  
> v1 · Handler · Call camera registration  
> v1 → v2 · Same ID found in the list  
> v2 · Manager · Return without storing

The return type of this function is `void`, so the handler cannot know about a rejection. Even if rejected, `createCamera()` can return 0 and `match()` can be `true`.

The rejected camera was created on the manager thread, so it is deleted immediately when the last reference disappears. The handler reference held by the camera is released as well.

If all of one handler's cameras are rejected, no camera holds on to that handler anymore. The device is then returned when that loop iteration ends, and the next handler can claim the same device again.

In this case, the same process could repeat endlessly. However, the result may differ if a derived handler keeps another strong reference. A strong reference keeps its target alive.

## <a id="d12-object-lifetime"></a>Object lifetime and deferred deletion

Object lifetime is determined by who keeps the handler alive. A strong reference keeps its target alive, and a weak reference does not.

| Owner | Target | Reference type |
| --- | --- | --- |
| Local variable in `pipelineFactoryMatch()` | handler | Strong reference, for one iteration |
| `CameraManager::Private` | `Camera` | Strong reference |
| Application | `Camera` | A retained shared pointer is a strong reference |
| `Camera::Private` | handler | Strong reference |
| handler | `Camera` | Weak reference |
| handler | Reserved `MediaDevice` | Strong reference |
| Enumerator | `MediaDevice` | Strong reference |

The handler records the camera weakly, so no circular ownership arises between the two. When the last camera is deleted and the last reference to the handler disappears, the handler's destructor releases the acquisition.

The deleter of `Camera` checks the current thread. If it is the thread the camera belongs to, it deletes the camera immediately. Otherwise, it uses `deleteLater()` to request that the owning thread delete it later. This method is deferred deletion.

### Thread-dependent deletion and handler reference release

If another camera still holds the same handler, the device is not returned.

> Thread-dependent deletion and handler reference release  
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

### From manager stop to device return

The `cleanup()` function, which cleans up the manager, works in the following order.

1. The `devicesAdded` connection is disconnected.
2. The camera list is cleared.
3. The pending deferred deletions are processed.
4. The enumerator is released.

According to a source comment, this order is intended to ensure that all cameras are deleted before the enumerator deletes the media devices. The Event loop is not running at this point, so deferred deletion must be processed directly. An Event loop is a repeated task in which a thread takes arriving events and messages one by one and processes them.

> From manager stop to device return  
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
> This example has one camera and no external references. The device object  
> can remain until the enumerator is released.  
> v1 · Handler · Claim the device  
> v1 → v2 · Manager stops after camera registration  
> v2 · Manager · Drop the camera reference  
> v2 → v3 · No strong reference remains  
> v3 · Camera deleter · Delete the camera  
> v3 → v4 · Last strong handler reference disappears  
> v4 · Handler · Destroy the handler  
> v4 → v5 · Claimed devices are cleaned up  
> v5 · Handler · Return the claimed device

The manager and application strongly reference the Camera, the Camera strongly references the handler, and the handler strongly references the claimed device while weakly referencing the Camera. If the application retains its Camera reference, deletion and device return are delayed even after the manager stops.

A camera that still has external references is not deleted even by this procedure.

When a device is disconnected, the handler's `disconnect()` notifies its registered cameras of the disconnection.

## Coverage of duplicate ID, device initialization and hotplug tests

Having a test is different from having verified a risk. The table below distinguishes what each test checks.

vimc, which appears in the table, is a virtual media driver used for testing without a real camera. Hotplug means connecting or disconnecting a device while the system is running.

| Test | What it checks | What it does not check |
| --- | --- | --- |
| `CameraIdTest` | Registering the same ID once and three times still yields one camera. | Device reservation, `SystemDevices`, re-reservation of a real device |
| Initialization in `MediaDeviceTest` | Enumeration and vimc search | Acquisition, locking and release within the scope of the initialization code |
| `HotplugTest` | Arrival of disconnect and reconnect signals | Handler destruction, device release |

The following three tests are recommended as additions.

- Entity order for regular expressions
- Lock contention
- Duplicate ID in a handler that holds a device

The fake handler of `CameraIdTest` does not use a media device, and returns `false` once the number of requests is reached. Therefore, the result of this test does not disprove the possibility of an infinite loop.

Verifying with `HotplugTest` requires the uvcvideo driver and root privileges. root privileges are the highest administrator privileges on Linux, which allow changing all settings and devices of the system.

## Impact and regression testing of duplicate ID changes

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | The handler holds a weak reference to the camera, so no ownership cycle is created, and when the last reference to the handler is gone, its destructor releases the device claim. |
| Code to open first | Check the loop condition for `match()` in `pipelineFactoryMatch()`, then open the duplicate ID handling in `registerCamera()` and `addCamera()`. |
| Example change | If the requirement is that `match()` must return `false` when every registration is rejected, review how to propagate the registration result, which is `void`, from `addCamera()` to `createCamera()`. |
| Scope of impact | Changing the return type of the registration function also requires checking the call sites in other handlers. If the loop ends with `false`, later devices of the same type are not attempted in that loop. |
| Regression tests | As a proposed test, give duplicate IDs to a fake handler that acquires a media device, then verify that the `match()` call terminates in finite time and the device is released. |

[Camera registration and duplicate IDs](#d12-duplicate-camera-id)

[IPA module selection and isolation](#doc-27)

<a id="doc-13"></a>

For Developers

# Connection Notifications and the Right to Use a Camera

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Android may receive `PRESENT`, a notification that an external camera is available, yet fail to open it. The adapter temporarily acquires the camera to prepare registration information and releases it afterwards. Opening requires another acquisition, held until close. On removal, an object can outlive its list entry.

In the Android adapter, `CameraHalManager::cameraAdded()` classifies the camera, creates a `CameraDevice` and adds it to the list if `initialize()` succeeds. If a callback is registered, it reports PRESENT, which signifies that the camera exists.

The actual open goes through `CameraHalManager::open()` and is handled by `CameraDevice::open()`. Distinguish the temporary acquisition made while preparing information from the acquisition made for opening. On failure the adapter leaves `*device` untouched. It neither retracts the previous notification nor retries automatically.

`cameraRemoved()` deletes the `CameraDevice` from the list without checking whether the camera is currently open or capturing. The Camera object may remain if the application holds a reference to it, but the `CameraDevice` has a separate lifetime. Therefore, unplugging a camera while it is in use cannot be guaranteed to be safe.

The PRESENT and NOT_PRESENT notifications are specific to Android.

Start reading from `CameraHalManager::cameraAdded()`, then examine `CameraDevice::open()` and `cameraRemoved()`, which handle opening and removal.

[Connection Paths from Apps to Cameras · Android HAL](#d1-fig-stack) · [Removal by registration, class and callback](#d13-fig-dev-removal-branches)

[Android notification and opening](#doc-9)

## Object responsibilities between libcamera and Android

First, let’s see which objects manage the list and notifications in the adapter between the Android framework and libcamera.

In libcamera, `CameraManager` manages the camera list on a dedicated thread.

One camera is represented by a `Camera` object. Processing that differs by device type is handled by a responsible object called the pipeline handler.

The camera list for the whole adapter is managed by `CameraHalManager`. The adapter wraps each `Camera` in a `CameraDevice` object and keeps it.

`CameraManager` sends a signal when a camera is added or removed. A signal is a notification mechanism that calls functions connected to it in advance. `CameraHalManager` connects its own functions to this signal when it starts.

The Android framework registers callbacks with the adapter. A callback is a function registered in advance so that it is called when a state change occurs.

The adapter uses this callback to report `PRESENT` or `NOT_PRESENT`. `PRESENT` is a status value meaning that the camera is present, and `NOT_PRESENT` is a status value meaning that the camera is gone. When reporting, it refers to the camera by an integer ID, a number that tells cameras apart.

The addition and removal signals belong to libcamera's common API. An API is the point of contact through which other code uses a feature. In contrast, `PRESENT`, `NOT_PRESENT`, and the integer ID belong to libcamera's Android adapter.

The following is a representative flow. An external camera is connected outside the device.

1. The framework registers the callback.
2. An external camera is connected.
3. The adapter announces the camera.
4. The framework opens the camera.
5. The camera is removed.

When reading the code, start with the functions in the table below. `CameraManager::Private` is the class that implements the internal behavior of `CameraManager`, and `PipelineHandler` is the class of the pipeline handler.

| Class | Functions to read first | Role |
| --- | --- | --- |
| `CameraManager::Private` | `addCamera`, `removeCamera` | Changes the list, then emits the `cameraAdded` and `cameraRemoved` signals. |
| `CameraHalManager` | `cameraAdded`, `cameraRemoved`, `setCallbacks`, `open` | Assigns IDs and reports status to Android. |
| `CameraDevice` | `initialize`, `open`, `close` | It prepares the information queried before opening and handles the actual open. |
| `Camera` | `acquire`, `release`, `disconnect` | Manages usage rights and the disconnected state. |
| `PipelineHandler` | `acquire`, `release`, `disconnect` | Handles device locking and disconnection notices. |

## Conditions for camera addition and PRESENT notification

When a camera is added, the adapter prepares the camera, puts it in the list, and sends `PRESENT`. To send the notification, initialization and registration in the list must succeed, and the stored callback `callbacks_` must exist.

1. First, the `addCamera` function on the `CameraManager` side checks whether the camera's ID string is a duplicate and puts it into the list. An ID string is the name by which libcamera distinguishes cameras.
2. This function releases the list lock and then emits the `cameraAdded` signal.
3. `CameraHalManager` classifies it as internal or external and creates a `CameraDevice`.
4. Next, it calls the `initialize` function of this object to prepare the camera information.
5. On success, it is added to the adapter's list `cameras_`, and if there are callbacks, `PRESENT` is sent.

```
Add to list: check for a duplicate ID string
Unlock, then send the added signal
Adapter: decide the classification and create CameraDevice
On successful initialization, register in the adapter list
If a callback exists, notify PRESENT
```

### Add paths by init result and callback

The notification at addition time has no condition that the ID be 1000 or higher.

> Add paths by init result and callback  
> `CameraManager` · Add to list, then signal  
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
> v1 · `CameraManager` · Add to list, then signal  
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

The exceptions and cautions are as follows.

- The notification at this point has no condition on the ID number. Therefore, a built-in camera added after callback registration also receives `PRESENT`.
- Without a callback, the camera stays in the list and only the notification is not sent.
- If initialization fails, there is neither list registration nor notification.

## Rules for integer IDs and facing

The adapter determines the integer ID and facing of an added camera. Facing is a value indicating which direction the camera is reported as: front, back, or external. ID classification and the facing decision are separate steps.

Two kinds of data are used for the decision. One is the properties that the camera has: the location is `Location` and the rotation angle is `Rotation`. The other is the entries written for each camera in the HAL configuration file.

IDs are classified in the following order.

1. If the same ID string has been seen, the previous integer ID and classification are reused.
2. If the new camera's `Location` is External, it is a candidate for an external camera. Otherwise, including when the property is absent, it is a candidate for an internal camera.
3. If a new external candidate has a configuration entry that specifies facing, it is changed to internal.
4. Internal cameras must have a configuration file and an entry. External cameras do not need them.
5. Internal cameras are numbered from 0, and external cameras from 1000.

The reason for changing the classification, as in item 3, is that a camera that libcamera reports as external may actually be built into the device. This case is common with UVC cameras built into laptops. UVC is the standard for USB video devices.

### ID reuse and external or internal number candidates

A candidate number is stored as a new mapping only if initialization succeeds.

> ID reuse and external or internal number candidates  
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
> External, facing unset  
> CameraHalManager · Internal  
> number candidate  
> Other or facing set  
> v1 · CameraHalManager · Look up ID string  
> v1 → v2 · Seen before  
> v1 → v3 · First seen  
> v2 · CameraHalManager · Reuse previous ID  
> v3 · CameraHalManager · Check location and config  
> v3 → v4 · From 1000  
> v3 → v5 · From 0  
> v4 · CameraHalManager · External number candidate  
> v5 · CameraHalManager · Internal number candidate

The facing and orientation are determined by the following conditions. Here, orientation is the angle that compensates for screen rotation. In the table, Front is the front side and Back is the rear side, and `EXTERNAL` is the value for a camera classified as connected outside the device.

| Condition | Result |
| --- | --- |
| `Location` is Front or Back | The property takes precedence. If it differs from the configuration, only a warning is logged. |
| `Location` is External | The facing in the configuration is used; if there is none, it is `EXTERNAL`. |
| No `Location` | If a configuration entry exists, facing is required; if it is missing, -EINVAL is returned. If the entry itself is absent, initialize uses the external default internally, but an entry is required to register an internal camera. |
| `Rotation` present | Uses `(360 - 값) % 360`. |
| No `Rotation` | If a configuration entry exists, rotation is required; if unspecified, -EINVAL is returned. Only when the entry itself is absent is 0 used. |

The reason for subtracting the `Rotation` value from 360 is that the reference for the rotation direction differs. The libcamera property is counterclockwise, and the value that Android requires is clockwise.

The exceptions and cautions are as follows.

- The configuration accepts only front and back as location values, and rotation must be at least 0 and less than 360. If any one of these is violated, the whole file is invalid.
- Even if the configuration file exists, it is treated like a missing file if it cannot be opened.
- An error log saying that it is "not described in the configuration" is also left for an external camera that has no configuration entry. This log alone is not enough to conclude that registration failed.
- The mapping between ID strings and integer IDs exists only in process memory and remains even when a camera is removed. There is no guarantee that the number stays the same after you change ports or restart.
- If initialization of the new camera fails, the mapping and the camera count are not updated.

## External camera re-notification on callback registration

The framework calls `setCallbacks` to register callbacks with the adapter. The function stores the callbacks, then sends `PRESENT` again only for cameras already in the list whose IDs are 1000 or higher.

`mutex_` is locked when the list is checked. `mutex_` is the lock shared by the functions that access the adapter's list.

```
Store the passed callback
Acquire the adapter lock
Check the cameras in the list one by one
If the ID is 1000 or higher, resend PRESENT
```

The reason for reporting again only for external cameras is written in the code's explanation. The Android framework assumes that built-in cameras already exist when it loads the module (adapter). External cameras, in contrast, can be discovered before the callback is registered, so they are reported explicitly.

For example, if you plug in an external camera first and register the callback later, you receive the notification within the registration call.

### Callback storage, traversal, resend targets

Callbacks are stored before the lock is taken.

> Callback storage, traversal, resend targets  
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
> v1 · Framework · setCallbacks call  
> v1 → v2 · Entry  
> v2 · CameraHalManager · Store callbacks\_  
> v2 → v3 · Lock acquired  
> v3 · CameraHalManager · Iterate list  
> v3 → v4 · External  
> v3 → v5 · Internal  
> v4 · CameraHalManager · Resend PRESENT  
> v5 · CameraHalManager · Skip resend

The exceptions and cautions are as follows.

- The `callbacks_` assignment happens **before** `mutex_` is locked. If it overlaps with an addition, removal, or open on another Thread, it becomes an unsynchronized access.
- If it overlaps with the add processing, `PRESENT` for the same camera may be sent twice. Therefore, you cannot assume that the notification arrives exactly once.
- Registering the callback again can repeat the notifications for external cameras.

## <a id="d13-dev-temporary-acquire"></a>Temporary registration acquire and open-time ownership

`acquire()` obtains access and `release()` returns it. Registration and opening acquire access separately, with different lifetimes.

During `initialize()`, the adapter briefly acquires the device to build stream configurations and the static metadata available before opening. It releases access once that information is ready.

The actual open is done in `CameraDevice::open`. After obtaining the right to use the camera, this function fills in the device structure and keeps that right until `close`. The device structure is the object passed to the framework, and the `priv` pointer inside it points to the corresponding `CameraDevice`.

```
Registration: temporarily acquire, create info, return usage right
Open: acquire the usage right again
On success, fill the device struct and keep the usage right
Close: stop video processing, then return the usage right
```

### Registration and open paths by acquire result

Another process can acquire the camera between registration and opening, so an open can fail even after `PRESENT`.

> Registration and open paths by acquire result  
> `CameraDevice` · Temporary acquire  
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
> `CameraDevice` · acquire in open  
> Open request after registration  
> Success  
> Failure  
> `CameraDevice` · Keep  
> acquisition  
> Acquisition succeeded  
> `CameraDevice` · Return error  
> Acquisition failed  
> v1 · `CameraDevice` · Temporary acquire  
> v1 → v2 · Success  
> v1 → v3 · Failure  
> v2 · Initialize capabilities · release after info creation  
> v3 · CameraHalManager · Abort registration  
> v2 → v4 · Later open  
> v4 · `CameraDevice` · acquire in open  
> v4 → v5 · Success  
> v4 → v6 · Failure  
> v5 · `CameraDevice` · Keep acquisition  
> v6 · `CameraDevice` · Return error

The exceptions and cautions are as follows.

- If another process has the device locked at registration time, the temporary acquisition fails. In this case, the camera is not registered, and there is no `PRESENT` either.
- Even if the temporary acquisition succeeded, a later open may fail to obtain the right to use the camera.
- `close` calls `stop` and then calls `release`. The case where the object is deleted first falls under the risk described in [Camera removal](#d13-dev-removal-branches).

## Open-failure errors across layers

If the open fails, the error value is passed from the lower layer to the upper layer. In this process, the original causes are merged or discarded.

Android's open request passes through the adapter's `CameraHalManager::open` to `CameraDevice::open` and `Camera::acquire`. `Camera::acquire` then delegates acquisition to the pipeline handler.

`-ENODEV` is the error value used when there is no camera to use or the camera has been disconnected. `-EBUSY` indicates that, on this path, the camera is not in a state where it can be acquired, or that the handler's acquisition failed. Available in the table is the state in which the camera can be acquired.

| Layer | Condition | Return |
| --- | --- | --- |
| `CameraHalManager::open` | No callback or no such ID | `-ENODEV` |
| `Camera::acquire` | Disconnected | `-ENODEV` |
| `Camera::acquire` | Not in the Available state | `-EBUSY` |
| `PipelineHandler::acquire` | Device lock failure or `acquireDevice` failure | `false`, `-EBUSY` at the upper level |
| Android open entry point | `-EBUSY` | `-EUSERS` |
| Android open entry point | Other errors | Passed through as is |

On this path, `-EBUSY` is first created in `Camera::acquire`. The adapter's two `open` functions pass this value up without changing it. The `-EUSERS` returned by the open entry point is not enough on its own to conclude that another process is using the camera.

The figure below shows only the last step, in which `-EBUSY` arrives at the open entry point. `HAL` in the figure refers to this open entry point. `Manager` in the figure is the adapter's `CameraHalManager`, not libcamera's `CameraManager`.

### -EBUSY returned to the open entry point

A case where Manager returns `-EBUSY` to HAL. HAL passes it to its caller as `-EUSERS`, while other errors are passed through unchanged.

> `-EBUSY` returned to the open entry point  
> UML / Sequence  
> HAL  
> Manager  
> Request camera open · Passes camera ID and  
> module  
> \[Device open yields `-EBUSY`\]  
> Return `-EBUSY` · HAL maps it to `-EUSERS` for  
> its caller; other errors stay unchanged  
> v1 · HAL · Request camera open  
> v1 → v2 · Device open yields `-EBUSY`  
> v2 · Manager · Return `-EBUSY`

Another libcamera process following the same locking scheme may be unable to acquire the shared device. Within the same process, the acquisition count (`useCount_`) is shared, and the lock is released on the final release.

The exceptions and cautions are as follows.

- Even if the log says that another process is using it, the actual cause may be a `acquireDevice` failure. This function is where the handler prepares the resources needed for acquisition.
- If the open fails, no value is written to `*device`, which would return the result, and there is no notification withdrawal or retry.
- The initialization function `hal_init` discards the initialization return value and always returns 0. Configuration errors and startup failures must be checked in the logs.
- The open entry point does not check the result of `atoi`, which converts a string to a number. Therefore, a non-numeric name can be interpreted as 0.

## <a id="d13-dev-removal-branches"></a>Camera removal notification conditions and deletion risks

When a camera is disconnected, libcamera and the adapter each remove the camera from their own lists. However, removing an external camera from the adapter's list while there is no callback dereferences a null pointer. The result is not merely a missed notification but an invalid memory access.

1. `Camera::disconnect` changes the running state to `Configured` (the configured state), marks it as disconnected, and then sends the `disconnected` signal.
2. The `removeCamera` function deletes the camera from the list in `CameraManager` and sends the `cameraRemoved` signal.
3. The adapter looks for the camera in its own list and returns immediately if it is not there.
4. If the ID is 1000 or higher, `NOT_PRESENT` is reported without checking whether the callback is null.
5. The adapter deletes `CameraDevice`.

```
Mark the camera as disconnected
Erase it from the manager list and send the removed signal
If it is not in the adapter list, exit
If external, notify NOT_PRESENT without checking the callback
Delete CameraDevice
```

### <a id="d13-fig-dev-removal-branches"></a>Removal by registration, class and callback

It does not check whether the camera is open or running before deletion.

If the external camera is registered in the CameraHalManager list, a null pointer is dereferenced when no callback is set. If it is not in the list, the function returns immediately.

> Removal by registration, class and callback  
> CameraHalManager · Search list  
> cameraRemoved received  
> Not registered  
> Return immediately  
> Not in list  
> Internal  
> Delete without notification  
> ID below 1000  
> Callback exists  
> External NOT_PRESENT then delete  
> External, callbacks set  
> No callback  
> External null deref  
> External, no callbacks  
> v1 · CameraHalManager · Search list  
> v1 → v2 · Not registered  
> v2 · CameraHalManager · Return immediately  
> v1 → v3 · Internal  
> v3 · CameraHalManager · Delete without notification  
> v1 → v4 · Callback exists  
> v4 · CameraHalManager · External NOT_PRESENT then delete  
> v1 → v5 · No callback  
> v5 · CameraHalManager · External null deref

The exceptions and cautions are as follows.

- If the ID is below 1000, it is deleted without calling the callback.
- The order in which an external camera is removed before the callback is registered cannot be considered safe.
- The deletion happens without checking whether the camera is open or running. There is a risk that the device structure handed to the framework and its `priv` pointer point to a deleted object.
- Removal can also intervene after the adapter's `open` releases the lock and before the entry point uses the returned object.
- Newly calling `acquire` on a disconnected `Camera` results in `-ENODEV`. In contrast, `release` is allowed even in the disconnected state. Therefore, you cannot generalize that every call fails after disconnection.
- The handling of pending requests (video capture jobs) is marked as a remaining task.

## Adapter lock deadlock and callback reentrancy risks

While holding `mutex_`, the adapter waits for work on another Thread or calls the framework's callbacks. Because of this, there are risks of deadlock and reentrancy.

The first risk is deadlock, which can occur in the following sequence.

1. The adapter's `open` acquires `mutex_`.
2. `Camera::acquire` sends a blocking call (a call that waits until it finishes) to the `CameraManager` thread.
3. If that thread is waiting for the same `mutex_` in `cameraAdded` or `cameraRemoved`, the two threads end up waiting for each other.

```
Calling thread: acquire the adapter lock
Manager thread: wait for the same lock while handling an add or removal
Calling thread: wait for the manager thread to finish the acquire work
Result: each waits for the other
```

### Mutual wait between mutex\_ and blocking acquire

> Mutual wait between mutex\_ and blocking acquire  
> Calling thread · Acquire mutex\_  
> Enter open  
> Events overlap  
> Open continues  
> `CameraManager` thread · Wait  
> for mutex\_  
> Addition or removal overlaps open  
> Calling thread · Wait in  
> blocking acquire  
> Other thread  
> Lock not released  
> No response  
> Two threads · Mutual wait  
> Both conditions above hold at once  
> v1 · Calling thread · Acquire mutex\_  
> v1 → v2 · Events overlap  
> v1 → v3 · Open continues  
> v2 · `CameraManager` thread · Wait for mutex\_  
> v3 · Calling thread · Wait in blocking acquire  
> v2 → v4 · Lock not released  
> v3 → v4 · No response  
> v4 · Two threads · Mutual wait

The second risk is reentrancy. Reentrancy is when a function of the same object is called again before a function has finished. The callbacks for addition, removal, and re-notification are called inside the lock. `mutex_` is not a recursive lock that the same thread can acquire repeatedly. Therefore, it is not safe for a callback to synchronously call `open` or `getCameraInfo`, a function that queries camera information, on the same Thread.

There is an exception to the deadlock sequence. The temporary acquisition during registration already runs on the `CameraManager` Thread, so the blocking call becomes a direct call. Because there is no step that waits for another Thread to finish, the temporary acquisition does not fall under the deadlock sequence above. This exception concerns deadlock; it is not an exception to the reentrancy risk.

## Existing test coverage and adapter integration tests

libcamera's `hotplug-cameras` test performs an unbind on a UVC device and then a bind again, and checks that the removal signal and the addition signal from `CameraManager` are each received within 1000ms. An unbind disconnects the Kernel driver from the device, and a bind connects the device to the driver.

The `statemachine` test checks camera state transitions and calls made in the wrong state.

To run the `hotplug-cameras` test, the `uvcvideo` driver must be loaded. This driver is the Kernel driver that handles UVC devices. The `statemachine` test requires a device to test.

Neither of the two tests verifies the adapter's `PRESENT` notification, ID classification, the case with no callbacks, concurrency, or removal of an open device. Therefore, the following integration tests should be added first.

1. Adding and removing an external camera before callback registration
2. Classification by configuration and ID on reconnection
3. Return values on open failure
4. Race between open and removal (a situation where multiple execution flows overlap)
5. Removal of an open device

In in-house code, you must first check whether `cameraRemoved` checks if `callbacks_` is null before calling `NOT_PRESENT`.

## Change scope and regression test for callback-free removal

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | `CameraHalManager` handles IDs and notifications, `Camera` handles usage rights and disconnection state, and `CameraDevice` handles the actual opening, so you can trace a failure by separating the layer in which it occurred. |
| Code to open first | Open `cameraRemoved` of `CameraHalManager` first, then check `setCallbacks` and `open`. |
| Example change | If removal must also be safe when there is no callback, review both the `callbacks_` null check before the `NOT_PRESENT` call and the `callbacks_` assignment that occurs before `mutex_` is acquired. |
| Scope of impact | Even if a null check is added, the risk of deleting `CameraDevice` without checking whether it is open remains, so object lifetime must be reviewed separately. |
| Regression tests | Add a test that connects and then removes an external camera before callback registration and then registers the callback, with the expected result being no invalid memory access and no `PRESENT` for that camera. |

[Camera removal notification conditions and deletion risks](#d13-dev-removal-branches)

[Android requests and results](#doc-26)

<a id="doc-14"></a>

For Developers

# Configuration Precedence and Reproducible Latency Measurement

Review copy

English translation · human review pending. Review states below refer to the Korean source.

If latency remains unchanged after a configuration change, first check which configuration the running libcamera selected and which processing path it actually used. The existence of a configuration file and a change in measured values alone do not prove that the configuration was applied or that the measurement intervals match.

The LTTng tracing tool records timestamps at specific points. The call interval for IPA, an image processing algorithm module, differs from overall app latency. Debayer produces color images from Bayer raw data. It can use a CPU path or an EGL path that uses the GPU. Check the actual path and the measurement start and end points before comparing results.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Configuration file selection path](#d14-fig-developers-configuration-lookup)

## Configuration file lookup and effective values

GlobalConfiguration reads global configuration associated with `CameraManager`. It looks for the user file first, then checks the system configuration and data directories if the file is absent. Files are not merged; only the first file found is used.

HOME/.config is used only when `XDG_CONFIG_HOME` is undefined. If `XDG_CONFIG_HOME` is an empty string, the user path is skipped. An open error other than ENOENT, a parsing error, or a version other than 1 stops the search and leaves no file configuration applied. Environment variable processing continues afterward.

The data path constant already includes the libcamera directory. This differs from the additional libcamera path shown in the documentation, so check the path specified for the build.

Choose one of the three outcomes for each candidate.

| Order | Configuration file candidate |
| --- | --- |
| User | XDG_CONFIG_HOME/libcamera/configuration.yaml |
| System | LIBCAMERA_SYSCONF_DIR/configuration.yaml |
| Data | LIBCAMERA_DATA_DIR/configuration.yaml |

### <a id="d14-fig-developers-configuration-lookup"></a>Configuration file selection path

> Configuration file selection path  
> Check in order  
> Check user, system, then data.  
> 1  
> Choose  
> Missing ·  
> ENOENT  
> Try the next  
> candidate, or stop  
> without a file if  
> none remain.  
> `Valid` · Use file  
> Use the selected  
> file and stop  
> searching.  
> Error · Stop  
> On another open  
> error, parsing  
> error, or version  
> error, stop  
> without a file.  
> 2  
> Choose one of the three outcomes for each candidate.  
> v1 · Choose · Check in order · Check user, system, then data.  
> v2 v1 → v2 · Missing · ENOENT · Try the next candidate, or stop without a file if none remain. · v1\>v2  
> v3 v1 → v3 · `Valid` · Use file · Use the selected file and stop searching. · v1\>v3  
> v4 v1 → v4 · Error · Stop · On another open error, parsing error, or version error, stop without a file. · v1\>v4

## Scope of environment variable overrides

GlobalConfiguration replaces the corresponding settings when any of the six environment variables below is nonempty. Lists replace existing lists rather than being appended to them. LIBCAMERA_IPA_FORCE_ISOLATION becomes `true` for every nonempty value, including 0.

Environment variables are read through `utils::secure_getenv`. Blocking during secure execution depends on build support for secure_getenv or issetugid; if neither is available, getenv is used. Check at each consumer whether a configuration node value is actually used.

IPAManager reads force_isolation inside the HAVE_IPA_PUBKEY condition. `IPAProxy::resolvePath` treats each proxy_paths entry as a directory and appends the worker file name. After the configured paths, it checks only the build path for an uninstalled run, or IPA_PROXY_DIR for an installed build. The implementation takes precedence over the wording in the function comment and documentation.

For example, LIBCAMERA_RPI_TUNING_FILE is an IPA-specific exception. If its value is nonempty, the ipaConfigurationFile helper called by `IPAProxy::configurationFile` returns it before checking config_paths and without checking whether the file exists. Check separately whether the returned path was actually opened.

| Environment variable | Target and consumer |
| --- | --- |
| LIBCAMERA_IPA_CONFIG_PATH | ipa.config_paths, IPAProxy configuration file lookup |
| LIBCAMERA_IPA_FORCE_ISOLATION | ipa.force_isolation, IPAManager |
| LIBCAMERA_IPA_MODULE_PATH | ipa.module_paths, IPAManager |
| LIBCAMERA_IPA_PROXY_PATH | ipa.proxy_paths, `IPAProxy::resolvePath` |
| `LIBCAMERA_PIPELINES_MATCH_LIST` | `pipelines_match_list`, pipeline preference list |
| LIBCAMERA_SOFTISP_MODE | software_isp.mode, SoftwareIsp processing path selection |

## Logs and LTTng trace points

Default logs are written to standard error. LIBCAMERA_LOG_FILE specifies the output destination, and syslog can also be selected. Use `LIBCAMERA_LOG_LEVELS` to specify categories and levels, such as Configuration:DEBUG,Benchmark:INFO, and use LIBCAMERA_LOG_COLOR to adjust colors. Refer to the existing documents for the basic log inspection procedure and IPA lookup and isolation.

LTTng records timestamps at specific points. Check that the Meson tracing setting and lttng-ust dependency are reflected in the installed build, then run the app in a session with userspace libcamera events enabled. Without tracing support, the general macro passes its arguments to an empty function, and the IPA begin and end macros generate no code.

The actual IPA event names are ipa_call_begin and ipa_call_end. They differ from the start and finish names in the documentation, and the IPA trace analyzer also pairs begin and end. Check the actual call sites and collected matching pairs on the target pipeline. This script analyzes IPA call intervals, which do not represent total app latency.

A build with tracing support and an LTTng userspace tracing environment are required.

### Trace collection procedure

> Trace collection procedure  
> Support check  
> Check tracing support in the libcamera build to be  
> run.  
> 1  
> Prepare  
> Session and event activation  
> Select libcamera userspace events.  
> 2  
> Setup  
> Session start and app execution  
> Collect events with the specified input.  
> 3  
> Run  
> Session stop and inspection  
> Check the actual event names and pairs.  
> 4  
> Analyze  
> A build with tracing support and an LTTng userspace tracing environment  
> are required.  
> v1 · Prepare · Support check · Check tracing support in the libcamera build to be run.  
> v2 v1 → v2 · Setup · Session and event activation · Select libcamera userspace events. · v1\>v2  
> v3 v2 → v3 · Run · Session start and app execution · Collect events with the specified input. · v2\>v3  
> v4 v3 → v4 · Analyze · Session stop and inspection · Check the actual event names and pairs. · v3\>v4

## Latency intervals and benchmark boundaries

The interval between request_queue in `PipelineHandler::queueRequest` and request_device_queue in `PipelineHandler::doQueueRequest` may include waits for Fence readiness and the device queue limit. Do not call the difference between these events pure device processing time.

The trace in `Request::Private::completeBuffer` occurs before the buffer is removed from the pending buffer set. `PipelineHandler::completeBuffer` emits `bufferCompleted` before that. `Request::Private::complete` records request_complete after changing the status, and `PipelineHandler::completeRequest` calls `Camera::requestComplete` in submission order. The request_complete timestamp can therefore differ from the time the app observes `requestCompleted`.

`Request::reuse` records a reuse trace before resetting the status and controls. `ReuseBuffers` reconnects existing buffers but does not reuse the Fence. Do not use the `ReuseBuffers` flag if fences are used. At call sites, request_queue and request_device_queue take Request pointers, while request_complete and request_complete_buffer take `Request::Private` pointers. Do not assume their addresses are identical. Assign a distinct app cookie to each concurrent request, and pair it with the submission number and reuse boundary from the app log. Addresses and cookies can recur, and decoded fields may differ between builds. Compare available evidence, match only uniquely associated events, and exclude ambiguous intervals. Refer to the request completion and reuse document for the detailed completion procedure.

Benchmark skips 30 frames and measures the next 30 frames by default. Change these values with software_isp.measure.skip and software_isp.measure.number. If number is 0, no measurement is performed. The finishFrame call that reaches the configured frame count logs aggregate total time and average time per frame, not individual frame values.

`DebayerCpu::process` measures from startFrame before DMA synchronization to finishFrame after synchronization ends. It includes lookup table updates, mapping, and processing thread waits, and excludes capture, waiting before processing, and output signal emission. On a mapping failure, it returns without calling finishFrame, but the frame still counts toward the measured frame count. Its time is omitted from the total while it remains in the average's denominator, which can distort the average. If mapping fails on the final measured frame, no result is logged.

`DebayerEGL::process` measures from startFrame through GPU processing, CPU statistics when needed, and output synchronization to finishFrame. It calls finishFrame even on a processing failure path, so failure time is included in the aggregate. Discard the built-in aggregate from a run with failures instead of using it as a successful result, and repeat without failures or use separate instrumentation to collect individual frame results. The separate `SwStatsCpu::processFrame` measurement covers only frames for which statistics are calculated; do not add it to Debayer results or compare them as the same interval.

The completion event and the app observation time are different points.

### Request completion and app observation

> Request completion and app observation  
> request_queue  
> A readiness wait may begin.  
> 1  
> Submit  
> request_device_queue  
> This point is before the cancellation check. An  
> already cancelled request completes without a device  
> queue call.  
> 2  
> Device  
> request_complete  
> Recorded after the request status changes.  
> 3  
> Complete  
> `requestCompleted` emission  
> The app may be notified after waiting for submission  
> order.  
> 4  
> Notify  
> request_reuse  
> The request can be reset and submitted again.  
> 5  
> Reuse  
> The completion event and the app observation time are different points.  
> v1 · Submit · request_queue · A readiness wait may begin.  
> v2 v1 → v2 · Device · request_device_queue · This point is before the cancellation check. An already cancelled request completes without a device queue call. · v1\>v2  
> v3 v2 → v3 · Complete · request_complete · Recorded after the request status changes. · v2\>v3  
> v4 v3 → v4 · Notify · `requestCompleted` emission · The app may be notified after waiting for submission order. · v3\>v4  
> v5 v4 → v5 · Reuse · request_reuse · The request can be reset and submitted again. · v4\>v5

## Before-and-after comparison with identical input

For example, use DebayerCpu for both runs: set version: 1 at the YAML top level and, under its sibling configuration, nest mode: cpu and either threads: 2 or threads: 4 under software_isp. Remove interference from LIBCAMERA_SOFTISP_MODE, hold the camera, resolution, pixel format, frame rate, exposure conditions, buffer count, and app constant, and change only threads between runs. For each run, record the selected file and environment variables, build, measurement start and end, skip and number, CPU load, and power and frequency conditions. The values are examples and do not guarantee a performance improvement.

First check the GlobalConfiguration selection result and the values Benchmark will read, then verify the actual SoftwareIsp processing path and repeatedly compare aggregates collected without failures from the same interval. Use separate instrumentation if individual frame comparisons are needed. A gpu setting is not evidence of actual GPU use. The SoftwareIsp implementation selects the CPU if it cannot find a display in a build with EGL support, and builds without EGL support also use the CPU path. If logs alone do not establish the path, observe the relevant object creation point.

Record configuration errors, cancellations, buffer errors, CPU mapping failures, and EGL processing failures. Discard the built-in aggregate from a run with failures and repeat without failures, or use separate instrumentation to collect individual frame results. Events or logs that were not collected are not evidence of successful application. Continue with Fixed settings and latency acceptance tests in the first-frame document for product acceptance testing.

Keep test conditions fixed except for the one item being changed.

### Identical input comparison procedure

> Identical input comparison procedure  
> Baseline condition record  
> Record configuration candidates, input, and  
> measurement interval.  
> 1  
> Baseline  
> Actual path check  
> Verify the selected configuration and CPU or EGL  
> use.  
> 2  
> Check  
> Single value change  
> Run again with the same input and measurement  
> conditions.  
> 3  
> Change  
> Successful sample comparison  
> Separate failures and cancellations and compare  
> repeated results.  
> 4  
> Review  
> Keep test conditions fixed except for the one item being changed.  
> v1 · Baseline · Baseline condition record · Record configuration candidates, input, and measurement interval.  
> v2 v1 → v2 · Check · Actual path check · Verify the selected configuration and CPU or EGL use. · v1\>v2  
> v3 v2 → v3 · Change · Single value change · Run again with the same input and measurement conditions. · v2\>v3  
> v4 v3 → v4 · Review · Successful sample comparison · Separate failures and cancellations and compare repeated results. · v3\>v4

[Fixed settings and latency acceptance tests](#d3-vendor-latency-test) · [Camera discovery](#doc-11) · [Request submission and completion](#doc-21) · [Request cancellation and reuse](#doc-23) · [IPA module selection and isolation](#doc-27) · [New boards, handlers, and IPA](#doc-4)

[Build, contribution, and code index](#doc-15)

<a id="doc-15"></a>

For Developers

# Build Choices and a Code Index for Change Responsibility

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You have rebuilt the configuration handling code, but configuration_set is missing from the test list. The public API index also describes a function differently from the current code. First, pin the target commit and Meson configuration, then check test registration and the index version separately.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Configuration Change Responsibility Handoff](#d15-fig-developers-responsibility-and-code-index)

## Target Version and Build Choices

This guide uses a public libcamera source tree that declares project version 0.8.0. Check the commit and options adopted by your product separately. Even at version 0.8.0, implementation and documentation can differ between commits, so record the full commit identifier and whether the working tree has changes.

The example follows a change to configuration handling in `Camera::configure()`. Set test to `true` in Meson, build the project, and check Sources, Enabled pipelines, Enabled IPA modules, and Unit tests in the configuration summary. test defaults to `false`; enabling it adds the test vimc handler and IPA to the selection.

For pipelines, auto selects handlers for the target architecture and all selects every handler. An IPA named in ipas is included only if its corresponding handler is also selected. For feature options such as android, gstreamer, and tracing, auto depends on the available dependencies, so check both the requested value and the actual summary.

| Check | Judgment |
| --- | --- |
| test | If `false`, tests are not registered. Set it to `true` and reconfigure. |
| pipelines and ipas | Compare the requested names with the actual Enabled entries. |
| Feature options | auto does not guarantee inclusion. Check dependencies and the actual summary. |

## API and ABI Impact and Index Version

An API is the contract for functions and data types that a program calls from source code. An ABI is the binary contract that aligns function calls and data layout between a compiled program and a library. Check source recompilation and the operation of existing executables with a new library separately.

For 0.y.z, the rule is to increment y when an API or ABI breaks and increment z for continuing development. API and ABI compatibility between releases is not guaranteed. The current shared library soname uses the major version and y.

The public index covers APIs used by applications, while the internal index is for developers examining the implementation. Compare the version shown in both indexes with Meson's Sources and verify the full commit in the build records. Even if the displayed versions match, regenerate the documentation from the target commit if the commit match is not proven. Without Git information, the displayed version may fall back to the project version.

documentation defaults to auto. If Doxygen and dot are available, targets for generating the public and internal APIs are prepared. Building the full documentation also requires Sphinx and the necessary modules, including doxylink 1.6.1 or later. Install the tools and dependencies, build the documentation, and inspect the generated indexes.

## Change Responsibility and Code Index to Related Chapters

For a configuration change, the application obtains a configuration with `Camera::generateConfiguration()`, modifies it, and examines the result of `CameraConfiguration::validate()`. The application decides whether to accept adjusted values. `Camera::configure()` checks the acquired state and configuration validity before passing processing to `PipelineHandler::configure()`.

The handler implementation applies the validated configuration to the device and associates a Stream with each configuration. First distinguish whether to change the application's acceptance decision, a common check, or a specific handler's application of the configuration. If adding an API that borrows a single-owner object for an extended period, document in detail in the API how long the owner guarantees validity and how the borrower may use it.

Continue examining each behavior in Discovery, Registration, Access Rights, and Initial Checks; Factory and Handler Selection and Lifetime; Image Path; Frame Lifetime; Recovery; Compatibility Layer; Algorithms; GStreamer; and Configuration Priority, Tracing, and Latency Comparison. For a compatibility application's device open issue, start with V4L2CompatManager::openat; for a frame processing issue, start with CameraStream::process. For delayed RkISP1 request completion, examine PipelineHandlerRkISP1::tryCompleteRequest; for a GStreamer format negotiation failure, examine gst_libcamera_src_negotiate.

This example assumes the application has acquired the camera and is preparing a configuration.

| Class and function | Related behavior | Tests and limitations |
| --- | --- | --- |
| `CameraManager::start()` | [Camera discovery](#doc-11) | configuration_set is skipped if the specified virtual camera is unavailable. |
| `Camera::configure()` and `PipelineHandler::configure()` | [Stream candidates and paths](#doc-16) | configuration_set covers default, modified, and invalid configurations but does not guarantee product-specific behavior. |
| `Camera::queueRequest()` and `PipelineHandler::queueRequest()` | [Request submission and completion](#doc-21) | capture compares completion counts but does not check the requeue return value in the completion callback. |
| `Request::addBuffer()` | [Buffer allocation and registration](#doc-19) | buffer_import covers the external buffer path but does not check the requeue return value in the completion callback. |

### <a id="d15-fig-developers-responsibility-and-code-index"></a>Configuration Change Responsibility Handoff

> Configuration Change Responsibility Handoff  
> Default configuration generation  
> The application obtains a configuration with  
> `Camera::generateConfiguration()`.  
> 1  
> Generate  
> Configuration validation and acceptance  
> The application checks the validation result and  
> adjusted values.  
> 2  
> Decide  
> Public function checks  
> `Camera::configure()` checks the state and  
> configuration.  
> 3  
> Call  
> Handler configuration  
> The `PipelineHandler::configure()` implementation  
> applies the configuration and connects the streams.  
> 4  
> Apply  
> This example assumes the application has acquired the camera and is  
> preparing a configuration.  
> v1 · Generate · Default configuration generation · The application obtains a configuration with `Camera::generateConfiguration()`.  
> v2 v1 → v2 · Decide · Configuration validation and acceptance · The application checks the validation result and adjusted values. · v1\>v2  
> v3 v2 → v3 · Call · Public function checks · `Camera::configure()` checks the state and configuration. · v2\>v3  
> v4 v3 → v4 · Apply · Handler configuration · The `PipelineHandler::configure()` implementation applies the configuration and connects the streams. · v3\>v4

## Existing Test Coverage and Regression Tests

After changing the configuration, check that configuration_set is registered in the camera group of the Meson test list and run it. If it is missing, check the test setting and the reconfigured build directory separately from build success.

Even when the test is registered, CameraTest returns skip if the specified vimc camera is unavailable. Failure to start `CameraManager` or a camera with no streams is a failure. A skip is not a pass; prepare the virtual device environment and run the test again.

configuration_set checks the default configuration, a configuration with a changed size, the unacquired state, and an invalid configuration. Add a regression case that directly checks the changed condition, and check expected results and return values. Run separate tests with the actual product sensor and options.

camera_reconfigure compares file descriptor counts before and after repeated runs of an isolated vimc IPA, but it does not check the return value of `startAndStop()`. A pass on this test alone therefore cannot establish successful repeated capture.

| Result | Next action |
| --- | --- |
| Not registered | Check the test setting and build configuration. |
| skip | Prepare the specified virtual camera and run the test again. |
| Failure | Examine the output and environment, fix the cause, and rerun the affected test. |
| Passed | Check the test's coverage and limitations, and add cases required by the change. |

## Contribution Requirements and Human Review

Summarize the reason for the change, its behavior, and test results so a person can understand them, and run checkstyle.py on the relevant commits. The tool reports potential problems and suggested fixes. Because `false` positives are possible, a person must compare the code with the style rules and exercise judgment rather than applying every suggested change automatically.

libcamera patches are reviewed on the public libcamera-devel mailing list. Contributors must prepare a commit message explaining the change and a Signed-off-by for each patch, and confirm their authority to submit under the Developer's Certificate of Origin. Passing automated checks does not mean the change has been reviewed or accepted by a person.

The project does not accept contributions intended for people, including code, documentation, commit messages, and bug reports, if any part was written using generative AI. AI agents are also prohibited from interacting with project infrastructure such as mailing lists, chat, and Git repositories. Language translation tools used on text written by a person are outside the scope of this policy. This draft was written by AI and cannot be used as a contribution.

For the configuration change example, record the test results for the target commit and the product execution results, then continue to Configuration Priority, Tracing, and Latency Comparison.

[Product Version and Build Choices and Change Impact](#d3-vendor-build-impact) · [Handler selection](#doc-12) · [Reconfiguration failure](#doc-24) · [Settings and latency measurement](#doc-14)

<a id="doc-16"></a>

For Developers

# Stream Candidates and Path Assignment

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You may receive a candidate configuration for preview, change one size, apply it and have it rejected. A candidate is not a finalized configuration but a starting point for validation.

`Camera::generateConfiguration()` takes a list of StreamRole values expressing the intended uses and returns a `CameraConfiguration` candidate created by the Handler. A Stream is one video output of a camera. After modifying the candidate, the application checks its status with `validate()`.

Save the original request because the handler may already adjust the candidate during generation. Stop if `validate()` returns `Invalid`. Compare the result with the original request for both `Adjusted` and `Valid`, since earlier adjustments can otherwise go unnoticed.

`Camera::configure()` clears the stream associations before validating again. Either `Adjusted` or `Invalid` now returns `-EINVAL`. The configuration object may have changed, but device configuration has not begun. Only `Valid` reaches the handler.

Camera handles state checks, while the device-specific Handler handles output combinations and path assignment. Look for the cause of a rejection in these two stages separately.

[From Camera Discovery to Capture Start · Apply config](#d1-fig-discovery) · [Rejection paths and active stream updates in configure](#d16-fig-dev-configure-revalidation)

[Output combinations and Streams](#doc-6)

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

A request is a unit of work that asks the camera to capture an image. A queue is a list where work waits to be processed in the order it was put in.

Use `acquire()` to acquire the right to use the camera. A camera appearing in the list does not mean it has been acquired.

`validate()` has three possible results.

1. `Valid` means that the configuration can be used as it is.
2. `Adjusted` means that values were changed.
3. `Invalid` means that the configuration cannot be accepted.

## Generation and selection of role-based configurations

`generateConfiguration()` is a function that takes a list of roles and creates candidate configurations. The returned object is not a finalized configuration but a candidate to start from. Creating a candidate, editing the settings directly, and validating and applying them are separate steps.

### Camera prechecks and handler candidate generation

Camera's `generateConfiguration()` checks the camera state and then returns `nullptr` if the number of roles exceeds the size of `streams()`. The request must pass this preliminary check to reach the handler's candidate generation and its upper limit check.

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
> `Valid` or `Adjusted` allowed  
> Go to E  
> Apply failure, `Invalid`, strict  
> `Adjusted`  
> Go to F  
> cam · E / Keep configuration  
> `Valid` or allowed `Adjusted`  
> cam · F / Stop  
> No candidate or rejected  
> v1 · cam · Decide role lists  
> v1 → v2 · Try one list  
> v2 · handler · Generate candidate  
> v2 → v3 · Return result  
> v3 · cam · Compare entry count  
> v3 → v2 · Failed, next list exists  
> v3 → v4 · Count matches  
> v3 → v6 · No lists left  
> v4 · cam · Apply options, validate  
> v4 → v5 · `Valid` or `Adjusted` allowed  
> v4 → v6 · Apply failure, `Invalid`, strict `Adjusted`  
> v5 · cam · Keep configuration  
> v6 · cam · Stop

### Empty role lists and hidden format adjustments

Given an empty role list, `rkisp1` and `imx8-isi` return an empty configuration, and this is not a failure.

Specifying only a size still counts as having a stream option. In this case, `Raw` is not tried again. If you need Raw, you must specify `raw` directly in the role.

Adjustments already made during the handler's internal validation may not appear again as `Adjusted` during validation by cam. Therefore, even if `--strict-formats` passes, compare each entry's pixel format (`pixelFormat`) and size (`size`) with the original request.

For example, on `imx8-isi`, a Raw request can change into a candidate with a processed format called `YUYV`. This format uses the YUV method, which represents color as a brightness component and color-difference components. A candidate changed in this way can also be accepted if it has the same number of entries. The same is `true` for a candidate with Raw in a processed video role.

`cam` may also be built to support the display output option `--display`. With this option, it allows only one `Viewfinder` stream.

## <a id="d16-dev-configure-revalidation"></a>Validation of added configurations and configure rechecks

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

If revalidation passes, the handler configures the hardware. After the handler succeeds, `Camera` updates the list of active streams. An active stream is a stream that takes part in this configuration. At this point, the camera state also becomes `Configured`, which means that configuration is complete. A handler failure returns its error. Unlike rejection during revalidation, this can leave the device partly configured.

### <a id="d16-fig-dev-configure-revalidation"></a>Rejection paths and active stream updates in configure

When `validate()` returns `Adjusted`, the app can inspect the changes. Revalidation inside `configure()` accepts only `Valid` and rejects both `Adjusted` and `Invalid`.

> Rejection paths and active stream updates in configure  
> Application · A / Call configure  
> Acquired camera  
> State check  
> Camera · B / Check state  
> Acquired or `Configured`  
> Allowed state  
> Go to C  
> `EACCES` or `ENODEV`  
> Go to F  
> Camera · C / Revalidate  
> Only `Valid` passes  
> `Valid`  
> Go to D  
> `Adjusted` or `Invalid`  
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
> v1 · Application · Call configure  
> v1 → v2 · State check  
> v2 · Camera · Check state  
> v2 → v3 · Allowed state  
> v2 → v6 · `EACCES` or `ENODEV`  
> v3 · Camera · Revalidate  
> v3 → v4 · `Valid`  
> v3 → v6 · `Adjusted` or `Invalid`  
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

## <a id="d16-dev-rkisp1-paths"></a>Main and self path assignment in rkisp1

The `validate()` of `rkisp1` assigns each entry to the main path or the self path. The two paths can differ in the formats and sizes they accept.

The order of entries does not directly determine their paths. When candidates are created from roles, the first entry is based on the main path and the second entry on the self path. `validate()` decides the final assignment again.

### Self path availability and concurrent output limit

The operating system represents the connections between the devices that make up a camera as a graph called a media device. One component of this graph is called an entity.

If there is an entity named `rkisp1_selfpath`, 2 paths are available. If not, there is 1 path, the main path.

`createCamera()` creates a camera and registers the streams of both paths with it even if there is no self path. Therefore, a size of 2 for `streams()` does not mean that both streams can be received together.

### Limit truncation and Raw mixing removal

`validate()` first tidies the list. The Sensor configuration that appears here is a set of settings with which the application specifies things such as the Sensor's bit depth or output size. Bit depth is the number of bits that represent one pixel value.

1. An empty configuration or a wrong Sensor configuration is `Invalid`. Only 8, 10, and 12 are accepted as the bit depth of the Sensor configuration.
2. Entries beyond the path count are truncated from the end and marked `Adjusted`. With one path, only the first entry remains.
3. If the first remaining entry is Raw, only that one is kept. Otherwise, all Raw entries are removed.

The reason for number 3 is that Raw and processed images cannot be captured at the same time. A code comment explains that the first stream is made to decide the type.

Truncation to the upper limit comes before Raw cleanup. So if you put in `[YUV, Raw, YUV]` when there are two paths, the third is cut first. Then Raw is removed and only one `YUV` remains. So even if you put in two processed images and one Raw, only one processed image may remain. If you put in `[Raw, YUV]`, only Raw remains.

### Entry evaluation order and path adjustment attempts

If there are two entries and the first entry fits both paths, evaluation starts with the second entry. This is because the first entry can also be handled on whichever path the second entry does not use. If both entries fit either path, the second gets the main path and the first gets the self path.

If there is no self path, test only the main path in the following order; otherwise, test each entry in that order.

1. Tests the main path without adjusting any values.
2. Tests the self path without adjustment.
3. Tests the main path with adjustment allowed.
4. Tests the self path with adjustment allowed.

If all remaining paths reject it, the result is `Invalid`. No code undoes the earlier assignments and searches again. Building the first candidate for the Main Path does not fix its eventual assignment. This assignment order is specific to RkISP1.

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
> F / Return `Invalid`  
> Reject all remaining paths  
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
> v6 · validate · Return `Invalid`

### Adjustment checks with a dewarper

The dewarper is a device that processes the video again after the ISP output, for purposes such as lens distortion correction. For processed images that use the dewarper, different decision criteria apply in attempts 1 and 2 above. This chapter calls these two attempts the attempts without adjustment.

First, the main or self path checks the ISP output values. Then the dewarper checks the values of the video it will output. Because the dewarper output is separate from the ISP path, its size is restored to the originally requested value before the check.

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

`imx8-isi` fixes the per-camera stream limit during matching, before checking configuration combinations.

### Per-camera pipe share and stream limit

A pipe is the unit in the ISI that receives and processes a stream's buffers. Each camera's share is the number of pipes divided by the number of cameras, using integer division.

The object that holds the data of one camera is `ISICameraData`. This object creates as many streams as the smaller of the per-camera share and the value 3 of the constant `kNumStreams`.

The crossbar is a switching device that connects multiple sensor inputs to ISI pipes. For each camera, the handler picks a non-overlapping start position for the crossbar outputs and registers the routes. If there are more cameras than pipes, matching fails.

### Raw and YUV validation by first entry format

The `validate()` of `imx8-isi` cuts off the entries that exceed the limit and marks the result as `Adjusted`. It then selects the validation method based on the format of the first remaining entry. So changing the order of the entries changes the result.

If the first entry is Raw, the `validateRaw` function validates it. If the first entry is processed video, the `validateYuv` function handles it.

A media bus code represents the data Format exchanged between the Sensor and hardware blocks; below, it is called code. RGB is a way of representing color with red, green, and blue components.

| Item | First entry is Raw (`validateRaw`) | First entry is processed video (`validateYuv`) |
| --- | --- | --- |
| First entry check | `Adjusted` to a supported Raw format only when changed; no format adjustment if unchanged; `Invalid` if there is no corresponding code | `Invalid` if the sensor has no suitable YUV or RGB code |
| Format of other entries | All take the first entry's Raw format | Raw and unsupported formats become `YUYV`; supported processed formats are kept |
| Size | The first entry's size is fitted to the limit, then all are set to the same size | Each entry is fitted to the limit separately |

If any value changes, the result is `Adjusted`. Streams are associated in entry order.

### Multistream width limit and sensor size selection

If there are two or more entries, the upper limit of the input width becomes 2048. The size limit applies to width and height separately. So if you request a large size, only the width may be reduced while the height stays the same. You therefore need to check the aspect ratio as well.

After validation, imx8-isi compares the entry sizes and selects one `maxSize`; it does not combine the maximum width and height from different entries. When aspect ratios differ, it compares area, then width if the areas are equal. The sensor size is chosen within the code matching the first entry's format. The first size in the list that is at least the selected size in both width and height and within the width limit is chosen.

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
> validate · E / `Valid` or `Adjusted`  
> Suitable size exists  
> validate · F / Return `Invalid`  
> No code or size  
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
> v5 · validate · `Valid` or `Adjusted`  
> v6 · validate · Return `Invalid`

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
> validate · `Valid` or `Adjusted`  
> Try succeeded  
> validate · `Invalid`  
> Check failed  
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
> v5 · validate · `Valid` or `Adjusted`  
> v6 · validate · `Invalid`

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
> Limit not reached, returns `false`  
> sinkRelease  
> cam · E / Attempt reuse and queueing  
> Immediately or on sinkRelease  
> Queue count below limit  
> Back to A  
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

In imx8-isi, `pipeIndex()` adds the stream index to the camera’s `xbarSourceOffset_`. With an offset of 2, streams 0 and 1 use pipes 2 and 3 respectively.

The crossbar routes for all cameras are applied together when the device is acquired while the use count is 0. If applying them fails, the acquisition fails. Therefore, a product that uses two cameras must verify concurrent capture in addition to the results of testing one camera at a time.

### Return timing of already delivered buffers

Here, configuration succeeded and delivery failed later. If the second pipe rejects its buffer, the submission function does not retrieve the buffer already queued to the first pipe. · [Links and formats left after a configuration failure](#d18-dev-state-after-configure-failure)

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

`camera_reconfigure` does not check the return value of `startAndStop()`. If that call returns a failure, the test will not detect it from the return value.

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

Test on one target board in the following order. If the product has two cameras, we also recommend testing simultaneous capture from both cameras in the app. When the app receives a `requestCompleted` notification from either camera, check that the corresponding request status is `Request::RequestComplete`. For each camera, check that every buffer has a frame status of `FrameMetadata::FrameSuccess`.

1. Request `[Viewfinder, Raw]` and record whether there is a candidate, the number of entries, the Format, and the size.
2. Build the same combination by hand and compare the results of `validate()` and `configure()`.

### From candidate request to manual comparison

In the success scenario, where the app directly requests Viewfinder and Raw and receives a candidate, compare the requested values with the actual result. If there is no candidate, run a separate test that builds the configuration by hand.

> From candidate request to manual comparison  
> UML / Activity  
> Test app · Request a two-role candidate  
> Request Viewfinder and Raw on an acquired camera  
> on the target board  
> \[With or without a candidate\]  
> Test app · Record the candidate  
> Presence, entry count, formats and sizes  
> \[After recording the candidate\]  
> Test app · Build the same combination  
> directly  
> Set the requested values to compare in the entries  
> \[After building the configuration\]  
> Test app · Compare the validate result  
> In the success case, `Valid` with requested values  
> kept  
> \[When the result is `Valid`\]  
> Test app · Compare the configure result  
> Check for a return of 0 and compare applied values  
> with the request  
> v1 · Test app · Request a two-role candidate  
> v1 → v2 · With or without a candidate  
> v2 · Test app · Record the candidate  
> v2 → v3 · After recording the candidate  
> v3 · Test app · Build the same combination directly  
> v3 → v4 · After building the configuration  
> v4 · Test app · Compare the validate result  
> v4 → v5 · When the result is `Valid`  
> v5 · Test app · Compare the configure result

## Impact and regression tests for rkisp1 cleanup changes

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Separating candidate generation, adjustment by `validate()`, and revalidation by `configure()` helps narrow down the stage at which the request was changed or rejected. |
| Code to open first | Open `validate()` of `rkisp1` first, then follow the order of truncating entries that exceed the number of paths, handling Raw, and assigning paths. |
| Example change | If the priority of retained entries needs to change, review the order of truncation and Raw handling, and also check the number of paths with and without `rkisp1_selfpath`. |
| Scope of impact | Changing the cleanup order can change which entries remain in a configuration you created or modified yourself, and how the main and self paths are assigned. Role requests that exceed the number of paths, and mixed-role requests that include Raw, are rejected with `nullptr`, so do not use candidate acceptance by `cam` as the means of verifying this change. |
| Regression tests | If the current behavior is to be kept, test on a device with two paths whether `[YUV, Raw, YUV]` leaves one `YUV` and `[Raw, YUV]` leaves one Raw. |

[Main and self path assignment in rkisp1](#d16-dev-rkisp1-paths)

[cam calls and file output](#doc-22)

[GStreamer renegotiation](#doc-31)

[Android requests and results](#doc-26)

<a id="doc-17"></a>

For Developers

# Sensor Mode Selection and Application

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Even when an app requests a 1920×1080 image, the sensor may output a larger image, so a sensor mode must be selected to determine the sensor output size and format. In RkISP1, `tryFormat()` tests the output format requested by the app on the video node, the device interface that supplies captured images. A successful test does not mean that the sensor output format has been applied.

The test leaves the current configuration unchanged. During configuration, treat the video node and sensor separately. For each device, compare the size and format returned by `setFormat()` with the values requested for that device. On failure, identify the failing call. Earlier changes to flips or RkISP1 links can persist. Raspberry Pi releases buffers before sensor configuration, so check the reallocation path as well. The app should review any adjustments from `validate()` first. Revalidation in `configure()` accepts only `Valid` and rejects even `Adjusted` with `-EINVAL`.

The sensor mode describes the size and format produced by the sensor. The app’s output stream may have a different size. An app can request sensor settings through `SensorConfiguration`. The device-specific handler determines how they take effect. RkISP1 and Raspberry Pi use `applyConfiguration()` for explicit settings. imx8-isi passes the sensor format computed during validation to `setFormat()`.

When the app leaves sensor settings unspecified, the handler selects the sensor format. The app’s output size alone cannot identify the sensor mode.

The Handler is responsible for selection and `CameraSensor` for Sensor control, so you can trace where a difference arose by separating selection from application.

Check `configure()` of the target Handler to see whether the specified values take effect. The device Driver in the Kernel ultimately determines the actual Format, so also check the return value and the Format handed back.

[Public API and Device Responsibilities · Pipeline Handler](#d1-fig-architecture) · [Setup and error paths by format availability](#d17-fig-developer-sensor-apply-configuration)

[Sensor connection and tuning](#doc-5)

## Responsibilities from stream request to sensor setup

An application stores the configuration of a stream, which represents one camera output, in `CameraConfiguration`. The pipeline handler handles device-specific operations; here we look at RkISP1 and Raspberry Pi. The ISP downstream of the sensor processes raw sensor data into a usable image.

Normal operation proceeds in the following order.

1. The application calls `validate` to validate the configuration. The result is one of `Valid`, valid as is; `Adjusted`, with adjusted values; or `Invalid`, which cannot be configured.
2. The application checks the adjusted values.
3. The application calls `Camera::configure` to apply the configuration.
4. The pipeline handler configures the Sensor and the remaining devices.

An application can also specify the Sensor bit depth and output size directly. The bit depth is the number of bits that represent one pixel value. The name of the set of values specified this way is `SensorConfiguration`.

`CameraSensor` represents the sensor in libcamera. RkISP1 and Raspberry Pi use `applyConfiguration()` when a `SensorConfiguration` is present. Otherwise they pass the format chosen by the handler to `setFormat()`. The imx8-isi handler described earlier does not follow this branch.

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

- If the application fills in `SensorConfiguration`, it directly specifies the bit depth and output size. When the application populates SensorConfiguration, handlers that process it check whether a matching mode exists. imx8-isi does not read this field and instead decides based on the streams.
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
> v1 · Sensor · Prepare pixel array  
> v1 → v2 · Pixel region  
> v2 · Sensor · analog crop  
> v2 → v3 · Cropped region  
> v3 · Sensor · binning·skipping  
> v3 → v4 · Downscaled result  
> v4 · Sensor · digital crop  
> v4 → v5 · Final region  
> v5 · Sensor · Output frame

For illustration, assume these dimensions. Analog crop selects 3840×2160 from a 4000×3000 pixel array. Applying 2×2 binning gives 1920×1080. Without digital crop, this is the output size.

### Frame time from blanking and pixel rate

To calculate the frame time, multiply the line length, which is the output width plus the horizontal blanking HBLANK, by the frame length, which is the output height plus the vertical blanking VBLANK, then divide by the pixel rate, the number of pixels per second.

For example, if HBLANK is 280, VBLANK is 45, and the pixel rate is 148,500,000 pixels per second, multiplying 2200 by 1125 and dividing by the pixel rate gives approximately 16.67ms.

### Scope differences between the conceptual model and implementation

The numbers above are not measurements of a particular Sensor. The pixel rate formula in the official documentation applies only to D-PHY. D-PHY is a physical layer standard for exchanging video signals between a camera and a chip.

The conceptual model and the current implementation are not the same. `SensorConfiguration` has the `analogCrop`, `binning`, and `skipping` fields. However, `applyConfiguration`, which applies the configuration to the Sensor, does not set these values on the Sensor.

Next, write down the bit depth and output size of the mode you want. Check that this combination is in the list of Formats that the Sensor reports.

## <a id="d17-developer-sensor-apply-configuration"></a>SensorConfiguration application to the sensor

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

### <a id="d17-fig-developer-sensor-apply-configuration"></a>Setup and error paths by format availability

If flip is not supported, the format is set without setting flip. An isValid failure also yields `-EINVAL`.

For a valid configuration, the function returns `-EINVAL` if there is no candidate with a code matching the requested bit depth and the exact output size. If flip is unsupported, it sets the format without setting flip.

Even if `setFormat` succeeds, this function does not compare the code and size returned by the driver with the selected values, so the caller must check them. If `sensorFormat` was provided, the actual applied format is returned there on success. Flip may also change the Bayer order and code.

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

The values that the apply function uses from the configuration are `bitDepth` and `outputSize`. The flip direction is received as a separate `transform` argument. A transform is a conversion applied to the orientation of the image, such as rotation or flipping.

### Format selection differences between validation and application

With an explicit sensor configuration, both RkISP1 and Raspberry Pi pass a pointer to the format variable from `configure` to `applyConfiguration`. On success, `applyConfiguration` overwrites that variable with the format selected using the bit depth and exact output size.

Validation uses a selection function, either `getFormat` or `findBestFormat`. Because the selection rules differ, do not assume that the code chosen during validation is the same as the code that is applied.

### Mismatch between successful return and applied format

- The `break` in the size search ends only the inner loop. If several codes support the same size, the last code in the list remains.
- `V4L2Subdevice::setFormat` can return 0 even when the driver returns a changed size or code. The apply function does not compare the returned values against the request again.
- The output argument `sensorFormat` is written only on success.

Therefore, you must not conclude from a return value of 0 alone that the requested mode was applied as is. Next, read the code and size from `sensorFormat` after application and compare them with the request.

When comparing codes, the effect of flip must be taken into account. On some Sensors, applying a flip changes the Bayer order, and the code may change as well. A source comment in `CameraSensorRaw` states that returning the actually applied Format is meaningful when an orientation transform has changed the Bayer order. Therefore, a difference in code alone is not enough to decide whether it is an error.

## RkISP1 output path and sensor format selection

RkISP1’s Main Path and Self Path may support different output formats and sizes. Distinguish the output constraints of each path from the sensor format that feeds them. · [How the two output paths are assigned](#d16-dev-rkisp1-paths)

### Stream combination validation and path assignment

The `RkISP1CameraConfiguration::validate` function validates the entire RkISP1 stream configuration. It works in the following order.

1. With a Sensor configuration, an `isValid` check and a bit depth check are performed. If it fails `isValid` or the bit depth is not 8, 10, or 12, the result is `Invalid`.
2. The number of streams is matched to the number of paths.
3. If Raw and processed images are mixed, the configuration is adjusted to match the kind of the first stream. Raw is the Sensor's Bayer data before the ISP converts it into a processed image Format. The two kinds cannot be captured at the same time.
4. A path is assigned to each stream.

### Raw candidate selection and size checks in RkISP1Path

The object that handles one output path is `RkISP1Path`. The `validate` function of this object checks the list of Formats supported by the path one by one from the front. While doing so, it both looks for the requested Format and collects Raw candidates. A Raw candidate is a Format that can be chosen instead when the requested Raw Format cannot be used.

Only Raw formats that the sensor supports are candidates. If a sensor configuration exists, only the formats among them whose bit count equals the bit depth of the configuration are kept. If there is no sensor configuration, candidates are not filtered by bit count.

Checking stops when the requested format passes the conditions above and matches an entry in the list. Raw formats later in the list are therefore not considered as candidates.

If the requested Raw Format does not meet the conditions above, the search continues past it and checks the later Formats. A requested Format excluded this way is treated as unsupported.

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

Only the case with a sensor configuration is shown. A failed tryFormat call also yields `Invalid`.

> Raw candidate, size checks to format trial  
> RkISP1Path · Select RAW candidate  
> Sensor configuration present  
> Absent  
> Present  
> RkISP1Path · No RAW  
> candidate, return `Invalid`  
> No RAW candidate  
> RkISP1Path · Check against  
> sensor size  
> RAW candidate found  
> Mismatch  
> Pass  
> RkISP1Path · Size mismatch,  
> return `Invalid`  
> Size condition not met  
> video node · tryFormat  
> Size condition met  
> v1 · RkISP1Path · Select RAW candidate  
> v1 → v2 · Absent  
> v1 → v3 · Present  
> v2 · RkISP1Path · No RAW candidate, return `Invalid`  
> v3 · RkISP1Path · Check against sensor size  
> v3 → v4 · Mismatch  
> v3 → v5 · Pass  
> v4 · RkISP1Path · Size mismatch, return `Invalid`  
> v5 · video node · tryFormat

The sensor lookup uses `getFormat` on the sensor object. If the sensor implementation is `CameraSensorRaw`, the lookup considers more than exact size matches: among sizes at or above the request, it picks one with a close aspect ratio and a small area difference. If a sensor configuration exists, the path then compares the lookup result with `outputSize` again.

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

### Matching rules and applied format with or without SensorConfiguration

With a Sensor configuration, the bit depth and size of the chosen Format must exactly match the configuration. If they differ, the result is `Invalid`. Without a configuration, this comparison is not performed. So validation can pass even if the Sensor does not have the exact same size.

Without a configuration, `configure` passes the Format chosen by score to the Sensor's `setFormat`.

With a configuration, the code chosen by score does not determine the applied code. This is because `configure` overwrites it with the value that `applyConfiguration` chooses again. The two selection rules differ, so do not assume the codes are the same.

### Score ties and omission of frame rate

If scores are equal, the candidate evaluated later remains. The score in this function has no frame rate term. The frame rate is the number of frames produced per second.

Raw streams and output streams are kept in separate lists. When you change the behavior that mixes the two kinds, please read through `platformValidate` as well.

Next, look at `Format` and `Score` in the validation log to check which candidate was selected and why.

## Differences between tryFormat trials and setFormat application

`tryFormat()` tests a format and `setFormat()` applies it to the device. Even after a `Valid` result, `configure()` can fail. Check the format returned at application time.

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

Neither RkISP1 nor Raspberry Pi calls the sensor’s `tryFormat` or `applyConfiguration` during validation. Errors setting the flip controls or the subdevice format may first surface when the configuration is applied.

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

### Residual link and resizer settings by failure stage

Even if the sensor step fails, the function contains no visible code that reverts the links changed earlier. You therefore cannot assume the device is as it was before the call.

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

Buffer cleanup comes before applying the sensor settings, and bridge configuration is last. If a sensor configuration is present, applyConfiguration is called; otherwise, `setFormat` is called.

> Flow from buffer cleanup to bridge setup  
> pipeline · Clean up buffers/flags  
> Enter configure  
> Apply after cleanup  
> `CameraSensor` · Apply config or `setFormat`  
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
> v1 · pipeline · Clean up buffers/flags  
> v1 → v2 · Apply after cleanup  
> v2 · `CameraSensor` · Apply config or `setFormat`  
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
- `CameraSensorLegacy` logs a Debug message if there is no rotation control. For a Bayer sensor, it fails with -EINVAL if any of ANALOGUE_GAIN, EXPOSURE, HBLANK, PIXEL_RATE, or VBLANK is missing; a missing orientation alone does not necessarily cause failure. If there is no orientation control, it logs a warning and sets the error value to `-EINVAL`.

### Driver, properties, tuning file, and video condition checks

For a new sensor, record each of the following items as **Confirmed**, **Unconfirmed**, or **Not applicable**.

| Check item | What to check |
| --- | --- |
| Kernel driver | Whether it provides the mandatory controls and selection |
| `CameraSensorHelper` and sensor properties | Whether the gain conversion and properties are registered |
| tuning file | Whether there is a file for the platform to be used |
| Video conditions | Whether the required resolution and frame rate are possible |

`CameraSensorHelper` converts between sensor gain setting codes and actual gain factors, while a tuning file contains values that adjust image processing.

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

[SensorConfiguration application to the sensor](#d17-developer-sensor-apply-configuration)

[Control delays](#doc-28)

[Auto Exposure Value Decisions](#doc-30)

<a id="doc-18"></a>

For Developers

# Media Links and Format Propagation

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When camera configuration fails and you are about to retry, some of the device connections may already be enabled. Do not assume that, because a function returned an error, the Media Links and Formats applied before it were also reverted automatically.

A media link connects one device’s output to the next device’s input. In imx8-isi, `MediaPipeline::init()` traces and records the route from the sensor to the crossbar that routes the signals. It does not enable links during this search.

At acquisition, crossbar routing is applied only if this handler’s `useCount()` is zero. Another camera already held on that handler prevents reapplication. During configuration, `initLinks()` activates the Links. `CameraSensor` then sets the Sensor Format, and `MediaPipeline::configure()` passes it to the downstream devices.

If activation of the second link fails, the first link may remain enabled. If a size adjustment is detected during format propagation, the formats already applied may remain. Because recording the path and applying it to the devices are separate steps, decide which state to query again according to which call failed.

[Public API and Device Responsibilities · Pipeline Handler](#d1-fig-architecture) · [Continuation or -EINVAL return after format comparison](#d18-fig-dev-format-propagation-and-color-space)

[New boards, handlers, and IPA](#doc-4)

## <a id="d18-parts-and-connections"></a>Connection elements and processing order from sensor to ISI

A sensor is a component that receives light and outputs video data. In the example configuration of this chapter, the sensor, the formatter, and the `crossbar` are connected in that order.

A formatter is a device in the middle of the path that adapts the format of the pixel data, and it may be absent depending on the product configuration. The `crossbar` is a switching device that connects several sensor inputs to the processing paths of the ISI. The ISI is the part of the i.MX8 family that receives video input and processes its size and format.

A pad is a connection point where data enters or leaves a device: a sink pad receives data, and a source pad sends it out. A link connects a source pad of one device to a sink pad of the next device and is either enabled or disabled.

The formatter in the example has two source pads. A setting that connects a sink pad to a source pad inside a device is called a route. A route that is currently set to be used is an active route.

A Format is the size and data representation of the video that devices exchange. The Formats of two connected pads must match for video to flow. One output through which a camera delivers video is called a stream.

The pipeline handler (below, handler) runs this process. A handler is the component responsible for processing that differs for each kind of device. This chapter covers `imx8-isi`, `rkisp1`, and `simple`.

In `imx8-isi`, the operation proceeds in the following order.

1. At the stage where it finds the devices it will handle, it finds and records a path for each sensor.
2. The routes of `crossbar` are applied at the acquisition stage, where the right to use the camera is obtained.
3. The links are enabled at the configuration stage, where the camera is set up.
4. Next, the format is set starting at the sensor and passed on to the downstream devices. This is called format propagation.

### Image Data Path

> Image Data Path  
> Output image data  
> The sensor receives light and outputs image data.  
> 1  
> Sensor  
> Adjust format in the formatter  
> When present the formatter adjusts the pixel data  
> format along the path.  
> 2  
> Middle  
> Connect paths in the crossbar  
> The crossbar connects the sensor input to an ISI  
> processing path.  
> 3  
> Switch  
> Process size and format in ISI  
> ISI receives the image input and processes its size  
> and format.  
> 4  
> Process  
> The formatter may be absent depending on the product configuration. The  
> rows show the order of connected devices.  
> v1 · Sensor · Output image data · The sensor receives light and outputs image data.  
> v2 v1 → v2 · Middle · Adjust format in the formatter · When present the formatter adjusts the pixel data format along the path. · v1\>v2  
> v3 v2 → v3 · Switch · Connect paths in the crossbar · The crossbar connects the sensor input to an ISI processing path. · v2\>v3  
> v4 v3 → v4 · Process · Process size and format in ISI · ISI receives the image input and processes its size and format. · v3\>v4

## <a id="d18-dev-route-candidates-and-call-order"></a>Sensor path search and active routes

Path search is the task of finding the connections from the Sensor to the target device. The data path found this way is stored in a `MediaPipeline` object.

### Calls from path recording to format propagation

The match operation in imx8-isi calls `MediaPipeline::init` for each sensor to record the path to the crossbar. During acquisition, acquireDevice applies the routing when the use count is zero and does not reapply it when the device is already in use.

`PipelineHandlerISI::configure` then enables the links through initLinks, sets the sensor format through `CameraSensor`, and propagates it to the downstream devices.

```
match: find and record a path for each Sensor
acquireDevice: apply the crossbar routes
configure: enable the links
configure: set the Sensor Format
configure: propagate the Format
```

### imx8-isi discovery, acquisition, and configuration order

This is the call order in the configuration example, going through the first acquisition.

> imx8-isi discovery, acquisition, and configuration order  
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
> `CameraSensor` · Set sensor format  
> Link enabling succeeds  
> \[Success\]  
> MediaPipeline · Propagate format from first  
> link  
> Sensor setup succeeds  
> v1 · PipelineHandlerISI · Discover and record path in match  
> v1 → v2 · Camera acquisition request  
> v2 · PipelineHandlerISI · Apply crossbar route in acquireDevice  
> v2 → v3 · Acquisition succeeds  
> v3 · MediaPipeline · Enable links with initLinks  
> v3 → v4 · Success  
> v4 · `CameraSensor` · Set sensor format  
> v4 → v5 · Success  
> v5 · MediaPipeline · Propagate format from first link

### Breadth-first search using active routes

The search is breadth-first: it examines devices in order, starting with the nearest ones. It therefore finds the path with the fewest devices.

The starting sensor has no sink pad through which the search entered, so all its source pads are examined. From the next device onward, `routedSourcePads` checks the active routes of the sink pad through which the search entered.

The search does not look at the `ENABLED` flag, which indicates that a link is on, and it does not change the link state either. So links that are off also remain as candidates. Being a candidate does not mean that a link is on. This description applies to `MediaPipeline::init`, which `imx8-isi` uses.

Each end of a route is specified by a pad number and a stream number. This stream number is associated with a route inside the device and is distinct from a stream that represents a camera video output.

Call the links connected to the Formatter's two source pads A and B. If only the route on the A side is active, only link A is a candidate. In the following cases, both A and B are candidates.

- This is the case where the routes on both sides are inactive.
- This is the case where opening the device or querying the routes fails.
- This is the case where the device does not support the stream feature of routes.
- This is the case where the source pad number of a route is invalid. In this case, the results collected up to that point are discarded.

When routes are compared, only the sink pad number and the `ACTIVE` flag, which marks a route as active, are checked. The stream number attached to a route is not checked.

The order of the candidates narrowed by routes follows the order of the routing table. When two paths have the same number of devices, the one that first recorded which device came before each device remains.

### Formatter Link Candidate Selection

> Formatter Link Candidate Selection  
> Check devices from the sensor outward  
> Examine all sensor source pads and check routes from  
> the incoming sink pad on each subsequent device.  
> 1  
> Discover  
> A only · Only  
> link A is a  
> candidate  
> If only the  
> formatter route on  
> side A is active  
> only link A  
> becomes a  
> candidate.  
> Both · Links A  
> and B are  
> candidates  
> Both links become  
> candidates if both  
> sides are inactive  
> or if opening the  
> device or querying  
> routes fails.  
> Both · Support  
> and numbering  
> exceptions  
> Both links also  
> become candidates  
> if the stream  
> feature is  
> unsupported or the  
> source pad number  
> is invalid.  
> 2  
> Shortest path  
> Link enablement is not checked. If paths have the same  
> number of devices the path whose earlier device was  
> recorded first is retained.  
> 3  
> Select  
> After the common discovery step A only and both are alternative cases  
> rather than sequential steps.  
> v1 · Discover · Check devices from the sensor outward · Examine all sensor source pads and check routes from the incoming sink pad on each subsequent device.  
> v2 v1 → v2 · A only · Only link A is a candidate · If only the formatter route on side A is active only link A becomes a candidate. · v1\>v2  
> v3 v1 → v3 · Both · Links A and B are candidates · Both links become candidates if both sides are inactive or if opening the device or querying routes fails. · v1\>v3  
> v4 v1 → v4 · Both · Support and numbering exceptions · Both links also become candidates if the stream feature is unsupported or the source pad number is invalid. · v1\>v4  
> v5 · v2 → v5 · v3 → v5 · v4 → v5 · Select · Shortest path · Link enablement is not checked. If paths have the same number of devices the path whose earlier device was recorded first is retained. · v2\>v5 · v3\>v5 · v4\>v5

### Collection and application timing of crossbar routes

The search ends when it reaches the `crossbar`. Therefore, the routes of the `crossbar` itself are not used to select candidates.

After a successful search, `match` adds the active route entry for the `crossbar` to the handler's `routing_` list. This step only collects entries.

The call that applies this to the device is `crossbar_->setRouting`. `acquireDevice` makes this call when no camera is currently acquired in this handler. That is, when `useCount()`, which reports the number in use, is 0. A code comment states that routing for all available Sensors is enabled at once.

### Route error handling and implementation limits

- If there is a route but it points to the wrong side, only that side is searched. Even if the target is not reached, the discarded candidates are not examined again.
- If no path is found, `MediaPipeline::init` returns a `-ENOLINK` error. `match` skips that sensor. That camera is not registered, so acquisition and configuration do not follow either.
- If applying the routes fails, `acquireDevice` returns `false`. Because acquisition fails, execution cannot proceed to `configure`.
- If a camera is already acquired, the routes are not applied again and `true` is returned.
- If the same device enters the search queue twice through different sink pads, a combination that does not correspond to an actual route could be recorded.
- The `routedSourcePads` of `simple` behaves differently from the common implementation. When it encounters an invalid source pad, it only logs a warning and adds a null pointer to the list.

## Link activation and partial failure state

Link enabling is the task of turning on the links of the recorded path. The example configuration has a first link from the sensor to the formatter and a second link from the formatter to the `crossbar`.

### Sequential activation of disabled links

The configuration function of `imx8-isi`, `PipelineHandlerISI::configure`, calls `initLinks` to process the links in turn, starting from the sensor side.

The library stores whether a link is enabled as a flag. If the stored flag already says enabled, that link is skipped. For a disabled link, `setEnabled` is called.

`MediaDevice::setupLink` requests the actual change from the Kernel. The Kernel is the central part of the operating system. The stored flag is updated only if this request succeeds.

### Link state after a failed kernel request

If the Kernel request fails, a value of the form `-errno`, which is the error number with a negative sign, is returned. The flags of that link stay as they were. If the failure occurs on the second link, the state is as follows.

- The first link remains enabled.
- The later links are not attempted.
- Execution does not enter sensor format configuration.

This function does not disable other links that compete for the same device. Before retrying, check both the enabled links on the selected route and competing links that should be disabled.

### First link left enabled after second-link failure

A failure case in the illustrative configuration. No automatic recovery step is visible.

> First link left enabled after second-link failure  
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
> v1 · MediaPipeline · First link enabled successfully  
> v1 → v2 · Next link  
> v2 · MediaPipeline · Second link enabling fails  
> v2 → v3 · Stop immediately  
> v3 · PipelineHandlerISI · Return error, first link left enabled

### Rereading actual link state from the kernel

After a failure, compare the stored flags with the current kernel state. If only the stored flag says enabled, `initLinks()` can skip a disabled link. Do not repeat the same configuration blindly. Check for other users changing the route. When it is safe to re-enumerate the devices, rebuild the route from current state and verify the links again. Keep capture stopped if the discrepancy persists. Check in this order.

1. Identify the failed link in the error log.
2. Query the current state with a tool such as `media-ctl -p`, which reads the connections between devices anew from the kernel.
3. Starting with the link on the sensor side, each link is checked for `ENABLED` in path order. Other links that should have been disabled are checked as well.

### Link switching order in rkisp1 and simple

The `configure` of **`rkisp1`** calls `initLinks`, which this handler has separately as its own. The processing order is as follows.

1. `disableLinks` disables all links that can be changed.
2. The sensor path is turned on.
3. Only the paths that correspond to outputs included in the configuration are enabled.

A path is an output path of the ISP. There are a main path and a self path; the self path is included only if the device has it.

The previous link configuration is not restored even if a later step fails. A failure while disabling leaves only some links disabled. If there is an unknown stream, a `-EINVAL` error is returned after the links have been changed. This error indicates that a passed value or request is invalid.

**`simple`** calls `setupLinks` during initialization and in `configure`. For each device, this function first disables the enabled links that are not the incoming link on the path, and then enables the incoming link.

`IMMUTABLE` links are links whose enabled state cannot be changed, so they are not disabled. On devices that support routing, only the sink pads and source pads on the path are cleaned up. A link in the next segment may be temporarily disabled, so a failure in between could leave the path broken.

`simple` changes links during initialization too. Therefore, the statement "the search does not change link state" must not be applied to the whole initialization of `simple`.

## <a id="d18-dev-format-propagation-and-color-space"></a>Code, size, and color space handling during format propagation

Format propagation means setting the format output by the sensor on the downstream devices in order, starting from the first link. Success of a format setting function does not mean that the requested values were applied as they are. For example, even if the sensor can output the requested size, the formatter may adjust it to a different size.

### Link-by-link propagation and checking of the sensor format

`imx8-isi` first sets the Sensor Format with `sensor->setFormat`. It then runs `MediaPipeline::configure`.

While propagating the Format, this function checks that the driver has not adjusted the desired Format. A driver is software in the Kernel that operates the hardware.

The values compared during the check are the media bus code and the size. The media bus code is a value that indicates the data format exchanged between devices, and it does not mean source code. Where the text below refers to the "code" of a format, it means this value.

```
Set the Sensor Format
Repeat for each link in order:
  If not the first link, read the source pad Format
  Request that Format on the opposite sink pad
  Compare the returned media bus code and size right away
  If different, return -EINVAL (next link is not configured)
```

For the first link, the sensor configuration result is requested on the sink pad; for subsequent links, the source pad format is read with `getFormat` and requested on the opposite sink pad with `setFormat`.

A call that passes only a pad number is forwarded as a call for stream 0. This 0 is a stream number inside the device. It does not refer to a video output of the camera. In this case, the default for the configuration target is `ActiveFormat`, which applies to the actual state instead of only testing.

### Code or size mismatches and color space differences

A color space is information that defines how colors are interpreted and the range of their values. Differences in code and size and differences in color space are handled differently, as follows.

- If the code or size differs, `-EINVAL` is returned. At that point the adjusted format is already applied to that sink pad, and settings of earlier segments also remain.
- If only the color space differs, processing continues without an error. If there is a next link, the color space value is newly overwritten when the next source pad is read.
- The color space returned from the last link is not overwritten and remains in the `format` variable. `imx8-isi` uses this value again as the requested value when configuring the first ISI sink pad.

### <a id="d18-fig-dev-format-propagation-and-color-space"></a>Continuation or -EINVAL return after format comparison

The first link uses the sensor setup result as the request. If there is no next link, the returned color space remains in format and is used in imx8-isi's ISI sink pad setup request.

After `setFormat` succeeds, if the code or size differs, it leaves the adjusted format in place and returns `-EINVAL`. If the code and size match, it continues even if the color space differs.

> Continuation or `-EINVAL` return after format  
> comparison  
> MediaPipeline · Set format on sink pad  
> `setFormat` call succeeds  
> Match  
> Mismatch  
> MediaPipeline · Allow color  
> space difference and continue  
> Code and size both match  
> MediaPipeline · Leave  
> adjusted format, return  
> `-EINVAL`  
> Code or size differs  
> v1 · MediaPipeline · Set format on sink pad  
> v1 → v2 · Match  
> v1 → v3 · Mismatch  
> v2 · MediaPipeline · Allow color space difference and continue  
> v3 · MediaPipeline · Leave adjusted format, return `-EINVAL`

### Color space in kernel requests and the CSC flag

`setFormat` applies the `colorSpace` value to the kernel request only when the value is present. The flag for color space conversion (CSC) is set only for source pads. Therefore, sink pad requests do not carry this flag.

If the value read is `V4L2_COLORSPACE_DEFAULT`, `colorSpace` is left empty.

RGB is a way of representing color with red, green, and blue. If a code unknown to libcamera has a non-default color space attached, libcamera logs a warning. It then converts it by assuming RGB encoding.

### Follow-up setup of all ISI sink pads

After the common propagation ends, `imx8-isi` sets the Format on all ISI sink pads that belong to the camera. According to a code comment, the `crossbar` output links cannot be changed. As a result, even the ISI processing paths (pipes) of unused outputs are included in the connections. All of them are set in order to avoid a link validation failure when video streaming starts.

Here, the same `format` variable is used for every pipe in turn. The adjusted results are not compared, so a value changed at one pipe becomes the requested value for the next pipe. No value comparison is visible either in the subsequent ISI source pad configuration or in the configuration on the image capture side.

### Format checks and the video node exception in simple

`simple` propagates formats with its own function, `setupFormats`, and compares only the code and size. The configuration target follows the `whence` value received as an argument. `configure` calls this function with `ActiveFormat` after `setupLinks`.

The device that receives video at the end of the path is called a video node. If the sink side is a video node classified as `MEDIA_ENT_F_IO_V4L`, the format setting and comparison used for components inside a device are skipped.

## <a id="d18-dev-state-after-configure-failure"></a>Settings left after configuration failure

If a failure occurs in the format stage, you need to check not only the segment where the error occurred but also the settings already changed before it. In the example, if the size was adjusted on the second link and this caused a failure, the following state may remain.

- Enabled link
- Sensor configuration
- Format of the preceding segment
- `Adjusted` sink format

This path does not undo earlier writes. Record the values read from the device separately from the values retained by each caller.

### Object state and supplied settings after Camera::configure fails

If the handler fails in `Camera::configure`, the active stream list (`activeStreams_`), each stream's configuration (`configuration_`), and the camera state are not updated. However, the stream pointers in the supplied configuration are cleared at the start of the call, after which the configuration is validated, so you cannot assume they retain their original values after failure.

### Propagation of a format mismatch error to Camera

An old stream list can coexist with newly enabled links. · [Checks on active streams and old Requests](#d24-configure-failures)

> Propagation of a format mismatch error to Camera  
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
> v1 · MediaPipeline · Return format mismatch error  
> v1 → v2 · Propagate error  
> v2 · PipelineHandlerISI · Return with previous stream list kept  
> v2 → v3 · Propagate error  
> v3 · Camera · Return without updating camera state

### Timing of enabledStreams\_ updates in imx8-isi

`enabledStreams_` is a list of video outputs that `imx8-isi` manages. This list is cleared after all ISI sink setup is finished. The per-stream setup is then repeated.

Therefore, if a failure occurs in the steps from link activation through ISI sink setup, the previous list remains as it was. If a failure occurs during the repeated per-stream setup, the list is either empty or holds only the streams that succeeded.

### Residual formats and crop state in simple

`simple` calls link setup and format setup in turn, and returns immediately when it receives a negative result. At the point where `setupFormats` fails, the links are already set up.

In this case, the camera property reporting the largest rectangular area to which the image can be cropped (`ScalerCropMaximum`) is not updated. The internal value (`scalerCrop_`) is not updated either.

`setupFormats` configures the Sensor first. Therefore, if a failure occurs during `ActiveFormat` propagation, the Sensor setting and the Formats of earlier segments may remain. If the failure is in the code and size comparison, the adjusted sink Format also remains. No recovery handling is visible in this code.

### Raw and dewarper flags retained in rkisp1

`rkisp1` also uses the same common propagation. This handler updates the `isRaw_` value after setting up the links. This value indicates whether the requested output is Raw, meaning unprocessed sensor data.

`usesDewarper_`, which is updated together, indicates whether to use the device that corrects image distortion. The sensor is configured after that. Therefore, even if `pipe_.configure`, the common propagation, fails, the two values are not reverted.

### Verifying capture start and kernel formats after failure

If you change code that depends on the state after a failure, you must directly test the following two things.

- Test how it behaves when `start`, which starts capture, is called after configuration has failed.
- Test whether the Kernel keeps the Format after a failure.

## Existing test coverage and gaps in path handling

The table below shows what the related test code checks. The vimc in the table is a virtual driver used for testing without a real camera.

| Test | What the code is meant to check |
| --- | --- |
| `color-space` | Conversion between `ColorSpace` and strings |
| `media_device_link_test` | Enabling and disabling vimc links, disabling all, refusal to disable an `IMMUTABLE` link |
| `test_formats` | Pad errors of the vimc Scaler and adjustment of unrealistic sizes |

Inactive routes and color space differences are not covered by these tests. These tests also do not call `init`, `initLinks`, or `configure` of `MediaPipeline`.

Therefore, when you change the following behaviors, do not judge from the results of these tests alone. Test them separately.

- How the candidates change with routes
- State after a link enabling failure
- How a format that differs only in color space is handled

When you test a Format that differs only in color space, distinguish between the expected results. The current code proceeds without an error, so do not expect `-EINVAL`. A test that expects `-EINVAL` applies only after the code is changed to treat a color space difference as a failure too.

## Impact and regression tests for color space check changes

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | `imx8-isi` separates `initLinks`, which enables links, from `MediaPipeline::configure`, which propagates formats, so you can trace the failed stage separately. |
| Code to open first | Open `PipelineHandlerISI::configure` first and follow the call order of `initLinks`, `sensor->setFormat`, and `MediaPipeline::configure`. |
| Example change | If you receive a requirement to treat a color space difference as a failure as well, review both the condition in `MediaPipeline::configure`, which compares only the code and size, and the flow in which the color space of the last link is reused in the ISI sink pad request. |
| Scope of impact | Changing the comparison condition in the common propagation may also affect `rkisp1`, and because `simple` performs its comparison separately in `setupFormats`, you need to check separately whether it requires the same policy. |
| Regression tests | The proposed check uses an input for the second and last link with the same code and size but a different color space, and verifies that `-EINVAL` is returned, that there is no recovery handling for the enabled links and adjusted formats, and that the previous list in `enabledStreams_` is retained. Also verify that the operation continues to succeed when the color spaces match. |

[Code, size, and color space handling during format propagation](#d18-dev-format-propagation-and-color-space)

<a id="doc-19"></a>

For Developers

# Buffer allocation and registration

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A UVC frame uses the same memory across several steps. Allocation exports shareable memory (DMA-BUF) to the application and frees the device slots used for allocation. At capture time, import prepares slots for external memory again. Queueing then supplies the actual buffer.

Allocate after configuring the camera and while capture is stopped. The caller must enforce this order because `allocate()` does not check that state itself. `FrameBufferAllocator::allocate()` prepares a `FrameBuffer` to hold one video frame. With UVC, memory created by the device is exported as DMA-BUF so that it can be shared.

When capture starts, PipelineHandlerUVC prepares to import buffers using `importBuffers()`. Then `queueRequestDevice()` calls `queueBuffer()` to add the buffer to the device queue.

The video device object's cache records the DMA-BUF associated with and in use for each Index, the device's buffer number. If an incompatible plane layout later makes `queueBuffer()` fail, the earlier zero return from `Camera::queueRequest()` cannot report that error. Check buffer cancellation and look for `RequestCancelled` at `requestCompleted`. Earlier requests can delay notification.

A completed buffer is dequeued with `dequeueBuffer()`, and the Request is completed through `imageBufferReady()`. When stopping, `releaseBuffers()` is called after `streamOff()`.

[UVC single-frame request and completion · Pipeline Handler](#d1-fig-frame) · [State transitions through stop results and UVC release](#d19-fig-dev-streamoff-state)

[External Buffers and Fences](#doc-7)

## Buffer movement for one UVC frame

UVC is a standard that defines how video devices, such as webcams, communicate with a computer over USB. libcamera is an open-source library for handling cameras on Linux and other systems. A program receives one image, that is, one frame, through libcamera.

`FrameBuffer` holds the memory layout and capture result for one frame, and `FrameBufferAllocator` can optionally create buffers. A stream is one image output, and a request is a unit of work containing the buffer and controls to use for that output.

A pipeline handler is an object that takes care of the processing that differs by device type, and `PipelineHandlerUVC` takes care of UVC cameras. This object exchanges Buffers through a video device object. The video device object handles one V4L2 video device. V4L2 is the Kernel interface in Linux through which programs control video devices.

Buffer handling involves two kinds of preparation. Exporting means taking a Buffer created by the device out as a dmabuf that can also be used elsewhere. A dmabuf is a Linux buffer object that lets a device and a Process use the same memory together. Importing means preparing the device to receive and use an existing dmabuf.

The video device object remembers two values. `memoryType_` is the buffer memory type: `MMAP` uses driver-allocated buffers, while `DMABUF` receives dmabufs. The buffer cache `cache_` records which dmabuf is attached to each device buffer index and whether it is in use.

### From buffer export to release after stop

In the UVC example that uses an allocator, one frame is processed in the following order.

1. The allocator's `allocate` function exports the Buffers. The call goes through `exportFrameBuffers` and reaches `exportBuffers`. After exporting, it empties the device's Buffer management.
2. The `start` function of the UVC handler imports Buffers with `importBuffers`. On success, the memory type becomes `DMABUF` and an empty cache is created.
3. If there are start controls, it applies them. It then turns on video transfer (streaming) with `streamOn`.
4. The `queueRequestDevice` function of the handler finds the Buffer in the request and applies the control values. It then registers the Buffer in the device's waiting line (queue) with `queueBuffer`.
5. When the device finishes processing, `dequeueBuffer` dequeues the completed buffer. `bufferReady`, the notification that the buffer is ready, is emitted. `imageBufferReady` receives this notification and completes the request.
6. When stopping, `stopDevice` turns off streaming with `streamOff`. It then releases the device's buffer management with `releaseBuffers`.

### Serial allocator, handler, video calls

This shows only the normal path of one frame, laid out serially.

> Serial allocator, handler, video calls  
> UML / Activity  
> Allocator · Export buffers  
> Configuration complete  
> \[Buffers obtained\]  
> UVC handler · Import buffers  
> Camera start  
> \[Success\]  
> Video device · Stream on  
> Import succeeded  
> \[Success\]  
> Video device · Queue buffer  
> Request arrives  
> \[Device completion\]  
> UVC handler · Complete buffer and request  
> Completed buffer received  
> \[Later stop\]  
> UVC handler · Stop and release  
> Camera stop called  
> v1 · Allocator · Export buffers  
> v1 → v2 · Buffers obtained  
> v2 · UVC handler · Import buffers  
> v2 → v3 · Success  
> v3 · Video device · Stream on  
> v3 → v4 · Success  
> v4 · Video device · Queue buffer  
> v4 → v5 · Device completion  
> v5 · UVC handler · Complete buffer and request  
> v5 → v6 · Later stop  
> v6 · UVC handler · Stop and release

### Request cancellation after queueing failure

A negative return from `Camera::queueRequest()` means submission was rejected. Do not wait for a completion notification for that attempt. Zero means the request was accepted. The call can return before device processing finishes. A subsequent failure in step 4 is visible through cancellation and completion notification, not through that earlier return value.

If step 4 has no Buffer matching the request, `-ENOENT` is returned. `ENOENT` is the error code meaning that a required entry does not exist.

When `queueRequestDevice` returns an error, the common handling function `PipelineHandler::doQueueRequest` calls `cancelRequest`. The results are as follows.

- Buffers that have not yet finished move to the cancelled state, and a completion notification `bufferCompleted` is emitted for each Buffer.
- The request state changes from pending, `RequestPending`, to cancelled, `RequestCancelled`.
- The request completion notification `requestCompleted` is delivered in the order in which the requests were submitted. If an earlier request is still pending, `completeRequest` delays delivery.

This cancellation path is separate from the path in step 6, where `streamOff` directly cancels the Buffers in the device queue.

## Separation of stream configuration and buffer allocation

The stream configuration struct holds desired values such as Format, size, and Buffer count. Each Buffer holds its own memory ranges. The allocator keeps a Buffer list for each stream.

`allocate` creates a new list, and `free` deletes the list. If a list for the same stream already exists, `allocate` returns `-EBUSY` and keeps the existing list. Therefore, to use the same allocator after reconfiguring with a different format or size, you must first `free` the previous list.

The export function `exportBuffers` requests `MMAP` buffers from the driver and creates `FrameBuffer` objects. It then requests zero buffers to clear the device's buffer management, leaving the exported buffers intact. Whether the operation succeeds or fails, it creates no cache and does not change `memoryType_`.

### Device buffer bookkeeping cleared after export

The exported buffers remain, but the device's readiness to use its queue does not.

> Device buffer bookkeeping cleared after export  
> UML / Activity  
> Video device · Request MMAP buffers  
> No existing cache  
> \[Buffers obtained\]  
> Video device · Create `FrameBuffer`  
> Requested count obtained  
> \[Creation succeeded\]  
> Video device · Clear device buffer  
> management  
> All buffers created successfully  
> v1 · Video device · Request MMAP buffers  
> v1 → v2 · Buffers obtained  
> v2 · Video device · Create `FrameBuffer`  
> v2 → v3 · Creation succeeded  
> v3 · Video device · Clear device buffer management

### Allocation and release checks and creation failures

- If export returns a negative value, the allocator erases the newly created list entry.
- For a stream that the allocator does not know, `free` returns `-EINVAL`, which means an invalid request.
- `free` does not check whether a buffer is in use.

The documentation requires allocation after the camera is configured and while it is stopped. However, the body of `allocate` has no code that directly checks the state. The comment on `free` lists `-EACCES`, which means a disallowed state, but there is no such check.

`createBuffers`, which creates buffers inside the device object, returns `-EINVAL` if a cache already exists. This differs from the `-EBUSY` stated in the comment, so you should go by the implementation. For failures after that point, the return value depends on when they occur.

- If the `REQBUFS` call that requests a number of buffers from the driver fails, that error is returned.
- If the number obtained is insufficient, it returns `-ENOMEM`. `ENOMEM` is an error code meaning that memory or Buffers could not be obtained.
- If creating the Buffers fails after they were successfully obtained, it requests 0, empties the entire output list, and then returns `-EINVAL`.

The return value of the zero-count request sent after a successful export is not checked.

## <a id="d19-dev-offset-contiguity"></a>Plane offsets and contiguity detection

A plane is one memory region that holds part of the data of one image. Each plane is described by three values.

- `fd` is a file descriptor, a number that refers to a dmabuf.
- `offset` is the position of the plane in bytes from the start of that memory.
- `length` is the length of the plane in bytes.

The `FrameBuffer` constructor checks each plane in turn. Both conditions below must hold for a contiguous layout.

1. Each `offset` must start at 0 and equal the cumulative sum of the preceding `length` values.
2. Every `fd` must be equal to the `fd` of the first plane or point to the same inode.

An inode is a number that identifies a file object. Even a `fd` with a different number can point to the same dmabuf, so the comparison uses the inode.

The result is stored in `isContiguous_`. Even a single plane is noncontiguous if its first offset is nonzero. The flag describes memory layout. Check device queue registration separately.

The default value of `offset` is `kInvalidOffset`, which means it has not been initialized. For each plane it examines, the constructor uses `ASSERT` to check that the value is not this one. `ASSERT` is an assertion that confirms a condition is `true`. `length` has no default initial value, so you must fill it in.

### Plane contiguity: offset and memory checks

This loop does not check any planes after the first mismatch.

> Plane contiguity: offset and memory checks  
> `FrameBuffer` · A / Assert offset is not invalid  
> Plane loop  
> `Valid` offset  
> B / Compare offset with running sum (starts at 0)  
> `Valid` offset  
> Matches running sum  
> Go to C  
> Differs from running sum  
> Go to E  
> C / Compare fd with first fd  
> Matches running sum  
> Different fd  
> Go to D  
> Same fd  
> Go to F  
> D / Compare inode with first fd  
> Different fd  
> Different inode  
> Go to E  
> Same inode  
> Go to F  
> E / Mark non-contiguous and stop loop  
> Differs from running sum / Different inode  
> F / Add length, move to next plane  
> Same fd / Same inode  
> v1 · `FrameBuffer` · Assert offset is not invalid  
> v1 → v2 · `Valid` offset  
> v2 · `FrameBuffer` · Compare offset with running sum (starts at 0)  
> v2 → v3 · Matches running sum  
> v2 → v5 · Differs from running sum  
> v3 · `FrameBuffer` · Compare fd with first fd  
> v3 → v4 · Different fd  
> v3 → v6 · Same fd  
> v4 · `FrameBuffer` · Compare inode with first fd  
> v4 → v5 · Different inode  
> v4 → v6 · Same inode  
> v5 · `FrameBuffer` · Mark non-contiguous and stop loop  
> v6 · `FrameBuffer` · Add length, move to next plane

### Early exit and validation gaps in plane checks

- The check stops at the first non-contiguous plane. An invalid `offset` in a later plane is not checked here.
- The documentation states that planes must not overlap, but the constructor has no code that checks for overlap or out-of-range values.
- The function that reads the inode returns 0 if `fd` is invalid.
- If the `fstat` call that reads the inode fails, a log is written at Fatal, the most severe level.

## Two device open methods and initial state

The video device object must open the device before it handles buffers. Right after the object is created, the buffer type `bufferType_` is in the `CAPTURE_MPLANE` family, that is, video capture using multiple planes. At this point, `memoryType_` is `MMAP`, and the operating state `state_` is `Stopped`, which means stopped.

When the device is opened, `bufferType_` is set again to match the device capabilities or the argument passed in the call. The open function `open` has two forms. One opens the device without an argument, and the other takes an already open file descriptor.

| Item | `open` with no arguments | `open` that takes a descriptor |
| --- | --- | --- |
| File descriptor | Open the device node in non-blocking mode. | Duplicates what it receives. |
| Kernel API version | Rejects versions below 5.0.0. | This check is absent. |
| Streaming support | If it is absent, reject. | If it is absent, reject. |
| Buffer type | Depending on the device capabilities, it sets video or metadata input or output. | Only the specified video capture or video output is accepted. |

A device node is an access point that the operating system provides so that a device can be opened. Non-blocking is a mode that does not wait when there is nothing to process right away. Metadata is information that accompanies the video.

Both methods create a notifier object that reports buffer completion and leave it disabled. Then `initFormats` initializes the device's Format list. The notification is turned on when the first Buffer is queued.

### From file descriptor setup to format initialization

The differences between the two ways of opening are summarized in the table in the body text.

> From file descriptor setup to format initialization  
> UML / Activity  
> video device · Prepare file descriptor  
> open call  
> \[Success\]  
> video device · Check device capabilities  
> Descriptor ready  
> \[Pass\]  
> video device · Create disabled notifier  
> Capability and type checks pass  
> \[Next\]  
> video device · Initialize format list  
> After notifier creation  
> v1 · video device · Prepare file descriptor  
> v1 → v2 · Success  
> v2 · video device · Check device capabilities  
> v2 → v3 · Pass  
> v3 · video device · Create disabled notifier  
> v3 → v4 · Next  
> v4 · video device · Initialize format list

### File descriptor cleanup after open failure

A failure partway through opening returns an error. Neither of the two `open` functions contains code that closes the opened File descriptor. The destructor, which runs when the object is destroyed, calls `close`. To check which resources remain immediately after a failure, you also need to look at the implementation of `close`.

## RkISP1 buffer counts and path startup

RkISP1 is the name of the ISP built into some Rockchip chips, and of its driver. An ISP is a processing unit that turns raw Sensor data into usable images. The RkISP1 pipeline handler starts several components in a different way from UVC.

RkISP1 has two candidate output paths: main path starts when `isEnabled` is `true`, and self path starts when both `hasSelfPath_` and `isEnabled` are `true`.

### Minimum buffer count and ISP internal buffers

`bufferCount` is the number of buffers for one stream, and kRkISP1MinBufferCount is 4 during configuration validation. A setting below 4 is not accepted as valid and is raised to 4 when adjusted. For non-RAW images, four parameter buffers for passing configuration values and four buffers for receiving statistics are allocated.

A dewarper is a device that performs tasks such as lens distortion correction after the ISP output. When this device is used, 4 internal Buffers of the ISP are exported from main path. However, the count passed when starting main path is the `bufferCount` of the main stream.

### Buffer import and streaming in RkISP1Path::start

Each path starts with `RkISP1Path::start`. This function imports buffers and turns on streaming. If both succeed, it sets `running_`, which records whether the path has started, to `true`.

```
reject if running_ is true
import Buffers with importBuffers
turn streaming on with streamOn
if turning it on fails, call releaseBuffers
on success, set running_ to true
```

### Duplicate start rejection and startup failure cleanup

- If `running_` is already `true`, `-EBUSY` is returned to prevent a duplicate start.
- If `importBuffers` fails, it returns without a separate release.
- If `streamOn` fails, `releaseBuffers` is called.

If self path fails to start, the rollback action registered earlier stops main path.

### Main path stop after self path startup failure

This is the case where the second start fails while both paths are active.

> Main path stop after self path startup failure  
> UML / Activity  
> RkISP1 handler · Start main path  
> main path active  
> \[Success\]  
> RkISP1 handler · Attempt self path start  
> self path exists and is active  
> \[Failure\]  
> RkISP1 handler · Roll back main path  
> self start fails  
> v1 · RkISP1 handler · Start main path  
> v1 → v2 · Success  
> v2 · RkISP1 handler · Attempt self path start  
> v2 → v3 · Failure  
> v3 · RkISP1 handler · Roll back main path

The handling of import and start failures is similar to UVC. However, RkISP1 additionally has a `running_` check and cleans up several components in reverse order.

## <a id="d19-dev-import-failure"></a>Import failures and memoryType\_

`importBuffers` requests a number of buffers from the driver so the device can receive dmabufs, and creates an empty cache. It does not allocate memory.

```
if a cache exists, return an error
change memoryType_ to DMABUF
request a buffer count from the driver
if it fails or falls short, return an error
create an empty cache of the requested size
```

It first checks whether a cache exists, and then changes `memoryType_`. This order is why the state after a failure differs.

| Condition | Return value | `memoryType_` | `cache_` |
| --- | --- | --- | --- |
| Cache already exists | `-EINVAL` | No change | Existing cache |
| `REQBUFS` call failure | The corresponding error | `DMABUF` | None |
| Too few obtained | `-ENOMEM` | `DMABUF` | None |

### Memory type and cache state by failure cause

Even for the same import failure, the remaining `memoryType_` and cache differ.

> Memory type and cache state by failure cause  
> video device · Check for cache  
> importBuffers call  
> Conflict  
> Request failure  
> video device · Keep existing  
> method and cache  
> Cache exists  
> video device · Only DMABUF  
> method remains  
> No cache and buffer request fails  
> v1 · video device · Check for cache  
> v1 → v2 · Conflict  
> v1 → v3 · Request failure  
> v2 · video device · Keep existing method and cache  
> v3 · video device · Only DMABUF method remains

If import fails, UVC's `start` returns immediately without `releaseBuffers`. If applying control values or `streamOn` fails after a successful import, it calls `releaseBuffers` and returns the original error.

`releaseBuffers` deletes the cache and requests 0 buffers from the driver. It does not reset `memoryType_` to `MMAP`. UVC discards the error from this release request.

### Boundary conditions for allocated count and existing cache

- If fewer are obtained than requested, it makes another request, this time for 0, and then returns `-ENOMEM`.
- It succeeds if more are obtained than requested. In this case, the size of the cache is the number requested by the caller, not the number obtained.
- When a cache already exists, the remaining mode may be `MMAP` or it may be `DMABUF`.
- The documentation comment says `-EBUSY`, but the implementation returns `-EINVAL`.

## <a id="d19-dev-queue-index"></a>Queue check order and index return

`queueBuffer` is a function that registers one buffer in the device queue. To register it, one free index must be obtained from the cache. The function performs its checks in the following order.

1. If the device is stopping, it returns `-ESHUTDOWN`. This error means that an operation was requested on a target that is stopping.
2. If there is no cache, a Fatal log is written, and the return value in the code is `-ENOENT`.
3. If there is no free index, `-ENOENT` is returned.
4. If the Buffer has fewer planes than the device Format requires, `-EINVAL` is returned.
5. If the number of planes differs from that of the device Format and it is non-contiguous, it returns `-EINVAL`.

If the check passes, it calls `QBUF`, which hands the Buffer to the Kernel. On success, it records the Buffer in the queue record `queuedBuffers_`. If the queue was empty, it also turns on completion notification.

### Scope guard index return on failure

A scope exit guard is an object that automatically runs a set action when execution leaves the function. If a failure occurs after an index is obtained, this guard calls `put` to give the index back. So the caller does not return the index directly. On success, the guard is released.

The failures that the guard handles are as follows.

- Plane check failed
- When there are gaps between the data while merging the planes to be sent to the output device into one
- `QBUF` failure

### Cache index return and device queueing

On failure after index acquisition, the guard clears the in-use flag. It does not restore earlier plane associations or usage order.

> Cache index return and device queueing  
> Cache index · Occupied  
> Free index lookup succeeds  
> Failure  
> Success  
> Cache index · Return to free  
> Plane check or `QBUF` fails  
> Cache index · Queued to device  
> `QBUF` succeeds  
> v1 · Cache index · Occupied  
> v1 → v2 · Failure  
> v1 → v3 · Success  
> v2 · Cache index · Return to free  
> v3 · Cache index · Queued to device

### Limits of cache recovery and plane validation

- If acquiring the index itself fails, the guard has not been created yet, so there is also no index to return.
- `put` reverts only the in-use mark. It does not restore the updated plane attachments or the usage order.
- When comparing buffers, the cache checks only `fd` and `length`, and does not check `offset`.
- If the number of planes equals that of the device Format, contiguity is not checked. It passes the check above even if it is non-contiguous or `offset` is not 0.

Registration with the `DMABUF` method passes only `fd` and does not pass `offset`. Therefore, **Passing the check does not mean that the `offset` layout can be considered applied to the device.**

## Completion handling and metadata validity

`dequeueBuffer` takes out a buffer that has finished processing, using a kernel call named `DQBUF`. If the index taken out is in the queue record, it returns the index to the cache and deletes the queue record.

Next, it writes the buffer metadata: completion status `status`, sequence number `sequence`, time `timestamp`, and bytes used per plane `bytesused`. The status is `FrameError` if V4L2 has set the error flag, or `FrameSuccess` otherwise.

The values that can be read differ depending on the state.

| `status` | Readable range |
| --- | --- |
| `FrameSuccess` | All fields |
| `FrameError` | `status`, `sequence`, `timestamp` |
| `FrameCancelled` | `status` |
| `FrameStartup` | All fields, and use for video is not recommended |

### From completed buffer cleanup to request completion

For UVC, use the individual buffer’s `status` to judge image usability. A completed Request can still contain a buffer with an error. · [Buffer completion and Request signal order](#d21-order)

> From completed buffer cleanup to request completion  
> UML / Activity  
> video device · Dequeue completed buffer  
> Completion notification  
> \[`Valid`\]  
> video device · Clear index and queue record  
> Index is queued  
> \[Next\]  
> video device · Record status and timestamp  
> Cleanup done  
> \[Completion signal\]  
> UVC handler · Complete request  
> `bufferReady` received  
> v1 · video device · Dequeue completed buffer  
> v1 → v2 · `Valid`  
> v2 · video device · Clear index and queue record  
> v2 → v3 · Next  
> v3 · video device · Record status and timestamp  
> v3 → v4 · Completion signal  
> v4 · UVC handler · Complete request

### Dequeue failures and unchecked buffer status in UVC

If `DQBUF` fails or returns an index absent from the queue record, `dequeueBuffer` returns `nullptr` without emitting `bufferReady`. In both cases, it returns before `put` and deletion of the queue record, so `dequeueBuffer` leaves cache occupancy, `queuedBuffers_`, and `memoryType_` unchanged.

UVC's `imageBufferReady` puts timestamp into the request's `SensorTimestamp` and completes the request without checking status.

When `V4L2VideoDevice::streamOff` succeeds, it cancels each buffer remaining in the queue and emits the `bufferReady` signal. When UVC's `imageBufferReady` receives this signal, it reads an invalid `timestamp`. The app must therefore check the buffer's `status` separately from request completion.

## Buffer and queue state by streamOff result

`streamOff` is a function that turns streaming off and cleans up the buffers left in the device queue. If the device is not streaming and the queue is also empty, it returns 0 immediately. Otherwise, it stops the watchdog timer and then asks the kernel to stop. The watchdog timer is a timer that checks whether buffer completion arrives within a set time.

If the stop succeeds, processing follows this order.

1. Changes the state to `Stopping`.
2. It returns the cache occupancy of the remaining buffers, then cancels the buffers so that `bufferReady` is emitted.
3. It clears the queue records and turns off completion notification.
4. Changes the state to `Stopped`.

The order in which canceled buffers are processed is not defined.

If the stop fails, an error is returned. The state, queue records, cache occupancy, and completion notifications remain as they were before the call. No cancel signal is emitted either.

### <a id="d19-fig-dev-streamoff-state"></a>State transitions through stop results and UVC release

On the failure branch, it cannot be assumed that a normal stopped state has been reached.

If buffers remain recorded in the queue and a cache exists when `STREAMOFF` fails, calling releaseBuffers while the stop failure state persists removes the cache but does not clear those queue records. In this case, the queue cannot be considered to have reached a normal stopped state. The remaining queue records shown in the diagram below correspond to this condition.

> State transitions through stop results and UVC release  
> video device · Streaming with buffers queued  
> Queueing and start succeed  
> Success  
> Failure  
> video device · Normal stop  
> `STREAMOFF` succeeds  
> video device · Stop-failure  
> state persists  
> `STREAMOFF` fails  
> UVC release  
> video device · Queue records remain without  
> cache  
> releaseBuffers called  
> v1 · video device · Streaming with buffers queued  
> v1 → v2 · Success  
> v1 → v3 · Failure  
> v2 · video device · Normal stop  
> v3 · video device · Stop-failure state persists  
> v3 → v4 · UVC release  
> v4 · video device · Queue records remain without cache

### Post-stop handling in UVC and RkISP1

`stopDevice` of UVC calls `releaseBuffers` without checking the result of `streamOff`. If the stop failed and Buffers remained in the queue, the cache is gone, and only the queue records and the previous state may remain.

`RkISP1Path::stop` releases the buffers and sets `running_` to `false` even after logging a failure warning. If `running_` is already `false`, it does nothing.

### Unsafe cache access for indices left after release

If a remaining index completes when there is no cache, `dequeueBuffer` will call `cache_->put` without checking whether the cache exists. The same risk exists when a later `streamOff` succeeds and cleans up the remaining queue.

## cam processing order and test coverage

`cam` is a program that captures video with libcamera. The output handler is an object that receives and processes completed requests in `cam`.

`cam` starts capture in the following order.

1. It calls `allocate` for each stream.
2. It creates as many requests as the smallest of the per-stream allocation counts.
3. If there is an output handler, it starts it.
4. It starts the camera.
5. It queues the requests.

### From buffer allocation to request queueing

Shows the normal path where an output handler exists.

> From buffer allocation to request queueing  
> UML / Activity  
> cam · Allocate buffers  
> Configuration complete  
> \[Success\]  
> cam · Create requests  
> All stream allocations succeeded  
> \[Then\]  
> cam · Start output processor  
> Output processor exists  
> \[Success\]  
> cam · Start camera  
> Output preparation succeeded  
> \[Success\]  
> cam · Queue requests  
> Camera start succeeded  
> v1 · cam · Allocate buffers  
> v1 → v2 · Success  
> v2 · cam · Create requests  
> v2 → v3 · Then  
> v3 · cam · Start output processor  
> v3 → v4 · Success  
> v4 · cam · Start camera  
> v4 → v5 · Success  
> v5 · cam · Queue requests

On a normal stop, the camera is stopped, the output handler is released, and then the requests and the allocator are deleted in turn.

### Error conversion and missing buffer status checks in cam

- Whatever error `allocate` produces, `cam` changes it to `-ENOMEM` and returns that. Therefore, the original cause cannot be determined from this value alone.
- If the call that queues a request fails, it stops the camera and the output handler.
- In completion handling, the part that reads and prints `timestamp` and `bytesused` does not check the Buffer's `status`.

### Coverage and exclusions of buffer-related tests

| Test | Scope to check |
| --- | --- |
| `request_buffers` | Returned count when allocating 8 buffers |
| `buffer_sharing` | Four exports and imports, 30-frame cycling, stop |
| `capture`, `buffer_import` | Number of successful buffers and completed requests with the default configuration |
| `buffer_cache` | Cache selection and return |
| `mapped-buffer` | How a Buffer is mapped to memory addresses in the program, and how that object is moved |

These tests do not check import failure, re-registration after a `QBUF` failure, stop failure, a non-zero `offset`, or metadata handling for each status.

## Buffer failure boundary tests on target devices

When you change failure handling, check the main branches with the tests below. In particular, check the following separately on the target device: the Kernel state after a failed stop, the driver's limit on the number of Buffers and its interpretation of `offset`, and resource cleanup after a failure partway through opening the device.

1. Create each of these cases: a conflict with an existing cache, a failed count request, and an insufficient number of allocated buffers. Record the return value and `memoryType_`.
2. While an earlier request is still pending, make the queueing step that follows index acquisition fail. Check the order of `bufferCompleted`, the request state, and `requestCompleted`. After receiving the request completion notification, queue the same Buffer again.
3. Register a Buffer with a non-zero `offset` on the target device and check the image contents.
4. Make the stop request fail, then trace the cache, the queue records, and late-arriving completions.

## Review scope for buffer failure handling changes

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Import, start, queueing, and stop are handled separately. So the failed stage lets you narrow down which cache and queue records to inspect. |
| Code to open first | First, open `importBuffers`, which `PipelineHandlerUVC::start` calls, and check the order of the cache check, the `memoryType_` change, and the check of the acquired count. |
| Example change | If you fix the stop failure handling, decide the condition under which `stopDevice` calls `releaseBuffers` after checking the result of `streamOff`. Then check accesses to the remaining `queuedBuffers_` and the removed `cache_`. |
| Scope of impact | If you change the code to keep the cache after a stop failure, the next `importBuffers` returns `-EINVAL` because of the existing cache. So you must also decide on the restart procedure. |
| Regression tests | Try testing whether you get `-ENOMEM` and no cache when fewer are obtained than requested, and whether the same Buffer can be queued again after `requestCompleted` if you make `QBUF` fail after obtaining an index. |

[Import failures and memoryType\_](#d19-dev-import-failure)

[IPA module selection and isolation](#doc-27)

[cam calls and file output](#doc-22)

[GStreamer sample lifetime](#doc-32)

[Android requests and results](#doc-26)

<a id="doc-20"></a>

For Developers

# Fence waiting and reclamation

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When you try to add a completed Buffer again, `addBuffer()` may reject it because a previous Fence remains. A Fence is a signal that an earlier operation has finished, so you need to know who owns it now in order to clean it up safely.

Even successful buffer registration transfers no Fence if none was supplied or its file descriptor is invalid. `Request::addBuffer()` moves ownership of the Fence to the `FrameBuffer` when its checks pass and the Fence is valid. `PipelineHandler::queueRequest()` puts the Request in a queue and calls `prepare()` to watch the Fence. When the signal arrives, the library closes the Fence and submits prepared Requests to the device in order. A timeout can cancel buffers before the final Request status is set.

If `Request::addBuffer()` returns `-EEXIST`, the caller’s pointer is unchanged. A Request that times out waiting for a Fence is cancelled without being sent to the device.

Reclaim a Fence left in a buffer after expiry or cancellation with `releaseFence()`, and confirm that the earlier use of the buffer has finished.

[Configuration and Request Lifetimes · Request](#d1-fig-objects) · [Completion paths for signal and expiry](#d20-fig-dev-signal-cancel)

[External Buffers and Fences](#doc-7)

## Objects around a fence and the normal flow

In libcamera, `FrameBuffer` represents an image buffer, and Request represents a capture request containing buffers and control values for each stream. A stream is one image output, and an application can optionally attach a Fence when registering a buffer.

The pipeline handler, which handles device-specific operations, submits a request to the device when fence preparation succeeds. If the wait expires and the request is cancelled, it completes the request without submitting it to the device.

The order of normal operation is as follows.

1. The application creates a fence from the fd.
2. When a Buffer is registered with a request, the fence moves into the Buffer.
3. The application places the request in the camera's queue.
4. When the fence is signaled, the library closes the fence.
5. When all fences are signaled, the request is submitted to the device according to queue order.
6. When processing finishes, the application receives the request completion callback (a function registered in advance that is called when a state changes).

## Buffer registration checks and conditional move

`Request::addBuffer()` associates a buffer with a stream and accepts an optional Fence. Zero means registration succeeded and a negative value means rejection. Check Fence validity as well to establish whether ownership moved.

### Order of checks and registration

1. If the stream pointer `stream` is null (a value that points to no object), it returns the error `-EINVAL`, which means that a value is invalid.
2. If a fence remains on the Buffer, it returns the error `-EEXIST`, which means rejection because an entry already exists.
3. If the same stream already exists in `bufferMap_`, where a request holds the buffer for each stream, it returns `-EEXIST`.
4. It sets the request on the Buffer and inserts the Buffer into `pending_`, the collection of buffers that have not completed.
5. If the fence is not null and has a valid fd, the fence is moved with the Buffer's `setFence()` function. After that, `0` is returned.

The leftover Fence check prevents another wait on an old Fence. Rejection leaves `bufferMap_`, `pending_` and the Fence unchanged. · [Separate checks at the device queue](#d19-dev-queue-index)

```
if stream is null, reject with EINVAL
if a fence remains on the Buffer, reject with EEXIST
if the same stream is already registered, reject with EEXIST
register the Buffer in the request
if the fence is valid, move it into the Buffer
return 0
```

### Conditions for ownership transfer

`std::unique_ptr` is a C++ smart pointer that solely owns one object. The type of the fence argument of `addBuffer()` is `std::unique_ptr<Fence> &&`. The `std::move()` used when passing a value here is only a cast that permits a move, and does not move anything by itself.

The move occurs when `setFence(std::move(fence))` is called. If the function returns `-EEXIST`, the caller's `fence` is unchanged. It still owns the fence if it did before and stays empty if it was empty.

### addBuffer rejection and acceptance paths

Successfully adding a Buffer and moving the fence are separate conditions.

> `addBuffer` rejection and acceptance paths  
> Request · Check input  
> `addBuffer` call  
> No stream  
> Existing entry  
> Checks pass  
> Request · Return  
> `EINVAL`  
> Null stream  
> Request · Return  
> EEXIST  
> Remaining fence or  
> duplicate stream  
> Request · Register  
> buffer  
> All three checks pass  
> isValid `true`  
> No fence or invalid  
> `FrameBuffer` · Own fence,  
> return 0  
> `Valid` fence  
> Request · Return 0 without  
> move  
> Null or invalid fence  
> v1 · Request · Check input  
> v1 → v2 · No stream  
> v1 → v3 · Existing entry  
> v1 → v4 · Checks pass  
> v2 · Request · Return `EINVAL`  
> v3 · Request · Return EEXIST  
> v4 · Request · Register buffer  
> v4 → v5 · isValid `true`  
> v4 → v6 · No fence or invalid  
> v5 · `FrameBuffer` · Own fence, return 0  
> v6 · Request · Return 0 without move

### Cases without a move and input limitations

If a temporary object created with `std::make_unique<Fence>()` in the call argument position is not moved, it is destroyed when the full expression ends, and a valid fd is closed.

`0` can be returned even when a null or invalid fence is passed. In that case, the Buffer is processed without fence watching.

The comment describes `-EINVAL` as the case where the Buffer does not reference a valid stream, but the implementation filters out only the case where `stream` is null. There is no null check for the Buffer pointer `buffer`.

A request stores only the pointer to a Buffer. Therefore, the caller must keep the Buffer alive until the request completion callback.

If `setFence()` is moved ahead of the checks, the caller loses ownership even on a failed call. If the `isValid()` condition that checks the validity of the fence is changed, the owner after `0` is returned becomes different.

## Fence monitoring and the request timer

`PipelineHandler` is the base class of pipeline handlers. `queueRequest()` of this class puts the request into the waiting queue `waitingRequests_` and calls `prepare(300ms)`. `prepare()` is a function that sets up the fence wait so that the request becomes ready to be handed to the device.

### Notifier and timer creation

1. For each Buffer in `pending_` that has a fence, it creates an `EventNotifier`. This object is a notifier that reports when a read event occurs on the fd.
2. If there are no watchers, it sets the ready state `prepared_` and immediately emits the `prepared` signal, which announces that preparation is complete. The time value is not used in this case.
3. If there are watchers and the time value is not `0ms`, it starts a `Timer`, which gives notice when the set time has passed.

`prepare()` returns without blocking the calling Thread (a flow that runs tasks in order) to wait for a signal. The timer is created in `prepare()`, not in the constructor, in order to bind it to the pipeline handler Thread.

```
add request to waiting queue
create watcher for each buffer with fence
if no watcher, notify ready immediately
if watchers exist, start 300ms timer
return without waiting for signal
```

### Monitoring branches in prepare

The timer starts only when there is a watcher.

> Monitoring branches in prepare  
> `PipelineHandler` · prepare call  
> Pass 300ms  
> No fence  
> Fence present  
> Request · Emit prepared  
> immediately  
> No watcher  
> Request · Wait for signals and  
> Timer  
> Watcher exists  
> v1 · `PipelineHandler` · prepare call  
> v1 → v2 · No fence  
> v1 → v3 · Fence present  
> v2 · Request · Emit prepared immediately  
> v3 · Request · Wait for signals and Timer

The `prepared` signal is connected to `doQueueRequests()`, which processes requests in queue order and stops if the request at the front is not ready.

### Scope of the timeout

There is one timer per request, and it does not restart even if only some fences are signaled. `300ms` applies only to the fence wait, not to device processing time.

If `0ms` is passed to `prepare()`, there is no timer. In this case, it waits until the fence is signaled or the request is cancelled.

When moving the place where the timer is created, the executing Thread must be reviewed as well. Changing the time value also changes the contract with the side that produces the fence signal.

## State changes on signal, expiry, and cancellation

A watched request emits the `prepared` signal when the last fence is signaled or the timer expires.

### Signaled fences

`notifierActivated()` is a function that handles the one corresponding Buffer when a notifier signals.

1. The Buffer's `releaseFence()` function takes out the fence. The return value is discarded, so the fence is destroyed and the fd is closed.
2. The corresponding watcher is removed.
3. If watchers remain, it returns while keeping the timer.
4. If it is the last signal, it removes the timer and emits `prepared`.

A fence signal does not reduce the number of Buffers in `pending_`. The `completeBuffer()` function handles Buffer completion separately.

### Expired timeouts

`timeout()` is a function that runs when the timer expires. It deletes the notifiers, goes through `cancel()`, which cancels the request, and emits `prepared`.

`doCancelRequest()`, which `cancel()` calls, cancels every Buffer in `pending_` and emits the `bufferCompleted` signal for each Buffer. This includes Buffers whose fence has already signaled and Buffers without a fence.

### Timing of final request status

`cancel()` immediately performs the Buffer cancellation described earlier and emits the `bufferCompleted` signal. It then leaves the cancellation mark `cancelled_` on the request and clears `pending_`, the notifiers, and the timer. However, this function does not finalize the completion state of the request. The completion state is finalized in the following order.

1. `doQueueRequests()` takes requests out in queue order.
2. `doQueueRequest()`, which takes over a single request, calls `completeRequest()` without device submission if the request is marked as cancelled.
3. In this process, the `Private::complete()` function sets the request status to `RequestCancelled`, which means cancelled.

### <a id="d20-fig-dev-signal-cancel"></a>Completion paths for signal and expiry

Expiry handling and finalization of the request status can happen at different times.

On expiry, the buffers are cancelled and prepared is emitted. Later, when the cancelled request reaches its turn in the queue, device submission is skipped and `RequestCancelled` is finalized. These can occur at different times.

> Completion paths for signal and expiry  
> Request · Watch fence  
> EventNotifier registration  
> Last signal  
> Timeout  
> Request · Close fences,  
> prepared  
> All signals arrived  
> Request · Cancel buffers,  
> prepared  
> Timer expiry  
> Skip device submission  
> `PipelineHandler` · Finalize `RequestCancelled`  
> Cancelled request's queue turn  
> v1 · Request · Watch fence  
> v1 → v2 · Last signal  
> v1 → v3 · Timeout  
> v2 · Request · Close fences, prepared  
> v3 · Request · Cancel buffers, prepared  
> v3 → v4 · Skip device submission  
> v4 · `PipelineHandler` · Finalize `RequestCancelled`

### Remaining fences by cancellation cause

The `stop()` function, which stops capture, also does not call `releaseFence()` when it cancels pending requests. So a fence that was not signaled remains in the Buffer.

In contrast, a request canceled because submission to the device failed has already finished waiting on its fences. Do not judge from the canceled status alone whether a fence remains; check the return value of `releaseFence()`.

## <a id="d20-dev-release-reuse"></a>Fence retrieval and request reuse

Reclaiming means that the application takes out the fence remaining in the Buffer. The `releaseFence()` of `FrameBuffer` transfers the fence's `std::unique_ptr` to the caller. Calling it again returns null.

### Ownership of return values and fds

`UniqueFD` is an object that solely owns one fd and closes it when destroyed. A fence keeps its fd in this object. Responsibility for closing the fd differs as follows, depending on which function is used.

| Code | Result |
| --- | --- |
| Return value of `releaseFence()` kept | The caller owns the fence. |
| Return value of `releaseFence()` discarded | The fence is destroyed and the fd is closed. |
| `Fence::release()` | It returns a `UniqueFD`, and the fd is closed when that object is destroyed. |
| `UniqueFD::release()` | The integer fd is handed over without being closed, so the caller must close it. |
| `fd().get()` | It is a borrowed number, so it must not be closed separately. |

Reclaiming does not signal the fence. Nor is there any guarantee that earlier work has finished using the Buffer. To wait again, the reclaimed fence can be passed to a new registration.

`releaseFence()` has no check that prevents taking back a fence from a Buffer that is still waiting. It must be called after the request has completed, so that an fd being watched is not closed.

### Reuse modes

Default `reuse()` clears the completed Request’s buffer list. Reclaim any remaining Fence before registering a saved buffer again with `addBuffer()`.

`ReuseBuffers` reattaches existing buffers. The next `prepare()` watches any remaining Fence.

### Fence checks by reuse mode

`ReuseBuffers` bypasses the `addBuffer()` check. Use default `reuse()` with Fences.

> Fence checks by reuse mode  
> Application · Select reuse  
> Buffer with leftover fence  
> Buffer list cleared  
> Buffer list kept  
> Application · Retrieve, then  
> `addBuffer`  
> Default reuse  
> Request · Re-add buffers  
> without check  
> `ReuseBuffers`  
> Fence remains  
> Request · Rewatch leftover fence  
> Next prepare without retrieval  
> v1 · Application · Select reuse  
> v1 → v2 · Buffer list cleared  
> v1 → v3 · Buffer list kept  
> v2 · Application · Retrieve, then `addBuffer`  
> v3 · Request · Re-add buffers without check  
> v3 → v4 · Fence remains  
> v4 · Request · Rewatch leftover fence

### Restrictions on using ReuseBuffers

After `ReuseBuffers`, a Buffer for the same stream is already present. So even if `addBuffer()` is called after the fence is taken back, the caller receives `-EEXIST`. A code comment also advises against using this value when fences are used.

Adding fence release to `reuse()` changes when the fd is closed and who is responsible for closing it.

## <a id="d20-dev-ownership-results"></a>Fence owner by outcome

After cancellation, check the last step reached by each buffer. The library closes a signalled Fence. If the wait timed out before the signal, the app must reclaim the Fence from that buffer. · [Choosing how to reattach buffers](#d23-reuse-fence)

| Result | Code location | Owner | Responsibility for closing and reclaiming |
| --- | --- | --- | --- |
| Addition succeeds with a valid Fence | `setFence()` in `addBuffer()` | Buffer | Processing moves on to the library's wait handling. |
| Addition fails | Early return from `addBuffer()` | Object passed as an argument | The caller cleans up. A temporary object is destroyed automatically. |
| Signal | `notifierActivated()` | None | The library takes it out with `releaseFence()` and closes it. |
| Expiry | `timeout()` | Buffer | The application reclaims it. |

When a fence is created, ownership of the file descriptor moves from UniqueFD to Fence and does not return to the original UniqueFD even if registration fails. If registration succeeds and the fence is valid, the `std::unique_ptr` that owns the fence moves to the buffer; the Fence object itself is neither copied nor moved.

## <a id="d20-dev-fence-test"></a>Coverage of the fence test code

`FenceTest` is a test class that checks fence handling. It creates two `eventfd` instances as stand-ins for fences. An `eventfd` is a Linux fd that produces a read event when a value is written to it.

The expiry scenario is written to check the following items.

- `addBuffer()` returns `0`.
- The status of the expired request is `RequestCancelled`.
- `releaseFence()` returns a valid fence.
- The reclaimed fd number is the same as the original one.

### Branch not reached by the signal scenario

The signal scenario does not go through the intended path. The cause lies in the completion numbers used by the two scenarios. A completion number counts, starting from 1, the order in which a request completed.

The test stores the buffer count in `nbuffers_`. The completion number at which expiry is checked (`expiredRequestId_`) equals `nbuffers_`, and the completion number at which the signal is checked (`signalledRequestId_`) is twice that value.

The code that attaches the fence is inside the `requestRequeue()` function, which queues a request again. This code attaches the fence when the completion number is `signalledRequestId_ - nbuffers_`. Evaluating this value gives `nbuffers_`, so it is equal to `expiredRequestId_`.

However, the test's request completion callback performs the expiry check and returns from the function immediately if the completion number is `expiredRequestId_`. `requestRequeue()` is not called for this number. Therefore, at the moment when the condition for attaching a fence holds, the code that checks that condition does not run.

As a result, the second fd, `eventFd2_`, is not moved into a fence, and the test's timer only writes a value to that fd. So even if this test passes after the signal handling is fixed, it is hard to consider the modified path verified.

When modifying signal handling, first strengthen the test so that it reaches the branch that attaches the fence, and strengthen the assertions (code that checks whether an expected condition holds) that check the completion count.

### Other test limitations

`requestRequeue()` does not check the return values of `addBuffer()` and `queueRequest()`.

The test's loop does not check the completion count, even when it ends because of the time limit. Therefore, a passing result alone does not show that the expiry check was performed.

It does not check addition failure, temporary objects, the case where only some fences are signaled, cancellation due to stopping, re-adding, or `ReuseBuffers`.

## Fence handling change impact and regression tests

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | The library closes a fence whose signal has arrived, and a fence that receives no signal before expiry remains on the Buffer. Therefore, close errors and missed reclamation can be checked separately for each path. |
| Code to open first | First check the order in which `notifierActivated()` closes the fence and deletes the notifier, and then look at the fence attachment condition in `FenceTest`. |
| Example change | Before changing signal handling, fix the condition so that the test reaches the fence attachment branch, and add assertions that check the return values of `addBuffer()` and `queueRequest()` and the completion count. |
| Scope of impact | Changing how the last signal is determined would change when the timer is released and when the `prepared` signal is emitted, which can also affect the processing of requests later in the queue. |
| Regression tests | We suggest adding a test that signals the fence of only one of two Buffers, and checking that the request becomes `RequestCancelled` and that, after completion, `releaseFence()` returns null for the signaled Buffer and the remaining fence for the other Buffer. |

[Coverage of the fence test code](#d20-dev-fence-test)

[Android requests and results](#doc-26)

<a id="doc-21"></a>

For Developers

# Request submission and completion

Review copy

English translation · human review pending. Review states below refer to the Korean source.

An application may submit A and then B, and the video for B may be ready first. Even so, the Request completion Signal is not emitted for B first by skipping over A.

A Request groups per-stream buffers and capture settings. `PipelineHandler::queueRequest()` puts accepted requests on a waiting list. A ready request must wait if an earlier request is not ready or the device request limit has been reached.

A zero return from `Camera::queueRequest()` means acceptance. A Fence signals that previous access to a buffer has finished. `doQueueRequests()` forwards requests to `queueRequestDevice()` from the head of the queue as prerequisites such as Fences are satisfied.

`completeBuffer()` reports each finished buffer. Even the last buffer does not automatically complete its request. When the handler calls `completeRequest()`, requests with final status are reported in order from the head of the queue. B’s buffer can be reported first, but its request completion still follows A’s.

Device processing and order management are separate, so the application can rely on a consistent Signal emission order even when completion timing differs between Handlers. However, the execution order of Callbacks on different Threads is not guaranteed.

[UVC single-frame request and completion · Request](#d1-fig-frame) · [Signal Emission When B Finishes First](#d21-fig-developers-order)

[Request handling and recovery](#doc-8)

## Request buffers and acceptance conditions

Consider two Requests with one buffer each, accepted by the same camera in the order A, then B.

A Request groups per-stream buffers with capture settings, called controls, and holds result information, called metadata. The ControlList of settings must contain only controls supported by the camera. Adding an unsupported control results in undefined behavior.

- `Camera::queueRequest` performs these checks in order and returns at the first failure. It returns `-ENODEV` if the camera is disconnected or `-EACCES` if the camera is connected but not `Running`.
- The function returns `-EXDEV` if another camera created the request, or `-EINVAL` if the request is not `Pending`.
- Check the control list's `infoMap()`. The function returns `-EINVAL` if it differs from the address of this camera's `controls()`.
- The function returns `-EINVAL` if there are no buffers or a buffer is associated with an inactive stream.

## <a id="d21-order"></a>Buffer completion and ordered request signals

Successful acceptance means `Camera::queueRequest` returned 0. It does not guarantee device registration or successful capture. In the figure below, submit means submission to the device, not acceptance.

In the normal completion path, `PipelineHandler::completeBuffer` emits `bufferCompleted` before removing the buffer from the pending set. A callback invoked immediately on the same thread can observe that the buffer is still in the set and the request is still `Pending`. `PipelineHandler::cancelRequest` does not call completeBuffer. It cancels each remaining buffer and emits `bufferCompleted`, then clears the pending set and calls `completeRequest`.

A request does not complete automatically when its last buffer finishes. Even if `PipelineHandler::completeRequest` finalizes B's state first, emission of B's `requestCompleted` signal is deferred while the earlier request A is `Pending`.

Once A's state is also finalized, `completeRequest` emits signals for A and B from the head of the queue and retries submission of waiting requests. This is the order of signal emission and does not guarantee the order of callbacks running on different threads or messages displayed in logs.

### <a id="d21-fig-developers-order"></a>Signal Emission When B Finishes First

Both Requests reached the device without Fences. Even if the handler calls `completeRequest` for B first, the queue waits for A at its head before emitting A then B. · [When one RkISP1 Request can complete](#d29-why-request-remains)

> Signal Emission When B Finishes First  
> A  
> B  
> Device submission (submit)  
> Send A to the device first.  
> 1  
> Device submission (submit)  
> Send B to the device next.  
> 2  
> Processing complete  
> Notify buffer completion and finalize state. Defer  
> request notification.  
> 3  
> Processing complete  
> Notify buffer completion and finalize request state.  
> 4  
> Completion signal emitted  
> Emit A's request completion signal.  
> 5  
> Completion signal emitted  
> Emit B's request completion signal.  
> 6  
> This scenario illustrates common completion handling. It is not a  
> measurement of a UVC device or a guarantee of reverse-order completion.  
> v1 · A · Device submission (submit) · Send A to the device first.  
> v2 v1 → v2 · B · Device submission (submit) · Send B to the device next. · v1\>v2  
> v3 v2 → v3 · B · Processing complete · Notify buffer completion and finalize state. Defer request notification. · v2\>v3  
> v4 v3 → v4 · A · Processing complete · Notify buffer completion and finalize request state. · v3\>v4  
> v5 v4 → v5 · A · Completion signal emitted · Emit A's request completion signal. · v4\>v5  
> v6 v5 → v6 · B · Completion signal emitted · Emit B's request completion signal. · v5\>v6

## <a id="d21-queue"></a>Head request preparation and submission queues

The accepted request pointer is passed to `PipelineHandler::queueRequest` on the `CameraManager` thread. The app must manage the lifetime of the Request and associated buffers so they remain valid until it handles the completion notification.

`waitingRequests_` tracks requests that are not yet ready or are waiting because of the device request limit. The prepared signal is connected to `PipelineHandler::doQueueRequests`, and A and B are prepared immediately because they have no fences.

Submission stops if an earlier request is not ready or the device request limit has been reached. Even if a later request is ready, it cannot overtake the head of the same camera's queue.

Requests are added to `Camera::Private`'s `queuedRequests_` immediately before device submission is attempted. Even after a request's status is finalized, it remains in the list and counts toward the device request limit while it waits for an earlier `Pending` request's completion signal to be emitted. Requests that fail preparation or registration may also enter this list for completion handling.

### From Acceptance to Submission

> From Acceptance to Submission  
> Processing Scheduled  
> `Camera::queueRequest` validates the request and  
> schedules processing.  
> 1  
> Accept  
> Queue Entry  
> `PipelineHandler::queueRequest` queues and prepares A.  
> 2  
> Prepare  
> Preparation Complete  
> The prepared signal wakes submission processing.  
> 3  
> Signal  
> Device Submission  
> doQueueRequests removes A from the head and attempts  
> device registration.  
> 4  
> Submit  
> The figure shows A's path when it has no fences and the device request  
> limit has spare capacity.  
> v1 · Accept · Processing Scheduled · `Camera::queueRequest` validates the request and schedules processing.  
> v2 v1 → v2 · Prepare · Queue Entry · `PipelineHandler::queueRequest` queues and prepares A. · v1\>v2  
> v3 v2 → v3 · Signal · Preparation Complete · The prepared signal wakes submission processing. · v2\>v3  
> v4 v3 → v4 · Submit · Device Submission · doQueueRequests removes A from the head and attempts device registration. · v3\>v4

## <a id="d21-uvc"></a>UVC buffer registration and error propagation

The common pipeline's default device request limit is 32, and UVC uses this value too. UVC's default buffer count of 4 is a separate resource. At startup, it prepares V4L2 buffer importing using the configured count, so the limit does not mean the actual device can register 32 requests.

`PipelineHandlerUVC::queueRequestDevice` finds the stream buffer, handles controls, and calls `V4L2VideoDevice::queueBuffer`.

If there is no empty V4L2 cache slot, control handling fails, or VIDIOC_QBUF fails, the error is returned through UVC to the common pipeline.

If registration fails after the higher-level request has already been accepted, common code calls cancelRequest to cancel the remaining buffers and handle completion. This differs from a request rejected by `Camera::queueRequest` at the outset. If an earlier request is `Pending`, emission of the request completion signal waits.

UVC connects the `video_` `bufferReady` signal to `UVCCameraData::imageBufferReady`. On the normal buffer-ready path, `V4L2VideoDevice::bufferAvailable` dequeues the buffer and emits this signal.

`imageBufferReady` records the buffer timestamp in `SensorTimestamp` and calls completeBuffer and `completeRequest` in order.

### Two Outcomes of UVC Device Registration

> Two Outcomes of UVC Device Registration  
> Buffer Registration Attempt  
> UVC checks the buffer and controls, then attempts  
> registration with queueBuffer.  
> 1  
> Attempt  
> Success · Device  
> Registration Succeeds  
> When VIDIOC_QBUF succeeds,  
> the device holds the buffer  
> and UVC waits for completion.  
> Failure · Error Propagation  
> and Cancellation  
> If slot acquisition or  
> VIDIOC_QBUF fails, the  
> error returns to the common  
> pipeline. It cancels the  
> remaining buffers and  
> completes the request. Signal  
> emission waits if an earlier  
> request is `Pending`.  
> 2  
> The request has already been accepted and UVC is attempting to register  
> it with the device.  
> v1 · Attempt · Buffer Registration Attempt · UVC checks the buffer and controls, then attempts registration with queueBuffer.  
> v2 v1 → v2 · Success · Device Registration Succeeds · When VIDIOC_QBUF succeeds, the device holds the buffer and UVC waits for completion. · v1\>v2  
> v3 v1 → v3 · Failure · Error Propagation and Cancellation · If slot acquisition or VIDIOC_QBUF fails, the error returns to the common pipeline. It cancels the remaining buffers and completes the request. Signal emission waits if an earlier request is `Pending`. · v1\>v3

## Request status and frame validity

RequestComplete means request processing has finished. It does not guarantee valid image data. If any buffer is cancelled, the request becomes `RequestCancelled`, so check the request status and `FrameMetadata` status separately.

`FrameMetadata::FrameSuccess` indicates a valid frame. With FrameError, data may be corrupted or invalid and only sequence and timestamp are valid. With `FrameCancelled`, fields other than status are invalid.

FrameStartup means capture succeeded but image quality is not suitable for use. UVC's `imageBufferReady` copies the timestamp without branching on status, so do not treat a `FrameCancelled` timestamp as a valid `SensorTimestamp`.

On registration failure, the common cancellation path cancels remaining buffers, emits `bufferCompleted` directly, and then completes the request.

By contrast, UVC's `stopDevice` calls `streamOff`. If VIDIOC_STREAMOFF succeeds in `streamOff`, it cancels buffers still queued to the device. It then emits `bufferReady`, delivering the buffers to `imageBufferReady`. completeBuffer records the buffer cancellation in the request.

## Signal emission logs and regression criteria

`Request::sequence` is a request tracking number assigned by common code immediately before device submission is attempted. The cookie is an identifier chosen by the app, and `FrameMetadata::sequence` is a stream frame number. Do not assume these numbers are the same.

Completion signals are emitted on the `CameraManager` thread. The default connection for an Object slot is synchronous on the same thread and asynchronous through the receiving object's event loop on a different thread. Check the actual connection type for direct connections and ordinary function connections as well.

When adding diagnostics, record the event type, cookie, request sequence number, thread, and observation time at both the emission and callback points.

Pointers used for asynchronous delivery must remain valid until receipt. Callbacks on the `CameraManager` thread must not block for long. After `completeRequest` returns, the pipeline must not access the request.

A regression test passes if A and B are controlled as assumed in the figure, B's buffer and state finish first, and `requestCompleted` is emitted for A and then B.

If only displayed logs were compared without observing the emission point, or reverse-order completion could not be reproduced with UVC, defer confirmation on that device. For earlier context on buffers and fences, see chapters 7 and 8.

[Buffer handling](#doc-19) · [Fence ownership and reclamation](#doc-20)

[Control delays](#doc-28)

[ISP completion conditions](#doc-29)

[cam calls and file output](#doc-22)

[GStreamer renegotiation](#doc-31)

[Android requests and results](#doc-26)

[Settings and latency measurement](#doc-14)

<a id="doc-22"></a>

For Developers

# Capture Completion and File Output in cam

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You may capture one frame with cam, see the completion line, and still find the intended save folder empty. The completion line only reports that the request was processed, not that the file was saved successfully, so the error output and the actual files must be checked separately.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Preparation and normal shutdown order of a cam session](#d22-fig-developers-app-call-order)

## Application call order

The first code to open is CameraSession. Its constructor selects the camera and then performs acquire, generateConfiguration and validate, and `CameraSession::start` continues from applying the configuration through queuing the requests. If `Camera::start` fails, the sink is stopped, and if the initial `queueRequest` fails, both the camera and the sink are stopped.

During normal capture, processRequest on the event loop handles each completed Request. requestComplete ignores a cancelled Request. When the capture limit is reached, the Request is not queued again and captureDone is sent. In normal shutdown, after `Camera::stop` and resource cleanup, the session destructor calls `Camera::release` to release the camera as run returns, and `CameraManager::stop` is called after that. However, if a later session among several cameras fails to start, the function returns immediately, so the shutdown order below does not apply to every failure path.

This is the case where a single camera starts and stops normally.

### <a id="d22-fig-developers-app-call-order"></a>Preparation and normal shutdown order of a cam session

> Preparation and normal shutdown order of a cam session  
> Camera selection and configuration validation  
> The session is created after `CameraManager::start` and  
> acquires the camera.  
> 1  
> Setup  
> Configuration and resource creation  
> After configure, the sink is set up, and buffers are  
> allocated and attached to each Request.  
> 2  
> Prepare  
> Sink and camera start  
> The calls are made in the order sink start,  
> `Camera::start` and `queueRequest`.  
> 3  
> Start  
> Capture stop and resource cleanup  
> After `Camera::stop`, the sink, the Requests and the  
> allocator are cleaned up in that order.  
> 4  
> Teardown  
> Camera manager stop  
> The session destructor calls `Camera::release`, and then  
> `CameraManager::stop` is called last.  
> 5  
> Final  
> This is the case where a single camera starts and stops normally.  
> v1 · Setup · Camera selection and configuration validation · The session is created after `CameraManager::start` and acquires the camera.  
> v2 v1 → v2 · Prepare · Configuration and resource creation · After configure, the sink is set up, and buffers are allocated and attached to each Request. · v1\>v2  
> v3 v2 → v3 · Start · Sink and camera start · The calls are made in the order sink start, `Camera::start` and `queueRequest`. · v2\>v3  
> v4 v3 → v4 · Teardown · Capture stop and resource cleanup · After `Camera::stop`, the sink, the Requests and the allocator are cleaned up in that order. · v3\>v4  
> v5 v4 → v5 · Final · Camera manager stop · The session destructor calls `Camera::release`, and then `CameraManager::stop` is called last. · v4\>v5

## Buffer retention and return in sinks

A sink is an object that consumes a completed frame by sending it to a display or a file. If processRequest returns `true` and the limit has not been reached, cam immediately revives the Request with the `ReuseBuffers` option of reuse and queues it again. If it returns `false`, the sink retains the Request and its buffers until it sends requestProcessed, and sinkRelease, on receiving the signal, queues it again.

FileSink always returns `true` after it finishes writing. KMSSink returns the previously displayed Request when the next display update completes, and if a display update is already pending, it returns `true` without retaining the new Request. `KMSSink::stop` cleans up the retained objects but does not send requestProcessed.

This is the case where KMSSink has accepted a Request for display.

### Request retention and return in the display sink

> Request retention and return in the display sink  
> Display request  
> processRequest returns `false` and the sink retains the  
> Request.  
> 1  
> Accept  
> Display update completion  
> That Request remains as the buffer of the current  
> screen.  
> 2  
> Display  
> Completion of the next display update  
> The sink sends requestProcessed for the previous  
> Request.  
> 3  
> Replace  
> Request requeue  
> If the limit has not been reached, it is queued to the  
> camera again through sinkRelease.  
> 4  
> Return  
> This is the case where KMSSink has accepted a Request for display.  
> v1 · Accept · Display request · processRequest returns `false` and the sink retains the Request.  
> v2 v1 → v2 · Display · Display update completion · That Request remains as the buffer of the current screen. · v1\>v2  
> v3 v2 → v3 · Replace · Completion of the next display update · The sink sends requestProcessed for the previous Request. · v2\>v3  
> v4 v3 → v4 · Return · Request requeue · If the limit has not been reached, it is queued to the camera again through sinkRelease. · v3\>v4

## File output setup failures

setFilePattern returns an error when DNG output is specified for a cam built without TIFF support. In that case `CameraSession::start` is aborted and cam exits with a failure.

This step does not check that the folder exists or that it is writable. Capture therefore starts even if a missing folder is specified, and the failure occurs only when the file is opened. mapBuffer, used to read the buffer, has no return value, and the mapping result is checked with assert.

## Write failures after request completion

writeBuffer of FileSink is a function with no return value. If opening or writing fails, it leaves a message on standard error, but processRequest still returns `true`. The completion line, capture count, requeue and exit code do not reflect this failure, so the file may be missing even when the exit code is 0.

If a write error or partial write occurs in binary output, the remaining planes are not written, and the partial file already created is not deleted. The result of close is not checked. If bytesused is larger than the mapped size, a warning is printed and only the mapped size is written.

| Observed symptom | First check |
| --- | --- |
| Missing file | Whether `--file` was specified, the working location and the failed to open file message |
| Undersized file | The write error or payload size message |
| Missing DNG or PPM | Messages that begin with failed to write |

## The # naming rule and file opening

If no name is given to `--file`, frame-#.bin is used, and if the name ends with /, this default name is appended. The first single # is replaced with the camera and stream names and a sequence number of at least 6 digits. For example, sequence number 0 on the first stream of the first camera gives frame-cam0-stream0-000000.bin.

The help text describes the # in the file name, but the code looks for the first # in the entire path. If a folder name contains #, that one is replaced, and the intended folder may fail to open.

| Binary output name | File open behavior |
| --- | --- |
| With # | Existing content under the same name is cleared and rewritten |
| Without # | Data is appended to the end of the existing file |

[Integration language, version, and save test](#d3-vendor-save-test) · [Camera discovery](#doc-11) · [Stream candidates and paths](#doc-16) · [Buffer allocation and registration](#doc-19) · [Request submission and completion](#doc-21) · [Request cancellation and reuse](#doc-23)

<a id="doc-23"></a>

For Developers

# Request cancellation and reuse

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Each Request represents one capture. At shutdown, some Requests may already have reached the device while others are still waiting. In the pipeline handler, which handles device-specific processing, device-specific code must complete Requests passed to the device. Common code then cancels the waiting Requests.

A Fence signals the end of a buffer's previous use. An unsignalled Fence may remain attached to the buffer after cancellation. Resubmitting based only on the completion notification can therefore fail.

`PipelineHandler::stop()` moves Requests that have not yet been submitted to a separate queue, then calls `stopDevice()`. Device-specific code must complete Requests already handed to the device. The common code then cancels waiting Requests in order, allowing the earlier device Requests to be cleared first. This is the required shutdown order. If UVC `streamOff` fails, device cancellation notifications may never arrive. Withhold reuse of the affected requests and buffers until device shutdown and the end of buffer access are confirmed.

To use a Request again, reset its state with `Request::reuse()`. This clears its settings and results.

`ReuseBuffers` can leave a Fence attached. After completion, check reclamation and previous access for each buffer. Resubmit only when the camera is running again.

[UVC single-frame request and completion · Request](#d1-fig-frame) · [Cleanup order of the common stop function](#d23-fig-developers-stop)

[Request handling and recovery](#doc-8)

## Camera state transitions for stop and restart

`Camera::stop()` immediately returns 0 if the camera is not running. If it is running but the access check fails, it returns an error without changing the state. Otherwise, it sets the state to CameraStopping and waits for `PipelineHandler::stop()` to finish, then sets the state to CameraConfigured and returns 0.

The start function proceeds only in the configured state and changes to CameraRunning only when pipeline start succeeds. The caller must synchronize functions that affect state, such as start and stop, so that they do not overlap.

| Stage | Camera state | New request acceptance |
| --- | --- | --- |
| Pre-stop | CameraRunning | Acceptance checks proceed |
| Stop in progress | CameraStopping | Access error |
| `Running` camera stopped successfully | CameraConfigured | Access error |
| Start success | CameraRunning | Acceptance checks resume |

## <a id="d23-stop"></a>Cancellation responsibility for device and pending requests

The stop function of the `PipelineHandler` class swaps `waitingRequests_` with a local queue and then calls `stopDevice`. Requests handed to the device must be completed by `stopDevice`, and common code clears requests in the local queue by calling cancel and doQueueRequest in turn.

`Pending` requests also receive a sequence number in doQueueRequest and briefly enter `queuedRequests_`. Because they are marked as cancelled, they move to `completeRequest` without a queueRequestDevice call.

### <a id="d23-fig-developers-stop"></a>Cleanup order of the common stop function

This prevents completion handling from queuing pending requests to the device again, and finishes the requests queued to the device earlier first. This order holds on the condition that `stopDevice` completes all requests on the device side.

> Cleanup order of the common stop function  
> Queue separation  
> `Pending` requests are moved to a local queue so that  
> completion handling cannot submit them again.  
> 1  
> Entry  
> `stopDevice` call  
> The device-specific implementation first completes the  
> requests handed to the device.  
> 2  
> Device  
> Sequential cancellation of remaining requests  
> cancel and doQueueRequest are called in local queue  
> order.  
> 3  
> Waiting  
> Empty queue check  
> Both request queues are checked to be empty, and the  
> request sequence number returns to 0.  
> 4  
> Exit  
> Function order on the condition that `stopDevice` completes all requests  
> handed to the device before returning.  
> v1 · Entry · Queue separation · `Pending` requests are moved to a local queue so that completion handling cannot submit them again.  
> v2 v1 → v2 · Device · `stopDevice` call · The device-specific implementation first completes the requests handed to the device. · v1\>v2  
> v3 v2 → v3 · Waiting · Sequential cancellation of remaining requests · cancel and doQueueRequest are called in local queue order. · v2\>v3  
> v4 v3 → v4 · Exit · Empty queue check · Both request queues are checked to be empty, and the request sequence number returns to 0. · v3\>v4

## Timing of completion notification and deferred callbacks

The `completeRequest` function removes a request from `queuedRequests_` and notifies only when the head request has finished. If a callback invoked directly in the same execution flow during stop resets the request and calls `queueRequest`, it receives `-EACCES` because the camera is not in the running state.

A slot on another thread or work on the app’s queue can run after `stop()` returns. For a resubmission just after restart, compare the capture session that scheduled the work with the one in which it ran. If the runs differ, discard the stale job without resubmitting its Request. · [Testing for stale capture sessions](#d8-repeat-verdict)

In UVC, `stopDevice` calls `streamOff`, and on success, cancelled buffers go through `imageBufferReady` to request completion.

If `streamOff` fails, these cancellation notifications do not occur, yet releaseBuffers is called without checking the return value, and remaining requests can trip the empty queue check. Do not reuse requests or buffers whose completion is unconfirmed. Resume recovery only after verifying that the device has stopped and no longer uses those buffers.

## <a id="d23-reuse-fence"></a>Two reuse modes and remaining fences

Calling the reuse function after request completion returns the request status to RequestPending and clears controls and metadata. Move result values out first and set the needed settings again, and do not expect this function to reject a request still in progress.

Specifying `ReuseBuffers` reattaches the existing buffers, while the default mode clears the attachments and requires `addBuffer` again. Neither mode reclaims buffer fences, but the check that immediately rejects a remaining fence exists only in `addBuffer`.

Stopping removes the watcher and timer but can leave a Fence attached. After Request completion, take charge of any remaining Fence on each buffer with `releaseFence()`. This transfers ownership only. Confirm that prior access has ended, for example from the signal, before resubmitting. · [Reclamation after registration, signalling or timeout](#d20-dev-ownership-results)

If the next capture also needs a new fence, use the default mode instead of `ReuseBuffers` and register the buffer and fence together with `addBuffer`.

### Fence branches on the ReuseBuffers path

> Fence branches on the `ReuseBuffers` path  
> Request state reset  
> The reuse function reattaches the same buffers to the  
> request.  
> 1  
> Notified  
> Retained · Waiting on the  
> previous fence again  
> On resubmission, prepare waits  
> for the remaining fence and  
> times out if no signal  
> arrives.  
> Reclaim · Detachment of the  
> previous fence  
> Detach it with releaseFence  
> and submit after confirming  
> that the buffer is ready for  
> use.  
> 2  
> Assumes that an unsignalled fence remains on the buffer of a cancelled  
> request whose completion notification has been received.  
> v1 · Notified · Request state reset · The reuse function reattaches the same buffers to the request.  
> v2 v1 → v2 · Retained · Waiting on the previous fence again · On resubmission, prepare waits for the remaining fence and times out if no signal arrives. · v1\>v2  
> v3 v1 → v3 · Reclaim · Detachment of the previous fence · Detach it with releaseFence and submit after confirming that the buffer is ready for use. · v1\>v3

## <a id="d23-resubmit-failure"></a>Resubmission failure by immediate rejection or cancellation after acceptance

The `queueRequest` function of the Camera class checks the state, the camera of the request, RequestPending status, controls, buffers, and streams. If these checks reject the request, handle the return value instead of waiting for a completion notification for that call.

A 0 return means that the pipeline call was handed over asynchronously. If queueRequestDevice fails later, cancelRequest proceeds with cancellation and `completeRequest`, and the notification is held back if earlier requests have not finished.

The message arrival order when `queueRequest` and stop are called concurrently from different threads is not determined from the code checked here alone. The application must coordinate resubmission and stop, and must not drop reclaim responsibility by guessing the internal delivery order of the library.

### Two observation paths for resubmission failure

> Two observation paths for resubmission failure  
> Acceptance checks  
> `queueRequest` checks the state and request contents.  
> 1  
> Call  
> At once · Call error return  
> If a check fails, a negative  
> value is returned and the  
> completion notification path  
> is not entered.  
> Accepted · Device queuing  
> cancellation  
> If device queuing fails after  
> a 0 return, it leads to  
> request completion with  
> cancelled status.  
> 2  
> Assumes that a reset request is submitted again and there is no race with  
> an ongoing stop call.  
> v1 · Call · Acceptance checks · `queueRequest` checks the state and request contents.  
> v2 v1 → v2 · At once · Call error return · If a check fails, a negative value is returned and the completion notification path is not entered. · v1\>v2  
> v3 v1 → v3 · Accepted · Device queuing cancellation · If device queuing fails after a 0 return, it leads to request completion with cancelled status. · v1\>v3

## Regression checks for stop path changes

When changing the stop function, check notification order and emptying of both queues with both device requests and pending requests outstanding. Immediate resubmission from the completion callback, late resubmission, and both reuse modes with a remaining fence also need separate test cases.

UVC stop failure is not covered by success path testing, so keep it as an error injection case. Also check state and buffer release after start failure, but do not assume that a successful restart means automatic reset or resubmission of previous requests.

[Queue check order and index return](#d19-dev-queue-index) · [Fence retrieval and request reuse](#d20-dev-release-reuse) · [UVC buffer registration and error propagation](#d21-uvc) · [Judging missed reclaim right after stop](#d8-stop)

[Per-file control and shared pool](#doc-25)

[ISP completion conditions](#doc-29)

[cam calls and file output](#doc-22)

[GStreamer renegotiation](#doc-31)

[GStreamer sample lifetime](#doc-32)

[Android requests and results](#doc-26)

[Settings and latency measurement](#doc-14)

<a id="doc-24"></a>

For Developers

# Request Validity after Reconfiguration Failure

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A Request associates capture buffers with each output stream (Stream). Let A be the previous configuration and B the one being attempted. After capturing with configuration A and then failing while applying configuration B, a Request for A may still pass the checks. Do not conclude from acceptance alone that the settings and Objects of A can still be used safely.

`Camera::configure()` replaces the active Stream list after the Handler successfully applies the configuration. `queueRequest()` checks the camera state, ownership, Request status and settings list, and Buffers, then checks whether each Buffer's Stream Pointer is in the active list.

The example isolates the checks made by Camera. Imagine a test handler in place of the one that talks to the device. It reports an error when applying B and success on the subsequent start. This example shows only that a Request from A can pass the checks. **Do not test this by resubmitting an old Request on real hardware.**

If configuration fails at the Handler stage, A's Streams may remain in the list. Therefore, even if `configure()` for B fails after `stop()`, a Request for A may pass the checks if `start()` succeeds again and the Request is prepared again and submitted.

This check compares stream pointers. The same pointer can refer to a different size or format, and the device may already have applied parts of B. Never resubmit the old objects on real hardware in this test.

To resume safely, wait until `configure()` returns 0 for the configuration you will use, then prepare new Buffers and Requests with that configuration's Streams. Submit only after `start()` has also succeeded.

[Configuration and Request Lifetimes · Camera](#d1-fig-objects) · [Check points met by a Request of A](#d24-fig-developers-validity)

[Request handling and recovery](#doc-8)

## Conditions behind submitting as is

Assume that `configure()` for B fails in the pipeline handler after `stop()` on the Camera has finished. The pipeline handler is responsible for configuration and capture for each device type, and a Camera that succeeded with A remains in the `Configured` state after this failure.

The `Configured` state only means that the state check of a `start()` call can be passed, not that start succeeds or that the A device settings are preserved. The submission analysis below is an assumption for reading the code decisions, not a procedure for reusing old objects on a real device.

## Order of preceding checks in queueRequest

`queueRequest()` does not check `activeStreams_` first. An error returned by an earlier check therefore cannot show whether the Stream of A remains.

Even when all preceding checks pass and 0 is returned, this means that the request was handed to the handler thread. If device submission fails afterward, the Request may be cancelled.

### <a id="d24-fig-developers-validity"></a>Check points met by a Request of A

If a request is submitted without calling `start()` after A is stopped, a connected Camera returns `-EACCES` at the state check. Even if `start()` succeeded, submitting a completed or cancelled Request without `reuse()` returns `-EINVAL` at the `Pending` check.

If `reuse()` and Buffer setup are done and every other condition is met, the Request may be accepted with a return value of 0 because the Stream of A remains in `activeStreams_` after the handler failure. This acceptance does not guarantee that the objects of A are valid or safe.

> Check points met by a Request of A  
> Connection and running check  
> A disconnected Camera returns `-ENODEV`, and a Camera  
> that is not running returns `-EACCES`.  
> 1  
> State  
> Creating Camera check  
> A Request created by another Camera returns `-EXDEV`.  
> 2  
> Owner  
> `Pending` and controls check  
> A status other than `Pending`, or a different base map  
> for controls, returns `-EINVAL`.  
> 3  
> Request  
> Buffer presence check  
> A Request without any Buffer returns `-EINVAL`.  
> 4  
> Buffer  
> Stream address lookup  
> A Stream pointer missing from `activeStreams_` returns  
> `-EINVAL`.  
> 5  
> Stream  
> Immediately after stop, the first check rejects the request. Later  
> checks assume start succeeded and earlier checks passed.  
> v1 · State · Connection and running check · A disconnected Camera returns `-ENODEV`, and a Camera that is not running returns `-EACCES`.  
> v2 v1 → v2 · Owner · Creating Camera check · A Request created by another Camera returns `-EXDEV`. · v1\>v2  
> v3 v2 → v3 · Request · `Pending` and controls check · A status other than `Pending`, or a different base map for controls, returns `-EINVAL`. · v2\>v3  
> v4 v3 → v4 · Buffer · Buffer presence check · A Request without any Buffer returns `-EINVAL`. · v3\>v4  
> v5 v4 → v5 · Stream · Stream address lookup · A Stream pointer missing from `activeStreams_` returns `-EINVAL`. · v4\>v5

## <a id="d24-configure-failures"></a>State changes by failure point

After passing the state check, `configure()` clears the Stream pointers of the input configuration and revalidates it. An `Adjusted` revalidation result is also rejected, and because input values may have been adjusted, the failed object is not regarded as the valid configuration of A.

After `setFormat()` succeeds, UVC returns `-EINVAL` if the returned format differs from the request. The function does not restore the previous format, so the A settings held by the Camera may differ from the device's actual format. UVC is a specification for USB video devices.

If the handler succeeds but does not attach a Stream, LOG(Camera, Fatal) leads to `std::abort()`. The list cleanup and `-EINVAL` return written after it in the code are not reached in this execution, and NDEBUG, which disables ASSERT, is not the same mechanism as LOG(Fatal).

| Failure point | Camera state | `activeStreams_` | Input configuration and result |
| --- | --- | --- | --- |
| Connection or state check | Existing state | No update | Return before pointer reset |
| Revalidation | Acquired or `Configured` | No update | Pointer reset and possible value adjustment |
| Handler error | Acquired or `Configured` | No update | Possible change of some values or pointers |
| Missing Stream after success | Process termination | No later observation possible | Fatal log |

### Update boundary inside configure

> Update boundary inside configure  
> State condition check  
> Only a connected Camera in the Acquired or `Configured`  
> state proceeds.  
> 1  
> Entry  
> Stream pointer removal  
> The Stream links of the input configuration are  
> changed to `nullptr`.  
> 2  
> Reset  
> Input configuration revalidation  
> Only a `Valid` result is passed to the handler.  
> 3  
> Validate  
> Handler configuration  
> A nonzero value is returned to the caller unchanged.  
> 4  
> Apply  
> Active list replacement  
> The list and configuration are filled with the Stream  
> objects of the successful handler, then the state  
> changes to `Configured`.  
> 5  
> Update  
> The success path after passing the state check; an intermediate failure  
> does not reach the later Camera state update.  
> v1 · Entry · State condition check · Only a connected Camera in the Acquired or `Configured` state proceeds.  
> v2 v1 → v2 · Reset · Stream pointer removal · The Stream links of the input configuration are changed to `nullptr`. · v1\>v2  
> v3 v2 → v3 · Validate · Input configuration revalidation · Only a `Valid` result is passed to the handler. · v2\>v3  
> v4 v3 → v4 · Apply · Handler configuration · A nonzero value is returned to the caller unchanged. · v3\>v4  
> v5 v4 → v5 · Update · Active list replacement · The list and configuration are filled with the Stream objects of the successful handler, then the state changes to `Configured`. · v4\>v5

## Object differences versus configuration differences

Even assuming that A and B use different Stream objects, a failed B handler does not newly register the B object in `activeStreams_`. Cases where B succeeds and fails must be separated to read correctly why a Request of A is rejected.

If the same Stream pointer is attached again in B, the ownership check cannot distinguish the configuration change. For example, the UVC success path attaches the same `stream_` object, but this fact is no evidence that the Buffer of A fits the size and format of B.

| Assumption | Stream lookup for A | Limit of interpretation |
| --- | --- | --- |
| Successful B configuration with a different object | `-EINVAL` | Conditional on passing the preceding checks |
| Failed B handler with a different object | Pass possible | Previous list remaining |
| Successful B configuration with the same object | Pass possible | No size or format comparison |
| Failed B handler with the same object | Pass possible | Uncertainty of actual device settings |

## <a id="d24-error-conversion"></a>State and error conversion in the compatibility layer

If the `S_FMT` call fails, do not call `QBUF` until a new configuration succeeds and Buffers are allocated again. Check this counterexample only on a test double.

`configure()` in `V4L2Camera` changes the internal `config_` to the new value before calling the Camera and does not restore the previous value on failure. If the UVC handler fails, the Stream in the internal configuration may be `nullptr`.

If `QBUF` is then called while the previous Buffers are still allocated, `qbuf()` may read an empty Buffer list out of bounds before `addBuffer()` performs its checks, and the process may crash.

In `S_FMT`, V4L2CameraProxy converts every `configure()` error from `vcam_` to `-EINVAL` and finally sets errno to `EINVAL`. Errors from earlier acquisition or format checks follow different paths, so not every `EINVAL` from `S_FMT` is classified as the same cause.

In `streamOn()`, the running flag remains set even if submission of pending Request objects fails partway after a successful `start()`. The next `STREAMON` may return 0, so do not interpret this as acceptance of all pending Request objects.

| Call boundary | Result before conversion | Category delivered to the app |
| --- | --- | --- |
| `configure()` in `S_FMT` | Negative error | `EINVAL` |
| `start()` or submission in `STREAMON` | `-EACCES` | `EBUSY` |
| Submission in `QBUF` | `-EACCES` | `EBUSY` |
| Submission in `STREAMON` or `QBUF` | `-EXDEV` or `-EINVAL` | Kept as EXDEV and `EINVAL` respectively |
| `addBuffer()` in `QBUF` | `-EEXIST` or another negative error returned by `addBuffer()` | ENOMEM |

## Code reading to narrow down the cause

First confirm the `configure()` return value and failure point, then identify which check in `queueRequest()` fails first.

When the libcamera API is called directly, the `-EINVAL` from `addBuffer()` rejecting a `nullptr` Stream is not a result of reaching the Stream lookup in `queueRequest()`. `QBUF` on the V4L2 compatibility path may access an empty Buffer list before reaching that rejection, so do not interpret it the same way.

Check that the revised code builds buffers and Requests from the new configuration’s `stream()` only after `configure()` succeeds.

[Validation of added configurations and configure rechecks](#d16-dev-configure-revalidation) · [Settings left after configuration failure](#d18-dev-state-after-configure-failure) · [Head request preparation and submission queues](#d21-queue) · [Resubmission failure by immediate rejection or cancellation after acceptance](#d23-resubmit-failure) · [Point at which request resumption is allowed](#d8-validity)

[Per-file control and shared pool](#doc-25)

[GStreamer renegotiation](#doc-31)

<a id="doc-25"></a>

For Developers

# Per-File Buffer Control and the Shared Request Pool in the Compatibility Layer

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The compatibility layer lets an existing V4L2 application capture using libcamera. Each Request represents one capture. Opens of the same camera in the same process share a buffer and Request pool. Permission to operate on the pool differs by file object.

A file descriptor (fd) is a number referring to an open file object. `dup` supplies another number for the same object. A separate open creates a new object. Suppose one process opens a camera to get A, uses `dup` on A, and then opens the same device again to get B. There are three fds but two file objects and one pool of buffers and Requests.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Changes in File Objects and Reference Count](#d25-fig-developers-files-and-proxy)

## Three fds and a Shared Proxy

The first function to open is `V4L2CompatManager::openat`. It opens the real device and checks whether it is a camera node. If it matches, the function closes the real fd, associates the eventfd number with a V4L2CameraFile, and then returns the eventfd.

`V4L2CompatManager::dup` associates a new number with the existing file object. Opening the same device again creates a separate object. That distinction determines who can control the pool.

Responsibilities are divided among four classes.

V4L2CompatManager maps fds to file objects, and V4L2CameraFile holds values that differ for each open, such as priority and `nonBlocking`. V4L2CameraProxy, called Proxy for short, manages V4L2 state and `owner_`, the permission to operate on Buffers. `V4L2Camera` handles the Camera and the Request pool.

The `requestPool_` of `V4L2Camera` owns the Request objects. The `pendingRequests_` of the same class is a list of pointers to those waiting for submission and does not own them. Files differ in whether they are `owner_`, but they share this pool.

Completion notification uses the original eventfd number stored in the file object. If the original fd is closed and only the duplicate fd remains, reads and writes go to a closed number. If the number is reused, there is also a risk of accessing a different file. This judgment comes from reading the code and has not been reproduced by execution.

### <a id="d25-fig-developers-files-and-proxy"></a>Changes in File Objects and Reference Count

> Changes in File Objects and Reference Count  
> First file object creation  
> The `refcount_` of Proxy becomes 1, and at this point  
> the open of `V4L2Camera` acquires the camera.  
> 1  
> Open A  
> Sharing of the same object  
> The duplicate fd points to the file object of A, and  
> `refcount_` remains 1.  
> 2  
> Dup A  
> Separate object creation  
> B has a new file object and eventfd, and the `refcount_`  
> of the same Proxy becomes 2.  
> 3  
> Open B  
> This is the case where camera acquisition succeeds, and A and B are  
> names used to aid understanding.  
> v1 · Open A · First file object creation · The `refcount_` of Proxy becomes 1, and at this point the open of `V4L2Camera` acquires the camera.  
> v2 v1 → v2 · Dup A · Sharing of the same object · The duplicate fd points to the file object of A, and `refcount_` remains 1. · v1\>v2  
> v3 v2 → v3 · Open B · Separate object creation · B has a new file object and eventfd, and the `refcount_` of the same Proxy becomes 2. · v2\>v3

## <a id="d25-buffer-ownership"></a>Acquisition and Release of File Ownership

The proxy compares the file object’s address with `owner_`. If A owns the pool, its duplicate passes too. On a separately opened B, `QBUF` returns `EBUSY` after the index check succeeds. · [Release order and error handling in the app](#d10-release-and-errors)

acquire is called from two places. `V4L2CameraProxy::vidioc_s_fmt` calls it after checking priority and before validating the format. Ownership can therefore remain even if format configuration fails. `V4L2CameraProxy::vidioc_reqbufs` calls it after finishing allocation and array setup when count is greater than 0.

release is called from `REQBUFS` with count 0 and from `V4L2CameraProxy::close` when a file object is destroyed.

Comments and code must also be read separately. The header comment states that anyone may call ioctls when there is no owner. However, `QBUF`, `DQBUF`, and `STREAMON` require the calling file to be the owner. In contrast, `STREAMOFF` can pass when there is no owner, and QUERYBUF and mmap do not check ownership.

Priority checks exist in `S_FMT`, `REQBUFS`, `STREAMON`, and `STREAMOFF`. If another file has a higher priority, even the owner can receive `EBUSY` from these calls.

| Value | What it manages | When it changes or ends |
| --- | --- | --- |
| shared_ptr | File object lifetime | Destruction when all references from fd entries and mapping entries are gone |
| `refcount_` | Number of file objects that have the camera open | Opening and destruction of file objects |
| `owner_` | File object that operates on Buffers | acquire and release |

## Creation of Index-Linked Pools

For a request with count greater than 0, `V4L2CameraProxy::vidioc_reqbufs` first releases any existing pool. This path does not check the running state or remaining mappings. It then calls `V4L2Camera::configure`, stores the adjusted count in `bufferCount_`, and calls `V4L2Camera::allocBuffers`.

`V4L2Camera::allocBuffers` allocates Buffers and passes indexes starting from 0 to createRequest of the Camera as cookies. `requestPool_` owns the created Requests. Proxy then creates the same number of v4l2_buffer entries.

For index 2, the third entry of the Request pool, the third Buffer of the allocator, and the third entry of the V4L2 state array correspond to one another.

This design assumes that the number of allocated Buffers matches count, but that match has not been verified here.

If Request creation fails partway, only the request pool is cleared and ENOMEM is returned. Buffers already allocated are not freed. The count in the response is 0, but `bufferCount_` keeps the previously stored number. A subsequent QUERYBUF or `QBUF` can pass the index check and read outside the bounds of the empty state array.

| Failure point | Remaining state | Next calls needing caution |
| --- | --- | --- |
| configure | Existing pool released and existing ownership kept | No assumption that new configuration and allocation succeeded |
| Buffer allocation | `bufferCount_` remaining with an empty state array | Risk of out-of-bounds access in QUERYBUF and `QBUF` |
| Request creation | Allocated Buffers also remaining in addition to the state above | No inference of internal reset from the count 0 of the failure response alone |

## Link Between Queuing and Completion

For a `QBUF` before `STREAMON`, `V4L2Camera::qbuf` attaches a Buffer to a Request and keeps it in `pendingRequests_`. A `QBUF` while running submits immediately.

The completion callback, `V4L2Camera::requestComplete`, stores the index from the cookie and the result, then notifies the waiting application.

A blocking `DQBUF` unlocks `proxyMutex_` before waiting, because holding the lock would prevent calls such as `STREAMOFF` on the same Proxy from entering. After waking, `DQBUF` checks the running state again. On a nonblocking file, the call returns `EAGAIN` if there is no completion.

`DQBUF` does not select the completed index directly but cycles `currentBuf_` in order. This structure relies on the assumption that buffers are queued from index 0 and complete in the same order. If the order diverges, the returned index can differ from the actual completion.

### Path of a Request Result to the Application

> Path of a Request Result to the Application  
> Holding in the pending list  
> `QBUF` attaches the Buffer to the Request for the  
> index and puts it in `pendingRequests_`.  
> 1  
> Queue  
> Submission to Camera  
> streamOn starts the Camera and then calls  
> `queueRequest`.  
> 2  
> Start  
> Result storage and notification  
> requestComplete stores the result, writes to the  
> eventfd, calls reuse, and wakes waiters in turn.  
> 3  
> Done  
> Return of the cycling index  
> `DQBUF` applies the result to the state array and  
> returns the entry at `currentBuf_`.  
> 4  
> Reclaim  
> This is the flow of one Buffer queued before `STREAMON` and completed  
> normally.  
> v1 · Queue · Holding in the pending list · `QBUF` attaches the Buffer to the Request for the index and puts it in `pendingRequests_`.  
> v2 v1 → v2 · Start · Submission to Camera · streamOn starts the Camera and then calls `queueRequest`. · v1\>v2  
> v3 v2 → v3 · Done · Result storage and notification · requestComplete stores the result, writes to the eventfd, calls reuse, and wakes waiters in turn. · v2\>v3  
> v4 v3 → v4 · Reclaim · Return of the cycling index · `DQBUF` applies the result to the state array and returns the entry at `currentBuf_`. · v3\>v4

## Partial Submission Failure and Stop

**Failure on the second submission.** `pendingRequests_` holds pointers to Requests awaiting submission. `V4L2Camera::streamOn` clears the list only after every submission succeeds. When the second submission fails, the list still contains the pointer to the first Request even though it has already been submitted. Camera has started and `isRunning_` is true.

So calling `STREAMON` again and receiving 0 does not submit the remaining Request or recover anything.

**Stopping while running**

Calling reuse on a Request returns it to the pending-submission status, and by default it also detaches the attached Buffers. `STREAMOFF` while running clears the pending list and calls stop, but the cancellation callback ends without notification or reuse. A cancelled Request therefore keeps its Buffer, and the next `QBUF` of the same index can fail with ENOMEM.

**Stopping before streaming starts**

`STREAMOFF` while not running calls reuse on the whole pool but does not empty `pendingRequests_`. Calling `QBUF`, `STREAMOFF`, and `QBUF` before `STREAMON`, or stopping and queuing again after a start failure, puts the same Request in the list twice. `REQBUFS` with count 0 empties this list.

**Stop failure**

If stop fails, `isRunning_` remains `true` and the step that wakes waiters is not reached. Even so, the pending list and the Buffer flags in Proxy are already cleared.

**Reallocation after a successful stop**

Even when `STREAMOFF` succeeds, it does not empty the completion list `completedBuffers_`, `bufferAvailableCount_`, which decides whether to wait, or the eventfd value. The completion list and `bufferAvailableCount_` remain after `REQBUFS` with count 0 as well. After a restart or reallocation, an old completion can be applied to the new state array, and if the new count is smaller this can cause an out-of-bounds access.

### Residual State After a Second Submission Failure

> Residual State After a Second Submission Failure  
> Successful Camera start  
> `isRunning_` becomes `true`.  
> 1  
> Start  
> Successful first submission  
> The first Request is delivered to the Camera.  
> 2  
> 1st  
> Submission error return  
> The running state and the two entries in the pending  
> list remain as they were.  
> 3  
> 2nd  
> Response that looks like success  
> `STREAMON` returns 0 but does not submit the  
> remaining Request.  
> 4  
> Retry  
> `Running` state cleanup  
> `STREAMOFF` clears the pending list and calls stop,  
> and the result must be checked.  
> 5  
> Stop  
> This is a hypothetical case traced by reading the code, not an execution  
> result.  
> v1 · Start · Successful Camera start · `isRunning_` becomes `true`.  
> v2 v1 → v2 · 1st · Successful first submission · The first Request is delivered to the Camera. · v1\>v2  
> v3 v2 → v3 · 2nd · Submission error return · The running state and the two entries in the pending list remain as they were. · v2\>v3  
> v4 v3 → v4 · Retry · Response that looks like success · `STREAMON` returns 0 but does not submit the remaining Request. · v3\>v4  
> v5 v4 → v5 · Stop · `Running` state cleanup · `STREAMOFF` clears the pending list and calls stop, and the result must be checked. · v4\>v5

## Two Release Paths and Change Checks

`REQBUFS` with count 0 returns `EBUSY` if mappings remain or streaming is running. If it passes, it cleans up the pending list, request pool, and Buffers, clears the count and array in Proxy, and then gives up ownership.

close is different. If references from dup or mappings remain, the file object is not yet destroyed. Even when the owning file is destroyed, the pool and stream are kept if other files exist.

Cleanup of the last file does not call stop, but deletes the request pool and allocator and then calls release on the Camera. The pending list, `isRunning_`, completion records, and the count and array in Proxy remain.

If you close while running and open again, `STREAMON` can return 0 without starting and `REQBUFS` with count 0 can return `EBUSY`. Nor can you assume that release succeeds while running. Because pending entries can point to freed Requests, normal shutdown must not be left to close alone.

Acquisition failure on the first open also needs examination. The file constructor discards the return value of the Proxy open, so the open call of the application can succeed. Closing this file decrements `refcount_`, an unsigned integer, from 0 to its maximum value, and the very next open skips camera acquisition.

Check this close and reopen error path by injecting the failure into a test double rather than on real hardware.

The safety of concurrent access to the manager map and of unlocked reads of `isRunning_` is also not considered guaranteed.

| Change point | Parts to trace together | Regression tests |
| --- | --- | --- |
| File open | Return value of Proxy open, fd entries, and `refcount_` | Close and reopen after acquisition failure in a test double |
| Pool creation | Allocator, request pool, `bufferCount_`, and state array | Partway failure of createRequest |
| Submission start | `isRunning_`, pending list, and attached Buffers | Restart after failure of the second `queueRequest` |
| Stop | Both `STREAMOFF` branches, pending list, completion list, `bufferAvailableCount_`, and eventfd | stop failure, requeuing after a stop before `STREAMON`, and start after stop and reallocation with unreceived completions |
| Release | Mapping references, pending list, `isRunning_`, and Proxy state | close with dup and mappings remaining, and reopen after the last close while running |

[Import failures and memoryType\_](#d19-dev-import-failure) · [Buffer completion and ordered request signals](#d21-order) · [Cancellation responsibility for device and pending requests](#d23-stop) · [State and error conversion in the compatibility layer](#d24-error-conversion) · [V4L2 App Connection](#doc-10)

<a id="doc-26"></a>

For Developers

# Android Request Descriptors and Per-Stream Result Lifetimes

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You take a picture, the shutter notification arrives, and the libcamera Request representing that capture completes, yet the JPEG result may still be waiting. The Android adapter in public libcamera delivers the result only after the required post-processing has finished and the results of earlier accepted Requests can be sent.

The request descriptor `Camera3RequestDescriptor` records the output buffer information and state for one Request, so it can track which outputs are still pending. `PostProcessorWorker`, a worker thread attached to an output stream, handles post-processing such as JPEG conversion, and the descriptor becomes ready to send only when all pending outputs have finished.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Creation and release of a request descriptor](#d26-fig-developers-descriptor-ownership)

## Request descriptor ownership and release timing

When processCaptureRequest receives an Android request, it creates a descriptor. The descriptor holds the per-output buffer information and settings, the libcamera Request and the result metadata. The cookie of the Request carries the descriptor address, so the completion callback can find the same descriptor again.

The descriptor does not own all the memory it points to. It points to the Android buffer handles it was given, and it borrows internal buffers from the CameraStream pool.

In the normal flow, processCaptureRequest places the descriptor in the `descriptors_` queue and returns 0 without checking the return value of `Camera::queueRequest`. If the request is rejected immediately, that descriptor may remain waiting for completion, along with subsequent results that must be sent in order. sendCaptureResults takes a completed descriptor out of the queue, calls `process_capture_result`, and then releases it. The stop function, described later, is a separate path that empties the queue without result callbacks.

The case where a request is accepted normally and needs post-processing.

### <a id="d26-fig-developers-descriptor-ownership"></a>Creation and release of a request descriptor

> Creation and release of a request descriptor  
> Descriptor creation  
> It is stored in the queue with the output information  
> and the Request.  
> 1  
> Accept  
> Descriptor lookup  
> The descriptor found through the cookie waits if  
> post-processing remains.  
> 2  
> Captured  
> Completion mark  
> Once all pending outputs have finished, it is ready  
> for delivery.  
> 3  
> PP done  
> Release after callback  
> The descriptor is released after its result is sent  
> from the head of the queue.  
> 4  
> Deliver  
> The case where a request is accepted normally and needs post-processing.  
> v1 · Accept · Descriptor creation · It is stored in the queue with the output information and the Request.  
> v2 v1 → v2 · Captured · Descriptor lookup · The descriptor found through the cookie waits if post-processing remains. · v1\>v2  
> v3 v2 → v3 · PP done · Completion mark · Once all pending outputs have finished, it is ready for delivery. · v2\>v3  
> v4 v3 → v4 · Deliver · Release after callback · The descriptor is released after its result is sent from the head of the queue. · v3\>v4

## Buffer supply and fence responsibility by stream type

Not every Android output maps one-to-one to a libcamera stream. Direct uses the Android buffer directly for capture, while Internal and Mapped read a captured source and write the result into the Android destination buffer. JPEG becomes Mapped if a non-JPEG configuration of the same size exists, and otherwise becomes Internal with an added NV12 configuration.

If the Direct output that is the source of a Mapped stream is absent from the current request, an internal buffer is borrowed and added to the source libcamera stream. A fence is a signal that indicates when a buffer may be used. The acquire fence of a Direct stream is passed to the Request, and if it remains in the `FrameBuffer` after completion, it is recovered and returned as release_fence.

For the destination fence of Internal and Mapped streams, `CameraStream::process` waits with poll, based on a limit of 300 ms, before queuing the job to the worker. On success it closes the fence, and on failure it returns the remaining fence as release_fence.

| Type | Capture source and destination | Destination fence handling |
| --- | --- | --- |
| Direct | Captures directly into the Android buffer. | Passes it to the Request and recovers any remaining fence. |
| Internal | Reads an internal buffer and writes into the Android buffer. | The adapter waits before post-processing. |
| Mapped | Reads the Direct source, or the internal buffer added in its place, and writes into the Android buffer. | The adapter waits before post-processing. |

## Success and failure paths of JPEG post-processing

When the Request completes normally, the adapter notifies the shutter, builds the result metadata and then starts post-processing. If encoding succeeds, PostProcessorJpeg records the JPEG size information in the destination buffer and adds ANDROID_JPEG_SIZE.

If a failure is detected in finding the source, waiting on the fence, preparing the destination or encoding, the buffer is marked as an error and CAMERA3_MSG_ERROR_BUFFER is notified. A borrowed internal buffer is returned to the pool when fence waiting or destination preparation fails, and when post-processing completion is reported, whether it succeeded or failed. The branch where the source is not found, however, has no call that returns the internal buffer to the pool.

A success status does not guarantee that the JPEG data is intact. On the libjpeg path, jpeg_mem_dest can reallocate different memory when space runs short, so the output is not written into the original buffer. No check that turns this situation into a failure is visible in the current code. The JEA encoder in ChromeOS builds takes a different path and must be checked separately.

Assumes a request whose libcamera Request completed normally.

### Post-processing flow for JPEG output

> Post-processing flow for JPEG output  
> Shutter notification  
> The capture time is reported before the  
> post-processing result.  
> 1  
> Complete  
> Source and destination check  
> The destination fence is awaited and the buffer is  
> prepared.  
> 2  
> Prepare  
> JPEG conversion by the worker  
> The worker thread reads the source and produces the  
> JPEG.  
> 3  
> Encode  
> Buffer status update  
> A detected failure becomes a buffer error, and the  
> descriptor completes when no work remains.  
> 4  
> Notify  
> Assumes a request whose libcamera Request completed normally.  
> v1 · Complete · Shutter notification · The capture time is reported before the post-processing result.  
> v2 v1 → v2 · Prepare · Source and destination check · The destination fence is awaited and the buffer is prepared. · v1\>v2  
> v3 v2 → v3 · Encode · JPEG conversion by the worker · The worker thread reads the source and produces the JPEG. · v2\>v3  
> v4 v3 → v4 · Notify · Buffer status update · A detected failure becomes a buffer error, and the descriptor completes when no work remains. · v3\>v4

## Android result delivery in acceptance order

Suppose request A, which needs JPEG, is accepted, followed by request B, which needs only preview. Even if B completes first, the result of B waits in the queue while post-processing for A remains. The shutter of B, however, is notified when the capture completion of B is processed, so it can arrive before the result of A.

The result also differs with the scope of the error. If the Request does not complete normally, CAMERA3_MSG_ERROR_REQUEST is notified and all output buffers are returned as errors, and neither shutter notification nor post-processing runs on this path.

If one post-processing buffer fails, only that buffer is changed to error and the other buffers keep their own status. The descriptor as a whole is also marked as an error, so partial_result is not set to 1. Both kinds of error result are delivered in queue order.

The case where A and B were accepted in that order and both captures succeeded.

### Waiting order of an earlier-finished request

> Waiting order of an earlier-finished request  
> A then B  
> The two descriptors are queued in acceptance order.  
> 1  
> Accept  
> Shutter and post-processing of A  
> A waits for the JPEG conversion to finish.  
> 2  
> A done  
> Shutter of B  
> B is complete, but its result stays behind A.  
> 3  
> B done  
> Delivery of A and B  
> The result of A is sent, followed by the result of B.  
> 4  
> A end  
> The case where A and B were accepted in that order and both captures  
> succeeded.  
> v1 · Accept · A then B · The two descriptors are queued in acceptance order.  
> v2 v1 → v2 · A done · Shutter and post-processing of A · A waits for the JPEG conversion to finish. · v1\>v2  
> v3 v2 → v3 · B done · Shutter of B · B is complete, but its result stays behind A. · v2\>v3  
> v4 v3 → v4 · A end · Delivery of A and B · The result of A is sent, followed by the result of B. · v3\>v4

## Lifetime risks of post-processing during stop

flush changes the state of a running camera to Flushing and calls stop on camera\_. It does not call `CameraStream::flush`, so the return of flush alone does not establish that all post-processing results have been delivered.

`CameraDevice::stop` is called from close and from new stream configuration. After stopping the camera, it empties descriptors\_ and releases streams\_. The wait for worker termination is part of stream release, and internal buffers are also freed before that wait.

Therefore, if post-processing is running, it may access descriptor information or internal buffers that have already been freed. This is a judgment from reading the code, not a defect reproduced by execution. When changing the shutdown path, check the order of blocking new jobs, finishing running jobs, handling results and releasing descriptors and buffers.

A request newly accepted during Flushing is completed with a request error. No call is visible here that recovers the fence of a Direct buffer from the Request or returns a borrowed internal buffer to the pool, so test these together. The ordinary Request failure path is also a target for checking internal buffer return.

Shows, in code order, the case where stop is called while post-processing work remains.

### Resource release order in stop

> Resource release order in stop  
> Camera stop  
> Calls stop on camera\_.  
> 1  
> 1  
> Descriptor queue clearing  
> Descriptors in the queue are released without result  
> callbacks.  
> 2  
> 2  
> Internal buffer release  
> The stream destructor first cleans up the internal  
> buffers and allocator.  
> 3  
> 3  
> Worker termination wait  
> It then waits for the worker thread to finish while  
> releasing members.  
> 4  
> 4  
> Shows, in code order, the case where stop is called while post-processing  
> work remains.  
> v1 · 1 · Camera stop · Calls stop on camera\_.  
> v2 v1 → v2 · 2 · Descriptor queue clearing · Descriptors in the queue are released without result callbacks. · v1\>v2  
> v3 v2 → v3 · 3 · Internal buffer release · The stream destructor first cleans up the internal buffers and allocator. · v2\>v3  
> v4 v3 → v4 · 4 · Worker termination wait · It then waits for the worker thread to finish while releasing members. · v3\>v4

[Acceptance tests for required Android outputs and JPEG error results](#d8-vendor-android-results) · [Connection notification and acquisition](#doc-13) · [Stream candidates and paths](#doc-16) · [Buffer allocation and registration](#doc-19) · [Fence waiting and reclamation](#doc-20) · [Request submission and completion](#doc-21) · [Request cancellation and reuse](#doc-23)

<a id="doc-27"></a>

For Developers

# IPA Module Loading and the Isolation Boundary

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Device control and image quality calculations based on image statistics are handled by separate modules. IPA stands for `Image Processing Algorithm`, a module that calculates image quality settings from image statistics. A proxy is an object that connects calls between the handler and the IPA. The proxy handles differences between execution modes, so the handler does not need to implement a separate calling method for each mode.

An RkISP1 log may seem to show that an isolated proxy was created, yet IPA initialization can still fail. Check module selection, proxy creation, and successful initialization separately.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Proxy selection branches for RkISP1](#d27-fig-developers-proxy-decision)

## Objects and call boundary from the handler to the IPA

`RkISP1CameraData::loadIPA` requests an IPA and receives a proxy. The handler makes its calls through the proxy, so the proxy handles the difference between in-process and isolated execution. The in-process Threaded proxy requires both module loading and interface creation to succeed. For the separate-process Isolated proxy, validity does not prove that the worker loaded the module. Check initialization separately in both cases.

Open the code at `IPAManager::createIPA` first. Then check `IPAManager::module` and `IPAModule::match`, `IPAManager::isSignatureValid` and the isValid check on the proxy. This list is a reading order, not a guide to extension points.

| Component | Responsibility |
| --- | --- |
| RkISP1 handler | Requests the IPA and handles the initialization result |
| IPAManager | Selects the module and decides the proxy type |
| Proxy | Connects thread calls or interprocess calls |
| IPARkISP1 | Performs initialization and algorithm processing for the hardware and sensor |

## Module search order and name and version matching

Module discovery checks the ELF format, bit width, byte order, `ipaModuleInfo` and its size, the API version and the characters in the name. It does not check `ipaCreate` at this stage, so verify the entry point separately even if the module appears in the list.

Module discovery runs when IPAManager is constructed. The list is built in this order: the order written in `ipa.module_paths`, the build path for an uninstalled run, then IPA_MODULE_DIR. The paths found by each search call are sorted.

RkISP1 looks up the module with the proxy's `T::name()` and the version range 1 to 1. The manager picks the first module that meets the conditions. It does not compare versions with later candidates, and it does not try the next candidate if the proxy for the picked module fails. RkISP1CameraData owns the proxy through a unique_ptr. When an isolated proxy is destroyed, it requests Exit asynchronously if IPC exists. The proxy owns the IPC pipe, and the pipe owns the Process. The Exit request does not confirm process termination.

## <a id="d27-proxy-decision"></a>Threaded or isolated proxy decision from signature verification

Isolation is decided in one place, so the handler does not need to implement a separate calling method for each signature condition. A build without verification support, forced isolation, a file read failure and a verification failure all take the Isolated path.

The Threaded constructor reaches a valid state only if both load and createInterface succeed. init runs on the calling thread and then moves the object to the IPA thread, and the thread is started in start.

Applies when a module with a matching name and version has been found.

### <a id="d27-fig-developers-proxy-decision"></a>Proxy selection branches for RkISP1

> Proxy selection branches for RkISP1  
> Check execution conditions  
> The signature is checked depending on forced isolation  
> and verification support.  
> 1  
> Decide  
> Success · Create Threaded  
> If the signature is valid, the  
> module is loaded in the same  
> process.  
> Else · Create Isolated  
> Under isolation conditions, a  
> separate worker is used.  
> 2  
> Applies when a module with a matching name and version has been found.  
> v1 · Decide · Check execution conditions · The signature is checked depending on forced isolation and verification support.  
> v2 v1 → v2 · Success · Create Threaded · If the signature is valid, the module is loaded in the same process. · v1\>v2  
> v3 v1 → v3 · Else · Create Isolated · Under isolation conditions, a separate worker is used. · v1\>v3

## Return paths for a missing module and failed proxy creation

For RkISP1, first check whether proxy creation succeeded. With no matching module, `createIPA` returns `nullptr` without a separate log. Selecting a module but failing to create its proxy has the same outcome. In either case `loadIPA()` returns `-ENOENT` and the camera for that sensor is not registered. RkISP1 returns `false` from `match` if no createCamera() call returns 0. A call can return 0 even if registration is rejected for a duplicate ID after registerCamera is called, so this result may differ from the actual camera list.

After proxy creation, a negative return from `ipa_->init()` logs `IPA initialization failure`. `loadIPA()` propagates that error and registration for the sensor stops before the camera is added. Even after the initialization check, loading the tuning file can fail. Confirm that `loadIPA()` returns zero, then check actual camera registration.

The isValid result of Isolated does not guarantee that the worker loaded the module successfully. The parent checks only that clone3 succeeded. The worker's initialization failure value is positive while main checks only for negative values, so the successfully initialized log is not sufficient evidence of success either. This was established by static inspection of the template.

There are no shared buffers yet at the IPA creation stage, so a failure here does not lead into a buffer release procedure.

Applies when the worker was created but no response arrives afterward.

### Failure that surfaces after isolated creation

> Failure that surfaces after isolated creation  
> Fork worker process  
> The parent does not yet receive the result of the  
> child's execution or module load.  
> 1  
> Create  
> init request  
> After sending the message, it waits for a synchronous  
> response.  
> 2  
> Call  
> Response timeout  
> When the response wait time elapses, an error is  
> returned.  
> 3  
> 2 s  
> Handle initialization failure  
> RkISP1 records IPA initialization failure.  
> 4  
> Return  
> Applies when the worker was created but no response arrives afterward.  
> v1 · Create · Fork worker process · The parent does not yet receive the result of the child's execution or module load.  
> v2 v1 → v2 · Call · init request · After sending the message, it waits for a synchronous response. · v1\>v2  
> v3 v2 → v3 · 2 s · Response timeout · When the response wait time elapses, an error is returned. · v2\>v3  
> v4 v3 → v4 · Return · Handle initialization failure · RkISP1 records IPA initialization failure. · v3\>v4

### <a id="d27-ipa-diagnostics"></a>Load and isolation log signals

Use Debug logs to identify the selected file and execution mode. `is signed` records that the signature file was opened. Verify signature validation, IPA initialization and camera registration separately. · [Vendor IPA deployment requirements](#d4-vendor-ipa)

The isolated worker starts in new user and network namespaces, so also check that the target environment allows this. This alone does not guarantee a complete sandbox. The worker unsets LIBCAMERA_LOG_FILE unless its value is syslog, so collect standard error in addition to the parent's log file.

| Sign to check | Meaning | Next checks |
| --- | --- | --- |
| loading IPA from | The selected file and execution mode are recorded. | Confirm that it is the expected installation. |
| signature is not valid | Signature verification failed, so the module is to be isolated. | Check the installed signature and the worker. |
| `Failed to get proxy worker path` | The worker to run was not found. | Check the install location and execute permission. |
| IPA initialization failure | IPA initialization failed. | For isolated execution, first look at the `Call timeout!` and `Failed to call init` logs and the worker's standard error, and check that the worker runs and loads `ipaCreate`. Then check the hardware revision, sensor support and tuning file. |

[Object lifetime and deferred deletion](#d12-object-lifetime) · [Import failures and memoryType\_](#d19-dev-import-failure) · [Vendor IPA implementation and deployment](#d4-vendor-ipa)

[Control delays](#doc-28)

[ISP completion conditions](#doc-29)

[Auto Exposure Value Decisions](#doc-30)

[Settings and latency measurement](#doc-14)

<a id="doc-28"></a>

For Developers

# Sensor Control Delays and Frame History

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You change the exposure to brighten the picture, yet the video from around the time you sent the value may look the same. The number of frames before a new value takes effect can vary by control and sensor. RkISP1 queues controls sent by the Image Processing Algorithm module, or IPA, in `DelayedControls`. These include exposure and VBLANK, the number of vertical blanking lines. At each frame start, it selects the values due to be written according to each control's delay and writes them to the sensor.

On the RAW (original sensor image) path, RkISP1 uses the image buffer's device sequence to look up the frame's history if the buffer was not cancelled. On the non-RAW path, it uses the statistics buffer's device sequence if that buffer was not cancelled. It passes the retrieved values to the IPA's `processStats`; if the relevant buffer was cancelled, it skips the lookup and call. Here we follow a single exposure value of 2000.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Write and effect order of exposure 2000 and gain 200](#d28-fig-developers-frame-start-write)

## Pipeline control number, device sequence and history index

All three numbers start near 0 and look alike, but they count different things. The RkISP1 pipeline increments the control number frame_ when it accepts a request, and uses it to tie IPA calls to the frame processing information. It is a separate value from `Request::sequence`, which records the order in which requests are queued to the camera. The device sequence, sequence, arrives with frame-start events and buffers. The history index is the position of a value inside DelayedControls. For example, if an image for control number 5 has device sequence 8, look up the applied control history using 8. Do not form a history index by adding the delay to 5.

frame\_ is not a pure running count of requests. On the non-RAW path, if the sequence of the statistics is greater than or equal to frame\_, frame\_ jumps to one more than sequence. The RAW path has no such correction. The history index also covers the initial-value slot and empty entries, so do not read it as a control number or a device sequence.

The first code to open is `PipelineHandlerRkISP1::createCamera`. It registers gain, exposure and VBLANK with the delay values of the sensor model and connects frameStart of isp\_ to `DelayedControls::applyControls`. HBLANK is not registered, and a control that the device does not expose is left out after an Error log.

| Number | Question it answers |
| --- | --- |
| frame\_ | Which request is this processing for |
| sequence | Which frame of the device is this |
| History index | Which slot of the history holds the value |

## The order in which IPA values enter the history

The IPA emits the setSensorControls signal inside `IPARkISP1::processStats`, which processes the statistics. `RkISP1CameraData::setSensorControls` receives it, does not use the frame argument, and passes only the list to `DelayedControls::push`. The values therefore carry no mark of which request they belong to.

push copies the previous entry, marks each newly received value as updated, meaning it still has to be written, and then increments queueCount\_. If there is an unknown or unregistered control, it returns `false` and does not increment queueCount\_, but the caller does not check this result.

reset creates the starting state. It places the values read from the device at index 0 and sets queueCount\_ to 1 and writeCount\_ to 0. These initial values are not written to the sensor again.

## Frame-start events and sensor write timing

applyControls writes controls with longer delays first and those with shorter delays afterwards. For each control it picks the index obtained by subtracting from writeCount\_ the difference between maxDelay\_ and the delay of that control, and uses 0 if the result is negative. It writes the entry only if it is marked updated.

Take the imx219 exposure delay of 2 and gain delay of 1 as an example. The values are assumed V4L2 codes, and VBLANK is not changed. The initial exposure and gain are 1000 and 100. After the start of sequence 0, push A, which is 2000 and 200. After the start of sequence 1, push B, which is 3000 and 300.

Exposure 2000 is written at sequence 1 and gain 200 at sequence 2. Apply the assumed delays of two frames for exposure and one for gain. Exposure gives `1 + 2 = 3` and gain gives `2 + 1 = 3`. Both are expected to take effect at sequence 3 only if these delays match the sensor.

After writing, writeCount\_ is set to one more than sequence, and if queueCount\_ falls short it is filled with empty pushes. VBLANK can affect the exposure range, so it is written separately before the other values. Conversely, if pushes accumulate faster than frames arrive, values take effect even later.

A calculation from the code assuming imx219 delay values and consecutive sequences, not an observation on a device.

### <a id="d28-fig-developers-frame-start-write"></a>Write and effect order of exposure 2000 and gain 200

> Write and effect order of exposure 2000 and gain 200  
> A queued  
> After start processing, 2000 and 200 wait at index 1.  
> 1  
> Seq 0  
> Exposure write  
> 2000 is written while gain 200 still waits.  
> 2  
> Seq 1  
> Gain write  
> 200 is written, along with exposure 3000 of B.  
> 3  
> Seq 2  
> A due to apply  
> Exposure 2000 and gain 200 line up on the same frame.  
> 4  
> Seq 3  
> A calculation from the code assuming imx219 delay values and consecutive  
> sequences, not an observation on a device.  
> v1 · Seq 0 · A queued · After start processing, 2000 and 200 wait at index 1.  
> v2 v1 → v2 · Seq 1 · Exposure write · 2000 is written while gain 200 still waits. · v1\>v2  
> v3 v2 → v3 · Seq 2 · Gain write · 200 is written, along with exposure 3000 of B. · v2\>v3  
> v4 v3 → v4 · Seq 3 · A due to apply · Exposure 2000 and gain 200 line up on the same frame. · v3\>v4

## <a id="d28-history-read"></a>Reading past values by device sequence

`get()` looks up stored values without reading the sensor again. The index is the device `sequence` minus `maxDelay_`, with negative results clamped to zero. Here `get(2)` returns the initial 1000 and 100, `get(3)` returns A’s 2000 and 200, and `get(4)` returns B’s 3000 and 300.

On the non-RAW path, statBufferReady passes to processStats the values obtained by get with the sequence of the statistics buffer, together with the control number held in the frame member of info. On the RAW path, `imageBufferReady` uses the sequence of the image buffer and puts 0 in bufferId. If that buffer is cancelled, it skips get and processStats and only sets metadataProcessed.

The next place to check is processStats. The values returned by get are in V4L2 units, so exposure is a number of lines and gain is a sensor gain code. `agc::extractControls` of libipa keeps the exposure line count as it is, converts the gain code to a multiplier through `CameraSensorHelper`, and stores both in frameContext.sensor. These are inputs to the AGC calculation, and for a frameContext with compress enabled the gain is multiplied by quantizationGain before being passed in. The exposure and gain carried in the metadata of the Request, however, come from frameContext.agc, not from frameContext.sensor. `AgcAlgorithm::fillMetadata` records as ExposureTime the exposure line count of frameContext.agc multiplied by the line duration, in microseconds, and records as AnalogueGain the gain multiplier of frameContext.agc without applying quantizationGain. This metadata is merged into the Request through metadataReady. These are not measurements from that image. They may match the applied values when controls are stable, but RkISP1 exposure and gain metadata alone cannot establish which frame first reflected a change. The values of request N enter the history, and become due for a sensor write, only after processStats for N sends them through setSensorControls. A mismatch between image brightness and metadata while values are changing can therefore be normal behavior.

## Skipped sequences and the limits of what the history guarantees

The values returned by get are not the result of reading the sensor again. Suppose A and B are pushed back to back after sequence 0 and the next event is sequence 3. Then only exposure 2000 is written, and at the following sequence 4 there is no new value to write. Yet get(5) returns 3000 and 300 of B. The values last requested from the sensor are exposure 2000 and the initial gain 100, so they disagree with the history.

This is the result of tracing the code and was not reproduced on a device. A skip does not lose every value. The problem arises when it passes over a waiting entry marked updated. Pushing the same control again makes it due for writing again.

Restart also needs care. The current RkISP1 calls reset only when the object is created and does not call it again in start or configure. If the device sequence starts over, it may disagree with the remaining indices. This is a risk inferred from the source.

Traced through the code for the case where the event after sequence 0 is 3.

| Condition | What is not guaranteed |
| --- | --- |
| A sequence that is too old or not yet filled | A valid value from the 16-entry circular history |
| setControls failure | Agreement between the history and the sensor values |
| Skipped sequence | The sensor write of waiting values |
| Restart after stop | Correspondence between new sequences and history indices |

### History and sensor requests diverging after skipped sequences

> History and sensor requests diverging after skipped  
> sequences  
> A and B queued  
> After start processing, the two values wait back to  
> back.  
> 1  
> Seq 0  
> A exposure write  
> Only exposure 2000 is written, and B is copied into an  
> empty entry.  
> 2  
> Seq 3  
> Nothing to write  
> The values of B and the gain of A are not requested  
> from the sensor.  
> 3  
> Seq 4  
> History read  
> get returns 3000 and 300 of B.  
> 4  
> Seq 5  
> Traced through the code for the case where the event after sequence 0 is  
> 3.  
> v1 · Seq 0 · A and B queued · After start processing, the two values wait back to back.  
> v2 v1 → v2 · Seq 3 · A exposure write · Only exposure 2000 is written, and B is copied into an empty entry. · v1\>v2  
> v3 v2 → v3 · Seq 4 · Nothing to write · The values of B and the gain of A are not requested from the sensor. · v2\>v3  
> v4 v3 → v4 · Seq 5 · History read · get returns 3000 and 300 of B. · v3\>v4

## Differences from the RPi pipeline

RPi puts ExposureTime, AnalogueGain, FrameDurationLimits, AeEnable, ExposureTimeMode and AnalogueGainMode into the IPA arguments right away, and holds the rest together with the request sequence. Putting them in right away does not mean they take effect on the sensor immediately. Held entries are merged in order once their number is at or below delayContext, and for the same control the later value overwrites the earlier one.

DelayedControls of RPi is a separate implementation from the one RkISP1 uses. push updates the current entry and start calls reset, so the accumulation and restart behavior described above must not be applied to RPi as is. On RPi only, `rpi::ControlListSequence` in the Request metadata gives the request number of the control list that the pipeline treats as just applied. The number follows `Request::sequence`. It is a value the pipeline records from its delay history, not the result of reading the sensor again.

[Verifying sensor control delays in product tests](#d5-vendor-control-delay) · [Sensor modes](#doc-17) · [Request submission and completion](#doc-21) · [IPA module selection and isolation](#doc-27)

[ISP completion conditions](#doc-29)

[Auto Exposure Value Decisions](#doc-30)

<a id="doc-29"></a>

For Developers

# Joining ISP Statistics and Parameters with Request Completion

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The image to be shown on screen has already arrived, but the application is still waiting for the Request representing that capture to complete. On RkISP1's normal non-RAW path, the Request does not complete just because its image buffers finish.

The parameter buffer for the Image Signal Processor, or ISP, must also return. The Image Processing Algorithm module, or IPA, must finish the metadata processing that follows from the statistics. Checking all three conditions for the same Request lets the application distinguish image buffer completion from completion of the whole capture. Which condition is satisfied last depends on the order in which the callbacks arrive.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Processing path of one non-RAW Request](#d29-fig-developers-parameter-to-metadata)

## <a id="d29-why-request-remains"></a>Pending Requests after image buffer completion

The first code to open is `PipelineHandlerRkISP1::tryCompleteRequest`. For non-RAW, all three conditions below must be met. If even one remains, the function returns as is and checks again at the next callback.

The arrival of the statistics buffer is not in itself a completion condition. The parameter buffer and the statistics buffer are internal buffers of the handler, not buffers carried by the Request, so the list of remaining buffers alone does not reveal their state. `paramDequeued` tracks return of the parameter buffer and `metadataProcessed` tracks metadata processing. RAW skips the parameter buffer wait. Normal RAW image completion still needs `metadataReady`, whereas cancellation sets `metadataProcessed` immediately.

| Completion condition | Where the condition is satisfied | Notes |
| --- | --- | --- |
| No buffers remaining in the Request | Image processing that calls completeBuffer | With a dewarper, dewarpBufferReady or cancellation handling |
| paramDequeued is `true` | paramBufferReady | Not checked for RAW |
| metadataProcessed is `true` | metadataReady | Set to `true` immediately on statistics cancellation and RAW image cancellation |

## Path from parameter computation to statistics metadata

Follow one non-RAW Request that does not use the dewarper. queueRequestDevice only creates an RkISP1FrameInfo and requests computeParams. It does not yet queue the image buffers to the device.

When paramsComputed returns, the parameter buffer, statistics buffer and image buffers are queued in turn. If queuing the parameter buffer fails, the function logs an error and returns, so the later buffers are not queued either, and this function has no call that cancels the Request. The return values from queuing the statistics buffer and the image buffers are not checked.

Normal returns are assumed, and the arrival order between device callbacks is not fixed.

### <a id="d29-fig-developers-parameter-to-metadata"></a>Processing path of one non-RAW Request

> Processing path of one non-RAW Request  
> Parameter computation requested  
> None of the three completion conditions is satisfied  
> yet.  
> 1  
> Submit  
> Buffers queued to the device  
> Receiving paramsComputed does not change any  
> completion condition.  
> 2  
> Computed  
> Statistics processing requested  
> statBufferReady requests processStats and waits for  
> metadataReady.  
> 3  
> Stats in  
> IPA metadata merged  
> metadataReady sets metadataProcessed to `true`.  
> 4  
> Result  
> Normal returns are assumed, and the arrival order between device  
> callbacks is not fixed.  
> v1 · Submit · Parameter computation requested · None of the three completion conditions is satisfied yet.  
> v2 v1 → v2 · Computed · Buffers queued to the device · Receiving paramsComputed does not change any completion condition. · v1\>v2  
> v3 v2 → v3 · Stats in · Statistics processing requested · statBufferReady requests processStats and waits for metadataReady. · v2\>v3  
> v4 v3 → v4 · Result · IPA metadata merged · metadataReady sets metadataProcessed to `true`. · v3\>v4

## Completion conditions and the RAW and dewarper branches

RAW uses neither the parameter buffer nor the statistics buffer. For a normal image, `imageBufferReady` requests processStats with bufferId 0, so metadataReady is still required after the image buffer has been completed. If the image is cancelled, metadataProcessed is set to `true` immediately.

With a dewarper, the ISP output is an internal buffer, and the application buffer is completed in dewarpBufferReady. If the input image was cancelled or queuing to the dewarper fails, cancelDewarpRequest completes the main stream buffer as cancelled, but the remaining conditions are still required.

| Path | Where the application buffer finishes | Results also awaited |
| --- | --- | --- |
| Non-RAW | `imageBufferReady` | Parameter return and metadata processing |
| RAW | `imageBufferReady` | Metadata processing |
| Non-RAW with dewarper | dewarpBufferReady or cancelDewarpRequest | Parameter return and metadata processing |

## Completion join across different arrival orders

If the image finishes first, its buffer is removed from the list of remaining buffers. If the parameter return or the metadata comes first, it is kept in the state of RkISP1FrameInfo. The metadata may therefore be last, or the image buffer or the parameter return may be last after the metadata has arrived first.

Once all three conditions are met, the frameInfo\_ entry is erased to reclaim the internal buffers, and then `completeRequest` is called. This order appears intended to let the next Request reuse the internal buffers, but that explanation is inferred from the code.

A late callback that cannot find its entry after release goes into the Fatal log path. However, internal buffers are reused, so not every late or duplicate callback can be assumed to be detected. The join also does not check whether the device sequences of the image and the statistics are the same.

One possible order for non-RAW without the dewarper is assumed.

### Join case where the parameter return is last

> Join case where the parameter return is last  
> Image buffer completes  
> No buffers remain, but both states are `false`.  
> 1  
> First  
> Statistics buffer arrives  
> It only requests processStats, and the states are  
> unchanged.  
> 2  
> Second  
> IPA metadata arrives  
> Only metadataProcessed becomes `true`, so the Request  
> still remains.  
> 3  
> Third  
> Parameter buffer returns  
> paramDequeued becomes `true` and all conditions are  
> satisfied.  
> 4  
> Fourth  
> One possible order for non-RAW without the dewarper is assumed.  
> v1 · First · Image buffer completes · No buffers remain, but both states are `false`.  
> v2 v1 → v2 · Second · Statistics buffer arrives · It only requests processStats, and the states are unchanged. · v1\>v2  
> v3 v2 → v3 · Third · IPA metadata arrives · Only metadataProcessed becomes `true`, so the Request still remains. · v2\>v3  
> v4 v3 → v4 · Fourth · Parameter buffer returns · paramDequeued becomes `true` and all conditions are satisfied. · v3\>v4

## Cancelled results and results that never arrive

A result that returns in a cancelled state can satisfy a condition, but a result that never arrives cannot. paramBufferReady does not check the status, so it sets paramDequeued to `true` for a cancelled return as well.

If the statistics buffer is `FrameCancelled`, metadataProcessed is set to `true` without going through the IPA. If all application image buffers are normal, the Request can become RequestComplete even without IPA metadata, so the completion status must not be read as a guarantee that the metadata is valid.

`stopDevice` has no code that directly cancels remaining Requests, and it checks with ASSERT that `queuedRequests_` is empty. A Request can remain if a result needed for a completion condition never arrives, for example after a failure to queue the parameter buffer, a missing paramsComputed or a missing metadataReady. In that state `stop()` is not a means of recovery, and in a build with assertions enabled it can end in an assertion failure. This is inferred from the code and has not been observed on real hardware. This chapter has not verified whether IPA results still in progress at stop time are delivered or discarded, or how stream shutdown returns the buffers. It therefore does not guarantee that stopping is safe at every point in time.

| Result received | Effect on conditions | Caution |
| --- | --- | --- |
| Cancelled image buffer | Completes the buffer and marks the Request as cancelled | The other non-RAW conditions remain |
| Cancelled parameter buffer | Sets paramDequeued to `true` | No status check |
| Cancelled statistics buffer | Sets metadataProcessed to `true` | No IPA call |
| Result that has not arrived | The corresponding condition remains | Do not assume automatic cancellation |

## Timeout scope and what is not guaranteed

The 300ms in `PipelineHandler::queueRequest` applies to the preparation stage before device submission, and a timer is created only when waiting on a Fence. The code examined has no timer that watches the image buffers, parameter buffer, statistics buffer or IPA results after submission.

If all three conditions are met but the app has no notification, check the head Request on the same camera. Ordered emission can hold later notifications behind it. At RkISP1’s four-Request device limit, further submissions also stop. Delay from a silent IPA is inferred from code and has not been reproduced on hardware. · [Why the head Request holds up notifications](#d21-order)

A situation is assumed in which the IPA metadata for the head Request never arrives.

### Delay propagation from the head Request

> Delay propagation from the head Request  
> Head result missing  
> The head Request stays in the `Pending` state.  
> 1  
> Start  
> Later conditions met  
> Later Requests are processed as complete but wait to  
> be reported to the application.  
> 2  
> Later  
> Device submission stalls  
> When the remaining entries reach 4, no more waiting  
> Requests are submitted.  
> 3  
> Limit  
> A situation is assumed in which the IPA metadata for the head Request  
> never arrives.  
> v1 · Start · Head result missing · The head Request stays in the `Pending` state.  
> v2 v1 → v2 · Later · Later conditions met · Later Requests are processed as complete but wait to be reported to the application. · v1\>v2  
> v3 v2 → v3 · Limit · Device submission stalls · When the remaining entries reach 4, no more waiting Requests are submitted. · v2\>v3

## Code reading to narrow down a stuck Request

First check whether the Request in question is the head Request. Then find which of the tryCompleteRequest conditions remains, and trace back to the callback that satisfies it.

If not even the image has arrived, also check the log for a queuing failure in paramsComputed. It has not been verified whether there are regression tests for missing statistics or an unresponsive IPA.

| Remaining condition | Next place to check | What to distinguish |
| --- | --- | --- |
| Application buffer | `imageBufferReady`, dewarpBufferReady | Device return and dewarper return |
| paramDequeued | paramBufferReady | Whether the parameter buffer has returned |
| metadataProcessed | statBufferReady, processStats, metadataReady | Where the break is among statistics arrival, IPA request and result return |

[Result obligations of a vendor IPA and completion checks](#d4-vendor-ipa-results) · [Request submission and completion](#doc-21) · [Request cancellation and reuse](#doc-23) · [IPA module selection and isolation](#doc-27) · [Control delays](#doc-28)

[Auto Exposure Value Decisions](#doc-30)

<a id="doc-30"></a>

For Developers

# Auto Exposure Value Decisions and Transitions

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Brightness can still change after you lock exposure time during automatic capture. In RkISP1, AGC uses image statistics to calculate whichever controls remain automatic. Exposure time is how long the sensor collects light. Analogue gain is the factor by which the sensor signal is amplified.

In RkISP1, the auto-exposure algorithm, AGC, keeps automatic values across requests in `activeState`, while `prepare` selects values for the current capture in the per-request `frameContext`. When `processStats` later calculates new automatic values from image statistics, values in already prepared requests do not change, and a subsequent `prepare` can use the new values. However, the per-request record alone does not establish which frame received those values at the sensor.

If you set only `ExposureTimeMode` to `Manual` and leave `AnalogueGainMode` on `Auto`, AGC keeps adjusting gain. Follow one Request to see when the app’s settings and the values calculated by AGC are used. Manual exposure time is converted to lines and constrained by the frame duration limits. Automatic updates require a non-RAW capture with AGC enabled and valid statistics. Missing AE or histogram data leaves the previous automatic value in place. Cancellation of the statistics buffer skips `processStats` entirely.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Creation and Use Points of Exposure Values](#d30-fig-developers-request-value-path)

## Value Path of One Request

AGC takes as inputs the AE means and histogram, the sensor exposure and gain obtained from DelayedControls, and the controls of the Request. In non-RAW processing, queueRequestDevice calls `queueRequest` and then computeParams for one Request. The exposure and gain of the current frame are therefore decided in prepare before the statistics arrive.

The auto values newly computed by processStats are stored in activeState. The setControls in the same call sends the values already decided in the corresponding frameContext, not the new ones. If several Requests were queued in advance, the new calculation is not reflected in the Requests prepared earlier.

The case where valid statistics arrive in a non-RAW configuration with Agc active.

### <a id="d30-fig-developers-request-value-path"></a>Creation and Use Points of Exposure Values

> Creation and Use Points of Exposure Values  
> Control state recording  
> `queueRequest` applies the modes and manual values.  
> 1  
> Intake  
> Current value finalization  
> prepare fills the auto items with the auto values in  
> activeState.  
> 2  
> Prepare  
> Auto state update  
> processStats computes the next values and sends the  
> current values to metadata and sensor controls.  
> 3  
> Stats  
> Updated value use  
> A prepare that runs afterward reads the new auto  
> values.  
> 4  
> Later  
> The case where valid statistics arrive in a non-RAW configuration with  
> Agc active.  
> v1 · Intake · Control state recording · `queueRequest` applies the modes and manual values.  
> v2 v1 → v2 · Prepare · Current value finalization · prepare fills the auto items with the auto values in activeState. · v1\>v2  
> v3 v2 → v3 · Stats · Auto state update · processStats computes the next values and sends the current values to metadata and sensor controls. · v2\>v3  
> v4 v3 → v4 · Later · Updated value use · A prepare that runs afterward reads the new auto values. · v3\>v4

## Helper and Tuning Prerequisites

`CameraSensorHelper` converts the sensor gain code into an actual multiplier and, on output, converts the multiplier back into a code. The RkISP1 IPA returns `-ENODEV` at initialization if it cannot create the helper. Although libipa has an AgcMSV branch for a missing helper, this initialization never reaches it. If the helper exists and only the exposure margin value is missing, a warning is logged and 4 lines are used.

Initialization fails if the tuning file cannot be opened or parsed, if version is not 1, or if the algorithms entry is missing. If not a single metering mode can be read, matrix weights are used by default. The description in this chapter assumes a configuration with Agc active in tuning and does not cover the behavior of configurations where Agc is absent or disabled.

## Mode Selection and Manual Value Acceptance

`queueRequest` of AgcAlgorithm does not read AeEnable directly. Before that, `Camera::patchControlList` converts AeEnable into ExposureTimeMode and AnalogueGainMode. It fills in only modes that the camera advertises, and if the same Request has a directly specified mode, that mode is kept.

ExposureTime and AnalogueGain are stored only when the corresponding item is Manual. If a mode transition and a value are put in the same Request, that value is used immediately. A value sent in the Auto state is ignored and is not kept for later either. The manual exposure time is converted into a line count and then limited to fit the frame duration range.

## Decision Owners with One Side Manual

The exposure and gain modes are independent of each other. When processing statistics, AGC sets the upper and lower limits of a manual item to the same value and decides only the auto items within the sensor or frame duration range.

So even with the exposure time fixed, the gain can move as the scene changes. If the application must decide both values that determine brightness, set both modes to Manual together.

| Mode combination | Exposure time | Analogue gain |
| --- | --- | --- |
| Both Auto | AGC | AGC |
| Only exposure Manual | Application manual state | AGC |
| Only gain Manual | AGC | Application manual state |
| Both Manual | Application manual state | Application manual state |

## Initial Values and Transitions without Values

The initial values of the manual state are the sensor default for exposure and the sensor minimum multiplier for gain. Do not assume they equal the advertised AnalogueGain default. A configuration that does not allow auto starts in manual from these initial values.

When switching from Auto to Manual without giving a value, a transition flag is recorded, and prepare copies the auto values at that point into the manual values. If the switch happens in the first Request and no statistics have been processed yet, the copied values are also the initial values. There is no guarantee that they match the metadata the application last received.

A non-RAW Request that changes only the mode from the auto state without supplying manual values.

### Value Copy in a Manual Transition without Values

> Value Copy in a Manual Transition without Values  
> Transition flag recording  
> `queueRequest` records in frameContext that this is a  
> transition without values.  
> 1  
> Intake  
> Auto value copy  
> prepare writes the current auto values to the manual  
> state and the current frame.  
> 2  
> Prepare  
> Manual value retention  
> Following Requests use the copied values until new  
> values are given.  
> 3  
> Next  
> A non-RAW Request that changes only the mode from the auto state  
> without supplying manual values.  
> v1 · Intake · Transition flag recording · `queueRequest` records in frameContext that this is a transition without values.  
> v2 v1 → v2 · Prepare · Auto value copy · prepare writes the current auto values to the manual state and the current frame. · v1\>v2  
> v3 v2 → v3 · Next · Manual value retention · Following Requests use the copied values until new values are given. · v2\>v3

## Starting Values on Return to Auto

No code copies the manual values into the auto state when returning from Manual to Auto. prepare reads the auto values in activeState. These values are updated while statistics are processed under the manual limits.

If the statistics of the manual interval have not been processed yet, the control contract of starting from the last manual value may not hold. Because the IPA stop clears only frameContext, the modes and values in activeState remain after a restart without reconfigure. A first Request does not always mean initial values.

The case where a non-RAW session that was capturing in manual specifies Auto.

### State Dependency on Return to Auto

> State Dependency on Return to Auto  
> Check statistics  
> `Valid` statistics processed under manual limits update  
> auto values; otherwise, previous values remain.  
> 1  
> Manual  
> Record auto mode  
> `queueRequest` does not move manual values into the auto  
> state.  
> 2  
> Intake  
> Use stored values  
> prepare uses the auto values as updated up to that  
> point.  
> 3  
> Prepare  
> The case where a non-RAW session that was capturing in manual specifies  
> Auto.  
> v1 · Manual · Check statistics · `Valid` statistics processed under manual limits update auto values; otherwise, previous values remain.  
> v2 v1 → v2 · Intake · Record auto mode · `queueRequest` does not move manual values into the auto state. · v1\>v2  
> v3 v2 → v3 · Prepare · Use stored values · prepare uses the auto values as updated up to that point. · v2\>v3

## Gaps between Control Contract and Implementation

The control definitions describe the meaning an application can expect, while the AGC code determines the actual behavior of RkISP1. Points where the two descriptions diverge must be checked separately in product testing.

AgcAlgorithm places the manual gain in frameContext without range limiting it or aligning it to sensor code units. Because the sensor receives the code converted by the helper, the requested multiplier and the sensor multiplier can differ.

| Item | Control contract | Current implementation |
| --- | --- | --- |
| Metadata exposure values | Values applied to the sensor | Values decided in frameContext |
| Return to auto | Start from the last manual value | Use of the stored auto state |
| AeState | AGC state report | Not set in libipa metadata |

## Statistics Gaps and Missing Calls

If processStats is called but the AE or histogram statistics are missing, no new auto values are computed and the previous auto state is kept. Frame duration handling, metadata writing, and sensor control delivery continue.

A cancelled statistics buffer is a different case. statBufferReady only marks metadataProcessed and does not call processStats. The Request can satisfy its completion conditions, but do not assume that AGC metadata is present.

| Situation | Auto state | AGC metadata and sensor delivery |
| --- | --- | --- |
| `Valid` statistics | Newly computed | Performed |
| Missing statistics items | Previous values kept | Performed |
| Statistics buffer cancellation | No update | Call missing |

## Interpretation Limits of Exposure Metadata

ExposureTime and AnalogueGain in metadata are written from the AGC values in frameContext. The values read from DelayedControls and placed in the sensor field of frameContext are inputs to the AGC calculation and are not the source of these two metadata items. Sensor application therefore cannot be confirmed from metadata alone.

In configurations that support compression, quantizationGain is also applied to the ISP, so AnalogueGain must not be read as the gain of the whole image. In addition, the frame number passed to setControls cannot yet be taken to fully account for the sensor delay, so do not determine from this number alone which frame the values apply to.

## Manual Restrictions in RAW Sessions

A RAW session does not allow auto control and advertises only Manual for both modes. `queueRequest` puts the manual state into frameContext, and queueRequestDevice does not call computeParams.

When a video buffer that is not cancelled arrives, processStats is called without statistics to handle frame duration, metadata, and sensor controls. If the video buffer is cancelled, this call does not happen either. Do not carry over auto behavior test results from non-RAW sessions to RAW sessions.

[ISP Support Scope and Exposure and Gain Transition Tests](#d5-vendor-exposure-tests) · [Sensor modes](#doc-17) · [IPA module selection and isolation](#doc-27) · [Control delays](#doc-28) · [ISP completion conditions](#doc-29)

<a id="doc-31"></a>

For Developers

# GStreamer Caps and Stream Renegotiation

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Downstream means the elements later in the pipeline that receive video. Caps describe conditions such as video format and size. Video may still fail to appear even after downstream says it can accept the caps. The acceptance query is only one step. Caps delivery, buffer preparation, camera start, submission of a Request representing one capture, and frame delivery still follow.

A pad is a connection point of a GStreamer element. A peer pad is the pad connected at the opposite end. A pool prepares buffers in advance, lends them out, and takes them back. `libcamerasrc` assigns one stream to each source pad and queries the peer's caps. After configuring the camera, it submits the pool's buffers in a Request. Stride, the byte distance between the start of one image row and the next, is another value to examine. Runtime renegotiation uses the same negotiation function, but the path after a failure differs from that of the initial negotiation.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Negotiation order for an adjusted configuration](#d31-fig-developers-adjusted-result-acceptance)

## Conversion between caps and stream configuration

The center of negotiation is gst_libcamera_src_negotiate. For each pad, it builds supported candidates with gst_libcamera_stream_formats_to_caps and calls gst_pad_peer_query_caps with them as the filter. If the result is empty, negotiation fails. If there are candidates, gst_libcamera_configure_stream_from_caps picks one and transfers it into a `StreamConfiguration`.

For size, it picks the value close to the default configuration, but a candidate with fixed width and height, if present, is used before range candidates. Closeness is calculated as the product of the width difference and the height difference, so the difference is 0 even when only one dimension matches. If the desired size is clear, it is better to specify both width and height in the downstream caps.

Format names must not be copied over as they are either. For example, RGB in GStreamer corresponds to BGR888 in libcamera. The frame rate is read from the first structure in each pad's caps; if the fraction field is absent, 30fps is used. With multiple pads, the value of the last processed pad remains. If FrameDurationLimits is unsupported, a warning is issued and that control setting is skipped; if supported, it is limited to the time range.

| caps field | Mapped setting |
| --- | --- |
| format | `pixelFormat` |
| width and height | size |
| colorimetry | colorSpace |
| framerate | FrameDurationLimits control |

## Applying adjusted results and caps acceptance

Even if downstream requests 1280x720, validate may adjust it to a different size. If only the size changes, to 1280x960 for instance, and the number of stream configurations stays the same, the status is `Adjusted`, and the element leaves an info message and then calls `Camera::configure` with the adjusted configuration. If the status is `Invalid` or the configure call fails, negotiation ends there. The exception is that an `Adjusted` result may also come from validate removing stream configurations, which reduces their number. The element compares the configuration count with the pad count by an assert right after the initial generateConfiguration, and after configure succeeds it does not check the count again but accesses one configuration per pad. If there are fewer configurations than pads, this is an out-of-range access with undefined behaviour, so normal error reporting such as a negotiation failure return or a bus error cannot be guaranteed. Therefore support only combinations in which the number of outputs the product requires is preserved after validate, and confirm on the product that video with allowed caps keeps arriving on all pads.

gst_pad_peer_query_accept_caps is called only when the status is `Adjusted`. At this point the camera configuration has already been applied, so a rejection by downstream cannot be taken to mean that the camera returns to the previous configuration. With multiple pads, a later pad may also fail after new caps have been delivered to an earlier pad.

Even after the query passes, gst_pad_push_event, allocator creation and preparation of any required copy pool remain. If any one of them fails, the negotiation function returns `false`.

The case where the validate result is `Adjusted`.

### <a id="d31-fig-developers-adjusted-result-acceptance"></a>Negotiation order for an adjusted configuration

> Negotiation order for an adjusted configuration  
> Candidate adjustment  
> validate changes some requested values.  
> 1  
> Validate  
> Camera configuration  
> `Camera::configure` applies the adjusted configuration.  
> 2  
> Apply  
> Pad acceptance  
> Query each pad for acceptance. A later pad may reject  
> after an earlier pad has received the event.  
> 3  
> Query  
> caps event delivery  
> Immediately after acceptance, send new caps to that  
> pad, then repeat the query and delivery for the next  
> pad.  
> 4  
> Send  
> Buffer and pool setup  
> Allocation must succeed for negotiation to finish.  
> 5  
> Allocate  
> The case where the validate result is `Adjusted`.  
> v1 · Validate · Candidate adjustment · validate changes some requested values.  
> v2 v1 → v2 · Apply · Camera configuration · `Camera::configure` applies the adjusted configuration. · v1\>v2  
> v3 v2 → v3 · Query · Pad acceptance · Query each pad for acceptance. A later pad may reject after an earlier pad has received the event. · v2\>v3  
> v4 v3 → v4 · Send · caps event delivery · Immediately after acceptance, send new caps to that pad, then repeat the query and delivery for the next pad. · v3\>v4  
> v5 v4 → v5 · Allocate · Buffer and pool setup · Allocation must succeed for negotiation to finish. · v4\>v5

## Runtime renegotiation and failure reporting

The streaming task checks for a pad's renegotiation request with gst_pad_check_reconfigure. Even when there is a request, it does not stop the camera right away. It queries the peer with the current caps as the filter, and only when the result is empty or its first structure differs from the current one does it perform `Camera::stop`, clearRequests and renegotiation in turn.

If the initial negotiation fails, it empties initControls\_, reports an error, stops the task and returns. A runtime failure also calls GST_ELEMENT_FLOW_ERROR and gst_task_stop, but there is no return. gst_task_stop does not end the function that is currently running, so the same iteration goes on to `Camera::start`, request submission and completed request processing.

The return value of `Camera::start` is not checked here. The fact that it was called therefore must not be taken to mean that the camera has restarted. An application that receives the error must decide whether to take down the pipeline or change the conditions and build it again.

There is a separate path for when the result of pushing a buffer downstream is NOT_NEGOTIATED. If at least one pad has the renegotiation mark, the condition above is checked again in a later iteration. If none has the mark, the task stops, and this branch itself does not post an element error message.

The case where the negotiation function returns `false` at runtime.

| Behavior after failure | Initial negotiation | Runtime renegotiation |
| --- | --- | --- |
| Error report and task stop calls | Performed | Performed |
| Immediate function return | Return | Does not return |
| Camera start in the same flow | Not called | Called |

### Same iteration after renegotiation failure

> Same iteration after renegotiation failure  
> Capture stop  
> The camera is stopped and the completion queue is  
> emptied.  
> 1  
> Stop  
> Error and stop request  
> The error is reported and a task stop is requested.  
> 2  
> Failure  
> Camera start call  
> The return value is not checked.  
> 3  
> Start  
> Request creation and submission  
> The task function keeps running.  
> 4  
> Submit  
> The case where the negotiation function returns `false` at runtime.  
> v1 · Stop · Capture stop · The camera is stopped and the completion queue is emptied.  
> v2 v1 → v2 · Failure · Error and stop request · The error is reported and a task stop is requested. · v1\>v2  
> v3 v2 → v3 · Start · Camera start call · The return value is not checked. · v2\>v3  
> v4 v3 → v4 · Submit · Request creation and submission · The task function keeps running. · v3\>v4

## Buffer pools and request submission

`GstLibcameraSrcState::queueRequest` creates a Request with createRequest and hands it to a RequestWrap. It then obtains a buffer from the pool of every pad and adds it. If even one cannot be obtained, it returns `-ENOBUFS`, and as the RequestWrap is destroyed, it releases the references of the buffers already added and cleans up the Request as well. The task may wait until a buffer return signal or the completion of another request wakes it again.

If Request creation fails, the `-ENOMEM` branch reports a resource error, stops the task and returns immediately. createRequest is also allowed in the `Configured` state, but `Camera::queueRequest` requires the `Running` state. Successful creation therefore does not mean successful submission.

The element also does not check the return value of `Camera::queueRequest`, puts the RequestWrap into the queue and returns 0. If submission is rejected, there is no basis for expecting a completion signal for that Request, and the buffers it holds may stay tied up in the queue. When there is no video, check both submission rejections and completion signals in the libcamera log.

When a normally submitted request completes, processRequest sends the buffers downstream. If downstream does not support video meta and the `stride` differs, they are first copied into buffers from a separate pool.

The case where buffers were obtained for some pads and then the next pad failed.

### Request cleanup on buffer shortage

> Request cleanup on buffer shortage  
> Request creation  
> RequestWrap owns the Request.  
> 1  
> Create  
> Per-pad buffer acquisition  
> Obtained buffers are added to the Request in turn.  
> 2  
> Acquire  
> Pool acquisition abort  
> It returns `-ENOBUFS` and does not submit.  
> 3  
> Failure  
> Held resource release  
> The references of the added buffers and the Request  
> are cleaned up.  
> 4  
> Cleanup  
> Next signal wait  
> A return or completion signal wakes the task again.  
> 5  
> Wait  
> The case where buffers were obtained for some pads and then the next pad  
> failed.  
> v1 · Create · Request creation · RequestWrap owns the Request.  
> v2 v1 → v2 · Acquire · Per-pad buffer acquisition · Obtained buffers are added to the Request in turn. · v1\>v2  
> v3 v2 → v3 · Failure · Pool acquisition abort · It returns `-ENOBUFS` and does not submit. · v2\>v3  
> v4 v3 → v4 · Cleanup · Held resource release · The references of the added buffers and the Request are cleaned up. · v3\>v4  
> v5 v4 → v5 · Wait · Next signal wait · A return or completion signal wakes the task again. · v4\>v5

[GStreamer output combination and renegotiation tests](#d6-vendor-gst-test) · [Stream candidates and paths](#doc-16) · [Request submission and completion](#doc-21) · [Request cancellation and reuse](#doc-23) · [Reconfiguration failure](#doc-24)

[GStreamer sample lifetime](#doc-32)

<a id="doc-32"></a>

For Developers

# Lifetime of Memory Held by GStreamer Samples

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Frame memory can remain after an app keeps one sample and brings libcamerasrc down to the NULL state. This is because the buffer allocation objects underneath are also kept alive while a GstMemory attached to the sample references the allocator. The NULL transition therefore cannot be treated as the point of memory reclamation, and whether the pixels can still be read after the transition must be checked separately.

[Configuration and Request Lifetimes](#d1-fig-objects) · [GstBuffer pointer handoff across a Request](#d32-fig-developers-cookie-buffer-handoff)

## Source Memory Lifetime with Sample Retention and Copying

First, distinguish which memory the retained sample points to. A sample points to a GstBuffer that holds the video data, and the buffer links one or more GstMemory objects. On the original path, this memory is the planes of a camera frame allocated by libcamerasrc.

On the separate copy path, `processRequest()` copies the frame into a buffer from the video pool. It then immediately releases the reference to the original GstBuffer and sends the copy downstream. In this case, even if the app retains the copy, that copy does not hold on to the original frame.

The video pool is created when the `stride` of the camera differs from that of GstVideoInfo, the format is not ENCODED, and downstream support for video meta is not confirmed. No property that lets the app directly choose whether to copy has been confirmed. The rules by which a sample references a buffer are GStreamer behavior, so they must be checked in the version in use.

| Delivery path | Memory received downstream | References to the original frame |
| --- | --- | --- |
| Original | GstMemory wrapping the camera planes | They remain while the receiver holds it. |
| Separate copy | Memory of a video pool buffer | The source releases the original buffer after copying. |

## GstBuffer Handoff through the Cookie

The cookie is used to find which GstBuffer to push out when a request has completed. `attachBuffer()` of RequestWrap, called from `queueRequest()`, adds the `FrameBuffer` to the Request and stores the GstBuffer pointer in the cookie. After completion, `processRequest()` takes out the pointer with `detachBuffer()` and changes the cookie to 0.

qdata differs in direction and role. The cookie finds the GstBuffer from a `FrameBuffer`, while qdata finds, from a GstMemory, the FrameWrap that manages that plane. `attachBuffer()` obtains the `FrameBuffer` through the qdata of the first GstMemory.

A cancelled request, or a request that could not be submitted because of a buffer shortage, does not reach `detachBuffer()`. In this case, the RequestWrap destructor releases the reference to the GstBuffer remaining in the cookie.

The case in which a request is submitted and completes normally.

### <a id="d32-fig-developers-cookie-buffer-handoff"></a>GstBuffer pointer handoff across a Request

> GstBuffer pointer handoff across a Request  
> Buffer taken from the pool  
> The memory of all planes of the frame is attached to  
> the GstBuffer.  
> 1  
> Acquire  
> attachBuffer call  
> The cookie holds the GstBuffer pointer.  
> 2  
> Prequeue  
> `requestCompleted` handling  
> The RequestWrap moves to the completed queue.  
> 3  
> Complete  
> detachBuffer call  
> The pointer is taken over and the cookie is changed to  
> 0.  
> 4  
> Process  
> The case in which a request is submitted and completes normally.  
> v1 · Acquire · Buffer taken from the pool · The memory of all planes of the frame is attached to the GstBuffer.  
> v2 v1 → v2 · Prequeue · attachBuffer call · The cookie holds the GstBuffer pointer. · v1\>v2  
> v3 v2 → v3 · Complete · `requestCompleted` handling · The RequestWrap moves to the completed queue. · v2\>v3  
> v4 v3 → v4 · Process · detachBuffer call · The pointer is taken over and the cookie is changed to 0. · v3\>v4

## Pool and Allocator References and Plane Return

`gst_libcamera_allocator_new()` creates a FrameWrap for each `FrameBuffer` of a stream. FrameWrap creates a GstMemory for each plane, and because DONT_CLOSE is specified, these memory objects do not close the fd. `gst_libcamera_allocator_prepare_buffer()` increases the outstanding count and the allocator reference by one each time it attaches a memory to a GstBuffer.

When the last reference to a GstMemory is released, `gst_libcamera_allocator_release()` revives the object and drops an allocator reference. If only one is returned in a two-plane frame, the FrameWrap is still in use. Both must be returned before it goes back to the FrameWrap queue of the allocator.

The queue of GstLibcameraPool separately holds the shell objects called GstBuffer. When a buffer is returned to the pool, reset_buffer detaches all memory. Even if the shell comes back, the frame cannot be reused while another reference holds on to a GstMemory. The return of a FrameWrap to its queue is also only readiness for reuse, not actual release of memory.

The case in which the original frame has two planes and their last references are released one after the other.

### Return of a two-plane frame

> Return of a two-plane frame  
> Two memories linked  
> There are two outstanding planes.  
> 1  
> Attach  
> End of references to one memory  
> One remains, so the FrameWrap does not go to the  
> queue.  
> 2  
> Return 1  
> End of the remaining references  
> The FrameWrap goes back to the queue and can be used  
> again.  
> 3  
> Return 2  
> The case in which the original frame has two planes and their last  
> references are released one after the other.  
> v1 · Attach · Two memories linked · There are two outstanding planes.  
> v2 v1 → v2 · Return 1 · End of references to one memory · One remains, so the FrameWrap does not go to the queue. · v1\>v2  
> v3 v2 → v3 · Return 2 · End of the remaining references · The FrameWrap goes back to the queue and can be used again. · v2\>v3

## Memory Retention after NULL and Test Limits

`gst_libcamera_src_task_leave()`, which runs on leaving the streaming task, stops the camera, empties the completed queue, and then releases the pools of the pads and the allocator reference of the source element. The allocator reference left by the memory of a sample is separate from this cleanup. The allocator keeps its `FrameBufferAllocator` and `CameraManager` references, and `FrameBufferAllocator` keeps a Camera reference.

When the last reference to the allocator ends, dispose deletes the FrameWraps in the queues. The following finalize deletes `FrameBufferAllocator` and lastly deletes the `CameraManager` reference.

gstreamer_memory_lifetime_test transitions to NULL while holding a sample and then checks that there is no crash when it is released in `cleanup()`. It does not map or read pixels after the transition and does not measure the amount reclaimed. The default ASan options of the test helper also turn off leak detection. Read safety, pixel preservation, and memory reclamation are not confirmed by this test alone.

The case in which a sample holding original memory becomes the last user of the allocator.

### Shutdown order with a retained sample

> Shutdown order with a retained sample  
> Source element cleanup  
> The memory of the sample continues to reference the  
> allocator.  
> 1  
> NULL  
> End of the last sample reference  
> The memory is returned if there is no other holder.  
> 2  
> Unref  
> Allocator dispose  
> The FrameWraps in the queues are deleted.  
> 3  
> Dispose  
> Allocator finalize  
> The manager reference is deleted after the buffer  
> allocator.  
> 4  
> Finalize  
> The case in which a sample holding original memory becomes the last user  
> of the allocator.  
> v1 · NULL · Source element cleanup · The memory of the sample continues to reference the allocator.  
> v2 v1 → v2 · Unref · End of the last sample reference · The memory is returned if there is no other holder. · v1\>v2  
> v3 v2 → v3 · Dispose · Allocator dispose · The FrameWraps in the queues are deleted. · v2\>v3  
> v4 v3 → v4 · Finalize · Allocator finalize · The manager reference is deleted after the buffer allocator. · v3\>v4

[GStreamer Sample Retention, Copy Choice, and Memory Reclamation Tests](#d7-vendor-sample-retention) · [Buffer allocation and registration](#doc-19) · [Request cancellation and reuse](#doc-23) · [GStreamer renegotiation](#doc-31)
