# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Using libcamera's public examples, this document explains how a camera is discovered, configured, and returns a Frame, along with the points to check along the way. Customer developers can start from the feature they want to implement to find what the product provides by default and what they need to handle. New developers can follow the flow of a single Frame to learn why responsibilities are divided as they are.

<details open>
<summary>Terms in this document: libcamera, Sensor, Kernel, pipeline handler, and 31 others</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **CPU**: A CPU is the central processing unit that executes program instructions in a computer. In this context, IPA is needed only on platforms where the host CPU controls the ISP, which is the image processing unit.
- **CameraManager**: CameraManager is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **CameraConfiguration**: CameraConfiguration holds StreamConfiguration objects in order and validates them together. If CameraConfiguration::validate returns Adjusted, check what changed before applying the configuration.
- **Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **FrameBuffer**: A FrameBuffer is an Object that holds the Memory layout of the Planes for a Frame together with completion Metadata. Check the storage layout and capture result separately: they describe different things.
- **FrameBufferAllocator**: An optional allocator that creates buffers through the camera when it is difficult for the application to obtain buffers elsewhere.
- **FrameMetadata**: FrameMetadata holds a Buffer's completion status, sequence number, timestamp, and Bytes used per Plane. Do not judge a Frame's validity from the Request status alone; check the FrameMetadata status too.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **CSI**: CSI is a camera serial interface that carries video signals from a camera sensor to a receiver.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- **Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **DMA-BUF**: a Linux buffer object that shares the same memory between a device and a process through a file descriptor.
- **Fence**: An object that wraps, as an fd, the ready signal announcing that earlier work has finished.
- **libcamerify**: libcamerify is a script that runs an app with the V4L2 compatibility layer preloaded.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- **SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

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
- `3A` refers to automatic exposure, automatic white balance, and autofocus. Support for each feature varies by platform and camera.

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

### Connection Paths from Apps to Cameras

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
> The diagram shows connection options and does not mean that every  
> component is installed. The upper V4L2 compatibility layer and the lower  
> kernel driver interfaces sit at different boundaries.  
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

For a C++ app, start with the public C++ interface. For a Python app, check CameraManager in the optional Python bindings. To use the V4L2 compatibility layer with an existing Video4Linux2 video app, install the compatibility shared library and load it through LD_PRELOAD when starting the target process. The compatibility layer aims to support functionality at the level of UVC cameras used for video conferencing, where possible, so it does not guarantee every V4L2 feature or app behavior. GStreamer apps use a capture element, while the Android camera framework uses the Android HAL, a hardware abstraction layer. The compatibility layer compares device numbers with the SystemDevices property of each Camera and selects the first match, so take care with mappings when multiple cameras share a node. Below libcamera, devices are controlled across the user-space and kernel boundary through the Media Controller, V4L2 Video Device, and V4L2 Subdev interfaces.

### Public API and Device Responsibilities

A camera may appear in the list without delivering its first frame. Which component handles device-specific behavior behind the public interface?

> Public API and Device Responsibilities  
> Control  
> Optional  
> API, core & isolation  
> Devices and connections  
> App  
> Public API  
> CameraManager  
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
> The diagram shows responsibilities and conditional connections. Not  
> every arrow represents a direct function call. An IPA module's origin  
> alone does not determine where it runs.  
> v1 · App  
> v2 · Public API  
> v3 · CameraManager  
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

First, examine CameraManager::start and CameraManager::cameras, which manage the camera list. Then examine the configuration and request submission of Camera, which represents an individual camera. The common core delegates processing to a device-specific PipelineHandler, while support classes help with common tasks such as kernel interfaces and buffer management. CameraManager handles initialization and events on a separate thread. IPA, which implements image processing algorithms, is integrated when a host-controlled image processing device is needed. IPAManager::createIPA selects a thread in the same process when forced isolation is disabled and the module signature is valid. If isolation is forced, the public key is missing, or signature verification fails, it selects isolation in a separate process, which requires inter-process communication, or IPC. IPA creation fails if the proxy cannot be loaded.

### Configuration and Request Lifetimes

After creating a capture request, you may be unsure which buffers to keep and for how long. What do configurations, streams, and requests reference?

> Configuration and Request Lifetimes  
> Control  
> Buffer link  
> Optional  
> Statistics and metadata  
> Camera and Configuration  
> CameraManager  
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
> FrameBuffer  
> References until completion  
> Buffer allocator  
> FrameBuffer  
> Optionally allocates buffers  
> Request  
> Metadata  
> Provides request results  
> The arrows distinguish ownership from references through their labels.  
> They do not show every object state transition. The capability  
> information exposed by Stream may still be insufficient.  
> v1 → v2 v1 v2 · Shared camera reference · CameraManager · Camera  
> v2 → v3 v3 · Generates config candidate · Camera config  
> v3 → v4 v4 · Contains stream configs · Stream config  
> v4 → v5 v5 · Links applied stream · Stream  
> v2 → v5 · Provides camera stream  
> v2 → v6 v6 · Static for camera lifetime · Camera props  
> v2 → v7 v7 · Provides supported controls · Control list  
> v2 → v8 v8 · Creates caller-owned request · Request  
> v8 → v5 · Attaches buffer per stream  
> v8 → v9 v9 · References until completion · FrameBuffer  
> v10 → v9 v10 · Optionally allocates buffers · Buffer allocator  
> v8 → v11 v11 · Provides request results · Metadata

Call Camera::generateConfiguration on a Camera obtained through CameraManager::cameras. Validate the StreamConfiguration entries in the CameraConfiguration, then inspect the applied Stream objects. The caller owns the Request returned by Camera::createRequest. Request::addBuffer attaches at most one FrameBuffer reference to each Stream, so keep the buffers alive until the request completes. FrameBufferAllocator is optional, and its allocated buffers become invalid when the corresponding stream is freed or the allocator is destroyed. The supported Controls and Properties of a Camera remain constant for its lifetime. A request's Controls and Metadata contain per-request values, while a FrameBuffer's FrameMetadata is valid from buffer completion until the buffer is reused or deleted. Return cameras before stopping CameraManager. After it stops, do not assume its resources remain valid.

### From Camera Discovery to Capture Start

A device may appear in the camera list without delivering its first frame. How can you tell how far it progressed after discovery?

> From Camera Discovery to Capture Start  
> Control  
> Buffer link  
> Notification  
> 1  
> CameraManager  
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
> Invalid candidate  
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
> The diagram shows a sequence of checks for the first capture. It does  
> not mean that all failures occur at the same stage. The diagram alone  
> cannot establish the complete state after configuration fails.  
> v1 → v2 v1 v2 · Starts device discovery · CameraManager · Device discovery  
> v2 → v3 v3 · Tries handler matching · Handler matching  
> v3 → v4 v4 · Registers matching camera · Camera register  
> v4 → v5 v5 · Acquires exclusive access · Exclusive access  
> v5 → v6 v6 · Generates stream config · Config candidate  
> v6 → v7 v7 · Checks and adjusts config · Config validation  
> v7 → v11 v11 · Invalid candidate · Check failure  
> v7 → v8 v8 · Applies valid config · Apply config  
> v8 → v9 v9 · Prepares active buffers · Buffer setup  
> v9 → v10 v10 · Start capture · Start capture  
> v10 → v11 · Returns start failure

Examine device enumeration by CameraManager::start and matching and registration by PipelineHandler, then check the result of exclusive acquisition through Camera::acquire. Acquisition can fail if another user has already acquired the camera or if a camera served by the same handler is in use by another libcamera instance. A camera appearing in the list does not guarantee the right to use it. If a preferred handler list exists, only the handlers in that list are tried in order, so an empty list or unknown names also affect discovery. After creating a candidate with Camera::generateConfiguration, check the result returned by CameraConfiguration::validate. Valid means it is valid without changes, Adjusted means it is valid after adjustment, and Invalid means it cannot be adjusted. With Adjusted, values may change or streams may be removed, so check whether the result meets the app's needs. Then check the return values of Camera::configure, buffer preparation, and Camera::start in sequence. Camera::configure accepts only a fully valid configuration, and even a configuration that passes validation can fail when applied. For example, validation for UVC, the USB video device standard, limits the configuration to one stream and briefly opens the device to test the format if needed. Discovery or candidate generation alone therefore does not guarantee successful configuration. When a request is submitted, Camera::queueRequest checks the camera that created it, its pending state, the original control map, its buffers, and the active streams.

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

A return value of 0 from queueRequest means the request has been handed off for asynchronous processing. It does not mean the request was submitted to the device or that capture succeeded. The bufferCompleted signal for buffer completion and the requestCompleted signal for request completion are distinct. Even after receiving a notification, the app must check the Request status and the FrameBuffer metadata status for cancellation or errors.

If no notification arrives, check request preparation and buffer submission, then check whether V4L2VideoDevice received the processed buffer back through dequeue. Next, check whether V4L2VideoDevice relayed that buffer to the UVC Pipeline Handler through the bufferReady signal. To resubmit a completed Request, it must be restored to the Pending state and supplied with the buffers to use.

A fence is a synchronization signal that indicates when a buffer is ready for use. If the request at the front of the queue is not ready, PipelineHandler::doQueueRequests makes even ready requests behind it wait. Waiting alone does not mean cancellation. However, if preparation fails because a fence is not signaled correctly or a timeout occurs, the request is cancelled. If a fence remains in a FrameBuffer after preparation fails, retrieve it with FrameBuffer::releaseFence and handle it appropriately before reusing the buffer. Cancelled requests also receive completion notifications, so check their status. ReuseBuffers in Request::reuse retains existing buffer associations but does not reuse fences. If using fences, do not use this option. Add the required buffers and fences again.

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
> FrameBuffer  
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
> The diagram shows an example of the RKISP1 non-RAW path, where the  
> signal passes through the CSI receiver and an image buffer is received  
> without a separate distortion correction unit. It does not show a  
> processing sequence that applies to every device. In the RAW path,  
> sensor control history is passed to processStats without a statistics  
> buffer only when the image buffer has not been cancelled. If the image  
> buffer is cancelled, metadata processing is marked as complete.  
> Submitting a non-RAW parameter buffer to the queue alone does not reveal  
> when the settings are actually applied to the hardware.  
> v1 → v2 v1 v2 · Sensor signal if receiver connected · Sensor · CSI receiver  
> v2 → v3 v3 · ISP input if receiver connected · Image processor  
> v3 → v4 v4 · Processed image output · FrameBuffer  
> v3 → v5 v5 · Non-RAW image statistics · Image statistics  
> v5 → v6 v6 · Passes statistics · IPA  
> v7 → v6 v7 · Passes request controls · Request  
> v6 → v8 v8 · Calculates processing values · Processing params  
> v8 → v3 · Handler queues buffer  
> v6 → v9 v9 · Queues sensor controls · Delayed controls  
> v9 → v1 · Applies controls with delay  
> v6 → v10 v10 · Reports processing metadata · Request metadata  
> v10 → v7 · Merges into request result

In PipelineHandlerRkISP1::initLinks, check the path from the sensor to the image signal processor, or ISP, and whether a connected CSI receiver exists. On the non-RAW path, the statistics buffer's bufferReady signal is connected to PipelineHandlerRkISP1::statBufferReady, which passes the statistics buffer and sensor control history to IPARkISP1::processStats in the IPA. IPARkISP1::processStats runs the active algorithms and then passes sensor controls and metadata through the setSensorControls and metadataReady signals. The feature support table indicates that automatic gain control statistics and automatic white balance are supported on RK3399 and RK3288. The table alone, however, cannot guarantee automatic exposure behavior for a particular camera or support for every automatic control feature. DelayedControls applies controls taking sensor-specific delays and frame starts into account. However, IPARkISP1::setControls has an outstanding issue stating that frame numbers may be inaccurate, so the exact frame on which a control takes effect cannot be determined with certainty. If a statistics buffer is cancelled, metadata processing is marked complete. Request completion requires all request buffers, metadata processing, and recovery of non-RAW parameters.

Use the table below to find chapters for your area.

| Component | For Vendors | For Developers |
| --- | --- | --- |
| CameraManager | [First support check](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-vendors.html) | [Camera listing and acquisition](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html) |
| Pipeline Handler | [Vendor handler adoption](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html) | [Handler matching and acquisition](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-developers.html) |
| CameraManager | [External camera notification and opening](https://ttolsun.github.io/libcamera-sdd/en/hotplug-exclusive-access-vendors.html) | [Camera notification and opening](https://ttolsun.github.io/libcamera-sdd/en/hotplug-exclusive-access-developers.html) |
| Camera | [Concurrent stream combinations](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html) | [Stream candidate validation](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html) |
| Camera hardware | [New sensor conditions](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-vendors.html) | [Sensor format selection and application](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-developers.html) |
| V4L2 driver | [Path setup and retries](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html#vendor-path-overview) | [Link activation and format propagation](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html) |
| FrameBuffer | [dmabuf supply and reclamation](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-vendors.html) | [Buffer handling](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) |
| FrameBuffer | [Dividing fence responsibilities](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-vendors.html#vendor-fence-responsibility) | [Fence ownership and reclamation](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html) |
| Request | [Request capacity and ordering](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html) | [Request queue completion flow](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) |
| Request | [Restart reclaim verdict](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html#restart-case) | [Cancel and reuse tracing](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html) |
| Camera | [Switch failure recovery criteria](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html#preview-switch) | [Reconfiguration failure trace](https://ttolsun.github.io/libcamera-sdd/en/reconfigure-request-validation-developers.html) |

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

For your first success, check the following three things in turn and use the recorded state as your baseline. Splitting it into steps lets you tell how far you got.

1. A camera entry appears in the output of `cam -l`.
2. Acquiring that camera succeeds.
3. One frame is completed.

[Detailed acquisition and frame completion checks](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-vendors.html#first-success-boundaries)

## Paths starting from the feature to implement

Customer developers should first check the boundary between default behavior and board-specific extensions in Product structure and first frame. Then choose the feature you need. To connect a device, read the Pipeline Handler and Sensor topics. To match video output and Memory, read the Stream configuration and external Buffer topics. To integrate with your product platform, read the request handling and Android camera topics. You do not need to read every chapter in order.

- [Product Structure and First Frame](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-vendors.html) — Understand what libcamera provides by default and check the success criteria for the first Frame on a new board.
- [New boards and Handlers](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html) — Decide whether to use an existing Pipeline Handler or implement a new one, and check the matching result.
- [Sensor connection and tuning](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-vendors.html) — Find the information a Sensor Driver must provide and where to implement gain conversion.
- [Output combinations and Streams](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html) — Determine whether the output combination your product needs passes validation and application.
- [External Buffers and Fences](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-vendors.html) — Connect external Buffers and decide Fence responsibilities and how to reclaim them after expiry.
- [Request handling and recovery](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html) — Distinguish acceptance from completion and define the conditions for resuming after a stop or configuration failure.
- [Android notification and opening](https://ttolsun.github.io/libcamera-sdd/en/hotplug-exclusive-access-vendors.html) — Test connection notification and successful opening separately on Android and decide how to handle failures.
- [V4L2 App Connection](https://ttolsun.github.io/libcamera-sdd/en/v4l2-buffer-request-pool-vendors.html) — Covers the call sites to check first, the normal sequence, release, and error checks when connecting an existing V4L2 application through libcamerify.

## Path following the flow of a single Frame

If you are new to the project, we recommend following a single Frame. Start with camera discovery and the first frame, look at Stream candidates and path assignment, then continue through Buffer allocation and registration to Request submission and completion to get the overall flow. Read the remaining chapters when you have questions about a point in this flow or need to deal with stopping and errors.

[Camera discovery](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html) → [Stream candidates and paths](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html) → [Buffer allocation and registration](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) → [Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html)

- [Camera discovery](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html) — Follow the flow from manager startup to camera registration and list retrieval.
- [Handler selection](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-developers.html) — Understand why Handler creation repeats or ends depending on the return value of match().
- [Connection notification and acquisition](https://ttolsun.github.io/libcamera-sdd/en/hotplug-exclusive-access-developers.html) — Understand why adding, opening, and removing a camera are separate stages on Android.
- [Stream candidates and paths](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html) — Find the branches where configuration candidates are validated and applied, and where they are rejected.
- [Sensor modes](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-developers.html) — Learn who chooses the Sensor Format and where to check what was actually applied.
- [Media Links and Formats](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html) — Trace the state left on the device when configuration fails partway.
- [Buffer allocation and registration](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) — Follow how a Buffer holding one image moves from allocation to return.
- [Fence waiting and reclamation](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html) — Determine who owns and must clean up a Fence depending on the outcome.
- [Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) — Distinguish Request acceptance from completion and understand the order of completion notifications.
- [Request cancellation and reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html) — Check who is responsible for cancellation on stop and the conditions for reusing a Request.
- [Reconfiguration failure](https://ttolsun.github.io/libcamera-sdd/en/reconfigure-request-validation-developers.html) — Distinguish passing internal checks from Object validity after applying a configuration fails.
- [Per-file control and shared pool](https://ttolsun.github.io/libcamera-sdd/en/v4l2-buffer-request-pool-developers.html) — Follows file objects, ownership, and pool creation and release to explain the state left behind after partial failures.

## Source version and verification limits

This document is based on public libcamera v0.8.0, commit `9b18b442`. It is an unofficial AI-generated SDD, that is, a design document that organizes the structure and behavior of the software. You must verify support and behavior on actual devices in the product where you will apply it.
