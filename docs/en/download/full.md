# Camera HAL SDD · Whole document

24 pages

- **Source site**: [https://ttolsun.github.io/libcamera-sdd/en/](https://ttolsun.github.io/libcamera-sdd/en/)

This copy reflects the documentation at export time. Automated checks do not imply human approval.

## Contents

1. Getting started

   1. [Document guide](#doc-1)
   2. [Glossary](#doc-2)
2. For Vendors

   1. [Support criteria and next steps for an empty camera list](#doc-3)
   2. [Vendor handler adoption checks and device claim lifetime](#doc-4)
   3. [External camera notification, classification, and open-failure handling](#doc-5)
   4. [Conditions and stop criteria for simultaneous Raw and preview capture](#doc-6)
   5. [Sensor support conditions and setup failure checks for new boards](#doc-7)
   6. [State checks and retry decisions after path setup failures](#doc-8)
   7. [Buffer responsibilities and acceptance checks for missing first frames](#doc-9)
   8. [Fence ownership by outcome and conditions for reclaiming the fence after a timeout](#doc-10)
   9. [Testing request capacity and completion order](#doc-11)
   10. [Acceptance criteria for request reclaim after stop and repeated restart](#doc-12)
   11. [Recovery test criteria after a failed configuration switch](#doc-13)
3. For Developers

   1. [CameraManager list creation and acquisition failure paths](#doc-14)
   2. [Tracing factory registration, match() loops and device release](#doc-15)
   3. [Camera notification, open and removal flows with failure conditions](#doc-16)
   4. [Candidate generation, validation order, and stream assignment failures](#doc-17)
   5. [Pipeline handler sensor format selection, application, and failure state](#doc-18)
   6. [Tracing route lookup, link activation, and format propagation calls](#doc-19)
   7. [UVC buffer handling call order and stage-specific failure causes](#doc-20)
   8. [Conditional fence moves in addBuffer and the fence handling flow](#doc-21)
   9. [From request preparation to ordered completion signals](#doc-22)
   10. [Cancellation order at stop and request reuse conditions](#doc-23)
   11. [Tracing Request checks after a failed reconfiguration](#doc-24)

<a id="doc-1"></a>

Getting started

# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

libcamera is an open-source library for managing complex cameras on Linux, Android, and ChromeOS. A camera may appear in the list but still fail to deliver its first frame. The vendor path helps you assess device support conditions and test results. The developer path follows the code to find where behavior diverged.

<details open>
<summary>Terms in this document: libcamera, Sensor, Kernel, pipeline handler, and 31 others</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **Android Framework**: The system code in Android that sits between apps and the HAL. It asks the HAL to list and open cameras, and receives state changes through callbacks.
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
- **ID**: A name or number assigned to distinguish one particular item from others.
- **AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- **SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.

Other terms can be found in the [Glossary](#doc-2).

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

### <a id="d1-fig-architecture"></a>Public API and Device Responsibilities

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

### <a id="d1-fig-objects"></a>Configuration and Request Lifetimes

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

### <a id="d1-fig-discovery"></a>From Camera Discovery to Capture Start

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

### <a id="d1-fig-frame"></a>UVC single-frame request and completion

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
| CameraManager | [First support check](#doc-3) | [Camera listing and acquisition](#doc-14) |
| Pipeline Handler | [Vendor handler adoption](#doc-4) | [Handler matching and acquisition](#doc-15) |
| CameraManager | [External camera notification and opening](#doc-5) | [Camera notification and opening](#doc-16) |
| Camera | [Concurrent stream combinations](#doc-6) | [Stream candidate validation](#doc-17) |
| Camera hardware | [New sensor conditions](#doc-7) | [Sensor format selection and application](#doc-18) |
| V4L2 driver | [Path setup and retries](#doc-8) | [Link activation and format propagation](#doc-19) |
| FrameBuffer | [dmabuf supply and reclamation](#doc-9) | [Buffer handling](#doc-20) |
| FrameBuffer | [Dividing fence responsibilities](#doc-10) | [Fence ownership and reclamation](#doc-21) |
| Request | [Request capacity and ordering](#doc-11) | [Request queue completion flow](#doc-22) |
| Request | [Restart reclaim verdict](#doc-12) | [Cancel and reuse tracing](#doc-23) |
| Camera | [Switch failure recovery criteria](#doc-13) | [Reconfiguration failure trace](#doc-24) |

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

[Detailed acquisition and frame completion checks](#d3-first-success-boundaries)

## Adoption and support decisions for customers

First establish the target device, configuration, and required operating conditions. Then distinguish what you have observed, from listing the camera through capturing an image, from conditions you have yet to verify. In each chapter, review product support and test results. When you need to understand why behavior differs, turn to the developer explanation for that topic.

If you have a candidate device for adoption, you first need to classify where it falls within the supported scope. So if you are responsible for a candidate device, read [The chapter on the camera list and the supported scope](#doc-3) in the list below first.

- [When the camera list is empty, so you cannot tell whether it is supported](#doc-3): You can classify the scope of support and judge the conditions for a first success. You can also decide the next action according to the observed result.
- [When you want to adopt a handler made by a vendor](#doc-4): You can judge the success conditions for adoption and what to check when a device is not recognized. You can also judge when devices are released.
- [When you want to decide whether to offer external cameras](#doc-5): You can judge how external and internal cameras are classified on Android and the scope of concurrent use. You can also check what to do when opening fails after a camera notification is received.
- [When you need to receive both raw images and images for on-screen display](#doc-6): You can judge whether the target board supports this combination and the conditions for stopping the integration. The original data from the Sensor is called Raw.
- [When you want to bring up a new Sensor on a new board](#doc-7): You can judge what material you need to obtain in addition to video output. You can also judge which items remain to be checked before deciding on adoption.
- [When setting up the path from the Sensor to the video input device fails](#doc-8): You can judge the conditions for treating the configuration result as normal and what to check before retrying. You can also judge how far the test results can be trusted.
- [When setting acceptance conditions for the case where the first frame does not arrive](#doc-9): covers cameras that use UVC, a communication standard for video devices such as USB webcams. You can determine the acceptance conditions for a Buffer, which is the memory that holds one image, the responsibility for reclaiming it after a failure, and the actual values to request from the supplier.
- [When the signal that the image memory may be used does not arrive in time](#doc-10): You can determine who must clean up the fence that serves as this ready signal, and the conditions under which the image memory can be used again after a capture request is cancelled because of a timeout.
- [Setting Concurrent Request Capacity and Completion Order](#doc-11): Define request capacity and completion order as separate product requirements and test them on the device.
- [When deciding acceptance of a product that stops and restarts the camera](#doc-12): Criteria for judging missed reclaim after stop and repeated restart, conditions for holding adoption, and test records.
- [When defining product recovery procedures and pass criteria after a failed preview configuration switch](#doc-13): Conditions for holding request submission after a failed configuration switch, with the sequence, stop criteria, and record items for safe recovery testing.

## Execution and failure tracing for developers

Look for boundaries where outcomes diverge, such as discovery and registration, configuration and application, or request acceptance and device submission. At each boundary, compare inputs, state, return values, and notification records. Follow the relevant implementation and next points to check in the chapter where the behavior is first explained.

- [When the camera list is empty or acquisition fails](#doc-14): You can trace the order in which the list is built and the right to use a camera is obtained. You can also check where the responsibility for releasing that right lies.
- [When you need to know how a handler finds and uses devices](#doc-15): you can trace the path from handler registration and creation, through claiming and using a device, to returning it. You can also check what happens when a camera ID, the name that identifies a camera, is duplicated.
- [When there is a problem with the notification or opening of an external camera on Android](#doc-16): You can trace the order of camera registration, notification, opening, and removal. You can also check the state after a failure and the risks of concurrent execution.
- [When configuring or allocating the requested video output fails](#doc-17): You can trace the order in which configuration candidates are generated and validated, and the hardware-specific rules for assigning outputs. You can also check the processing order of capture requests.
- [When the image size and data representation cannot be applied to the Sensor](#doc-18): You can trace the order of selection and application for each Platform and the state that remains after a failure. You can also check the requirements for a new Sensor.
- [When Format configuration fails after the links between devices are enabled](#doc-19): You can trace the call order that finds the data path, enables the links, and then matches the formats. A Format is the image size and the way the data is represented. You can also check the state that remains after a failure.
- [When buffer handling fails on a UVC camera](#doc-20): you can trace the call order for preparing memory to hold images, handing it to the device, and getting it back. You can also check the cause of failure at each step and the state that remains after a failure.
- [When registration of image memory is rejected, or a capture request waiting for the ready signal is cancelled](#doc-21): You can trace the order of registering, waiting on, and reclaiming the fence that signals that earlier work has finished using the memory, and check who must clean up for each outcome.
- [When a Later Request Buffer Finishes First](#doc-22): Follow the code from request preparation and device registration to buffer completion and ordered signals.
- [When changing code that resubmits requests after stop, or tracing its failures](#doc-23): Function-level trace from the state transition of the stop call to pending request cancellation, deferred callbacks, fences, and resubmission failure.
- [When tracing whether an old Request is rejected after a configuration failure, or the cause of an error code](#doc-24): A trace from the failure points of configure() to the checks in queueRequest() and the error conversion in V4L2CameraProxy.

## Source version and verification limits

This document is based on public libcamera v0.8.0, commit `9b18b442`. It is an unofficial AI-generated SDD, that is, a design document that organizes the structure and behavior of the software. You must verify support and behavior on actual devices in the product where you will apply it.

<a id="doc-2"></a>

Getting started

# Glossary

Review copy

English translation · human review pending. Review states below refer to the Korean source.

**A collection of the meanings of the abbreviations and domain terms that appear in the documents.**

Click an underlined term in the body text to see its meaning right there. You can also search by term name in the document search.

Shortcuts: [A](#d2-term-acquisition-acquire) · [B](#d2-term-bayer-pattern) · [C](#d2-term-cache) · [D](#d2-term-d-phy) · [E](#d2-term-eacces) · [F](#d2-term-facing) · [G](#d2-term-범용-handler) · [H](#d2-term-hal) · [I](#d2-term-id) · [K](#d2-term-커널) · [L](#d2-term-lc-compliance) · [M](#d2-term-매크로) · [N](#d2-term-ndebug) · [O](#d2-term-object) · [P](#d2-term-packing) · [Q](#d2-term-qbuf) · [R](#d2-term-raw) · [S](#d2-term-s_fmt) · [T](#d2-term-스레드) · [U](#d2-term-udev) · [V](#d2-term-v4l2) · [W](#d2-term-weak-reference) · [X](#d2-term-xdg_config_home) · [Y](#d2-term-yuv)

- <a id="d2-term-acquisition-acquire"></a>**Acquisition (acquire)**: The stage in which you obtain the right to use a camera chosen from the list. A camera that is visible in the list has not thereby been acquired.
- <a id="d2-term-active-route"></a>**Active Route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- <a id="d2-term-activeformat"></a>**ActiveFormat**: This option makes a V4L2 Subdevice Format query or update target the active state. It reads or changes the active Format instead of the trial state selected by TryFormat.  
  Related · [TryFormat](#d2-term-tryformat) · [Format](#d2-term-형식)  
  Code · `V4L2Subdevice::setFormat`
- <a id="d2-term-adapter"></a>**Adapter**: A component that connects different interfaces or components so they can work together.
- <a id="d2-term-ai"></a>**AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- <a id="d2-term-algorithm"></a>**Algorithm**: A procedure for solving a problem or calculating a result. A libcamera image algorithm may calculate image quality settings suited to capture conditions.
- <a id="d2-term-analog-crop"></a>**Analog Crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- <a id="d2-term-android-프레임워크"></a>**Android Framework**: The system code that sits between apps and the HAL on Android. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- <a id="d2-term-api"></a>**API**: A defined interface through which a program requests and uses the functions of other software.
- <a id="d2-term-application"></a>**Application**: A program that performs tasks for a user. A camera application can capture or process images.
- <a id="d2-term-argument"></a>**Argument**: A value passed to a function when it is called.
- <a id="d2-term-assert"></a>**ASSERT**: A debug assertion macro that logs a Fatal message and aborts the process when its condition is false, but does not evaluate the condition in builds that define NDEBUG.  
  Related · [NDEBUG](#d2-term-ndebug) · [LOG](#d2-term-log)
- <a id="d2-term-bayer-pattern"></a>**Bayer Pattern**: The order in which red, green, and blue pixels are arranged in a RAW sensor.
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
- <a id="d2-term-dmabuf"></a>**DMA-BUF**: A dmabuf is a Linux Buffer Object that lets devices and Processes share the same Memory through a File Descriptor. Distinguish between exporting a Buffer created by a device and importing an existing dmabuf.  
  Related · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [File Descriptor](#d2-term-파일-디스크립터)  
  Code · `FrameBuffer::Plane`
- <a id="d2-term-driver"></a>**Driver**: Software that controls a hardware device in the operating system. libcamera requests or registers buffers with drivers to exchange data with video devices.
- <a id="d2-term-dw100"></a>**DW100**: The model name of a hardware unit used to correct image shapes that a lens has bent or distorted.
- <a id="d2-term-eacces"></a>**EACCES**: Camera::queueRequest returns -EACCES without queuing the Request when the camera is not in the Running state. It checks for disconnection first, however, and returns -ENODEV if the camera is disconnected.  
  Related · [ENODEV](#d2-term-enodev) · [CameraRunning](#d2-term-camerarunning)  
  Code · `Camera::queueRequest`
- <a id="d2-term-ebusy"></a>**EBUSY**: In this Android open path, EBUSY is the lower-layer error for a camera that is not in the Available state or for a failed PipelineHandler acquisition.
- <a id="d2-term-eexist"></a>**EEXIST**: An error code used to reject an operation because an item already exists.
- <a id="d2-term-einval"></a>**EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- <a id="d2-term-enodev"></a>**ENODEV**: In Camera::queueRequest, -ENODEV is returned when the camera is disconnected. The function checks for disconnection before checking the Running state, so first check the camera connection when you receive this error.  
  Related · [EACCES](#d2-term-eacces) · [Hotplug](#d2-term-hotplug)  
  Code · `Camera::queueRequest`
- <a id="d2-term-enoent"></a>**ENOENT**: An error code indicating that a required item does not exist. Here, it is used when there is no buffer or no free index.
- <a id="d2-term-enolink"></a>**ENOLINK**: The negative error value that `MediaPipeline::init` returns when it finds no path to the target device.
- <a id="d2-term-enomem"></a>**ENOMEM**: An error code indicating that the required memory or buffers could not be obtained.
- <a id="d2-term-환경-변수"></a>**Environment Variable**: A setting passed to a program as a name and a value when the program is run.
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
- <a id="d2-term-export"></a>**Export**: The operation that exports buffers created by the device as dmabufs so that they can be used elsewhere.
- <a id="d2-term-external"></a>**EXTERNAL**: A facing value indicating that a camera is classified as attached outside the device rather than on its front or back.
- <a id="d2-term-facing"></a>**Facing**: A value indicating whether a camera is reported as front, back, or external.
- <a id="d2-term-factory"></a>**Factory**: An object responsible for creating other objects. In libcamera, registered factories are used to create Pipeline Handlers for devices.
- <a id="d2-term-factory-registration"></a>**Factory Registration**: The state of being on the roster of handlers that can be created. Being on the roster does not mean that a device for the handler has been found.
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
- <a id="d2-term-framebuffer"></a>**FrameBuffer**: A FrameBuffer is an Object that holds the Memory layout of the Planes for a Frame together with completion Metadata. Check the storage layout and capture result separately: they describe different things.  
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
- <a id="d2-term-graph"></a>**Graph**: A structure representing elements and the connections between them.
- <a id="d2-term-hal"></a>**HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- <a id="d2-term-handler"></a>**Handler**: An object responsible for handling a particular device or task. For example, a Pipeline Handler handles device-specific camera operations.
- <a id="d2-term-hardware"></a>**Hardware**: The physical devices that make up a computer or camera.
- <a id="d2-term-하드웨어-리비전"></a>**Hardware Revision**: A value that indicates the hardware version. It is read from the media device, and the format of the value differs from driver to driver.
- <a id="d2-term-hblank"></a>**HBLANK**: The horizontal blanking added after the visible pixels in one line.
- <a id="d2-term-hotplug"></a>**Hotplug**: Connecting or disconnecting a device while the system is running.
- <a id="d2-term-id"></a>**ID**: A name or number assigned to distinguish one particular item from others.
- <a id="d2-term-immutable-link"></a>**Immutable Link**: A link whose enabled state cannot be changed from user space.  
  Related · [MEDIA_LNK_FL_ENABLED](#d2-term-media_lnk_fl_enabled)
- <a id="d2-term-import"></a>**Import**: The operation that prepares buffer management so that the device can receive and use existing dmabufs.
- <a id="d2-term-index"></a>**Index**: A number used to identify an item among others. A Buffer Cache uses device buffer indices to manage associated dmabufs and usage status.
- <a id="d2-term-상속"></a>**Inheritance**: A C++ method of creating a new class that inherits the functionality of an existing class.
- <a id="d2-term-inode"></a>**inode**: A number that identifies a file object. It is used when comparing whether different fds refer to the same object.
- <a id="d2-term-instance"></a>**Instance**: An individual occurrence of a program or object created to run or be used. Multiple libcamera instances may try to access the same device, so device access rights are checked.
- <a id="d2-term-interface"></a>**Interface**: A defined boundary through which components use functions or exchange information.
- <a id="d2-term-내부-pipe"></a>**Internal Pipe**: In RkISP1, the set of devices and links that video data passes through from the Sensor to the ISP. The pipeline handler propagates the Format set on the Sensor along this path to the ISP.
- <a id="d2-term-ipa"></a>**IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- <a id="d2-term-ipu3"></a>**IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- <a id="d2-term-ipu6"></a>**IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- <a id="d2-term-isi"></a>**ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- <a id="d2-term-isi-채널"></a>**ISI Channel**: A hardware unit inside the ISI that processes video input. The ISI on i.MX8MP has two of them.
- <a id="d2-term-isp"></a>**ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- <a id="d2-term-커널"></a>**Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- <a id="d2-term-lc-compliance"></a>**lc-compliance**: A libcamera command-line program that tests whether a camera behaves as libcamera expects.
- <a id="d2-term-libcamera"></a>**libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- <a id="d2-term-libcamera_log_levels"></a>**LIBCAMERA_LOG_LEVELS**: This Environment Variable sets libcamera Log levels by category. Specifying categories and levels lets you select detailed Logs for troubleshooting.  
  Related · [Environment Variable](#d2-term-환경-변수) · [DEBUG](#d2-term-debug)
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
- <a id="d2-term-preferred-pipeline-list"></a>**Preferred Pipeline List**: A setting that defines the names and order of the handlers to try. If it has a value, handlers outside the list are not tried.
- <a id="d2-term-present"></a>**PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- <a id="d2-term-프로세스"></a>**Process**: A single running program. If you run the same program twice, there are also two processes.
- <a id="d2-term-qbuf"></a>**QBUF**: A V4L2 operation that queues a Buffer, which the compatibility layer attaches to a Request and either submits immediately or holds until streaming starts.  
  Related · [V4L2](#d2-term-v4l2) · [STREAMON](#d2-term-streamon)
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
- <a id="d2-term-timeout"></a>**Timeout**: The situation in which a set waiting time passes and expires.
- <a id="d2-term-transform"></a>**Transform**: A transform to apply to the image orientation, such as rotation or flipping.
- <a id="d2-term-tryformat"></a>**TryFormat**: A configuration mode that tries which format a subdev accepts without changing the active state.  
  Related · [ActiveFormat](#d2-term-activeformat)
- <a id="d2-term-tuning-file"></a>**Tuning File**: A file containing values that tune image processing for a particular sensor and platform.
- <a id="d2-term-udev"></a>**udev**: A system component on Linux that detects when devices are connected or disconnected and manages the nodes used to access them. libcamera uses it to find devices and to be notified of changes.
- <a id="d2-term-unbind"></a>**unbind**: Disconnecting a device from its Kernel driver. The Hotplug test uses this operation instead of physically unplugging the camera.
- <a id="d2-term-uniquefd"></a>**UniqueFD**: An object that solely owns one fd and closes it when destroyed.
- <a id="d2-term-usb"></a>**USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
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

# Support criteria and next steps for an empty camera list

Review copy

English translation · human review pending. Review states below refer to the Korean source.

During a camera test, you may request a list and find no devices. Before halting adoption, let’s separate what has been confirmed from what still needs investigation.

<details open>
<summary>Terms in this document: libcamera, API, Kernel, pipeline handler, and 14 more</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Exit Code**: The number a program returns when it ends. Usually, 0 means it ended without an error.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Dedicated Handler**: a pipeline handler made separately for a specific hardware platform. It is listed with its target platform in the support list of the official documentation.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **Generic Handler**: a pipeline handler that is not for one specific platform. It takes care of multiple devices that can be handled in the same way, such as USB cameras.
- **IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- **IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- **RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Plane**: one of the memory regions that the data of a single image is divided into. Formats that store brightness and color in separate regions have multiple planes.
- **Process**: A single running program. If you run the same program twice, there are two processes.

Other terms can be found in the [Glossary](#doc-2).

</details>

The next test differs depending on whether the list is empty or contains an entry that cannot be acquired. For an empty list, first check whether the device and handler are ready. For an acquisition failure, preserve the error message for the selected camera. Appearing in the list does not guarantee that exclusive access can be acquired.

**Does an empty list from cam -l mean the device is unsupported?**

[From Camera Discovery to Capture Start · Camera register](#d1-fig-discovery) · [cam -l startup and list results](#d3-fig-empty-list-verdict)

[Trace the code paths for camera selection and acquisition failures](#d14-selection-acquire-fork)

## Roles of cam, camera manager and handlers

libcamera is an open source library for working with cameras on Linux, Android, and other platforms. It provides an API, a common interface through which programs request functionality. The kernel, the core of the operating system, controls the hardware through device-specific drivers.

Inside libcamera, a pipeline handler takes care of the processing that differs for each kind of device. Below, it is called a handler for short. The step in which a handler finds the device it is responsible for and tries to set up a camera is called matching.

`cam` is a command-line program that uses libcamera to query and test cameras. `cam` first starts the camera manager (`CameraManager`). The camera manager is the point of contact that finds devices and manages the camera list. `cam` gets the list as of the time of the query from this manager and prints it.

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

## Empty list versus unsupported device

Here we determine whether an empty list alone is enough to judge a device as 'unsupported'. The conclusion is that **An empty list alone is not enough to decide**.

To check, run `cam -l`, which requests the camera list. If all is normal, numbered camera entries appear under the heading `Available cameras:`. If the list is empty, there are no entries under the heading, as follows.

```
Available cameras:
```

The example above is the list portion, without the log lines. A log is a record that a program leaves about what it is doing.

This result means that the camera manager started and the list was empty when queried. An exit code of 0 does not mean a camera was found. The device connection, support status, or other cause of the empty list still needs investigation.

`CamApp` in the figure below is the part that takes care of running the `cam` program. The calling thread is the flow of execution that requests the start and the query. `start()` is the function that starts the camera manager.

### <a id="d3-fig-empty-list-verdict"></a>cam -l startup and list results

These are conditional branches, not concurrent execution. The list can be empty even when startup succeeds, and this diagram does not show why it is empty.

The list can be empty even if startup succeeds. The diagram alone does not explain why.

> cam -l startup and list results  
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

If the list is empty, do not conclude that the device is "unsupported". Go on to check the support conditions and the observed results.

## <a id="d3-support-scope-classification"></a>Documented handler coverage by device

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

Being listed in the documentation does not guarantee that a particular device works. `vimc` is a virtual driver used for testing without a real camera, so keep it separate from product support targets. Success with `vimc` does not prove that real hardware is supported.

## <a id="d3-first-success-boundaries"></a>Success criteria for listing, acquisition and frames

Here, you judge whether you have reached first success. First success means the following: **At least one camera appears in the list, acquisition succeeds, and one frame is completed**. Success in an earlier step does not guarantee success in the next step, so the three steps must be recorded separately.

After acquisition comes session configuration. Session configuration is the work of preparing the settings for receiving video from the selected camera. The default settings made at this point are for a stream. A stream is one output through which the camera sends out video. Capture is the work of receiving video from the camera.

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
> These are conditional branches, not concurrent execution.  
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

### Completion line for a captured frame

In capture, you put a unit of work called a request into the camera. A request holds a Buffer, which is memory for holding video, and setting values.

In step 3, run `cam -c 1 --capture=1` and check that a completion line appears. A completion line has the following form.

```
<seconds>.<6-digit microseconds> (<fps> fps) cam0-stream0 seq: <6-digit number> bytesused: <byte count>
```

The number of bytes follows `bytesused:`. A plane is one of the memory regions that the data of a single image is divided into. If there are several planes, the byte counts are separated by `/`.

`cam0: Capture 1 frames` is a notice that capture has started, so do not count it as a completion line. Do not count a cancelled request (`RequestCancelled`) as a completed frame either.

Capture can fail to start even if session configuration succeeds. A completion line may also fail to appear even after capture has started. Record these two cases according to the observed results.

### Limits of completion and failure messages

The first completion line proves only that 1 request that was not cancelled completed and that `cam` processed it. This line does not prove that the image content is correct. It also does not prove that saving to a file, displaying on screen, or continuous capture succeeded. This output process does not check the error status of the buffer either.

`Failed to create camera session` alone does not tell you which step failed: selection, acquisition, or configuration. Therefore, you also need to check the surrounding cause messages in the full output.

In execution order, the cause message comes first. However, `cam` sends messages through two output streams, `cerr` and `cout`. If you collect the two streams together, the order may appear to be different.

## Follow-up actions by observed output

Here, you decide what to do next according to the output you observed.

First, check the list again while recording detailed logs. `LIBCAMERA_LOG_LEVELS` in the command below is a value that sets the log level of libcamera. `DEBUG` is a level that records even internal behavior in detail so that you can find the cause.

```
LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l
```

To read the table below, find what you observed in the left column and follow the action in the right column. A process in the table is one running program. Ctrl-C is the key you press to stop a running `cam`.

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

## Adoption conditions and success criteria

| What to check | In this chapter |
| --- | --- |
| Problem to solve | libcamera delegates device-specific camera processing to a pipeline handler and provides a single API to higher-level programs. |
| Applicability conditions | The target device and kernel driver must be present on the system, and you must also check whether the relevant handler is included in the build, the handler restriction settings, and the access permissions of the executing account. |
| Where to start | First, use the support coverage table to classify whether the target device falls under a dedicated handler, a generic handler, or is not listed. |
| Success criteria | First success is the state in which the camera entry in `cam -l`, successful acquisition, and completion of one frame have each been separately verified and recorded. |
| Next checks | If the list is empty, run `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l` and include the command, full output, exit code, device model, and handlers included in the build with your support inquiry. |

[Start with the relevant section](#d3-support-scope-classification)

<a id="doc-4"></a>

For Vendors

# Vendor handler adoption checks and device claim lifetime

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A camera may not appear in the list of a product that includes a vendor handler. First check whether that handler was actually tried to distinguish a configuration issue from a device matching failure.

<details open>
<summary>Terms in this document: Exit code, ID, libcamera, pipeline handler, and 13 more</summary>

- **Exit Code**: The number a program returns when it ends. Usually, 0 means it ended without an error.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Environment Variable**: A setting passed to a program as a name and a value when the program is run.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Secure Execution Environment**: A state in which Linux restricts some features for security, such as when an executable runs with higher privileges than the user who launched it. In this state, libcamera may not read some environment variables. In environments that do not check this state, such as Android, it reads them as usual.
- **Inheritance**: A C++ method of creating a new class that takes on the functionality of an existing class.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **Regular Expression**: A notation that uses symbols to describe the shape of the string you want to find.
- **Hardware Revision**: A value that indicates the version of the hardware. It is read from the media device, and the format of the value differs from driver to driver.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Shared Pointer**: A C++ tool that lets several places point to the same object together. The object does not disappear as long as at least one place still points to it.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.

Other terms can be found in the [Glossary](#doc-2).

</details>

Imagine comparing two runs on the same device with a defined preference list: one excludes the vendor's name and the other includes it. When the name is absent, that handler is not selected through the list. Both runs may exit with code 0, so check the attempt and success logs together with the expected camera ID when deciding whether the test passes.

**If there is a preference list, are other handlers tried too?**

[From Camera Discovery to Capture Start · Handler matching](#d1-fig-discovery) · [Factory iteration by list presence and return value](#d4-fig-preferred-list)

[Assessment of device occupancy, drivers, and entities when device discovery returns no results](#d15-device-match)

## From device discovery to camera setup

To judge whether this applies, you need to know the relationship between the manager, handlers, factories, and devices. The manager is the point of contact in libcamera that finds devices and manages the camera list, and its name is `CameraManager`.

A pipeline handler handles a particular type of device, and a factory creates new instances of that handler. Registering a factory does not mean a device has been found. The manager calls match() on a handler it creates to attempt device discovery and camera configuration.

Here, a device means a media device. Media devices are provided by the Kernel, the central part of the operating system. A handler acquires the devices it will use. To acquire a device means to hold it for its own exclusive use, so that other handlers skip it.

If `match()` returns true, a new handler from the same factory tries again. If it returns false, the attempts for that factory end.

### Device Discovery Responsibilities

> Device Discovery Responsibilities  
> Responsibility  
> Responsibility  
> Media device  
> handler  
> Factory  
> Camera manager  
> Selects and requests creation  
> Creates a new object  
> Finds and acquires  
> The connections show responsibilities including creation and ownership as  
> well as calls.  
> v4 · Media device  
> v3 · handler  
> v2 · Factory  
> v1 · Camera manager  
> v1 → v2 · Selects and requests creation  
> v2 → v3 · Creates a new object  
> v3 → v4 · Finds and acquires

### Logs and camera IDs for a successful match

If everything is normal, the log keeps a record that the vendor handler was tried and a record of success, and the expected ID appears in the camera list. A log is a record of actions that a program leaves. An ID is a name that distinguishes one camera.

The check uses a command-line program called `cam`. The command below turns on logging at the `DEBUG` level, which also records internal behavior, prints the camera list, and then shows the Exit code. The Exit code is the number that a program returns when it finishes.

`LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?`

The `Found` log means that the handler was tried. It does not mean that a device was found. Confirm success with the `matched` log and the camera list under `Available cameras:`.

### Missing attempt logs and the preference list

Even if you received a delivery with the vendor handler included in the build, the log may show no record of an attempt. A build is the process of turning source code into executables and libraries.

In this case, first check the preference list of the test environment before looking for a device fault. The preference list is a setting that defines the names and order of the handlers to try. This is because handlers that are not on the list are not tried.

## <a id="d4-same-exit-code"></a>Pass criteria with exit code 0 and camera IDs

When setting the pass criteria for the adoption check, do not judge it as normal based only on Exit code 0. Usually, 0 means that the program finished without an error. However, runs that tried different handlers and found no camera at all can each finish with 0 as well.

We recommend including **camera ID list** in the acceptance criteria, along with the exit code.

### Test commands for preference list values

The preference list can be specified with the Environment variable `LIBCAMERA_PIPELINES_MATCH_LIST`. An Environment variable is a setting passed as a name and a value when a program is run.

In the command below, `uvcvideo` is the handler for USB video class cameras. `vimc` is the handler for a virtual media driver used for testing without a real camera. A driver is software that the Kernel uses to operate hardware. `invalid` is a value for testing a name that is not registered.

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

If the `matched` log never appears, interpret this as meaning that no `match()` succeeded. In this case, do not judge it as a pass even if the Exit code is 0.

### Configuration file state in test records

The range of attempts also varies with the list in the configuration file. So you must record the state of the configuration file together with the run results to compare them.

## <a id="d4-preferred-list"></a>Attempt scope set by the preference list

What you need to determine here is whether the vendor handler is tried under the current configuration. The preference list is not a setting that only determines priority. If the list exists, **the scope of attempts itself narrows to the list.**

The list is specified with the Environment variable `LIBCAMERA_PIPELINES_MATCH_LIST` or the `pipelines_match_list` item in the configuration file. If the Environment variable has a value, it takes priority over the list in the configuration file.

In the normal case, either no list is used, or the list contains the registered name of the vendor handler.

### <a id="d4-fig-preferred-list"></a>Factory iteration by list presence and return value

If there is a list, only the names in the list are tried. On either path, match() must return false to move on to the next target.

If a list exists, only its names are tried and unknown names are skipped. The search moves to the next target only when match() returns false.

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
> match() must return false before moving to the next target.  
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

### Environment variable and configuration file lookup

Do not change any Environment variable, and check in the order below, in the same execution environment as the application.

1. Run `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` to see which method was used for the attempts. `Found listed` means that the attempts used the list, and `Found registered` means that all registered factories were tried. If neither appears, check whether none of the names in the list are registered.
2. Run `printenv LIBCAMERA_PIPELINES_MATCH_LIST; echo $?` to see the state of the environment variable. If it is not set, the exit code is 1. If it is an empty string, an empty line is printed and the exit code is 0.
3. Check the user configuration file `$XDG_CONFIG_HOME/libcamera/configuration.yaml`. `XDG_CONFIG_HOME` is an environment variable that sets the location of the user configuration file. If this variable is not set, check `~/.config/libcamera/configuration.yaml`.
4. If there is no user configuration file, check the system configuration file. The user configuration file is also not read if `XDG_CONFIG_HOME` is an empty string.

The location of the system configuration file depends on the build's install location settings (`prefix`, `sysconfdir`, `datadir`). For example, a build that uses the `etc` and `share` directories under the install location searches in the following order. First, it checks `libcamera/configuration.yaml` under `etc`. If this file does not exist, it checks `libcamera/configuration.yaml` under `share`.

If the first file exists, the search does not move on to the second file, even if opening or parsing fails or `version` is not 1.

To find the actual location, use the command below to query the generated configuration of the build that produced the libcamera used by the application. If the build directory is not `build`, you must change the path written in the command.

```
grep -E "LIBCAMERA_(SYSCONF|DATA)_DIR" build/config.h
```

First check `configuration.yaml` under the printed `LIBCAMERA_SYSCONF_DIR`. If that file does not exist, check `configuration.yaml` under `LIBCAMERA_DATA_DIR`.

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

## Vendor handler registration and return conditions

Here, you determine whether the vendor handler can be a candidate for an attempt and whether `match()` returns correctly.

A vendor handler must inherit from PipelineHandler and be registered with a name using REGISTER_PIPELINE_HANDLER to be considered for matching. Registration adds a factory that creates the handler to the list.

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

The vendor's `match()` must do work that matches its return value. This is because the manager keeps creating a new handler and repeating the call until false is returned.

To succeed and return true, the handler must acquire the devices it needs, then create and register a camera. Then a new handler from the same factory tries again.

If it could not create a camera, it must return false. Then the loop ends, and that handler returns the devices it acquired as it is destroyed. Destruction means that the handler ceases to exist.

### True returns that can prolong retries indefinitely

- If it returns true without reserving a device, the next handler may return true again under the same conditions.
- If it returns true without creating a camera, the handler releases the device as it is destroyed, so the next handler can reserve the same device again.
- The same symptom can also occur if all registered cameras are rejected because of a duplicate ID.

### Failure and success returns in the RkISP1 handler

The RkISP1 handler returns false if it cannot acquire a matching device, verify its hardware revision, or initialize its device nodes. It attempts to create a camera for each sensor, which receives light and produces image data, and returns true if it creates at least one.

## Matching conditions for undetected devices

If your device is not picked up, determine whether the conditions the handler requires match the device's composition. The conditions are defined by the driver name and entities. An entity is a component that makes up a media device.

A device node is an access point that the operating system provides so that an entity can be opened and used. Below, 'node' means a device node.

A Regular expression is a notation that uses symbols to describe the pattern of the string to find. A handler requires entity names as exact names or Regular expressions.

### Driver name and entity condition table

Fill in the table below from the top. 'Common rule' is how the decision is made, and 'RkISP1 example' is an example from one handler. The example values are not common rules for all handlers. In 'Your value', write the details of your own device.

A required entity is one that must be present, and an optional entity is one that the handler decides on separately. Additional initialization is the further preparation the handler performs after the conditions are met.

| Check item | Common rule | RkISP1 example | Your value |
| --- | --- | --- | --- |
| Reservation state | Devices already reserved are not examined. | Same |  |
| Driver name | Must be exactly equal. | rkisp1 |  |
| Required entities | The name must be equal and a device node must exist. | rkisp1_isp, rkisp1_resizer_mainpath, rkisp1_mainpath, rkisp1_stats, rkisp1_params |  |
| Regex entities | Partial name matches are allowed, and the order rule is followed. | Not used |  |
| Optional entities | The handler decides separately. | rkisp1_selfpath |  |
| Additional initialization | Defined by the handler. | Hardware revision, node opening, camera creation per sensor |  |

### Regex entity results by encounter order

For each Regular expression, the device's entity list is examined in a fixed order. The left column of the table below is the order in which entities with matching names appear, and the right column is the decision result.

| Order of entities whose names match | Result |
| --- | --- |
| One with a node | Succeeds. |
| One with a node followed by another match (with or without a node) | Fails. A `Multiple entities match regex` error is logged. |
| One without a node followed by one with a node | Skips the item without a node and succeeds. |
| Only items without nodes | Fails. |

### Empty entity conditions and failures after matching

If both the required entity conditions and the regular expression conditions are empty, a match is made on the driver name alone. Include the necessary entities in the conditions so that unintended devices are not reserved.

Even if a device satisfies the condition table, no camera is created if initialization fails. Also, even if `match()` succeeds, registration in the camera list is not guaranteed. This is because a duplicate ID is rejected.

## Device return timing after camera release()

When you review application code, distinguish between ending the use of a camera and the handler returning its devices. Doing `release()` on a camera does not mean that the handler returns its devices.

Obtaining the right to use a camera chosen from the list is called acquisition (`acquire`), and `release()` is the function that gives that right back. While a camera is in use, its devices are locked so that other libcamera processes cannot use them. A Process is one running program. This lock is effective among participants that follow the same method.

### Handler lifetime through strong references

The manager's camera list and shared pointers held by an application are strong references that keep a Camera alive. A Camera also holds a strong reference to the handler that created it, so an application that retains a reference can keep the device acquired. The handler is destroyed and releases the device only when its last strong reference disappears.

### Resources freed by release, stop and destruction

In the table below, the middle column is what that action releases, and the last column is what still remains afterward. The enumerator is the part that finds the system's devices and manages them as a list.

| Behavior | What is freed | What remains |
| --- | --- | --- |
| Last `Camera::release()` | Inter-process lock | Device reservation by the handler |
| `CameraManager` stop | Camera references held by the manager | Camera references held by the application |
| Handler destruction | Device reservation | Device objects, while the enumerator is alive |

### Camera reference release before manager stop

In the shutdown procedure, we recommend that you first release the camera references held by the application, and then stop the manager.

### Device return outcome by reference release order

You must stop the manager after releasing all of the application's camera references. If the last reference is released after the stop, the deletion request is not processed, so the handler may remain and keep holding the device.

> Device return outcome by reference release order  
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
> reservation may remain.  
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

### Lock period within the device claim

The device hold lasts for as long as the handler keeps the device, and the lock is applied only while the application is using the camera.

> Lock period within the device claim  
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
> This is a normal single-camera case. A claim means the handler holds the  
> device, while a lock keeps other libcamera processes from using it during  
> camera use. Unlocking does not end the claim, which lasts until the handler  
> is destroyed.  
> v1 · Handler · Claim the device  
> v1 → v2 · Application acquires the camera  
> v2 · Handler · Lock the device  
> v2 → v3 · Last use is released  
> v3 · Handler · Unlock the device  
> v3 → v4 · Last strong handler reference disappears  
> v4 · Handler · Release the device claim

## Checks for the adoption decision

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Using a preference list lets you configure which handlers are attempted and in what order. |
| Applicability conditions | The vendor handler must be included in the build, and its registered name must not collide with that of another handler. |
| Where to start | In the same runtime environment as the application, check the `LIBCAMERA_PIPELINES_MATCH_LIST` environment variable and `pipelines_match_list` in the configuration file to see whether a preferred list is actually in effect. If a list is defined, check that it includes the vendor handler name. If there is no list, all registered factories are tried by default, so leave it unset instead of creating a new list just to add the name. |
| Success criteria | Check the DEBUG log for the vendor handler's attempt and the `matched` record; the expected ID must appear in the camera list. |
| Next checks | If there is no record of an attempt, check the spelling of the names in the list and whether an environment variable takes precedence. If the name is still absent from `Found registered` when run without the list, ask the vendor whether it is included in the build. |

[Start with the relevant section](#d4-preferred-list)

<a id="doc-5"></a>

For Vendors

# External camera notification, classification, and open-failure handling

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You may connect an external camera and receive a presence notification, yet still be unable to open its video stream. To claim hotplug support in a product, verify the connection notification and actual use separately.

<details open>
<summary>Terms in this document: Process, PRESENT, HAL, Android framework, and 6 more</summary>

- **Process**: A single running program. If you run the same program twice, there are two processes.
- **PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- **HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- **Android Framework**: The system code in Android that sits between apps and the HAL. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **NOT_PRESENT**: A status value that tells the framework a camera is gone.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **Resource Cost**: An estimate, from 0 to 100, of how much shared hardware is used when a camera is in use. A larger value means more use. The HAL reports it for each camera. If the sum for cameras not reported as devices that cannot be used together is 100 or less, Android considers that they can be open at the same time.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.

Other terms can be found in the [Glossary](#doc-2).

</details>

Even with the same external camera, an initialization failure prevents registration with the adapter and produces no presence notification. If registration succeeds but another process acquires access afterward, opening the camera may fail after the notification. Record notification and open results separately for both tests to establish release criteria and identify the failed stage.

**Can an external camera fail to open after a PRESENT notification?**

[Connection Paths from Apps to Cameras · Android HAL](#d1-fig-stack) · [Notification timing and open outcomes](#d5-fig-vendor-present-not-open)

[Risk of external camera removal and object deletion before callback registration](#d16-dev-removal-branches)

## Notification and opening structure for external cameras

What the product must decide is whether to offer external cameras and the scope of concurrent use. Hotplug means connecting or disconnecting a device while the product is running. If the requirements document only says 'hotplug support', you must separately define how far counts as passing.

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

## <a id="d5-vendor-requirement-levels"></a>Requirement levels for hotplug and camera use

This section explains how to distinguish, among the customer's requests, the items that are requirements from the items to be decided in the product. A Process is one running program. A configuration file is a file that records values such as the camera location, and it contains per-camera setting entries.

The table below is a starting point for comparison with customer requirements. 'Required' in the 'Category' column means that the item is in the public requirements document; it does not mean that the implementation has been verified. 'Optional' is an item for the product to decide, and 'Unconfirmed' is an item that still needs to be checked. The 'Item' column is the content of the requirement, and the 'Description' column is the related behavior or what to do first.

| Item | Item | Description |
| --- | --- | --- |
| Required | Support for connection and disconnection (hotplug) | The adapter has a path that reports additions and removals. |
| Required | Each camera is used by only one process at a time | The adapter acquires exclusive use of the camera when it opens it. |
| Optional (product decision) | Whether to offer external cameras as a product feature | The adapter can also register an external camera that has no configuration entry. |
| Optional (product decision) | Concurrent use of multiple cameras | You must first define the situations in which cameras are used together in the product. |
| Unconfirmed | Actual concurrent operation of the desired camera combination | This must be checked on the target device. |

### Shared hardware and limits of reported concurrency values

Cameras may share the same hardware path that processes images. While one Process is using such a camera, another Process may be unable to acquire it. Even then, the other Process can still query the camera list.

The adapter reports camera information that includes 'devices that cannot be used together' and 'Resource cost'. Resource cost is an estimate of the amount of shared hardware used when the camera is in use.

The public adapter leaves the list of devices that cannot be used together empty and reports the Resource cost as 0. It puts the same values in every camera, so you must not use these values to conclude that concurrent use is possible.

## PRESENT notification versus successful opening

PRESENT indicates that a camera is registered, so successful opening must be tested separately.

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

### <a id="d5-fig-vendor-present-not-open"></a>Notification timing and open outcomes

If acquisition or initialization fails during registration, there is no notification, and opening can still fail after a notification is received.

An open error is returned if the camera ID is no longer in the list or exclusive access cannot be acquired. If acquisition or initialization fails during registration, no notification is sent.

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

### Separate tests for notification and opening

Ask the development team to test connecting and opening a camera on the target product. Record receipt of `PRESENT` and a successful open separately. Both results must appear for it to be normal.

If there is no notification, check the log of the registration process. A log is a record that a program leaves while it is running. If opening fails, check the error code. An error code is a value that tells you what kind of failure the request had.

### Product behavior for open failures after notification

The product behavior must include the case where opening fails after the notification is received. The product must decide whether to retry and how to inform the user.

## Internal and external classification by location and configuration

This section explains the conditions and exceptions under which a camera is handled as external or internal. USB is a standard for connecting a computer and peripheral devices. A camera connected over USB is not always handled as external.

UVC is a standard that defines how video devices such as webcams communicate over USB. Some cameras are reported as external even though they are fixed to the device, such as a UVC camera built into a laptop. The code description states that the intent is to specify the location in the configuration file to correct such cases.

### New camera registration by location and configuration

A new camera is a camera that has not yet been successfully registered in the current process. An internal candidate is a camera being considered for registration as an internal camera. A new camera with no location information at all is also handled as an internal candidate.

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

### Location configuration and registration checks for internal cameras

If there is a camera to be treated as built-in, check the location entry in the configuration file with the development team. It is normal if the camera is registered as shown in the results in the table. If it is registered differently or there is no notification, check the configuration entry and the log.

### Precedence between reported and configured locations

If the device reports front or back and the configured value differs, the adapter uses the value reported by the device. The warning log left in this case is `Camera location does not match configuration file`. The configured value takes precedence when the device reports external.

### IDs, classification, and notifications on reconnection

If a camera reconnects with the same camera identifier within the same process, it keeps its previous ID and classification. If there is a callback and re-registration succeeds, a `PRESENT` notification is sent even for a built-in camera.

A camera classified as built-in does not increase the number of cameras reported by the adapter again, even when it reconnects. Removing a built-in camera does not send a `NOT_PRESENT` notification, and the reported number of cameras does not decrease either.

## <a id="d5-vendor-first-checks"></a>Notification and opening failure diagnosis and release risks

This section explains the information to secure first when there is no notification or opening fails, and the risks to review before release.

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

Ask the development team to run connection, notification, open, disconnection, and reconnection once, in that order, on the target product. Ask them to record the following items for each connection.

- Camera identifiers
- HAL ID
- Notification received
- Error codes and logs

For the HAL ID to appear in the log, you must enable the HAL's Debug log. The Debug log is a record that captures details down to the internal operation of the program.

### Risks of removal before callback registration or during use

The following two risks must be reviewed before release.

- If an external camera is disconnected before the notification callback is registered, the code has a path that performs an invalid memory access.
- Safe shutdown when an open camera is disconnected is marked as remaining implementation work.

## Applicability and acceptance criteria for external camera support

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Separating required items, product decision items, and unverified items helps avoid promising that notification support alone guarantees camera usability. |
| Applicability conditions | This guide applies to products that use the Android adapter of libcamera. |
| Where to start | First, decide whether external cameras will be offered as a product feature. If any camera is to be treated as internal, check the location entry in the configuration file with the development team. |
| Success criteria | For the connection criterion, check by recording receipt of `PRESENT` and a successful camera open separately. For the disconnection criterion, check receipt of `NOT_PRESENT`, that no abnormal termination occurs when disconnecting while open, and that disconnecting before callback registration is safe (receiving a notification before registration is not required). Both criteria must be met. |
| Next checks | If no notification arrives, collect the logs from the registration process; if opening fails, collect the error code at that time and the logs immediately preceding it, and send them to the development team. |

[Start with the relevant section](#d5-vendor-requirement-levels)

<a id="doc-6"></a>

For Vendors

# Conditions and stop criteria for simultaneous Raw and preview capture

Review copy

English translation · human review pending. Review states below refer to the Korean source.

During board testing, a request for preview and Raw together may return no configuration candidate. Raw is the original image data from the sensor. This chapter examines when a product that needs both images at the same time can continue testing and when it must stop pursuing the configuration.

<details open>
<summary>Terms in this document: Raw, Sensor, RkISP1, ISP, and 14 more</summary>

- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **YUV**: A way of representing image color as one brightness component and two color difference components.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **PiSP**: The name of the image processing hardware used in the Raspberry Pi 5. libcamera handles it with a pipeline handler separate from the one for the VC4 family.
- **Packing**: The way pixel values are stored in memory. There is a way that stores the bits contiguously with no gaps, a way that stores them in compressed form, and a way that does not group them. Even with the same bit depth, the data layout differs if this way differs.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.

Other terms can be found in the [Glossary](#doc-2).

</details>

In rkisp1, even if a combined role request is rejected, you can continue with additional tests if you obtain a candidate for each role separately. Even if you add processed video and Raw directly to a configuration with two paths, validation removes either Raw or processed video according to the first entry if the preliminary checks pass. A product that requires both outputs at the same time must not adopt the configuration merely because a candidate can be created.

**Should testing stop if there is no candidate for the preview and Raw combination?**

[From Camera Discovery to Capture Start · Config validation](#d1-fig-discovery) · [Test paths by candidate and check results](#d6-fig-vendor-raw-and-preview)

[Candidate rejection for combined roles and removal of a directly added Raw entry](#d17-dev-rkisp1-paths)

## <a id="d6-vendor-basics"></a>Configuration stages and checks for stream combinations

What is being determined is whether the desired video combination carries through to an actual camera configuration.

The raw data from the sensor goes through the ISP. The ISP is a processing unit that turns this data into a usable image through steps such as color correction. The image converted this way is the processed image, and the preview is received as a processed image.

Raw is sensor data before it is converted to a processed image format. This data is in Bayer format. In the Bayer format, red, green and blue pixels are arranged in a fixed order.

A stream is a single output through which the camera sends images. So receiving Raw and preview together requires two streams.

You request a video combination from libcamera. libcamera is an open source library that handles cameras with complex structures.

Within libcamera, a pipeline handler takes care of the processing that differs for each kind of device. Below, it is also called a handler for short. `rkisp1` and `imx8-isi` are different handlers, so their results can differ even for the same request.

A request starts from a role. A role means the intended use. For example, `Viewfinder` is the preview role and `Raw` is the Raw role.

libcamera takes roles and creates a candidate configuration. The candidate holds configuration entries in order, one per stream, and each entry has a format and a size. If a candidate cannot be created, it returns the empty value `nullptr`.

The candidate is checked with `validate()`. This function fixes the settings as needed and reports one of the following statuses.

- `Valid`: The configuration is valid.
- `Adjusted`: It can be configured, but it may differ from the request.
- `Invalid`: The configuration is not valid.

Finally, `configure()` applies the configuration to the camera. This function succeeds if it returns 0 and fails if it returns a negative number.

If all is normal, every required stream remains. The Format and size are within the product's allowed range, and `configure()` returns 0.

Check in the following order.

1. Write down the original request.
2. Receive the candidate.
3. Compare the configuration before and after calling `validate()`.
4. Record the return value of `configure()`.

## <a id="d6-vendor-raw-and-preview"></a>Simultaneous Raw and preview restrictions on rkisp1 and imx8-isi

Here we determine whether Raw and preview can be received at once from the same camera. The conclusion is that neither `rkisp1` nor `imx8-isi` can configure this combination.

`imx8-isi` can return a candidate with two entries. However, it either makes both entries Raw or changes the Raw entry to a processed image format. So you must not conclude from the number of entries alone that simultaneous reception works.

### Output paths, ISI pipes, and video formats

The ISP of `rkisp1` has output paths called the main path and the self path. The self path may or may not be present, depending on the configuration.

ISI is a device in the i.MX8 family that receives video input and processes its size and Format. A pipe is a processing unit inside ISI that is connected to a Sensor input.

To add an entry to the candidate, use `addConfiguration()`. Below, this is called direct addition.

Formats for processed video include YUV types and RGB types. YUV represents color as one brightness value and two color differences. RGB represents color as red, green, and blue.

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

On the board, run both the role request test and the direct addition test. If the results match the table above, the two streams cannot be received at the same time.

First, run the role request test in the following order.

1. Request `{Viewfinder, Raw}` and `{Raw, Viewfinder}` separately and record whether you received a candidate.
2. If you received a candidate, compare the number of entries, Format, and size with the original request, entry by entry.
3. If you get `nullptr`, move on to the direct-add test.

The candidate received from a role request is a value that has already been adjusted once. So even if `validate()`, called again, is `Valid`, that does not mean there was no adjustment. For this reason, you must compare it directly with the original request.

Next, run the direct-addition test in the following order.

1. Generate a candidate with one role.
2. Use `addConfiguration()` to add the entry from a candidate generated separately with the other role. Test both orders: processed video first and Raw first.
3. Record the entry count, formats, and sizes before and after `validate()`, and the returned status.
4. If the result meets the product requirements, call `configure()` and record the return value.

Even if you have not changed the candidate, you must call validate() and check the result. If the camera state check passes, configure() validates it again and rejects any result other than Valid with -EINVAL, indicating an invalid request.

### <a id="d6-fig-vendor-raw-and-preview"></a>Test paths by candidate and check results

The direct-add test still proceeds even if the role-based request returns nullptr.

Even if the role combination request returns nullptr, if candidates for all required individual roles can be obtained, directly add an entry from one candidate to the other and test both orders. If a required individual role candidate is also nullptr, this direct-addition test cannot be performed. If validate() returns Invalid or the result does not meet the requirements, stop testing that configuration. The direct-addition path in the diagram below also applies only when candidates for all required individual roles have been obtained.

> Test paths by candidate and check results  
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

## <a id="d6-vendor-stream-limits"></a>Per-camera stream limits by board configuration

Here we determine the maximum number of streams that one camera on the target board can receive.

The upper limit is not determined by the platform name alone, so you must check the board's setup first. Platform is a term that refers to the chip, board and drivers that use the camera, taken together. A driver is software that operates hardware.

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

Here you judge the result of directly adding a Raw entry and a processed image entry together on Raspberry Pi.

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

Here you judge whether to accept the result or to stop applying it.

### Role, stream configuration, buffer, and Request counts

The meaning of "two" or "four" depends on what is being counted.

A buffer is memory that holds the data of one image frame. A `Request` is a unit of work that holds buffers and control values and is put into the camera's queue.

The table below shows what each value counts, with examples from an assumed product.

| Value | What is counted | Example in an assumed product |
| --- | --- | --- |
| Role count | Uses initially wanted | Preview and Raw, 2 |
| Stream configuration count | Outputs remaining after adjustment | Can drop to 1 |
| Buffer count (`bufferCount`) | Buffers used for one stream | At least 4 on `rkisp1` |
| Request count | `Request` queued for capture | Decided by the application |

Having 4 buffers does not mean you can receive 4 streams. Adding several `Request` objects does not increase the number of streams either.

### validate result comparison and configure revalidation

If validate() returns Adjusted, compare the changed entries with the original request to determine whether they meet the product requirements.

### Configuration adjustment and Adjusted result on recheck

In this hypothetical case, configure rechecks a configuration whose earlier adjustment was accepted, and gets Adjusted. Camera then rejects the request by returning -EINVAL to its caller. Adjusted from the first check is not itself a permanent failure. Valid on the recheck is only a precondition for applying the configuration and does not guarantee success.

> Configuration adjustment and Adjusted result on recheck  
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

## Adoption checks for the target board

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Calculating the upper limits for the board configuration first makes it possible to filter out unsupported stream combinations before they are finalized as requirements. |
| Applicability conditions | The upper-limit rules concern `rkisp1` and `imx8-isi`, so you need to know the target board's platform, number of cameras, and pipe or path configuration. |
| Where to start | Write down the required number of streams and the acceptable ranges of formats and sizes, then ask the development team for the `validate()` and `configure()` results for that combination. |
| Success criteria | The configuration stage criteria are considered met if all required streams remain, formats and sizes are within the acceptable ranges, and `configure()` returns 0. |
| Next checks | If the criteria are not met, do not rely on a single status value; compare the entry count, formats, and sizes of the original request and the result to identify the condition under which they diverged. |

[Start with the relevant section](#d6-vendor-stream-limits)

<a id="doc-7"></a>

For Vendors

# Sensor support conditions and setup failure checks for new boards

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Even if a sensor produces images on a new board, it may not yet deliver the required field of view and frame interval. Before deciding to adopt it, review the driver and sensor documentation and test the required mode on the target board.

<details open>
<summary>Terms in this document: Sensor, Field of view, binning, skipping, and 16 more</summary>

- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Field of View**: The extent of the scene that the camera captures at one time. Reading only part of the Sensor narrows this extent.
- **Binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- **Skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **Pixel Array**: The grid of all the pixels placed on the sensor. It also includes pixels that are not used in the image.
- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Bit Depth**: The number of bits used to represent one pixel value.
- **Analog Crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Pixel Rate**: The number of pixels per second used to calculate sensor output timing.
- **Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.

Other terms can be found in the [Glossary](#doc-2).

</details>

The same output size can yield different fields of view when the actual readout regions differ. Binning and skipping reduce size while preserving the field of view. The current sensor configuration implementation ignores crop and subsampling when calculating size, so do not assume the requested values were applied; check the actual region on the target board. To assess the requirements, also compare the frame time calculated from the current blanking values and pixel rate with the measured frame interval.

**What should I check if the calculated frame interval differs from the measured value?**

[From Camera Discovery to Capture Start · Apply config](#d1-fig-discovery) · [From request records to frame interval measurement](#d7-fig-vendor-device-comparison)

[Flip control failure between format testing and application, and the format returned after application](#d18-developer-try-versus-set-format)

## Readiness items and check order for sensor adoption

This section explains the preparation items needed for the adoption decision, the relationships between the items, and the order of checking them.

Using a sensor requires a kernel driver that controls the hardware. Check whether libcamera can read the format, which describes the image size and data representation, and the controls, which are configuration settings, from the driver. Also check whether the driver supports the Selection API for sensor region information.

Even when the driver is ready, two things must be checked separately. The first is a component called the helper, which interprets setting values that differ from Sensor to Sensor.

The second is the tuning file, which contains values that adjust image processing. Check the tuning file for each Platform. Platform is a term that refers collectively to the chip, the board, and the drivers on them.

Finally, check the Sensor mode. A Sensor mode is an operating combination that determines which region the Sensor reads and at what size and in what way it outputs images.

What to check in a Sensor mode is whether it delivers the required resolution and frame rate. The resolution is the number of pixels across and down an image, and a pixel is a single dot that makes up the image. The frame rate is the number of images output per second.

The check order is as follows.

1. Check the physical connection between the sensor and the board.
2. Check the controls and region information provided by the kernel driver.
3. Check the sensor-specific helper.
4. Check the tuning file for the target platform.
5. Check the required resolution and frame rate.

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

## <a id="d7-vendor-driver-requirements"></a>Missing driver information and sensor initialization failure

This section explains how to determine whether the driver provides the information that libcamera needs to initialize the Sensor. Even a driver that has produced images with another program cannot be assumed to be safe. This is because libcamera has to read more information than just the Format.

The required information includes exposure and gain. Exposure is the setting for how long the Sensor receives light. Gain is the setting for the factor by which the Sensor signal is amplified.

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

If everything is normal, `CameraSensorRaw` reads the default crop area and the current crop area. Then, after checking all six controls, it proceeds with the next initialization.

If even one control is missing, an error is returned. In this case, a message saying that the Kernel driver needs to be fixed is left in the log. A log is a record of operations that a program leaves. Initialization also fails if either of the two crop regions cannot be read.

### RAW sensor crop query and control checks

If the area query or mandatory control check fails, sensor initialization does not proceed.

> RAW sensor crop query and control checks  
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

Please confirm the following with the driver supplier.

- Which sensor implementation path is used
- Whether the six controls and region queries are supported
- What the unit of the exposure value is

The unit of the exposure value must be image lines, that is, a number of lines in the image. A driver that does not follow this produces wrong results. The check above only looks at whether the control exists and does not determine its unit. Therefore, passing the check does not mean that the value is correct.

If you need to flip the image vertically or horizontally, there is more to check. It must be possible to write values to the flip controls.

The order in which color pixels are arranged on a RAW Sensor is called the Bayer pattern. If flipping changes this pattern, the driver must report the change correctly.

There is a difference between the documentation and the implementation. The driver requirements document classifies `V4L2_CID_CAMERA_ORIENTATION` and the Selection API as optional requirements. The Selection API is an interface for querying or setting rectangular areas such as the crop. However, `CameraSensorRaw` checks more strictly than the document, as described above.

There is also another kind of Sensor implementation, called `CameraSensorLegacy`. If the driver has no placement information, this implementation logs a warning and sets an error value. If it cannot read the areas, it substitutes default values.

## Sensor-specific gain conversion and platform-specific tuning

This section explains what to prepare for brightness and image quality beyond the mandatory controls. Having a control, interpreting its value correctly, and tuning image quality are separate preparation items.

The control value for analogue gain is called the gain code, and its unit differs from Sensor to Sensor. For example, a code of 100 does not mean that the gain is 100 times.

Converting between a code and the actual gain requires a Sensor-specific helper. In the code, the name of this component is `CameraSensorHelper`.

The tuning file must be checked separately to match the image processing of the platform. Having a file that is used on one platform does not mean that preparation for another platform is complete.

In the table below, the left column lists the items to review, and the right column lists the material to request from the supplier.

| Check item | Evidence to request from the supplier |
| --- | --- |
| helper | Whether the sensor model is registered, and the gain conversion rule |
| tuning | A file matching the target platform and sensor model |
| Image quality | Results evaluated under the target lighting and mode |

Check for the helper and the tuning file by Sensor model name in the libcamera version you will use. Even if the files exist, you must evaluate image quality on the target board.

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

The analog crop is not checked. Binning and skipping are only checked for being nonzero, and they are not used when selecting a Format or applying it to the Sensor.

Therefore, modes with the same output size are not distinguished at this step, even if their crop or binning differs. A result where `isValid` is true also does not mean that the Sensor supports that combination.

So do not use the output size as the only acceptance criterion. Write the required Field of view, crop, and downscaling method in your requirements. The Field of view is the extent of the scene that the camera captures at once. Then ask the driver supplier for evidence about that mode.

If the application does not specify a Sensor configuration, the pipeline handler chooses the mode. The pipeline handler is a component that takes care of the processing for each kind of device, and the selection rules differ by Platform.

Raspberry Pi uses the largest RAW output as the reference. If there is no RAW output, it uses the default bit depth and the size of the largest output as the reference. The function that selects a Format based on this reference is `findBestFormat`.

RkISP1 is the name of an ISP, and of its driver, found in some Rockchip chips and other hardware. An ISP is a processing unit that turns raw Sensor data into usable images. In libcamera, the pipeline handler of the same name is in charge of this ISP. This handler selects the Sensor Format after it assigns the paths through which images will be output.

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
> This calculation assumes no separate digital crop.  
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

Even if a format test passes, application can fail while setting flip controls. If format application fails afterward, the changed flip values may remain, so check the state after failure on the target board as well.

A successful return also does not mean that the request and the result are the same. The driver may change the size and the format code before returning them. The format code is a value that indicates the data format.

`applyConfiguration`, which applies the Sensor configuration, returns success without comparing the returned values with the request again. The Bayer arrangement order may also change depending on flipping.

If it fails, use the log to determine at which stage it failed: `validate`, flip setting, or format setting. Even if it succeeds, compare the returned size and format with the requested values.

On some Platforms, side effects may remain after applying fails.

The RkISP1 pipeline handler configures the links before the Sensor. A link is a connection between one device and another. No code that reverts the links is visible in `configure`, so the changed links may remain if the Sensor step fails. If a failure occurs in the step that configures a video output path, the Sensor and ISP have already been configured.

Raspberry Pi releases the Buffers before it configures the Sensor. A Buffer is memory that holds the data of one image. It also clears the `External` mark that was attached to the video outputs. No code that restores these after a failure is visible, so the released and cleared state may remain.

## <a id="d7-vendor-device-comparison"></a>Measured checks of applied settings and frame time

This section explains what to check, and in what order, when the calculated frame time differs from the value on the actual device. Before doubting the formula, first check that the conditions used in the calculation were actually applied to the device.

1. Record the requested bit depth, crop, binning/skipping, and output size.
2. Record the output size and format code returned after application.
3. Read the current analog crop. Check binning/skipping separately in the driver configuration material.
4. Read the current horizontal and vertical blanking and the pixel rate, then recalculate the frame time.
5. Measure the interval between consecutive frames and compare it with the calculated value.

### <a id="d7-fig-vendor-device-comparison"></a>From request records to frame interval measurement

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
> This is the comparison order to follow during adoption.  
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

## Conditions and success criteria for sensor adoption

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Checking the driver controls, per-sensor helper, tuning file, and actual modes separately can reveal preparation items that are easy to miss when an adoption decision is based on video output alone. |
| Applicability conditions | First confirm with the supplier whether the RAW sensor is handled as `CameraSensorRaw`, and define the target platform, libcamera version, and required resolution and frame rate. |
| Where to start | First, ask the driver supplier whether the six required controls, including `V4L2_CID_EXPOSURE`, and the region queries are supported, and what units the exposure values use. |
| Success criteria | Use the following as success criteria: on the target board, the returned output size and format match the request; the current analog crop readback and the binning/skipping confirmed from driver configuration data match the requirements; and the measured frame interval and image quality meet the defined requirements. |
| Next checks | If sensor initialization is rejected, send the log to the supplier and ask them to identify which control or region query is missing. |

[Start with the relevant section](#d7-vendor-driver-requirements)

<a id="doc-8"></a>

For Vendors

# State checks and retry decisions after path setup failures

Review copy

English translation · human review pending. Review states below refer to the Korean source.

If no video appears after you reconfigure a camera path, first check the state an earlier failure left the device in. This chapter distinguishes candidate paths from actual connections and examines the conditions for adopting a path and testing it again.

<details open>
<summary>Terms in this document: color space, Format, pad, Kernel, and 11 more</summary>

- **Color Space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Active Route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Formatter**: A device that adjusts the format of the pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **Crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **Competing Link**: Another link that is connected to a device on the path to be used but is not used by that path. Some devices cannot enable several links at once, so such a link must be disabled first.

Other terms can be found in the [Glossary](#doc-2).

</details>

Even when two tests use the same code and size, one may have a color space different from the requested one. Common format propagation does not return an error for a color space difference alone, so you must read and compare the color space of each pad separately from checking whether configuration succeeded.

**What should I check before retrying a failed path configuration?**

[From Camera Discovery to Capture Start · Apply config](#d1-fig-discovery) · [Kernel query, cache check, recovery review](#d8-fig-vendor-retry-and-test-trust)

[Handling branches for code and size mismatches and color space differences](#d19-dev-format-propagation-and-color-space)

## Camera path components and conditions for a normal state

The image data output by the sensor passes through several devices in turn and arrives at the video input device. A connection point on a device where data enters or leaves is called a pad. The side where data enters is a sink pad, and the side where it leaves is a source pad.

A link is a connection between a source pad of one device and a sink pad of another device. A link has an enabled or disabled state.

A route is a setting that connects a sink pad and a source pad within one device. A route that is currently set to be connected is called an active route.

A Format is the size and data representation that devices must match when they exchange video. Video can be sent only when the Formats of the two connected pads match.

libcamera is an open source library for handling cameras on Linux and other systems. The part of libcamera that handles the processing for each device type is called a pipeline handler, or handler for short.

To judge the result as correct, the required links must be enabled. The format read back from each pad must also match the requirements. These values are determined at different times, so you must read each at the appropriate time.

If path setup fails once and you try again, a required link may still be disabled. So check the actual state of the device before increasing the number of retries.

## Candidate paths checked against actual device state

What you need to decide here is whether the result that a path was found also matches the actual device state.

### Candidate paths versus link activation

The following is an example configuration for explanation, not a real board. In this example, the sensor is connected to a formatter. A formatter is a device in the middle of the path that matches the format of the pixel data.

A `crossbar` is a switching device that connects several sensor inputs to video processing paths. The formatter in the example has two source pads. The two pads are connected to the `crossbar` by link A and link B, respectively.

A candidate path found by MediaPipeline is different from a path that is actually enabled. If only the route toward A is active at the sink pad reached by the search, only A becomes a candidate. If no active route can be obtained, all source pads become candidates. Even if you enable the link to A, you must separately check whether the device accepts the requested format unchanged.

### Link candidate selection from active formatter routes

Illustrative configuration. Candidate selection is independent of whether links are enabled.

> Link candidate selection from active formatter routes  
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

### Timing of ISI route, link and format setup

ISI is a device in the i.MX8 family that receives video input and processes its size and format. In the handler responsible for ISI, the device state is determined at three separate points in time.

1. In the `match` stage, which finds the devices, the path is recorded and a routing table is created. The routing table is the list of routes to apply to the `crossbar`. The `MediaPipeline` processing that records the path does not change links or routes. At this stage, the routing table is not written to the `crossbar` device.
2. Obtaining the right to use a camera is called acquisition. The routing table is applied to the device at the first acquisition.
3. In the `configure` stage, which configures the camera, the links are enabled first. Then the sensor format is set and passed on to the following devices in turn.

If applying the routing table fails, camera acquisition also fails. If there is already an acquired camera, the routing table is not applied again.

Therefore, read and judge the routes of the `crossbar` after acquisition succeeds. Read and judge the links and formats after `configure` succeeds. The mere fact that a link is disabled before `configure` is not enough to judge it a defect.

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

An indicator of the state of a link is called a flag. The `MEDIA_LNK_FL_ENABLED` flag indicates that the link is enabled. The `MEDIA_LNK_FL_IMMUTABLE` flag indicates that a program cannot change the enabled state.

A format contains a code, which is a value that indicates how the data is represented. A color space is information that defines things such as the color reference and the value range.

The first column of the table below is the value to check, and the second column is what to look for in that value.

| Values to check | What to look at |
| --- | --- |
| Route state | Sink pad and source pad that are actively connected inside a device |
| Link state | Two flags of a link between devices |
| Actual Format | Code, size, and color space read back from each pad |

The expected result is that the required path is connected and the formats match the requirements. If the result differs, do not judge it as correct, even if the path search succeeded.

### Color space omitted from format propagation checks

The common handling that passes on the Format in order compares only the code and size. Therefore, it passes even if the color space differs.

If there is a required color space, you must read and compare the format on each pad. What you read here is the format currently applied on the device, which the code refers to as `ActiveFormat`.

### Special cases in route fallback and color space conversion

In the following cases, the search treats all source pads as candidates. The result is the same even if other sink pads have active routes.

- When the device does not support routing
- When the sink pad that was reached has no active route
- When opening or querying the device fails
- When the source pad number of a route is wrong

Therefore, you must not judge that the routes are correct solely from the fact that the path search succeeded.

V4L2 is the kernel interface that programs on Linux use to control video devices. If the driver returns `V4L2_COLORSPACE_DEFAULT` as the color space, libcamera's color space value is left empty (`std::nullopt`).

RGB is a way of representing color with red, green, and blue. If a code unknown to libcamera has a non-default color space attached, libcamera logs a warning. It then converts it by assuming RGB encoding.

## <a id="d8-vendor-retry-and-test-trust"></a>Retry conditions and test coverage after setup failure

What you need to decide here is whether it is acceptable to retry the same settings as they are.

### Partially applied settings and cached link state

In the example, if enabling the link on the crossbar side fails after the link on the sensor side has been enabled, the earlier link remains enabled. A failure during format propagation also leaves settings that have already been applied in place, so failure does not mean the original state has been restored.

libcamera keeps its own stored copy of the link state. This stored value is called the cache here. `flags()` returns the cached link state without querying the device again.

The cache is updated when libcamera succeeds in enabling or disabling a link. So checking only `flags()` cannot reveal a device state that another party has changed.

### Failure stage identification and device state requery

Check in the following order.

1. Identify the failed step from the log and the return value. For example, the handler in charge of the ISI leaves the log `Failed to set up pipe links` if it cannot enable a link.
2. Check the actual link state by a method that queries the kernel again, such as `media-ctl -p`. Query routes and active formats again from the device as well.
3. Compare the queried link state with the `flags()` values.
4. Check how the handler you use treats links on retry.

### <a id="d8-fig-vendor-retry-and-test-trust"></a>Kernel query, cache check, recovery review

A recommended inspection order, not a recovery procedure that the code performs automatically.

Check the failed step and return value, then query the links, routes and formats from the kernel again. Compare the link state with the flags() cache, then check how the handler resets links.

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

The state left after a failure differs from handler to handler. For example, the `simple` handler disables competing links while it sets up the path. A competing link is a link that is connected to a device on the path to be used, but is not used by that path.

If `configure` fails, the state of the camera object is not updated. Even if the previous state was Configured, which means configuration was complete, this does not mean the hardware has returned to the previous configuration.

## Conditions and success criteria for path adoption

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Querying the actual link state and the format of each segment again reduces the chance of deciding whether to adopt a path while wrongly assuming that the settings have been restored. |
| Applicability conditions | You should be able to retain the log and return value of the failed step and check whether another camera uses the same media device. |
| Where to start | First, check that the links on the required path are enabled by querying the kernel again, for example with `media-ctl -p`. |
| Success criteria | After `configure` succeeds, all required links must be enabled, and the code, size, and color space read back from each pad must match the defined requirements. |
| Next checks | If the retry fails again, send the supplier a record comparing the queried link state with the libcamera `flags()` value, and ask them to confirm how the handler in use handles retries. |

[Start with the relevant section](#d8-vendor-retry-and-test-trust)

<a id="doc-9"></a>

For Vendors

# Buffer responsibilities and acceptance checks for missing first frames

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Consider a UVC webcam that configures successfully but never delivers its first frame. Testing and troubleshooting depend on who supplies the buffer for a frame and when that buffer is reclaimed.

<details open>
<summary>Terms in this document: Buffer, UVC, Format, bufferCount, and 7 more</summary>

- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **bufferCount**: A configuration value giving the number of buffers to use for one stream.
- **Stride**: The number of bytes in memory from the start of one image line to the start of the next.
- **FrameBuffer**: A FrameBuffer is an Object that holds the Memory layout of the Planes for a Frame together with completion Metadata. Check the storage layout and capture result separately: they describe different things.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **inode**: a number that identifies a file object. It is used to compare whether different fds point to the same object.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **SKIP**: A test result marked as skipped (SKIP) is neither a success nor a failure. A skipped test is not used as verification evidence for any behavior.

Other terms can be found in the [Glossary](#doc-2).

</details>

Even with the same two-plane buffer, queue registration is rejected if the device format requires one plane and there is a gap between the planes. If the device format requires two planes, the buffer can pass the continuity check, but the plane offsets are not passed to the device, so you must also check the actual image and device support.

**What is needed to wait for the first frame after UVC camera configuration succeeds?**

[From Camera Discovery to Capture Start · Start capture](#d1-fig-discovery) · [Buffers and stream start needed for queuing](#d9-fig-vendor-first-frame)

[Queue checks and index return by plane count](#d20-dev-queue-index)

## Prerequisites and buffer responsibility for first-frame waiting

This section explains the conditions under which you can wait for the first frame after configuration succeeds, and who is responsible for the Buffers. A frame is a single captured video image.

### Stream configuration versus buffer memory

The application is the program that uses the camera. A stream is one output through which the camera sends out video. The application first sets the stream's resolution and pixel Format (the way pixels are represented as data).

Successful configuration means that the Format, size, and Buffer count have been decided. It does not mean that the memory to hold the image has been passed to the device. So the first frame may not arrive even if configuration succeeds.

StreamConfiguration holds bufferCount, the number of buffers; stride, the byte distance between rows; and frameSize, the size of a frame. A separate FrameBuffer points to the actual memory. Each plane that holds part of the image data has an fd identifying its memory, an offset specifying its start, and a length specifying its size.

### UVC slot preparation, stream start and buffer queuing

The `UVC handler` is in charge of UVC cameras. A handler is a libcamera component that does the processing suited to a type of device, and libcamera is a library for working with cameras.

To wait for the first frame, the following three steps must succeed in order.

1. Import slots are prepared. Importing lets the device receive and use buffers that already exist, and a slot is the place where such a buffer goes.
2. Start the stream. This is the step where the video device, which sends and receives video data, begins operating.
3. Queue registration. This step passes the `fd` of the previously secured buffer to the device so that the buffer waits for its turn to be filled with video.

`FrameBufferAllocator` is an optional allocator that an application can use to create buffers. Even when you use buffers created by this allocator, UVC only prepares the requested number of `DMABUF` slots at start. `DMABUF` is a method where the device receives and uses memory shared through an `fd`. Each buffer's `fd` is passed when the buffer is queued. So even if allocation and start succeed, a problem with a buffer itself can show up at queueing.

### <a id="d9-fig-vendor-first-frame"></a>Buffers and stream start needed for queuing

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
> The first frame can be awaited only if buffer allocation and stream start  
> are both complete and queueing then succeeds.  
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

A request is a unit of work that holds the Buffers and control values to use for capture. The application submits a request with `Camera::queueRequest`. Even if this function returns 0, it does not mean that queueing to the device succeeded. This is because the function passes the request to the handler side for processing and returns immediately.

Ask the supplier for the return values and error logs of allocation, import, start, and queueing. Each step must succeed before you can wait for the first frame. If there is a record of a failure, identify at which step it failed.

### Owners of buffer supply, deletion and reclamation

First settle the following three things with the supplier.

1. Decide who supplies the buffers. The application can provide buffers from an external device or an external allocator. When it has no way to obtain buffers, it can choose `FrameBufferAllocator`.
2. It determines who deletes the buffers. The application owns the buffers that the allocator created. A Buffer that has been queued and has not yet completed must not be deleted. The allocator's release function `free` does not check whether a Buffer is in use, so the application must enforce this itself.
3. Decide who reclaims external Buffers. This must be stated in the supplier-side contract.

## Plane layouts acceptable to the device

This section explains how to determine whether the device can accept the plane layout of a Buffer.

### Contiguity by first offset, lengths and shared memory

Multiple planes can use the same `fd` and separate their positions with `offset`. The planes of `FrameBuffer` correspond to the color components of the pixel Format. The number of V4L2 planes that the device Format requires can differ from this. V4L2 is the interface through which programs on Linux work with video devices.

The table below is a simplified example of 640×480 video with a brightness component plane (0) and a color difference component plane (1). `offset` is the start position, `length` is the length, and the end position is the sum of the two. The unit is bytes.

| Layout | Plane | `fd` | `offset` | `length` | End position |
| --- | --- | --- | --- | --- | --- |
| Adjacent layout | 0 | 10 | 0 | 307200 | 307200 |
| Adjacent layout | 1 | 10 | 307200 | 153600 | 460800 |
| Layout with gaps | 0 | 10 | 0 | 307200 | 307200 |
| Layout with gaps | 1 | 10 | 311296 | 153600 | 464896 |

For a buffer to be considered contiguous, the first offset must be 0, and each subsequent offset must equal the sum of the preceding lengths. All fd values must be the same or have the same inode identifying the same memory object. A layout with adjacent planes meets these conditions, but a layout with a 4096-byte gap is non-contiguous. The result is stored in the buffer, and creation does not fail solely because the buffer is non-contiguous.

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
> Connectors show memory position order within the same fd 10, not processing  
> or time order. Plane 1 ends at 464896. These values are illustrative  
> examples, not measurements from a real device.  
> v1 · Plane 0 · offset 0  
> v1 → v2 · Adjacent in memory  
> v2 · Gap · offset 307200  
> v2 → v3 · Adjacent in memory  
> v3 · Plane 1 · offset 311296

### V4L2 plane-count checks and offset forwarding limits

The next result depends on the number of V4L2 planes in the device format.

- If the device Format has one plane, a two-plane Buffer with a gap is rejected by the queue check with `-EINVAL` (an error that reports an invalid value or request).
- If the device Format has two planes, the counts are equal, so the contiguity check is not performed. However, the queuing code passes only `fd` to the device and does not pass `offset`.

Therefore, passing the check alone must not be taken to mean that the driver (the software that operates the device) interprets the position of the second plane correctly.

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

The UVC path uses the `bufferCount` of the stream configuration as it is. The results of requesting buffer slots from the device are as follows.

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

## <a id="d9-vendor-failure-recovery"></a>Residual state and buffer reclamation after failures

This section explains what remains at each failure point, and who must reclaim the buffers and when. The remaining state differs from point to point, so responsibility is also assigned per point.

### Cache, queue record and notification duties by failure point

The cache records the link between the device's Buffer numbers (indexes) and memory, and whether each is in use. `memoryType_` is the memory type value that the device object remembers. The queue record is the list of buffers that have entered the device queue.

`VIDIOC_QBUF` is a call that asks the driver to queue a buffer. `queueBuffer` is a function that registers one buffer with this call. `streamOff` is a function that stops the device's stream. The request completion notification is `requestCompleted`, and `FrameCancelled` is the status of a canceled buffer.

The table below shows, in order, the failure point, the state left in UVC at that time, and the responsibility to check.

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
> The four branches are distinct failures, not sequential steps.  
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

Cancellation on a queuing failure differs from cancellation by `streamOff`. If queuing fails, the common processing code cancels that request even if the stream is not stopped. On stop, `streamOff` directly cancels the buffers already queued in the device queue.

UVC does not check or record the result of `streamOff`. Therefore, even if `Camera::stop`, which stops the camera, returns 0, this is not enough to conclude that the device stopped normally.

In addition, `Camera::stop` checks that no requests remain before it returns. If requests remain, it may not be able to return normally.

Reopening the device is not a recovery method with a guaranteed effect. Therefore, the acceptance procedure does not assume that reopening alone achieves recovery.

## <a id="d9-vendor-acceptance-values"></a>Real-device records required for acceptance

This section explains the records to obtain from the supplier in order to make the acceptance decision. Knowing how the code behaves must be kept distinct from confirming the result on an actual device.

Request the following values as records from a real device.

1. The `fd`, `offset`, and `length` of each plane, and the number of planes in the device Format
2. The `bufferCount` requested in the configuration, the adjusted count, and the number allocated by the driver
3. Return values and error logs for allocation, import, start, queue registration, and stop
4. `status`, `sequence`, `timestamp`, and `bytesused` of the completed Buffer

If a failure is recorded, identify where it occurred and apply the previously assigned responsibility for reclaiming resources. If queue registration fails, reclaim the buffer after receiving requestCompleted.

If a test result is marked skipped (SKIP), it is neither a pass nor a failure. Do not use a skipped test as verification evidence for any behavior.

## Agreements and success criteria for adoption

| What to check | In this chapter |
| --- | --- |
| Problem to solve | If you check the state left at each failure point separately, you can decide who must release the cache and reclaim the Buffers, and when. |
| Applicability conditions | This covers the UVC path. You must first agree on the buffer provider, who deletes the buffers, and who reclaims external buffers. |
| Where to start | Ask the supplier to first confirm the per-plane `fd`, `offset`, and `length` of `FrameBuffer`, the number of planes in the device format, and whether a nonzero `offset` is supported. |
| Success criteria | It is enough to observe that, on the normal path, `status` of the completed Buffer is `FrameSuccess`, and that, on a queuing failure, the Buffer is reclaimed after `requestCompleted` is received. |
| Next checks | Ask the supplier to make return values and error logs distinguish which step failed: allocation, import, start, queueing, or stop. |

[Start with the relevant section](#d9-vendor-failure-recovery)

<a id="doc-10"></a>

For Vendors

# Fence ownership by outcome and conditions for reclaiming the fence after a timeout

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Imagine needing to return an image buffer to the camera while the display device is still reading it. A fence passes a readiness signal that indicates the earlier operation has finished, coordinating the two devices' use of the buffer.

<details open>
<summary>Terms in this document: Buffer, FrameBuffer, File descriptor, libcamera, and 4 more</summary>

- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **FrameBuffer**: A FrameBuffer is an Object that holds the Memory layout of the Planes for a Frame together with completion Metadata. Check the storage layout and capture result separately: they describe different things.
- **File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **std::move**: A cast that turns an object into one that can be moved from. It does not perform the move by itself.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **EEXIST**: The error code used when an operation is rejected because of an item that already exists.

Other terms can be found in the [Glossary](#doc-2).

</details>

Consider a request with two buffers, each carrying a valid fence. The results of reclaiming the fences after completion differ depending on whether both signals are handled or the wait expires after only one is handled. In the latter case, even though the request is cancelled, reclaiming the fence from the buffer whose signal was handled returns null. Checking only one buffer can therefore cause you to overlook responsibility for the fence remaining on the other buffer.

**What happens to the fences if time expires after only buffer A has signaled?**

[Configuration and Request Lifetimes · FrameBuffer](#d1-fig-objects) · [Differing fence states of two buffers](#d10-fig-vendor-partial-signal)

[Timing difference between signal handling and confirmation of request cancellation after expiry](#d21-dev-signal-cancel)

## Fence meaning and responsibility by outcome

Responsibility for cleaning up the fence is determined by the registration result and the signal result.

### Ownership relations of buffers, fences, and fds

A buffer is memory that holds image data, and a fence is a signal that indicates an earlier use has finished. The file descriptor wrapped by a fence is a number that identifies an operating system resource. One party must be responsible for cleanup so the descriptor is neither left open nor closed twice.

### Requests and buffer registration

A request is a unit of work that holds the Buffers and control values to use for capture and is queued to the camera. libcamera, the library that handles cameras, processes this request.

Registration is the call with which the application attaches a buffer to a request. A fence can be passed along at this time, and the side that calls the registration function is called the caller.

The registration function reports the result through its return value. `0` means success, and a negative number means failure.

### Fence handling on successful registration and signal arrival

In the normal case, the registration returns `0`, and the library waits for the fence signal. When the signal arrives, the library closes the fence.

The wait has a time limit, and expiry after that limit passes is called a timeout. When processing of a request ends, the library calls a function that the application registered in advance, which is called the request completion callback.

Reclaiming means taking out the fence left on the Buffer, so that the caller takes over responsibility for it. `releaseFence()` does this. If the Buffer has no fence, it returns null, a value that points to nothing.

### Fence responsibility by registration and signal outcome

Each row in the table below is one outcome. The second column is who holds the fence at that point, and the third column is what the application has to do.

| Result | Holder of the fence | Application's responsibility |
| --- | --- | --- |
| Successful registration: return value `0`, valid fence | Buffer | The passed fence is not closed separately, and the Buffer is kept until the request completes. |
| Failed registration: negative return value | The caller, if it was kept in a named variable | Reuses or closes the fence. |
| Signal arrives | The library takes it from the buffer and closes it | It does not reclaim or close that fence. |
| Timeout | An unsignaled fence remains in the buffer | Reclaims it after request completion and decides how to handle it. |

When testing the situation in which all signals arrive, the expected result is that the request completes and `releaseFence()` returns null.

However, the fact that one Buffer returned null must not by itself lead to the judgment that all signals have arrived. Even when only some signals arrive and the request is cancelled, a Buffer that received its signal returns null.

### Fences left with the caller after failed registration or invalidity

std::move() is a C++ expression that permits a move, but it does not move anything by itself. If you pass a named fence variable, the caller still owns that fence after registration fails. Even if registration succeeds, an invalid fence is not moved, so check both the return value and the fence's validity.

Even if the return value is `0`, a fence that is null or invalid is not moved to the buffer.

## Ownership contract based on registration return values

This explains the condition under which a registration call transfers ownership of the fence, that is, the responsibility for cleaning up the fence.

The buffer takes ownership of the fence only when Request::addBuffer() succeeds and the fence is valid. If registration fails, the caller can reuse or clean up the retained fence.

### Contract conditions for fence passing and buffer pointers

It is recommended that the rules for integrating an application include the following conditions. Below, a stream means one output through which the camera delivers video, and a pointer means a value that points to an object.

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

Who is responsible for the fence depends on the return value and on how the fence was passed.

> Fence fate by result and passing form  
> Application · Request fence registration  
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
> Fence responsibility depends on the return value and how the fence is  
> passed.  
> v1 · Application · Request fence registration  
> v1 → v2 · Registration succeeds  
> v1 → v3 · Fails, held by name  
> v1 → v4 · Fails, passed as temporary  
> v2 · Buffer · Own fence  
> v3 · Application · Keep fence  
> v4 · Temporary object · Destroyed, fd closed

### Fence validity check limited to the fd number

Here, "valid" only means that the fd number is 0 or greater. This check does not verify whether the fd is actually open or whether it is of a type that can be used as a fence.

Therefore, the side that creates the fence must guarantee that it passes an fd that is open and usable as a fence.

## Scope of signal waiting and timeout

Explains the intervals where the `300ms` time limit applies and where it does not apply.

When a request is queued to the camera, the library waits for the Buffer's fence signal before submitting the request to the device. Submitting to the device means handing the request to the camera device so that it is used for capture.

A pipeline handler is the part of the library responsible for the processing that differs for each kind of device. The pipeline handler applies `300ms` to this wait.

In the normal case, all signals arrive within the time limit, and the request becomes eligible for submission to the device.

The table below shows how the timer behaves for each item in the left column. A queue is a list where requests wait for their turn to be processed.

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
> One timer per request limits the wait for all fences.  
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

## Observed outcomes of partial signaling and expiry

This explains the state in which the request and Buffer end up when only some of the signals have arrived.

Take as an example a request in which a fence is attached to each of buffers A and B of two streams. In this case, the signal for A arrives within `300ms` and the signal for B does not arrive.

In this case, the whole request completes with `RequestCancelled`, which indicates a cancelled status. Even though A received its signal, it has not yet been submitted to the device, so it is cancelled as well. The same applies if the request has additional Buffers without a fence.

In the table below, the left column is the item to observe, and the other two columns are the results for each Buffer.

| Observed item | Buffer A | Buffer B |
| --- | --- | --- |
| Fence | Closed at signal time | Remains in the buffer |
| Buffer result | Cancellation | Cancellation |
| `releaseFence()` after completion | Null | Remaining fence |

### <a id="d10-fig-vendor-partial-signal"></a>Differing fence states of two buffers

The two Buffers are cancelled together, but their remaining fences differ.

Consider A and B belonging to the same request, each with a valid fence. If A's signal is processed as a notification and its fence is released, but the 300 ms readiness timer expires while B is still waiting, both buffers are cancelled together. After the request completes, reclaiming A returns null, while B's fence can be reclaimed. The diagram below also assumes these conditions.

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
> Both buffers are cancelled together, but their remaining fences differ.  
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

## <a id="d10-vendor-recovery"></a>Conditions for fence release and buffer re-registration

This explains the conditions for reusing a cancelled request's Buffer in the next capture.

The library does not close an unsignaled fence and leaves it in the buffer. The application decides how to handle the remaining fence.

### Order of fence release and re-registration

1. Checks the cancellation status in the request completion callback.
2. The buffer pointer is kept separately.
3. `releaseFence()` is called on each Buffer. If the result is not null, responsibility for that fence passes to the caller.
4. Checks whether the earlier work has finished, or decides whether to pass the same fence again to the next registration.
5. Add the Buffer to a request whose corresponding stream is empty, and check the return value. In the normal case, `0` is returned.

### Ownership transfer of the remaining fence

Reclaiming is a transfer of responsibility. Confirming that the memory is safe to use is a separate step.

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
> Retrieval transfers responsibility; verifying memory-use safety is a  
> separate step.  
> v1 · Application · Confirm cancel completion  
> v1 → v2 · After completion  
> v2 · Application · Retrieve via releaseFence  
> v2 → v3 · Ownership acquired  
> v3 · Application · Decide handling  
> v3 → v4 · Wait method settled  
> v4 · Application · Re-add to empty request

### Release, closing, and safety confirmation

The three operations are different from one another. The table below shows the scope of what each operation means.

| Behavior | Meaning |
| --- | --- |
| Reclaiming | Responsibility moves from the Buffer to the caller. The fd remains open. |
| Close | This cleans up the caller's fd. It is not an operation that sends a signal. |
| Safety check | Determines whether the earlier work has finished using the Buffer. |

Reclaiming or closing the fence does not make the memory safe to use. If the signal has not arrived, earlier work may still be using the Buffer.

### Re-registration conditions rejected with -EEXIST

If registration is rejected with -EEXIST, check whether a previous fence remains on the buffer. Even after reclaiming it, the same error is returned if the request already has a buffer registered for the same stream.

### Reuse conditions for requests with fences

`reuse()` is a function that resets a request so that it can be used again without creating a new one. A request that uses fences either uses the default `reuse()`, which empties the Buffers, or is newly created.

`ReuseBuffers` is an option value that lets a request be used again while keeping the previously added Buffer. This approach does not go through the fence check, so the contract is that it is not used.

## Observable results in integration tests

This explains the test situations and expected results that can be used to judge whether the fence integration is working correctly.

Integration tests check externally visible results instead of the library's internal state. In the table below, the left column is the situation to create, and the right column is the expected result.

| Situation | Result to check |
| --- | --- |
| Duplicate stream registration | `-EEXIST` is returned, and the fence remains in the caller's variable. |
| All signals arrive | The request completes, and `releaseFence()` returns null. |
| Expiry after some signals | The request is cancelled, and a fence is reclaimed only from the Buffer that had not been signaled. |
| Adding again without reclaiming | `-EEXIST` is returned. |
| Adding to an empty request after reclaiming | `0` is returned. |

This must be confirmed by actually running it with the fence type and device configuration in use.

### Coverage of the bundled test code

The scope of the fence test code provided with it is narrow. This code is written to check the cancelled status of an expired request and the reclaiming of the remaining fence.

Registration failure, partial signals, and re-registration are not checked. In the path that receives a signal, the code attaches no fence.

The presence of a check in the test code is different from that check having been run and passed on the target device.

## Adoption conditions and success criteria for post-timeout fence release

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Deciding who retrieves and handles an unsignaled fence can reduce missed and duplicate resource cleanup when a cancelled buffer is reused. |
| Applicability conditions | The application must keep the Buffer pointer, keep the Buffer alive until it receives the request completion callback, and only then reclaim the fence. |
| Where to start | The integration contract specifies that the cancellation status is checked in the request completion callback, then `releaseFence()` is called on each Buffer, and the caller takes charge of any non-null return value. |
| Success criteria | After reclaiming the fence and confirming that the earlier work has finished using the Buffer, observe whether `0` is returned when the Buffer is registered with a request whose corresponding stream is empty. |
| Next checks | If `-EEXIST` is still returned after reclaiming, check whether a Buffer remains on the same stream of the request and whether `ReuseBuffers` was used. |

[Start with the relevant section](#d10-vendor-recovery)

<a id="doc-11"></a>

For Vendors

# Testing request capacity and completion order

Review copy

English translation · human review pending. Review states below refer to the Korean source.

In a capture test, several requests may be accepted even though the required number cannot be processed at the same time. Let's look separately at request acceptance and actual device registration.

<details open>
<summary>Terms in this document: buffer, UVC, Request, FrameMetadata, and 4 more</summary>

- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **FrameMetadata**: FrameMetadata holds a Buffer's completion status, sequence number, timestamp, and Bytes used per Plane. Do not judge a Frame's validity from the Request status alone; check the FrameMetadata status too.
- **CameraManager**: CameraManager is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Event Loop**: An Event Loop repeatedly takes and processes Events and Messages arriving on a Thread. Deferred deletions assigned to that Thread are not processed automatically while its Event Loop is stopped, so check the shutdown order.
- **DMA-BUF**: a Linux buffer object that shares the same memory between a device and a process through a file descriptor.

Other terms can be found in the [Glossary](#doc-2).

</details>

Suppose there are four buffer slots available for the device. If all four are occupied, an attempt to register a fifth buffer fails because no slot is free. In UVC, this failure cancels the request, so reusing the same request requires the reuse procedure after completion. Once a buffer is returned and a slot becomes available, a new registration can be attempted. Check registration and return records alongside accepted request counts to determine the observed number of concurrent registrations, but do not treat those records alone as proof of maximum capacity.

**What happens if you register a fifth buffer when all four buffer slots are in use, and what does the common pipeline limit of 32 device requests guarantee?**

[UVC single-frame request and completion · Request](#d1-fig-frame) · [Conditions for a Fifth Registration](#d11-fig-vendors-capacity)

[The path from UVC buffer registration failure to cancellation and completion notification](#d22-uvc)

## Requests combining buffers and controls

In the assumed log, A and B are accepted, followed by completion of B's buffer and then A's buffer. The request completion signal log shows A followed by B.

A request groups the buffers used for a frame with the capture settings, called controls. Result information, called metadata, is also associated with the request. Unsupported controls must not be included.

## Completion signals in acceptance order

Acceptance is the stage at which Camera::queueRequest() schedules processing, while device submission passes a prepared request to the device. Even after the buffers complete, the pipeline must complete the request separately. If the later request B completes while the earlier accepted request A is still pending, B's request completion signal is held until A completes.

### Signal Emission When B Completes First

Assume that a single camera accepts requests A and B in that order and submits them to the device without fences. Even if B's buffer and request status complete first, the request completion signals are emitted for A and then B.

[Diagram of request completion signals when B finishes first](#d22-fig-developers-order)

## Buffer capacity and request limits

Queue depth is the number of requests that can be held or processed at the same time, and it must be specified for a particular queue. In a per-camera queue, later requests may wait because the request at the front is not ready or because the device submission limit has been reached.

The four buffers in the default UVC configuration and the common pipeline's limit of 32 device requests are different resources. The buffer count is not necessarily the request limit, and the limit does not mean that the actual device and driver will accept 32 registrations.

For example, if four requests using one buffer each are registered and all four slots are in use, registration of a fifth buffer may fail because no slot is free. A slot tracks a device buffer. The actual result depends on the configuration, driver, and which buffers have completed by that point.

### <a id="d11-fig-vendors-capacity"></a>Conditions for a Fifth Registration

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

## Capture results after request acceptance

A return value of 0 from Camera::queueRequest() means that the upper-level checks and request acceptance succeeded. Device registration and capture success must be checked separately. A request rejected by the upper-level checks does not enter the queue.

In UVC, if control processing, acquisition of a free buffer slot, or device registration fails, the common pipeline cancels the request and handles its completion. Emission of its completion signal may also be delayed if an earlier request is still pending.

RequestComplete means that the request completed without being cancelled. It does not guarantee that the image is valid. FrameSuccess in FrameMetadata indicates a valid frame, while FrameError indicates that the data is corrupted or invalid.

FrameStartup means capture succeeded, but the frame is in the image quality startup phase and is recommended for non-use. With FrameCancelled, FrameMetadata fields other than status are invalid, and the request becomes RequestCancelled.

### Two Outcomes After Acceptance

> Two Outcomes After Acceptance  
> Request Acceptance  
> Camera::queueRequest() returns 0 if the request passes  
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
> v1 · Accept · Request Acceptance · Camera::queueRequest() returns 0 if the request passes the upper-level checks.  
> v2 v1 → v2 · Register · Successful Device Registration · If the device accepts the buffer, wait for buffer completion. · v1\>v2  
> v3 v1 → v3 · Register · Failed Device Registration · If registration fails, the common pipeline cancels the request. · v1\>v3  
> v4 · v2 → v4 · v3 → v4 · Complete · Result Check · Check the request status and frame status separately in the completion notification. · v2\>v4 · v3\>v4

## <a id="d11-acceptance"></a>Acceptance criteria for capacity and notification order

Define concurrent request capacity as the number of requests actually registered with and processed by the device under the required conditions. Define completion order separately as the order in which requestCompleted is emitted for the same camera. Do not confuse it with callback execution time.

Completion signals are emitted from the CameraManager thread. With the default connection, a slot connected to an Object runs immediately if it is in the same thread, or in the receiving object's event loop if it is in another thread. Ensure that pointers and references used for asynchronous delivery remain valid.

Callbacks running on the CameraManager thread must not block for long. Pass the following tests only when they demonstrate the product's specified capacity and order. If the conditions cannot be created or signal emission cannot be verified, mark the requirement pending.

| Input | Observation | Judgment |
| --- | --- | --- |
| Accept the required number of requests with valid buffers. | Record each request's device registration and buffer return times and its frame status to establish how many requests were registered concurrently and how they were processed. | Pass if the required number of requests is registered with the device concurrently, those requests are processed, and the frames meet the product's validity criteria. |
| Submit A and B in order and create conditions in which B completes first. | Record buffer completion, request status finalization, and completion signal emission separately. | Pass the order criterion if the request completion signals are emitted for A and then B. |
| Create conditions that cause registration to fail. | Record the acceptance return value, subsequent request status, and completion signal. | Pass the failure handling criterion if a failure after successful acceptance results in cancellation and a completion notification. |
| Reverse completion order or the required load conditions cannot be produced. | No signal emission record is available for those conditions. | Mark requirements that could not be observed as pending. |

## Device testing and buffer preparation

The reverse completion order in this chapter is an assumption used to explain common completion handling. It is not a result measured or guaranteed on a UVC device. For an actual product, test concurrent request capacity and notification order separately using the complete configuration, including the device and driver.

See chapter 7 for the context of preparing requests and buffers. Continue to chapter 8 for fence ownership and readiness conditions.

[dmabuf supply and reclamation](#doc-9) · [Dividing fence responsibilities](#doc-10)

<a id="doc-12"></a>

For Vendors

# Acceptance criteria for request reclaim after stop and repeated restart

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The return of the stop call alone is not enough to judge that every request can be reused right away. This page explains why request notifications, fences left on buffers, and late follow-up work from the previous capture need separate checks.

<details open>
<summary>Terms in this document: Buffer, UVC, Request, libcamera, and 1 more</summary>

- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.

Other terms can be found in the [Glossary](#doc-2).

</details>

**When all three requests come back as cancelled at stop, why can only one of them be cancelled again after restart?**

[UVC single-frame request and completion · Request](#d1-fig-frame) · [Differences in reclaim results for three requests](#d12-fig-vendors-stop)

## Expected and observed results of immediate restart

Assume that on one camera, requests A and B are in the device, and request C is waiting for a fence, the signal that its buffer may be used. The user presses stop and then start right away, and the product reuses the returned requests as they are.

Because all three requests have returned, it is easy to expect them to be in the same state. However, a cancellation notification means that request processing has ended, not that the request is ready to be submitted again.

| Check target | Common expectation | Actual criterion |
| --- | --- | --- |
| Return of the stop call | Successful device stop | Separate check of device error records |
| Cancellation notification | Immediately reusable | Check of request reset and fence reclaim |
| Restart | Automatic return of previous requests | Explicit resubmission by the product |

## <a id="d12-stop"></a>Judging missed reclaim right after stop

For request reclaim, we recommend confirming that the completion notification, requestCompleted, is seen exactly once for each successfully submitted request. Rather than comparing only the accepted count with the notification count, match the request identifiers assigned by the product one by one to tell omissions from duplicates.

A request for which queueRequest returned an error directly was not accepted, so remove it from the list awaiting this notification. In contrast, keep a request that returned 0 as a target for checking the cancellation notification, even if device queuing fails later.

### <a id="d12-fig-vendors-stop"></a>Differences in reclaim results for three requests

Assume that the buffer of the third request still holds an unsignalled fence, the signal that the buffer may be used. Resetting the request does not remove that fence. If the request is resubmitted with its buffers still attached, it waits for the remaining fence again and is cancelled again when no signal arrives within the preparation time limit. Notification reclaim and fence reclaim therefore need to be separate acceptance items.

> Differences in reclaim results for three requests  
> Different waiting locations  
> A and B are in the device, and C is waiting for its  
> fence.  
> 1  
> Pre-stop  
> Cancellation reclaim of A and B  
> Buffers in the device are processed as cancelled, and  
> notifications for both requests are delivered.  
> 2  
> Dev stop  
> Cancellation reclaim of C  
> C, never queued to the device, also gets a  
> cancellation notification, but the fence on its buffer  
> remains.  
> 3  
> Cleanup  
> Separate check of notification and fence  
> After confirming the three notifications and  
> reclaiming the fence of C, also confirm that earlier  
> use of the buffer has ended before reusing it.  
> 4  
> Verdict  
> Assumes that the UVC device stop succeeds, A and B have not finished  
> before stop, and the fence of C has not been signalled.  
> v1 · Pre-stop · Different waiting locations · A and B are in the device, and C is waiting for its fence.  
> v2 v1 → v2 · Dev stop · Cancellation reclaim of A and B · Buffers in the device are processed as cancelled, and notifications for both requests are delivered. · v1\>v2  
> v3 v2 → v3 · Cleanup · Cancellation reclaim of C · C, never queued to the device, also gets a cancellation notification, but the fence on its buffer remains. · v2\>v3  
> v4 v3 → v4 · Verdict · Separate check of notification and fence · After confirming the three notifications and reclaiming the fence of C, also confirm that earlier use of the buffer has ended before reusing it. · v3\>v4

## <a id="d12-repeat-verdict"></a>Repeated restart mixed with late follow-up work

If the product hands follow-up work of the completion notification to its own work queue, work from the previous capture can run after restart. Because the camera is running at that point, a validly reset previous request can be accepted into the new capture.

The sequence number returns to 0 after stop, so do not tell capture runs apart by sequence number alone. Consider a policy in which the product assigns a run number at each start and stores with each request the run number in effect when it was submitted. Just before resubmission, follow-up work compares the stored run number with the current value and does not resubmit if they differ. Recording the run number only when late work executes cannot identify previous requests.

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

## Observed conditions for holding adoption

If any of the conditions below is observed, we recommend holding the acceptance verdict for repeated restart. This is a proposed product acceptance criterion and does not mean that libcamera checks every item automatically.

In particular, the UVC stopDevice function does not pass a device stop failure to the caller. Do not conclude that the device stopped normally from a record of a 0 stop return value alone. A 0 return in a non-running state, such as after camera disconnection, can also be a return without any stop work.

| Observed condition | Risk | Evidence for lifting the hold |
| --- | --- | --- |
| Missing notification for an accepted request | Missed resource reclaim | Per-request matching of notifications |
| Device stop failure log | Incomplete device state | Root cause fix and repeated testing |
| Unreclaimed fence | Repeated waiting and recancellation | Per-buffer reclaim records |
| Resubmission from a previous run | Mixing of capture results | Confirmation of per-run discarding |
| Only a 0 return secured after disconnection | Overlooked unreclaimed requests | Separate reclaim check for the disconnection case |

## Repeated test conditions and records to keep

Test stop timing in separate cases: a request in the device, a request waiting for a fence, and completion follow-up work still pending. For device queuing failure and stop failure, first determine how far the product test setup can inject them.

This source does not set the repetition count or the maximum reclaim time, so agree on them according to customer usage. Record untested timings as unconfirmed, not as passed.

| Record item | Value to keep | Acceptance judgment |
| --- | --- | --- |
| Capture run | Order of start and stop | Separation of requests by run |
| Acceptance result | Request identifier and return value | Determination of accepted targets |
| Completion notification | Request status and arrival time | No omissions or duplicates |
| Fence reclaim | Reclaim status per buffer | Confirmed handling of remaining fences |
| Device state | Error logs for stop and start | Confirmed cause of errors |

## Reclaim contract to settle before adoption

In the success criteria for the stop button, we recommend writing down notifications for accepted requests, fence handling, and blocking of previous-run work as separate items. The product also needs to decide which component monitors timeouts and reports omissions.

Checking the flow of public code alone cannot guarantee repeated restart on the target device. Decide on adoption based on records obtained from the actual device and the thread structure of the product.

[Real-device records required for acceptance](#d9-vendor-acceptance-values) · [Conditions for fence release and buffer re-registration](#d10-vendor-recovery) · [Acceptance criteria for capacity and notification order](#d11-acceptance) · [Cancellation responsibility for device and pending requests](#d23-stop)

<a id="doc-13"></a>

For Vendors

# Recovery test criteria after a failed configuration switch

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A failed switch to configuration B does not mean that the device settings and requests of preview A remain valid. A safe product criterion is to hold capture resumption until a new configure() returns 0 and new Stream, Buffer, and Request objects are ready.

<details open>
<summary>Terms in this document: Stream, Request, Format, Process, and 5 more</summary>

- **Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **EACCES**: Camera::queueRequest returns -EACCES without queuing the Request when the camera is not in the Running state. It checks for disconnection first, however, and returns -ENODEV if the camera is disconnected.
- **ENODEV**: In Camera::queueRequest, -ENODEV is returned when the camera is disconnected. The function checks for disconnection before checking the Running state, so first check the camera connection when you receive this error.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **ID**: A name or number assigned to distinguish one particular item from others.

Other terms can be found in the [Glossary](#doc-2).

</details>

**When may a product submit requests again after stopping preview A and failing to switch to B?**

[Configuration and Request Lifetimes · Camera](#d1-fig-objects) · [Product recovery branches after a switch failure](#d13-fig-vendors-validity)

## Decisions remaining after the failure screen

Assume that a user stops preview A, selects configuration B, and the switch fails. Returning the screen to A may seem sufficient, but a failure return does not mean that the device has reverted to the A settings.

Under the public contract, a Stream remains valid until the next configure() or release() call, and this is not limited to successful calls. Therefore, no promise should be made that the Stream and Request objects of A remain usable after a failure. Here, a Stream is a video output flow, and a Request is an object that bundles Buffers and settings to request capture.

## <a id="d13-validity"></a>Point at which request resumption is allowed

Base the product resumption condition on whether a new configuration has been committed, not on whether old requests are rejected. An old object that can pass internal checks is still no evidence that the size, format, and device state match.

### <a id="d13-fig-vendors-validity"></a>Product recovery branches after a switch failure

The product must first choose which configuration to recover to: a return to A or a retry of B. Assuming that the Camera is connected and A has finished stopping, the recommendation in either case is to start only after a new configure() returns 0 and Stream, Buffer, and Request objects are prepared again from its result. Submit requests only after start() also returns 0. Compare the output video with the size and format of the chosen configuration. This is a proposed product policy, not behavior that the library enforces in full.

> Product recovery branches after a switch failure  
> End of A capture  
> Check the return value of stop() and the retrieval  
> results of previous Request objects.  
> 1  
> Stop  
> B apply failure  
> Record the configure() error and hold capture  
> resumption.  
> 2  
> Switch  
> Success · New object setup  
> If configure() for the chosen  
> configuration, A or B,  
> returns 0, prepare Buffer and  
> Request objects with the  
> resulting Stream, then submit  
> after start() returns 0.  
> Failure · Capture kept  
> stopped  
> If configure() for the chosen  
> configuration or the following  
> start() fails, do not submit,  
> and hand over to the fault  
> response procedure.  
> 3  
> A proposed product policy for cases where the Camera remains connected  
> and the process has not terminated, not the result of an executed test.  
> v1 · Stop · End of A capture · Check the return value of stop() and the retrieval results of previous Request objects.  
> v2 v1 → v2 · Switch · B apply failure · Record the configure() error and hold capture resumption. · v1\>v2  
> v3 v2 → v3 · Success · New object setup · If configure() for the chosen configuration, A or B, returns 0, prepare Buffer and Request objects with the resulting Stream, then submit after start() returns 0. · v2\>v3  
> v4 v2 → v4 · Failure · Capture kept stopped · If configure() for the chosen configuration or the following start() fails, do not submit, and hand over to the fault response procedure. · v2\>v4

## Pass conditions and immediate stop conditions

A return value of 0 from configure() alone does not determine a pass. The completion status of the new Request and the size and format of the output video also require checking.

An internal Fatal log terminates the process, so it is not classified as a case of recovery from a received error value. Fatal means a critical error judged to make continued execution impossible.

| Observed condition | Test verdict | Follow-up action |
| --- | --- | --- |
| New configuration success and normal completion of a new Request | Pass candidate | Comparison of size and format |
| Configuration retry failure | Halt | Hold on request submission and record of cause |
| Start or submission before a successful new configure() | Fail | Correction of product state control |
| Process termination | Halt | Preservation of logs and backtrace |
| Mismatch in output size or format | Fail | Re-query of device settings |

## Test execution that protects real devices

Separate tests that induce configuration failure from tests that misuse old Request objects. Do not resubmit old Buffer or Request objects on a real device; check this counterexample on a test double that does not reach hardware.

Test revalidation rejection and device apply failure in the order of the diagram below. State rejection is a separate test that calls configure() before A is stopped; confirm -EACCES, then stop A and end the test. Device disconnection is also a separate test; once configure() returns -ENODEV, record a halt without attempting reconfiguration on the same Camera. Also check separately a device apply failure in the first configuration and a reconfiguration failure on a Camera with a history of success. Approve the failure injection method and device protection conditions on the target product first.

### Test progression with protection conditions

> Test progression with protection conditions  
> Stop condition setup  
> Define device protection conditions and record items  
> before starting the test.  
> 1  
> Prepare  
> Normal A capture  
> Record the Request completion and video format of A  
> as baseline values.  
> 2  
> Baseline  
> Induced B switch failure  
> Stop A, apply one selected failure point, and check  
> the return value.  
> 3  
> Failure  
> New configuration apply  
> Prepare new objects only when configure() returns 0,  
> and submit the new Request after start() returns 0.  
> 4  
> Recovery  
> New capture verdict  
> Compare the completion status of the new Request and  
> the video size and format.  
> 5  
> Verify  
> Applies only to revalidation rejection and device apply failure on a  
> Camera that remains connected. Assumes an approved test environment  
> capable of injecting device failures, with no submission of old objects  
> to a real device.  
> v1 · Prepare · Stop condition setup · Define device protection conditions and record items before starting the test.  
> v2 v1 → v2 · Baseline · Normal A capture · Record the Request completion and video format of A as baseline values. · v1\>v2  
> v3 v2 → v3 · Failure · Induced B switch failure · Stop A, apply one selected failure point, and check the return value. · v2\>v3  
> v4 v3 → v4 · Recovery · New configuration apply · Prepare new objects only when configure() returns 0, and submit the new Request after start() returns 0. · v3\>v4  
> v5 v4 → v5 · Verify · New capture verdict · Compare the completion status of the new Request and the video size and format. · v4\>v5

## Identifiers and observations per attempt

Assign a product-defined run number to each test to distinguish capture before the switch from capture after recovery. Observations of matching or differing Stream addresses may be recorded, but addresses alone do not determine whether configurations are identical.

When using the V4L2 compatibility path, keep both the errno received by the app and the log from before conversion. errno is a value that conveys the cause category of a failed call, and in configuration requests, different causes may be merged into EINVAL.

| Record target | Identifier | Result |
| --- | --- | --- |
| Test attempt | Run number and Camera ID | Failure point |
| Configuration call | A or B and requested format | Original return value |
| Compatibility layer call | Call name | errno and pre-conversion log |
| Stream | Observed address | Configured size and format |
| Request | cookie and run number | Return value and completion status |
| Device | Re-queried settings | A, B, or other state |

## Commitments to settle before product acceptance

Customers should define in the product contract the screen shown during a switch failure, the retry count, and the conditions for stopping capture. Do not assume in advance that release() with reacquisition, or a device restart, guarantees recovery; check this on the target device.

Refer also to chapter 4 for configuration revalidation, chapter 6 for partially applied states, chapter 9 for request submission, and chapter 10 for stop and reuse.

[Configuration stages and checks for stream combinations](#d6-vendor-basics) · [Retry conditions and test coverage after setup failure](#d8-vendor-retry-and-test-trust) · [Acceptance criteria for capacity and notification order](#d11-acceptance) · [Repeated restart mixed with late follow-up work](#d12-repeat-verdict) · [Order of preceding checks in queueRequest](#d24-validity)

<a id="doc-14"></a>

For Developers

# CameraManager list creation and acquisition failure paths

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You may see a log saying a registered handler was found, then query the list and find no cameras. Let’s follow the flow from discovery through registration and acquisition to see where the paths diverge.

<details open>
<summary>Terms in this document: CameraManager, UVC, libcamera, Thread, and 11 more</summary>

- **CameraManager**: CameraManager is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **CameraSession**: The object that the \`cam\` program creates to select, acquire and configure one camera.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **udev**: A system component on Linux that detects when devices are connected or disconnected, and manages the nodes used to access devices. libcamera uses it to find devices and to be notified of changes.
- **Dependency Node**: A device node that must be ready before a media device can be used. Each component of a media device may have a corresponding node, and if any node does not exist yet, libcamera postpones adding that media device.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.

Other terms can be found in the [Glossary](#doc-2).

</details>

CameraManager::Private::init() returns an error if device enumerator creation or enumeration fails, but initialization can succeed even if matching finds no cameras. CameraManager::cameras() then copies the current list rather than discovering devices again, so investigate the earlier matching and registration logs when the result is empty.

**Why is the list empty when the log shows that the UVC factory was found?**

[From Camera Discovery to Capture Start · Handler matching](#d1-fig-discovery) · [From UVC factory discovery to match success](#d14-view-registered-handler-paradox)

[Handler coverage for the target device and conditions for further checks](#d3-support-scope-classification)

## Object relationships for camera discovery, registration, and use

`CameraManager` is the entry point object through which a program makes its first request to libcamera. libcamera is an open source library for handling cameras. This object finds devices and manages the camera list.

This work is done on a dedicated thread called the manager thread. A thread is a flow that runs tasks in order inside a running program.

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
> CameraManager  
> handler  
> creates  
> registers cameras with  
> delegates device discovery to  
> The connections show discovery and registration responsibilities rather  
> than call order.  
> v2 · Camera  
> v4 · Enumerator  
> v3 · CameraManager  
> v1 · handler  
> v1 → v2 · creates  
> v1 → v3 · registers cameras with  
> v3 → v4 · delegates device discovery to

## Normal flow from manager startup to shutdown

After the manager starts, if a camera selection option is present, the program selects a camera, acquires exclusive access, and prepares the output configuration. Appearing in the list and being acquired successfully are separate outcomes. If the capture option is present, the program starts capture and stops it when finished. It then releases access and shuts down the manager.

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

The management Thread in the diagram below refers to the manager Thread.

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
> The caller uses a lock and condition variable to check initialization  
> completion, then reads the result once complete. Neither  
> notification-before-wait ordering nor wake-up timing is guaranteed. A  
> negative result leads to a manager-thread exit request, a wait and an error  
> return; otherwise the return value is zero.  
> v1 · Caller · Manager thread start  
> v1 → v2 · Initialization finished and result published  
> v2 · Manager · Initialization completion notice

It is not a problem if the notification happens before the wait. This is because the waiting side checks a value called `initialized_` as its condition, not the notification itself. A lock object called `mutex_` protects this value.

The handler registers a camera with the `registerCamera()` function. This function directly calls `addCamera()`, which puts the camera into the list, on the manager Thread.

Therefore, a camera that is registered successfully during the initial matching enters the list before `start()` returns. Matching is the stage in which a handler finds the device it will be responsible for and tries to set up cameras.

The exception is when the ID duplicates that of an existing camera. In this case, an error is logged and the camera is not added to the list.

A successful `start()` does not mean that all devices are ready. A device that becomes ready late can be matched again later on the manager thread.

Therefore, a program that must not miss added devices should also consider the `cameraAdded` notification. With this notification, a function connected in advance is called when a camera is added. That function should not do work that blocks for a long time.

## Conditions for an empty camera list

`cameras()` is the function that returns the manager's camera list. This function does not search for devices again. It only copies the current list while holding a lock.

Giving `cam` the `-l` option prints this copy. If the list in this output is empty, it means that `cameras()` returned an empty vector.

### Empty-list output after successful startup

If the manager starts successfully, `CamApp` prints the list heading and then prints the items of the copy one by one.

> Empty-list output after successful startup  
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

If there are no entries, the loop does not run even once, so only the header remains. In contrast, if `start()` fails, execution does not reach the `run()` function that prints the list, and an error is printed.

The reason the list can be empty even when `start()` succeeds lies in the success condition of initialization. The initialization function `init()` returns a negative error value, `-ENODEV`, if it cannot create the enumerator. It returns the same value if `enumerate()`, which checks the devices, fails. The diagram calls this checking work device enumeration.

In contrast, `createPipelineHandlers()`, which carries out handler matching, has no return value. So `init()` returns 0 even if not a single camera is created.

The manager Thread stores the result of `init()` in a value called `status_`, and sends the notification after releasing the lock. The calling Thread finishes waiting and reads this value.

### Camera list initialization, query, and shutdown flow

Even if the start succeeds, the list is empty if there is no registered camera. This diagram is a code path.

> Startup wait and device enumeration  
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

The function that attempts matching is `match()`. The manager takes one factory, creates a new handler on each attempt, and calls this function. If `true` is returned, it creates yet another handler and tries again. If `false` is returned, it ends the loop for that factory.

> Handler matching and camera registration  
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

After the notification, the manager thread behaves differently depending on the result. On success, it enters `exec()`, a loop that processes arriving messages. On failure, it runs `cleanup()`, which cleans up the list and the enumerator, and ends.

The calling thread calls `exit()` when it requests the manager thread to exit, and `wait()` when it waits for it to end. It calls them inside `start()` when initialization has failed, and inside `CameraManager::stop()` during normal shutdown.

> Execution branches by initialization result  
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

If initialization fails, the error is printed after confirming that the manager thread has ended.

> Thread exit and error output on init failure  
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

If it succeeds and `-l` was specified, it prints the number and name for each item of the copy.

> List copy and entry output  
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

When an exit request is received, `exec()` ends, and the manager thread runs `cleanup()` and then terminates.

> Shutdown request handling in the manager thread  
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

### <a id="d14-view-registered-handler-paradox"></a>From UVC factory discovery to match success

For a camera to come into existence, several steps must succeed even after the factory is found. Inside `match()`, the UVC handler takes charge of the device, initializes the data, and then requests camera registration.

Finding the factory is separate from registering a camera. If device acquisition or initialization fails, false is returned before registration. A duplicate ID is not added to the list.

> From UVC factory discovery to match success  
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

If matching succeeds, a line containing `matched` is left. When a camera is added to the list, a line starting with `Adding camera` is left. Therefore, when investigating an empty list, you need to distinguish the `Found registered` line from these two lines.

The absence of the two lines alone does not tell you why `match()` did not succeed.

`vimc` is a virtual media driver used for testing without a real camera. A record that a factory with this name was found does not mean that a `vimc` device exists.

## <a id="d14-selection-acquire-fork"></a>Camera object selection and access acquisition failure

`CameraSession` first selects a camera object, and acquires it only after selecting it. The two stages have different failure messages.

Selection proceeds in this order:

1. If the entire input is a number greater than 0, it is interpreted as a 1-based index and looked up in the `cameras()` copy.
2. If it was not found, the same string is used as the ID to search with the `get()` function.
3. If there is still no camera, `Camera … not found` is printed and the constructor ends.

When the object is found, `acquire()` is called to obtain the right to use the camera. If this function returns a nonzero value, `Failed to acquire camera …` is printed.

```
If it parses as a number, look it up in the list copy
If not there, look up the same string as an ID
If still not there, end with selection failure
If found, try to acquire it
If acquisition fails, leave a failure message and end
```

`acquire()` first checks the camera's connection and state. If the checks pass, it hands the acquisition work to the handler.

The handler locks the media devices when it has its first user. It then performs the preparation work specific to the handler type. On success, it increments the use count, `useCount_`, and returns `true`.

If the first acquisition fails partway, the lock is rolled back. When the handler returns `true`, the camera state becomes `Acquired` (acquired), and `CameraSession` goes on to create, apply and validate the output configuration.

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

> State checks and handler device acquisition  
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

> Follow-up processing by acquisition result  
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

> Stream configuration results and session cleanup  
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

Therefore, `-EBUSY` alone cannot establish that another Process has occupied the camera. A Process means one running program.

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

A Request is a unit of work that holds the memory and settings used for capture and is put into the camera. When capture is stopped, pending Requests are cancelled and completed with an error status. After that, the camera becomes `Configured`, the state in which output configuration is complete.

In the normal flow of `cam`, `CameraSession::stop()` calls `Camera::stop()`. After that, the destructor of `CameraSession` calls `release()`. session is a local object of `run()`, so it is cleaned up before `CameraManager::stop()`.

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

[Start with the relevant section](#d14-selection-acquire-fork)

<a id="doc-15"></a>

For Developers

# Tracing factory registration, match() loops and device release

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The manager's camera list may not grow even after a handler reports that it has registered a camera. Following this difference reveals a failure path where repeated matching and object lifetime meet.

<details open>
<summary>Terms in this document: match, ID, API, Exit code, and 25 more</summary>

- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Exit Code**: The number a program returns when it ends. Usually, 0 means it ended without an error.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Macro**: A name in C++ that is replaced with predefined code before compilation.
- **Shared Pointer**: A C++ tool that lets several places point to the same object together. The object does not disappear as long as at least one place still points to it.
- **Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **Environment Variable**: A setting passed to a program as a name and a value when the program is run.
- **DeviceMatch**: A search condition that describes the wanted media device by driver name and entity conditions.
- **Regular Expression**: A notation that uses symbols to describe the shape of the string you want to find.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **stats**: The device node that receives the image statistics produced by the RkISP1 ISP. The IPA looks at these statistics and calculates the next setting values.
- **params**: The device node that passes processing setting values to the RkISP1 ISP.
- **Hardware Revision**: A value that indicates the version of the hardware. It is read from the media device, and the format of the value differs from driver to driver.
- **DW100**: The model name of a hardware unit used to correct image shapes that a lens has bent or distorted.
- **Params Block**: A group of the processing settings passed to the RkISP1 ISP, divided by function. The kinds of groups that a driver supports can differ.
- **Video Node**: A V4L2 device node that a program opens to exchange video data.
- **Event Loop**: An Event Loop repeatedly takes and processes Events and Messages arriving on a Thread. Deferred deletions assigned to that Thread are not processed automatically while its Event Loop is stopped, so check the shutdown order.
- **vimc**: A virtual media driver used for testing without a physical camera.
- **Hotplug**: Connecting or disconnecting a device while the system is running.
- **Root Privileges**: The highest administrator privilege in Linux, which can change all settings and devices on the system.

Other terms can be found in the [Glossary](#doc-2).

</details>

When addCamera() stores a new ID, the Camera holds a reference to its handler. For a duplicate ID, addCamera() returns without storing it or reporting the outcome. If a handler whose registrations were all rejected has no other strong references, the device may be released and become available again. When an implementation keeps returning true from match(), trace repeated attempts on the same device.

**Why create another handler after match() succeeds?**

[Public API and Device Responsibilities · Pipeline Handler](#d1-fig-architecture) · [Retry or exit based on the match() result](#d15-fig-match-loop)

[Test distinguishing vendor handler attempts and camera IDs in runs with the same exit code](#d4-same-exit-code)

## Handler-related objects and processing flow

### Roles of the manager, enumerator and handler

libcamera is a library that handles cameras. Within it, the object that finds devices and manages the camera list is `CameraManager`, called the manager below. The manager works on a dedicated thread. A thread is a flow that runs tasks in order inside a running program.

The manager uses an enumerator. An enumerator is an object that examines the devices in the system and keeps them as a list.

What the list contains are media devices. The central part of an operating system is called the Kernel. The object that represents one Kernel media device within libcamera is `MediaDevice`.

A media device consists of components called entities. Some entities have a device node. A device node is an access point that the operating system provides so that an entity can be opened and used.

The object in charge of the handling that differs for each device type is the pipeline handler, called the handler below. The object that creates a new handler is a factory.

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

When a handler is needed later, the factory's `create()` function is called. This function creates a new handler with the internal `createInstance()`. It then attaches the factory name and returns the handler as a Shared pointer. A Shared pointer is a C++ tool that lets several places point to the same object together, and keeps the object from disappearing while any of them still points to it.

`match()`, the function that finds devices, is not called in the `create()` step.

The factory list is a static variable inside a function, so it is initialized on first use. According to the source comment, this is so that it is initialized without depending on link order.

Placing device-specific processing in handlers follows the design intent of separating common parts from device-specific parts.

However, using a static variable does not guarantee the registration order **between** factories. Duplicate factory names are not checked either.

### Handler creation by registration and lookup

How the manager later looks up the registered factories depends on the settings. The setting value that lists the names and order of the handlers to try is called the priority list below.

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

Factory selection means that the manager decides which factories to try and in what order.

The manager's initialization function is `CameraManager::Private::init()`. This function first creates an `IPAManager` object. The IPA in the name refers to an image processing algorithm module that calculates image quality settings.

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

`init()` returns 0 even if no matching succeeds.

## Repeated matching with new handlers

Matching is performed by the handler's `match()` function, which returns the result as `true` or `false`.

The manager's `pipelineFactoryMatch()` function takes one factory and repeats matching. On each iteration, it **Create a new handler, and** attempts matching. If the result is `true`, it tries once more, and it stops at the first `false`.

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

The reason for repeating is written in a source comment. If there are several devices for the same pipeline, the intent is to create one handler per device to handle them.

### <a id="d15-fig-match-loop"></a>Retry or exit based on the match() result

There is no upper limit on the number of iterations.

When match() returns true, a new handler is created and tried again. The loop ends when it returns false. There is no limit on the number of iterations.

> Retry or exit based on the match() result  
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

There is no upper limit on the number of iterations. Therefore, if there is a handler that keeps returning `true`, the loop does not end.

Also, if initialization of the first candidate fails and the result is `false`, the loop ends. Even if a device of the same kind comes later, this loop does not try it.

## <a id="d15-device-match"></a>Device search conditions

The acquireMediaDevice() function used by a handler's match() finds a device through DeviceEnumerator::search() and then attempts to acquire it. The search uses busy() to skip devices already acquired and returns the first device matching the DeviceMatch. The driver name must match, and each entity specified by an exact name must have both a matching name and a device node. The acquireMediaDevice() function returns nullptr if there is no search candidate or acquisition fails after the search.

`DeviceMatch::match()` decides in the following order.

1. If the driver name differs, the result is `false`.
2. For each specified exact name, it looks for an entity that has a device node. An entity with the same name but no node is skipped, and the search continues.
3. For each regular expression, the entities are checked one by one. A match on only part of the name counts as a match.
4. If everything passes, the result is `true`.

### Branches for busy, driver and entity checks

If there are no more candidates, the search result is nullptr.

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

If there is no entity condition at all, a matching driver name alone is enough to pass.

The Regular expression check follows different rules from the exact name check. Here, finding an entity whose name matches the Regular expression and which also has a device node is called a valid match. The following rules apply to each Regular expression.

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

Acquisition and locking have similar names but are different steps. Acquisition means leaving a mark during matching that the device is in use. Locking means preventing use by another Process when a camera is acquired. A Process is one running program.

The function in charge of acquisition is `MediaDevice::acquire()`. This function opens the device and leaves an acquired mark on the object.

The function in charge of locking is `MediaDevice::lock()`. This function places a lock between Processes. It uses the `lockf` function, which locks or unlocks a file or device.

### Device reservation during matching

`acquireMediaDevice()` acquires the device found by the search. Only a successfully acquired device is kept in the handler's device list. When the handler is destroyed, the destructor calls the device's `release()` to release the acquisition.

### Locking during camera acquisition

The lock is intended to prevent other libcamera processes from using the camera while it is in use. It is effective among participants that follow the same scheme.

When the application calls `Camera::acquire()`, this function calls `PipelineHandler::acquire()`. The handler records in `useCount_` the number of times it is in use. After locking, it calls the `acquireDevice()` function, which does the per-camera preparation.

```
If useCount_ is 0, lock all of the handler's devices
    If any one fails, release the locks and return false
Do the camera-specific preparation with acquireDevice()
    On success, increment useCount_
```

If `acquireDevice()` fails, `useCount_` is not incremented. If it fails on first use, the lock is released. If already in use, the lock is kept.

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

A self path being **absence** is not a failure. DW100, the hardware that corrects warping in the video, is not a required condition either.

`createCamera()` returns a nonzero value if any one of the following fails.

- Initialization of the path to the sensor
- Sensor object creation
- IPA loading

In contrast, there is a query whose failure does not stop camera creation. `createCamera()` queries which params block types are supported. A params block is a group of the processing settings passed to the ISP, divided by function. If this query fails, it logs an error and continues camera creation using default values.

If even one of the two sensors succeeds, the result is `true`. If there is no sensor entity or all of them fail, the result is `false`. If the result is `false` after a device has been acquired, the handler returns the device as it is destroyed.

The comment on `match()` is written as if it allows releasing directly on failure. In contrast, the comment on `acquireMediaDevice()` says not to release directly. RkISP1 leaves the release to the destructor.

## <a id="d15-duplicate-camera-id"></a>Camera registration and duplicate IDs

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
> Neither branch reports the result to the handler.  
> v1 · Manager · Compare ID  
> v1 → v2 · New ID  
> v1 → v3 · Duplicate  
> v2 · Manager · Store and signal  
> v3 · Manager · Error log  
> v2 → v4 · Return  
> v3 → v4 · Return  
> v4 · handler · Proceed, result unknown

### Rejected duplicate cameras and apparent success

If the ID is a duplicate, `addCamera()` only logs an error and returns.

> Rejected duplicate cameras and apparent success  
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

The return type of this function is `void`, so the handler cannot know about a rejection. Even if rejected, `createCamera()` can return 0 and `match()` can be `true`.

The rejected camera was created on the manager thread. So when the last reference disappears, it is deleted immediately without deferring the deletion, and the handler reference held by the camera is released with it.

If all of one handler's cameras are rejected, no camera holds on to that handler anymore. The device is then returned when that loop iteration ends, and the next handler can claim the same device again.

In this case, the same process could possibly repeat endlessly. However, the result may differ if a derived handler keeps another strong reference. A strong reference is a reference that keeps its target alive.

## Object lifetime and deferred deletion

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

A camera that still has external references is not deleted even by this procedure.

When a device is disconnected, the handler's disconnect() notifies its registered cameras of the disconnection.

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

[Start with the relevant section](#d15-duplicate-camera-id)

<a id="doc-16"></a>

For Developers

# Camera notification, open and removal flows with failure conditions

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When an external camera is disconnected, libcamera removes it from its list and signals the Android adapter. The same disconnection can lead to different outcomes depending on whether the camera is registered in the adapter list and whether a callback is present.

<details open>
<summary>Terms in this document: libcamera, CameraManager, HAL, Android framework, and 13 more</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **CameraManager**: CameraManager is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.
- **HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- **Android Framework**: The system code in Android that sits between apps and the HAL. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **EBUSY**: In this Android open path, EBUSY is the lower-layer error for a camera that is not in the Available state or for a failed PipelineHandler acquisition.
- **EUSERS**: EUSERS is what the Android open entry point returns in place of EBUSY, and it does not prove that another process is using the camera.
- **unbind**: Disconnecting a Kernel driver from a device. The Hotplug test uses this operation instead of physically unplugging the camera.
- **bind**: Connecting a device to a Kernel driver. The Hotplug test uses this operation instead of physically plugging the camera back in.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.

Other terms can be found in the [Glossary](#doc-2).

</details>

CameraHalManager::cameraRemoved returns immediately if the camera is absent from the adapter list. However, if a registered external camera is present and there is no callback, it dereferences a null pointer without checking it, resulting in undefined behavior. Even after CameraManager::Private::removeCamera removes the camera from its list, an application may still hold a reference to the Camera, so removal from the list alone does not mean the object’s lifetime has ended.

**What happens if an external camera is disconnected before callbacks are registered?**

[Connection Paths from Apps to Cameras · Android HAL](#d1-fig-stack) · [Removal by registration, class and callback](#d16-fig-dev-removal-branches)

[Product test records from connection through reconnection and conditions for pre-release checks](#d5-vendor-first-checks)

## Object responsibilities between libcamera and Android

First, let’s see which objects manage the list and notifications in the adapter between the Android framework and libcamera.

The object that manages the camera list in libcamera is `CameraManager`. This object works on a dedicated Thread. A Thread is a flow that executes tasks in order within a running program.

One camera is represented by a `Camera` object. Processing that differs by device type is handled by a responsible object called the pipeline handler.

The camera list for the whole adapter is managed by `CameraHalManager`. The adapter wraps each `Camera` in a `CameraDevice` object and keeps it.

`CameraManager` sends a signal when a camera is added or removed. A signal is a notification mechanism that calls functions connected to it in advance. `CameraHalManager` connects its own functions to this signal when it starts.

The Android framework registers callbacks with the adapter. A callback is a function registered in advance so that it is called when a state change occurs.

The adapter uses this callback to report `PRESENT` or `NOT_PRESENT`. `PRESENT` is a status value meaning that the camera is present, and `NOT_PRESENT` is a status value meaning that the camera is gone. When reporting, it refers to the camera by an integer ID, a number that tells cameras apart.

The addition and removal signals belong to libcamera's common API. An API is the point of contact through which other code uses a feature. In contrast, `PRESENT`, `NOT_PRESENT`, and the integer ID belong to libcamera's Android adapter.

The representative flow is as follows. Here, an external camera is a camera connected outside the device.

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

The facing and orientation are determined by the following conditions. Here, orientation is the angle that compensates for screen rotation. In the table, Front is the front side and Back is the rear side, and `EXTERNAL` is the value for a camera classified as connected outside the device.

| Condition | Result |
| --- | --- |
| `Location` is Front or Back | The property takes precedence. If it differs from the configuration, only a warning is logged. |
| `Location` is External | The facing in the configuration is used; if there is none, it is `EXTERNAL`. |
| No `Location` | The configured value is used. |
| `Rotation` present | Uses `(360 - 값) % 360`. |
| No `Rotation` | The configured value is used; 0 if there is no configuration. |

The reason for subtracting the `Rotation` value from 360 is that the reference for the rotation direction differs. The libcamera property is counterclockwise, and the value that Android requires is clockwise.

The exceptions and cautions are as follows.

- The configuration accepts only front and back as location values, and rotation must be at least 0 and less than 360. If any one of these is violated, the whole file is invalid.
- Even if the configuration file exists, it is treated like a missing file if it cannot be opened.
- An error log saying that it is "not described in the configuration" is also left for an external camera that has no configuration entry. This log alone is not enough to conclude that registration failed.
- The mapping between ID strings and integer IDs exists only in Process memory, and it remains even when a camera is removed. A Process is one running program. There is no guarantee that the number stays the same after you change ports or restart.
- If initialization of the new camera fails, the mapping and the camera count are not updated.

## External camera re-notification on callback registration

`setCallbacks` is the function that the framework calls to register callbacks with the adapter. This function stores the callbacks and then sends `PRESENT` again only for those cameras already in the list whose ID is 1000 or higher.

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

The exceptions and cautions are as follows.

- The `callbacks_` assignment happens **before** `mutex_` is locked. If it overlaps with an addition, removal, or open on another Thread, it becomes an unsynchronized access.
- If it overlaps with the add processing, `PRESENT` for the same camera may be sent twice. Therefore, you cannot assume that the notification arrives exactly once.
- Registering the callback again can repeat the notifications for external cameras.

## Temporary registration acquire and open-time ownership

`acquire` is the function that obtains the right to use a camera, and `release` is the function that returns that right. The adapter also obtains the right to use a camera when it registers it, but this is not an open.

The temporary acquisition during registration happens in the capability information initialization step that follows from `initialize`. This step creates the stream (video output) configurations and the static metadata, and then returns the right to use the camera. Static metadata is information that is queried before the camera is opened. Creating this information requires brief access to the device, so a temporary acquisition is performed.

The actual open is done in `CameraDevice::open`. After obtaining the right to use the camera, this function fills in the device structure and keeps that right until `close`. The device structure is the object passed to the framework, and the `priv` pointer inside it points to the corresponding `CameraDevice`.

```
Registration: temporarily acquire, create info, return usage right
Open: acquire the usage right again
On success, fill the device struct and keep the usage right
Close: stop video processing, then return the usage right
```

### Registration and open paths by acquire result

The acquisition made during registration is released, and the camera is acquired again on open.

> Registration and open paths by acquire result  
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

The exceptions and cautions are as follows.

- If another process has the device locked at registration time, the temporary acquisition fails. In this case, the camera is not registered, and there is no `PRESENT` either.
- Even if the temporary acquisition succeeded, a later open may fail to obtain the right to use the camera.
- `close` calls `stop` and then calls `release`. The case where the object is deleted first falls under the risk described in [Camera removal](#d16-dev-removal-branches).

## Open-failure errors across layers

If the open fails, the error value is passed from the lower layer to the upper layer. In this process, the original causes are merged or discarded.

The open entry point is the function that first receives Android's open request. This function goes down through the adapter's `CameraHalManager::open` to `CameraDevice::open` and `Camera::acquire`. `Camera::acquire` in turn delegates the acquisition to the pipeline handler.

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

A case where Manager returns -EBUSY to HAL. HAL passes it to its caller as -EUSERS, while other errors are passed through unchanged.

> -EBUSY returned to the open entry point  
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

Another libcamera process following the same locking scheme may be unable to acquire the shared device. Within the same process, the acquisition count useCount\_ is shared, and the lock is released on the final release.

The exceptions and cautions are as follows.

- Even if the log says that another process is using it, the actual cause may be a `acquireDevice` failure. This function is where the handler prepares the resources needed for acquisition.
- If the open fails, no value is written to `*device`, which would return the result, and there is no notification withdrawal or retry.
- The initialization function `hal_init` discards the initialization return value and always returns 0. Configuration errors and startup failures must be checked in the logs.
- The open entry point does not check the result of `atoi`, which converts a string to a number. Therefore, a non-numeric name can be interpreted as 0.

## <a id="d16-dev-removal-branches"></a>Camera removal notification conditions and deletion risks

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

### <a id="d16-fig-dev-removal-branches"></a>Removal by registration, class and callback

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

The exceptions and cautions are as follows.

- If the ID is below 1000, it is deleted without calling the callback.
- The order in which an external camera is removed before the callback is registered cannot be considered safe.
- The deletion happens without checking whether the camera is open or running. There is a risk that the device structure handed to the framework and its `priv` pointer point to a deleted object.
- Removal can also intervene after the adapter's `open` releases the lock and before the entry point uses the returned object.
- Newly calling `acquire` on a disconnected `Camera` results in `-ENODEV`. In contrast, `release` is allowed even in the disconnected state. Therefore, you cannot generalize that every call fails after disconnection.
- The handling of pending requests (video capture jobs) is marked as a remaining task.

## Adapter lock deadlock and callback reentrancy risks

While holding `mutex_`, the adapter waits for work on another Thread or calls the framework's callbacks. Because of this, there are risks of deadlock and reentrancy.

The first risk is deadlock. Deadlock is a state in which two or more execution flows cannot proceed because each waits for the other's work to finish. Deadlock can occur in the following order.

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
> v1 · Calling thread · Acquire mutex\_  
> v1 → v2 · Events overlap  
> v1 → v3 · Open continues  
> v2 · CameraManager thread · Wait for mutex\_  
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

[Start with the relevant section](#d16-dev-removal-branches)

<a id="doc-17"></a>

For Developers

# Candidate generation, validation order, and stream assignment failures

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Even after an application obtains a stream configuration candidate, the configuration applied to the device may change or be rejected. This chapter follows the decisions each function makes from candidate generation through validation and application, showing where the outcomes diverge.

<details open>
<summary>Terms in this document: RkISP1, Raw, Sensor, ISP, and 19 more</summary>

- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **YUV**: A way of representing image color as one brightness component and two color difference components.
- **Dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **Crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **Media Bus Code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **ISI Channel**: A hardware unit inside the ISI that processes video input. The ISI in the i.MX8MP has 2 of them.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **PiSP**: The name of the image processing hardware used in the Raspberry Pi 5. libcamera handles it with a pipeline handler separate from the one for the VC4 family.
- **bufferCount**: A configuration value giving the number of buffers to use for one stream.
- **Mapping**: Connecting a Buffer so that a program or an output device can use it. For example, when cam saves to a file, it connects the Buffer to a memory address of the program so that the Buffer contents can be read.
- **vimc**: A virtual media driver used for testing without a physical camera.
- **File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.
- **lc-compliance**: A libcamera command-line program that tests whether a camera behaves as libcamera expects.

Other terms can be found in the [Glossary](#doc-2).

</details>

In rkisp1, when there are two paths and you directly configure entries in the order processed video, Raw, and processed video, validate() first cuts off the third entry and then removes Raw if the preliminary checks pass, leaving one processed video entry at this stage. If Raw is first, it removes the other entries at this stage. When investigating a missing output, check the preliminary and subsequent validation results, the order before validation, and when truncation occurs.

**Can configure() reject a configuration after validate() adjustments were accepted?**

[From Camera Discovery to Capture Start · Apply config](#d1-fig-discovery) · [Rejection paths and active stream updates in configure](#d17-fig-dev-configure-revalidation)

[Board testing and stop conditions for simultaneous Raw and preview capture](#d6-vendor-raw-and-preview)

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

## <a id="d17-dev-configure-revalidation"></a>Validation of added configurations and configure rechecks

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

### <a id="d17-fig-dev-configure-revalidation"></a>Rejection paths and active stream updates in configure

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

## <a id="d17-dev-rkisp1-paths"></a>Main and self path assignment in rkisp1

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

[Start with the relevant section](#d17-dev-rkisp1-paths)

<a id="doc-18"></a>

For Developers

# Pipeline handler sensor format selection, application, and failure state

Review copy

English translation · human review pending. Review states below refer to the Korean source.

After a sensor configuration is applied, the format returned by the driver may differ from the one selected by the caller. Track the selection function's result separately from the value applied to the device to find where the difference arose.

<details open>
<summary>Terms in this document: pipeline handler, Sensor, Format, EINVAL, and 36 more</summary>

- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **Flip**: Flipping the image horizontally or vertically. Depending on the sensor, this can change the Bayer order.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **CameraConfiguration**: CameraConfiguration holds StreamConfiguration objects in order and validates them together. If CameraConfiguration::validate returns Adjusted, check what changed before applying the configuration.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Bit Depth**: The number of bits used to represent one pixel value.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Pixel Array**: The grid of all the pixels placed on the sensor. It also includes pixels that are not used in the image.
- **Analog Crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- **Binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- **Skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- **Digital Crop**: Digital Crop selects a portion of image data.
- **Pixel Rate**: The number of pixels per second used to calculate sensor output timing.
- **HBLANK**: The horizontal blanking added after the visible pixels in one line.
- **VBLANK**: The vertical blanking added after the visible lines in one frame.
- **D-PHY**: A physical layer standard for exchanging video signals between a camera and a chip. It is one of several physical layers defined by MIPI.
- **SensorConfiguration**: A set of settings with which an application specifies the sensor's bit depth, crop, downscaling method, and output size.
- **Media Bus Code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- **Transform**: A transform to apply to the image orientation, such as rotation or flipping.
- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Video Node**: A V4L2 device node that a program opens to exchange video data.
- **Dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Internal Pipe**: The set of devices and links in RkISP1 that video data passes through from the Sensor to the ISP. The pipeline handler passes the Format set on the Sensor along this path to the ISP.
- **Resizer**: A device on an RkISP1 output path that crops or resizes the video sent by the ISP. It comes before the video node that receives the video. Some chips, such as the i.MX8MP, do not support cropping here.
- **Media Graph**: A graph showing how the devices, pads and links that make up a camera are connected.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Bridge**: An intermediate device placed between the Sensor and the video receiver that carries video data from one to the other. In Raspberry Pi configurations, several of them may be chained together.
- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **Pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **Tuning File**: A file containing values that tune image processing for a particular sensor and platform.
- **CameraSensorHelper**: A component that converts between a sensor-specific gain code and the actual gain multiplier.

Other terms can be found in the [Glossary](#doc-2).

</details>

CameraSensorRaw::getFormat selects a candidate whose dimensions are at least as large as requested, but CameraSensorRaw::applyConfiguration returns -EINVAL if no format with the requested bit depth has exactly the requested width and height. RkISP1 validation returns Invalid when an explicitly requested sensor output size differs from the selected size. Because applyConfiguration currently ignores crop and subsampling when calculating size, check the inputs and return values at each stage separately.

**What happens if there is no sensor format candidate or flip is unsupported?**

[Public API and Device Responsibilities · Pipeline Handler](#d1-fig-architecture) · [Setup and error paths by format availability](#d18-fig-developer-sensor-apply-configuration)

[Target board comparison of the applied format, current region and frame interval](#d7-vendor-device-comparison)

## Responsibilities from stream request to sensor setup

An application stores the configuration of a stream, which represents one camera output, in CameraConfiguration. The pipeline handler handles device-specific operations; here we look at RkISP1 and Raspberry Pi. The ISP downstream of the sensor processes raw sensor data into a usable image.

Normal operation proceeds in the following order.

1. The application calls `validate` to validate the configuration. The result is one of `Valid`, valid as is; `Adjusted`, with adjusted values; or `Invalid`, which cannot be configured.
2. The application checks the adjusted values.
3. The application calls `Camera::configure` to apply the configuration.
4. The pipeline handler configures the Sensor and the remaining devices.

An application can also specify the Sensor bit depth and output size directly. The bit depth is the number of bits that represent one pixel value. The name of the set of values specified this way is `SensorConfiguration`.

When it configures the Sensor, the pipeline handler calls functions of the object that handles the Sensor inside libcamera. The class name of this object is `CameraSensor`. If there is a set of values, it is applied with the `applyConfiguration` function. If there is none, the Format chosen by the pipeline handler is passed to the `setFormat` function.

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

- If the application fills in `SensorConfiguration`, it directly specifies the bit depth and output size. The platform code checks whether a matching mode exists.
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

We will use numbers assumed for explanation. From a 4000×3000 pixel array, analog crop selects 3840×2160. Applying 2×2 binning to this gives 1920×1080. Without digital crop, this size is the output.

### Frame time from blanking and pixel rate

To calculate the frame time, multiply the line length, which is the output width plus the horizontal blanking HBLANK, by the frame length, which is the output height plus the vertical blanking VBLANK, then divide by the pixel rate, the number of pixels per second. For example, if HBLANK is 280, VBLANK is 45, and the pixel rate is 148,500,000 pixels per second, multiplying 2200 by 1125 and dividing by the pixel rate gives approximately 16.67ms.

### Scope differences between the conceptual model and implementation

The numbers above are not measurements of a particular Sensor. The pixel rate formula in the official documentation applies only to D-PHY. D-PHY is a physical layer standard for exchanging video signals between a camera and a chip.

The conceptual model and the current implementation are not the same. `SensorConfiguration` has the `analogCrop`, `binning`, and `skipping` fields. However, `applyConfiguration`, which applies the configuration to the Sensor, does not set these values on the Sensor.

Next, write down the bit depth and output size of the mode you want. Check that this combination is in the list of Formats that the Sensor reports.

## <a id="d18-developer-sensor-apply-configuration"></a>SensorConfiguration application to the sensor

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

### <a id="d18-fig-developer-sensor-apply-configuration"></a>Setup and error paths by format availability

If flip is not supported, the format is set without setting flip. An isValid failure also yields -EINVAL.

For a valid configuration, the function returns -EINVAL if there is no candidate with a code matching the requested bit depth and the exact output size. If flip is unsupported, it sets the format without setting flip. Even if setFormat succeeds, this function does not compare the code and size returned by the driver with the selected values, so the caller must check them. If sensorFormat was provided, the actual applied format is returned there on success. Flip may also change the Bayer order and code.

> Setup and error paths by format availability  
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

The values that the apply function uses from the configuration are `bitDepth` and `outputSize`. The flip direction is received as a separate `transform` argument. A transform is a conversion applied to the orientation of the image, such as rotation or flipping.

### Format selection differences between validation and application

If a sensor configuration exists, `configure` on both platforms passes a pointer to the format variable to `applyConfiguration`. If applying succeeds, that variable is overwritten with the result that the apply function selected again using the bit depth and the exact size.

Validation uses a selection function, either `getFormat` or `findBestFormat`. Because the selection rules differ, do not assume that the code chosen during validation is the same as the code that is applied.

### Mismatch between successful return and applied format

- The `break` in the size search ends only the inner loop. If several codes support the same size, the last code in the list remains.
- `V4L2Subdevice::setFormat` can return 0 even when the driver returns a changed size or code. The apply function does not compare the returned values against the request again.
- The output argument `sensorFormat` is written only on success.

Therefore, you must not conclude from a return value of 0 alone that the requested mode was applied as is. Next, read the code and size from `sensorFormat` after application and compare them with the request.

When comparing codes, the effect of flip must be taken into account. On some Sensors, applying a flip changes the Bayer order, and the code may change as well. A source comment in `CameraSensorRaw` states that returning the actually applied Format is meaningful when an orientation transform has changed the Bayer order. Therefore, a difference in code alone is not enough to decide whether it is an error.

## RkISP1 output path and sensor format selection

The ISP in RkISP1 has output paths called the main path and the self path. The two paths may accept different Formats and sizes.

### Stream combination validation and path assignment

The `RkISP1CameraConfiguration::validate` function validates the entire RkISP1 stream configuration. It works in the following order.

1. With a Sensor configuration, an `isValid` check and a bit depth check are performed. If it fails `isValid` or the bit depth is not 8, 10, or 12, the result is `Invalid`.
2. The number of streams is matched to the number of paths.
3. If Raw and processed images are mixed, the configuration is adjusted to match the kind of the first stream. Raw is the Sensor's Bayer data before the ISP converts it into a processed image Format. The two kinds cannot be captured at the same time.
4. A path is assigned to each stream.

### Raw candidate selection and size checks in RkISP1Path

The object that handles one output path is `RkISP1Path`. The `validate` function of this object checks the list of Formats supported by the path one by one from the front. While doing so, it both looks for the requested Format and collects Raw candidates. A Raw candidate is a Format that can be chosen instead when the requested Raw Format cannot be used.

Only Raw formats that the sensor supports are candidates. If a sensor configuration exists, only the formats among them whose bit count equals the bit depth of the configuration are kept. If there is no sensor configuration, candidates are not filtered by bit count.

Checking stops once the requested format passes the conditions above and matches an entry in the list. In this case, Raw formats later in the list do not become candidates.

On the other hand, if the requested Raw Format does not meet the conditions above, the search does not stop when it reaches that Format and goes on checking the later Formats. A requested Format excluded in this way is handled as an unsupported Format.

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

Only the case with a sensor configuration is shown. A failed tryFormat call also yields Invalid.

> Raw candidate, size checks to format trial  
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

The sensor lookup uses `getFormat` of the sensor object. If the sensor implementation is `CameraSensorRaw`, this function does not search only for the exactly matching size. Among sizes at or above the request, it picks one with a close aspect ratio and a small area difference. So if a sensor configuration exists, the path compares the lookup result with `outputSize` again.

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

### Matching rules and applied format with or without SensorConfiguration

With a Sensor configuration, the bit depth and size of the chosen Format must exactly match the configuration. If they differ, the result is `Invalid`. Without a configuration, this comparison is not performed. So validation can pass even if the Sensor does not have the exact same size.

Without a configuration, `configure` passes the Format chosen by score to the Sensor's `setFormat`.

With a configuration, the code chosen by score does not determine the applied code. This is because `configure` overwrites it with the value that `applyConfiguration` chooses again. The two selection rules differ, so do not assume the codes are the same.

### Score ties and omission of frame rate

If scores are equal, the candidate evaluated later remains. The score in this function has no frame rate term. The frame rate is the number of frames produced per second.

Raw streams and output streams are kept in separate lists. When you change the behavior that mixes the two kinds, please read through `platformValidate` as well.

Next, look at `Format` and `Score` in the validation log to check which candidate was selected and why.

## <a id="d18-developer-try-versus-set-format"></a>Differences between tryFormat trials and setFormat application

`tryFormat` is a call that tries out a Format. `setFormat` is a call that changes the device state. Therefore, even if validation returns `Valid`, `configure` can still return an error.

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

No call to the Sensor's `tryFormat` or `applyConfiguration` is visible in the validation code of either Platform. Errors in the flip setting or the subdev Format setting may first appear at the apply stage.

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

### Residual link and resizer settings by failure stage

Even if the Sensor step fails, no code is visible in this function that reverts the links changed earlier. So you cannot assume the device is as it was before the call.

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

Buffer cleanup comes before applying the sensor settings, and bridge configuration is last. If a sensor configuration is present, applyConfiguration is called; otherwise, setFormat is called.

> Flow from buffer cleanup to bridge setup  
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
- `CameraSensorLegacy` logs a Debug message if there is no rotation control. If there is no orientation control, it logs a warning and sets the error value to `-EINVAL`.

### Driver, properties, tuning file, and video condition checks

For a new sensor, record each of the following items as **Confirmed**, **Unconfirmed**, or **Not applicable**.

| Check item | What to check |
| --- | --- |
| Kernel driver | Whether it provides the mandatory controls and selection |
| `CameraSensorHelper` and sensor properties | Whether the gain conversion and properties are registered |
| tuning file | Whether there is a file for the platform to be used |
| Video conditions | Whether the required resolution and frame rate are possible |

CameraSensorHelper converts between sensor gain setting codes and actual gain factors, while a tuning file contains values that adjust image processing.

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

[Start with the relevant section](#d18-developer-sensor-apply-configuration)

<a id="doc-19"></a>

For Developers

# Tracing route lookup, link activation, and format propagation calls

Review copy

English translation · human review pending. Review states below refer to the Korean source.

If configuration fails after a path has been found, examine the search result and the settings left on the device separately. This chapter follows the calls from recording the path through applying links and formats to distinguish the points where failure can occur.

<details open>
<summary>Terms in this document: media link, Format, Sensor, pad, and 18 more</summary>

- **Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **Formatter**: A device that adjusts the format of the pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- **Active Route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **Crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Color Space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **Media Bus Code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **CSC**: Color space conversion. Here it relates to the flag that requests a color space setting on a source pad.
- **Video Node**: A V4L2 device node that a program opens to exchange video data.
- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **vimc**: A virtual media driver used for testing without a physical camera.

Other terms can be found in the [Glossary](#doc-2).

</details>

During imx8-isi configuration, if MediaPipeline::initLinks fails on the second link, the first link remains enabled and sensor format configuration is not reached. By contrast, if MediaPipeline::configure detects a size adjustment on a sink pad, it returns an error while leaving already applied formats in place. The state you need to query again therefore depends on where configuration failed.

**When does MediaPipeline return an error if the sink pad format changes?**

[Public API and Device Responsibilities · Pipeline Handler](#d1-fig-architecture) · [Continuation or -EINVAL return after format comparison](#d19-fig-dev-format-propagation-and-color-space)

[Comparison of device state and link cache before retrying](#d8-vendor-retry-and-test-trust)

## Connection elements and processing order from sensor to ISI

A sensor is a component that receives light and outputs video data. In the example configuration of this chapter, the sensor, the formatter, and the `crossbar` are connected in that order.

A formatter is a device in the middle of the path that adapts the format of the pixel data, and it may be absent depending on the product configuration. The `crossbar` is a switching device that connects several sensor inputs to the processing paths of the ISI. The ISI is the part of the i.MX8 family that receives video input and processes its size and format.

A pad is a connection point where data enters or leaves a device. The side where data enters is called a sink pad, and the side where it leaves is called a source pad. A link is a connection from a source pad of one device to a sink pad of the next device, and it is either enabled or disabled.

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

## Sensor path search and active routes

Path search is the task of finding the connections from the Sensor to the target device. The data path found this way is stored in a `MediaPipeline` object.

### Calls from path recording to format propagation

The match operation in imx8-isi calls MediaPipeline::init for each sensor to record the path to the crossbar. During acquisition, acquireDevice applies the routing when the use count is zero and does not reapply it when the device is already in use. PipelineHandlerISI::configure then enables the links through initLinks, sets the sensor format through CameraSensor, and propagates it to the downstream devices.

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
> CameraSensor · Set sensor format  
> Link enabling succeeds  
> \[Success\]  
> MediaPipeline · Propagate format from first  
> link  
> Sensor setup succeeds  
> Call order through the first acquisition in the illustrative configuration.  
> v1 · PipelineHandlerISI · Discover and record path in match  
> v1 → v2 · Camera acquisition request  
> v2 · PipelineHandlerISI · Apply crossbar route in acquireDevice  
> v2 → v3 · Acquisition succeeds  
> v3 · MediaPipeline · Enable links with initLinks  
> v3 → v4 · Success  
> v4 · CameraSensor · Set sensor format  
> v4 → v5 · Success  
> v5 · MediaPipeline · Propagate format from first link

### Breadth-first search using active routes

The search is breadth-first: it examines devices in order, starting with the nearest ones. It therefore finds the path with the fewest devices.

The starting sensor has no sink pad that was entered, so all of its source pads are examined. From the next device onward, the `routedSourcePads` function checks the active routes. It checks the routes of the sink pad through which the search entered.

The search does not look at the `ENABLED` flag, which indicates that a link is on, and it does not change the link state either. So links that are off also remain as candidates. Being a candidate does not mean that a link is on. This description applies to `MediaPipeline::init`, which `imx8-isi` uses.

Each end of a route is specified by a pad number together with a stream number. Here, the stream number is a number attached to a route inside the device. Read it as distinct from a stream that means a camera video output.

Call the links on the side of the two source pads of the Formatter A and B. If only the route on the A side is active, only link A is a candidate. In the following cases, both A and B are candidates.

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

`PipelineHandlerISI::configure`, the configuration function of `imx8-isi`, calls `initLinks`. This function processes the links in turn, starting from the sensor side.

The library stores whether a link is enabled as a flag. If the stored flag already says enabled, that link is skipped. For a disabled link, `setEnabled` is called.

`MediaDevice::setupLink` requests the actual change from the Kernel. The Kernel is the central part of the operating system. The stored flag is updated only if this request succeeds.

### Link state after a failed kernel request

If the Kernel request fails, a value of the form `-errno`, which is the error number with a negative sign, is returned. The flags of that link stay as they were. If the failure occurs on the second link, the state is as follows.

- The first link remains enabled.
- The later links are not attempted.
- Execution does not enter sensor format configuration.

This function does not disable other links that compete for the same device.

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
> A failure case in the illustrative configuration. No automatic recovery  
> step is visible.  
> v1 · MediaPipeline · First link enabled successfully  
> v1 → v2 · Next link  
> v2 · MediaPipeline · Second link enabling fails  
> v2 → v3 · Stop immediately  
> v3 · PipelineHandlerISI · Return error, first link left enabled

### Rereading actual link state from the kernel

After a failure, do not judge from the stored flag alone. Query the device again. The following procedure is suggested.

1. Identify the failed link in the error log.
2. Query the current state with a tool such as `media-ctl -p`, which reads the connections between devices anew from the kernel.
3. Starting with the link on the sensor side, each link is checked for `ENABLED` in path order. Other links that should have been disabled are checked as well.

### Link switching order in rkisp1 and simple

The `configure` of **`rkisp1`** calls `initLinks`, which this handler has separately as its own. The processing order is as follows.

1. `disableLinks` disables all links that can be changed.
2. The sensor path is turned on.
3. Only the paths that correspond to outputs included in the configuration are enabled.

Here, path means an output path of the ISP, the device that processes images. There are a main path and a self path. The self path is included only if the device has it.

The previous link configuration is not restored even if a later step fails. A failure while disabling leaves only some links disabled. If there is an unknown stream, a `-EINVAL` error is returned after the links have been changed. This error indicates that a passed value or request is invalid.

**`simple`** calls `setupLinks` during initialization and in `configure`. For each device, this function first disables the enabled links that are not the incoming link on the path, and then enables the incoming link.

`IMMUTABLE` links are links whose enabled state cannot be changed, so they are not disabled. On devices that support routing, only the sink pads and source pads on the path are cleaned up. A link in the next segment may be temporarily disabled, so a failure in between could leave the path broken.

`simple` changes links during initialization too. Therefore, the statement "the search does not change link state" must not be applied to the whole initialization of `simple`.

## <a id="d19-dev-format-propagation-and-color-space"></a>Code, size, and color space handling during format propagation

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

For the first link, the sensor configuration result is requested on the sink pad. For the links after it, the format of the source pad is read with `getFormat`. That value is then requested on the opposite sink pad with `setFormat`.

A call that passes only a pad number is forwarded as a call for stream 0. This 0 is a stream number inside the device. It does not refer to a video output of the camera. In this case, the default for the configuration target is `ActiveFormat`, which applies to the actual state instead of only testing.

### Code or size mismatches and color space differences

A color space is information that defines how colors are interpreted and the range of their values. Differences in code and size and differences in color space are handled differently, as follows.

- If the code or size differs, `-EINVAL` is returned. At that point the adjusted format is already applied to that sink pad, and settings of earlier segments also remain.
- If only the color space differs, processing continues without an error. If there is a next link, the color space value is newly overwritten when the next source pad is read.
- The color space returned from the last link is not overwritten and remains in the `format` variable. `imx8-isi` uses this value again as the requested value when configuring the first ISI sink pad.

### <a id="d19-fig-dev-format-propagation-and-color-space"></a>Continuation or -EINVAL return after format comparison

The first link uses the sensor setup result as the request. If there is no next link, the returned color space remains in format and is used in imx8-isi's ISI sink pad setup request.

After setFormat succeeds, if the code or size differs, it leaves the adjusted format in place and returns -EINVAL. If the code and size match, it continues even if the color space differs.

> Continuation or -EINVAL return after format comparison  
> MediaPipeline · Set format on sink pad  
> setFormat call succeeds  
> Match  
> Mismatch  
> MediaPipeline · Allow color  
> space difference and continue  
> Code and size both match  
> MediaPipeline · Leave  
> adjusted format, return  
> -EINVAL  
> Code or size differs  
> The first link uses the sensor setup result as the request. If there is no  
> next link, the returned color space remains in format and is used in  
> imx8-isi's ISI sink pad setup request.  
> v1 · MediaPipeline · Set format on sink pad  
> v1 → v2 · Match  
> v1 → v3 · Mismatch  
> v2 · MediaPipeline · Allow color space difference and continue  
> v3 · MediaPipeline · Leave adjusted format, return -EINVAL

### Color space in kernel requests and the CSC flag

`setFormat` applies the `colorSpace` value to the kernel request only when the value is present. The flag for color space conversion (CSC) is set only for source pads. Therefore, sink pad requests do not carry this flag.

If the value read is `V4L2_COLORSPACE_DEFAULT`, `colorSpace` is left empty.

### Follow-up setup of all ISI sink pads

After the common propagation ends, `imx8-isi` sets the Format on all ISI sink pads that belong to the camera. According to a code comment, the `crossbar` output links cannot be changed. As a result, even the ISI processing paths (pipes) of unused outputs are included in the connections. All of them are set in order to avoid a link validation failure when video streaming starts.

Here, the same `format` variable is used for every pipe in turn. The adjusted results are not compared, so a value changed at one pipe becomes the requested value for the next pipe. No value comparison is visible either in the subsequent ISI source pad configuration or in the configuration on the image capture side.

### Format checks and the video node exception in simple

`simple` propagates formats with its own function, `setupFormats`, and compares only the code and size. The configuration target follows the `whence` value received as an argument. `configure` calls this function with `ActiveFormat` after `setupLinks`.

The device that receives video at the end of the path is called a video node. If the sink side is a video node classified as `MEDIA_ENT_F_IO_V4L`, the format setting and comparison used for components inside a device are skipped.

## <a id="d19-dev-state-after-configure-failure"></a>Settings left after configuration failure

If a failure occurs in the format stage, you need to check not only the segment where the error occurred but also the settings already changed before it. In the example, if the size was adjusted on the second link and this caused a failure, the following state may remain.

- Enabled link
- Sensor configuration
- Format of the preceding segment
- Adjusted sink format

No handling that reverts this is visible in this code. Apart from the hardware, the state that software remembers must be checked separately for each caller.

### Object state and supplied settings after Camera::configure fails

If the handler fails in Camera::configure, the activeStreams\_ list, each stream's configuration\_ value, and the camera state are not updated. However, the stream pointers in the supplied configuration are cleared at the start of the call, after which the configuration is validated, so you cannot assume they retain their original values after failure.

### Propagation of a format mismatch error to Camera

Not updating state is different from restoring the hardware.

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
> Not updating state is different from restoring the hardware.  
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

In this case, the update of `ScalerCropMaximum` is not reached. This value is a camera property that reports the largest rectangular area to which the image can be cropped. The internal value `scalerCrop_` is not updated either.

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

[Start with the relevant section](#d19-dev-format-propagation-and-color-space)

<a id="doc-20"></a>

For Developers

# UVC buffer handling call order and stage-specific failure causes

Review copy

English translation · human review pending. Review states below refer to the Korean source.

If buffers remain queued when UVC capture is stopped, check which resources the completion handler accesses during the stop operation. Follow the state from exporting and importing buffers through borrowing and returning indices.

<details open>
<summary>Terms in this document: UVC, Buffer, dmabuf, USB, and 17 more</summary>

- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **DMA-BUF**: a Linux buffer object that shares the same memory between a device and a process through a file descriptor.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **FrameBuffer**: A FrameBuffer is an Object that holds the Memory layout of the Planes for a Frame together with completion Metadata. Check the storage layout and capture result separately: they describe different things.
- **FrameBufferAllocator**: An optional allocator that creates buffers through the camera when it is difficult for the application to obtain buffers elsewhere.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.
- **inode**: a number that identifies a file object. It is used to compare whether different fds point to the same object.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **bufferCount**: A configuration value giving the number of buffers to use for one stream.
- **RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- **Dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.

Other terms can be found in the [Glossary](#doc-2).

</details>

If a cache already exists, importBuffers fails before changing the memory type. If the buffer count request fails, however, the DMABUF memory type remains in place without a cache. To distinguish these failures, inspect the return value and memoryType\_ as well as whether a cache existed before the call and the failure log.

**What state remains if buffers are released after `STREAMOFF` fails on UVC?**

[UVC single-frame request and completion · Pipeline Handler](#d1-fig-frame) · [State transitions through stop results and UVC release](#d20-fig-dev-streamoff-state)

[Buffer layout and failure records for acceptance testing on an actual device](#d9-vendor-acceptance-values)

## Buffer movement for one UVC frame

UVC is a standard that defines how video devices, such as webcams, communicate with a computer over USB. libcamera is an open-source library for handling cameras on Linux and other systems. A program receives one image, that is, one frame, through libcamera.

FrameBuffer holds the memory layout and capture result for one frame, and FrameBufferAllocator can optionally create buffers. A stream is one image output, and a request is a unit of work containing the buffer and controls to use for that output.

A pipeline handler is an object that takes care of the processing that differs by device type, and `PipelineHandlerUVC` takes care of UVC cameras. This object exchanges Buffers through a video device object. The video device object handles one V4L2 video device. V4L2 is the Kernel interface in Linux through which programs control video devices.

Buffer handling involves two kinds of preparation. Exporting means taking a Buffer created by the device out as a dmabuf that can also be used elsewhere. A dmabuf is a Linux buffer object that lets a device and a Process use the same memory together. Importing means preparing the device to receive and use an existing dmabuf.

The video device object remembers two values. `memoryType_` is the memory type of the buffers. `MMAP` uses buffers allocated by the driver, and `DMABUF` receives and uses dmabufs. `cache_` is a buffer cache that records, for each buffer number (index) of the device, which dmabuf is attached and whether it is in use.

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
> Shows only the normal path of one frame, serialized.  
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

The program submits a request with `Camera::queueRequest`. This function hands over the request asynchronously and then returns 0 without waiting for the actual processing. Therefore, a failure in step 4 cannot be detected from this return value.

If step 4 has no Buffer matching the request, `-ENOENT` is returned. `ENOENT` is the error code meaning that a required entry does not exist.

When `queueRequestDevice` returns an error, the common handling function `PipelineHandler::doQueueRequest` calls `cancelRequest`. The results are as follows.

- Buffers that have not yet finished move to the cancelled state, and a completion notification `bufferCompleted` is emitted for each Buffer.
- The request state changes from pending, `RequestPending`, to cancelled, `RequestCancelled`.
- The request completion notification `requestCompleted` is delivered in the order in which the requests were submitted. If an earlier request is still pending, `completeRequest` delays delivery.

This cancellation path is separate from the path in step 6, where `streamOff` directly cancels the Buffers in the device queue.

## Separation of stream configuration and buffer allocation

The stream configuration struct holds desired values such as Format, size, and Buffer count. Each Buffer holds its own memory ranges. The allocator keeps a Buffer list for each stream.

`allocate` creates a new list, and `free` deletes the list. If a list for the same stream already exists, `allocate` returns `-EBUSY` and keeps the existing list. Therefore, to use the same allocator after reconfiguring with a different format or size, you must first `free` the previous list.

The export function `exportBuffers` requests buffers of the `MMAP` type from the driver and creates `FrameBuffer` objects. It then requests zero buffers to clear the device's Buffer management. The exported buffers remain. Whether it succeeds or fails, this function does not create a cache and does not change `memoryType_`.

### Device buffer bookkeeping cleared after export

The exported buffers remain, but the device's readiness to use its queue does not.

> Device buffer bookkeeping cleared after export  
> UML / Activity  
> Video device · Request MMAP buffers  
> No existing cache  
> \[Buffers obtained\]  
> Video device · Create FrameBuffer  
> Requested count obtained  
> \[Creation succeeded\]  
> Video device · Clear device buffer  
> management  
> All buffers created successfully  
> Exported buffers remain, but device queue readiness does not.  
> v1 · Video device · Request MMAP buffers  
> v1 → v2 · Buffers obtained  
> v2 · Video device · Create FrameBuffer  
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

## Plane offsets and contiguity detection

A plane is one memory region that holds part of the data of one image. Each plane is described by three values.

- `fd` is a file descriptor, a number that refers to a dmabuf.
- `offset` is the position of the plane in bytes from the start of that memory.
- `length` is the length of the plane in bytes.

The constructor that runs when a `FrameBuffer` is created examines the planes one by one and determines whether the memory is contiguous. Both of the following conditions are required for it to be determined contiguous.

1. Each `offset` must start at 0 and equal the cumulative sum of the preceding `length` values.
2. Every `fd` must be equal to the `fd` of the first plane or point to the same inode.

An inode is a number that identifies a file object. Even a `fd` with a different number can point to the same dmabuf, so the comparison uses the inode.

The result of the determination is stored in `isContiguous_`. Therefore, if `offset` is not 0, it is non-contiguous even if there is only one plane.

The default value of `offset` is `kInvalidOffset`, which means it has not been initialized. For each plane it examines, the constructor uses `ASSERT` to check that the value is not this one. `ASSERT` is an assertion that confirms a condition is true. `length` has no default initial value, so you must fill it in.

### Plane contiguity: offset and memory checks

This loop does not check any planes after the first mismatch.

> Plane contiguity: offset and memory checks  
> FrameBuffer · A / Assert offset is not invalid  
> Plane loop  
> Valid offset  
> B / Compare offset with running sum (starts at 0)  
> Valid offset  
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
> The loop stops at the first mismatch.  
> v1 · FrameBuffer · Assert offset is not invalid  
> v1 → v2 · Valid offset  
> v2 · FrameBuffer · Compare offset with running sum (starts at 0)  
> v2 → v3 · Matches running sum  
> v2 → v5 · Differs from running sum  
> v3 · FrameBuffer · Compare fd with first fd  
> v3 → v4 · Different fd  
> v3 → v6 · Same fd  
> v4 · FrameBuffer · Compare inode with first fd  
> v4 → v5 · Different inode  
> v4 → v6 · Same inode  
> v5 · FrameBuffer · Mark non-contiguous and stop loop  
> v6 · FrameBuffer · Add length, move to next plane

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
> The table in the text summarizes the differences between the two open  
> methods.  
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

RkISP1 has main path and self path as candidate output paths. main path starts when `isEnabled` is true. self path starts when both `hasSelfPath_` and `isEnabled` are true.

### Minimum buffer count and ISP internal buffers

bufferCount is the number of buffers for one stream, and kRkISP1MinBufferCount is 4 during configuration validation. A setting below 4 is not accepted as valid and is raised to 4 when adjusted. For non-RAW images, four parameter buffers for passing configuration values and four buffers for receiving statistics are allocated.

A dewarper is a device that performs tasks such as lens distortion correction after the ISP output. When this device is used, 4 internal Buffers of the ISP are exported from main path. However, the count passed when starting main path is the `bufferCount` of the main stream.

### Buffer import and streaming in RkISP1Path::start

Each path starts with `RkISP1Path::start`. This function imports buffers and turns on streaming. If both succeed, it sets `running_`, which records whether the path has started, to true.

```
reject if running_ is true
import Buffers with importBuffers
turn streaming on with streamOn
if turning it on fails, call releaseBuffers
on success, set running_ to true
```

### Duplicate start rejection and startup failure cleanup

- If `running_` is already true, `-EBUSY` is returned to prevent a duplicate start.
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
> Case where the second start fails with both paths active.  
> v1 · RkISP1 handler · Start main path  
> v1 → v2 · Success  
> v2 · RkISP1 handler · Attempt self path start  
> v2 → v3 · Failure  
> v3 · RkISP1 handler · Roll back main path

The handling of import and start failures is similar to UVC. However, RkISP1 additionally has a `running_` check and cleans up several components in reverse order.

## <a id="d20-dev-import-failure"></a>Import failures and memoryType\_

`importBuffers` requests a number of buffers from the driver so that the device can receive dmabufs, and creates an empty cache. This function does not allocate memory.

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

Even for the same import failure, the remaining memoryType\_ and cache differ.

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
> The same import failure can leave different memoryType\_ and cache states.  
> v1 · video device · Check for cache  
> v1 → v2 · Conflict  
> v1 → v3 · Request failure  
> v2 · video device · Keep existing method and cache  
> v3 · video device · Only DMABUF method remains

`start` of UVC returns immediately, without `releaseBuffers`, if the import fails. If applying control values or `streamOn` fails after a successful import, it calls `releaseBuffers` and returns the original error.

`releaseBuffers` deletes the cache and requests 0 buffers from the driver. It does not reset `memoryType_` to `MMAP`. UVC discards the error from this release request.

### Boundary conditions for allocated count and existing cache

- If fewer are obtained than requested, it makes another request, this time for 0, and then returns `-ENOMEM`.
- It succeeds if more are obtained than requested. In this case, the size of the cache is the number requested by the caller, not the number obtained.
- When a cache already exists, the remaining mode may be `MMAP` or it may be `DMABUF`.
- The documentation comment says `-EBUSY`, but the implementation returns `-EINVAL`.

## <a id="d20-dev-queue-index"></a>Queue check order and index return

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

On a failure after the index is acquired, the scope exit guard returns it.

> Cache index return and device queueing  
> Cache index · Occupied  
> Free index lookup succeeds  
> Failure  
> Success  
> Cache index · Return to free  
> Plane check or QBUF fails  
> Cache index · Queued to device  
> QBUF succeeds  
> After an index is acquired, the scope exit guard returns it on failure.  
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

Next, it writes the Buffer's metadata. Metadata here is the information that holds the completion status `status`, sequence number `sequence`, time `timestamp`, and bytes used per plane `bytesused`. If V4L2 has set the error flag, the status is `FrameError`; otherwise, it is `FrameSuccess`. The sequence number and time are recorded as well.

The values that can be read differ depending on the state.

| `status` | Readable range |
| --- | --- |
| `FrameSuccess` | All fields |
| `FrameError` | `status`, `sequence`, `timestamp` |
| `FrameCancelled` | `status` |
| `FrameStartup` | All fields, and use for video is not recommended |

### From completed buffer cleanup to request completion

Request completion in UVC does not mean that the Buffer succeeded.

> From completed buffer cleanup to request completion  
> UML / Activity  
> video device · Dequeue completed buffer  
> Completion notification  
> \[Valid\]  
> video device · Clear index and queue record  
> Index is queued  
> \[Next\]  
> video device · Record status and timestamp  
> Cleanup done  
> \[Completion signal\]  
> UVC handler · Complete request  
> bufferReady received  
> UVC request completion does not imply buffer success.  
> v1 · video device · Dequeue completed buffer  
> v1 → v2 · Valid  
> v2 · video device · Clear index and queue record  
> v2 → v3 · Next  
> v3 · video device · Record status and timestamp  
> v3 → v4 · Completion signal  
> v4 · UVC handler · Complete request

### Dequeue failures and unchecked buffer status in UVC

If `DQBUF` fails or returns an index that is not in the queue record, `dequeueBuffer` returns `nullptr`. In this case, `bufferReady` is not emitted. In both cases, it returns before `put` and before the queue record is deleted. Therefore, `dequeueBuffer` does not change the cache occupancy, `queuedBuffers_`, or `memoryType_`.

UVC's imageBufferReady puts timestamp into the request's SensorTimestamp and completes the request without checking status. If bufferReady sent by a successful streamOff for a cancelled buffer reaches this function, it reads an invalid timestamp, so the application must check the buffer's status separately from request completion.

## Buffer and queue state by streamOff result

`streamOff` is a function that turns streaming off and cleans up the buffers left in the device queue. If the device is not streaming and the queue is also empty, it returns 0 immediately. Otherwise, it stops the watchdog timer and then asks the kernel to stop. The watchdog timer is a timer that checks whether buffer completion arrives within a set time.

If the stop succeeds, processing follows this order.

1. Changes the state to `Stopping`.
2. It returns the cache occupancy of the remaining buffers, then cancels the buffers so that `bufferReady` is emitted.
3. It clears the queue records and turns off completion notification.
4. Changes the state to `Stopped`.

The order in which canceled buffers are processed is not defined.

If the stop fails, an error is returned. The state, queue records, cache occupancy, and completion notifications remain as they were before the call. No cancel signal is emitted either.

### <a id="d20-fig-dev-streamoff-state"></a>State transitions through stop results and UVC release

On the failure branch, it cannot be assumed that a normal stopped state has been reached.

If buffers remain recorded in the queue and a cache exists when `STREAMOFF` fails, calling releaseBuffers while the stop failure state persists removes the cache but does not clear those queue records. In this case, the queue cannot be considered to have reached a normal stopped state. The remaining queue records shown in the diagram below correspond to this condition.

> State transitions through stop results and UVC release  
> video device · Streaming with buffers queued  
> Queueing and start succeed  
> Success  
> Failure  
> video device · Normal stop  
> STREAMOFF succeeds  
> video device · Stop-failure  
> state persists  
> STREAMOFF fails  
> UVC release  
> video device · Queue records remain without  
> cache  
> releaseBuffers called  
> The failure branch cannot be considered to have reached the normal stopped  
> state.  
> v1 · video device · Streaming with buffers queued  
> v1 → v2 · Success  
> v1 → v3 · Failure  
> v2 · video device · Normal stop  
> v3 · video device · Stop-failure state persists  
> v3 → v4 · UVC release  
> v4 · video device · Queue records remain without cache

### Post-stop handling in UVC and RkISP1

`stopDevice` of UVC calls `releaseBuffers` without checking the result of `streamOff`. If the stop failed and Buffers remained in the queue, the cache is gone, and only the queue records and the previous state may remain.

`RkISP1Path::stop` releases the buffers and sets `running_` to false even after logging a failure warning. If `running_` is already false, it does nothing.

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
> Shows the normal path with an output processor.  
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

[Start with the relevant section](#d20-dev-import-failure)

<a id="doc-21"></a>

For Developers

# Conditional fence moves in addBuffer and the fence handling flow

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Start with a request that is rejected when the same buffer is registered again because a fence remains on it. A fence is a readiness signal that indicates an earlier operation has completed, and either the caller or the buffer is responsible for cleaning it up, depending on the registration result.

<details open>
<summary>Terms in this document: Buffer, Request, EEXIST, File descriptor, and 6 more</summary>

- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **EEXIST**: The error code used when an operation is rejected because of an item that already exists.
- **File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **FrameBuffer**: A FrameBuffer is an Object that holds the Memory layout of the Planes for a Frame together with completion Metadata. Check the storage layout and capture result separately: they describe different things.
- **Fence**: An object that wraps, as an fd, the ready signal announcing that earlier work has finished.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **UniqueFD**: An object that solely owns one fd and closes it when destroyed.
- **std::unique_ptr**: A C++ smart pointer that solely owns one object.

Other terms can be found in the [Glossary](#doc-2).

</details>

If Request::addBuffer() finds an existing fence and returns -EEXIST, the newly passed named fence remains with the caller. If the check passes and the passed fence is valid, it moves to the buffer. Failing to check whether the move occurred on the failure path can leave the caller's fence uncleaned, leaking a file descriptor.

**When is a request finalized as cancelled after a fence wait expires?**

[Configuration and Request Lifetimes · Request](#d1-fig-objects) · [Completion paths for signal and expiry](#d21-fig-dev-signal-cancel)

[Reclaiming a remaining fence after request completion and checking safety](#d10-vendor-recovery)

## Objects around a fence and the normal flow

In libcamera, FrameBuffer represents an image buffer, and Request represents a capture request containing buffers and control values for each stream. A stream is one image output, and an application can optionally attach a Fence when registering a buffer. The pipeline handler, which handles device-specific operations, submits a request to the device when fence preparation succeeds. If the wait expires and the request is cancelled, it completes the request without submitting it to the device.

The order of normal operation is as follows.

1. The application creates a fence from the fd.
2. When a Buffer is registered with a request, the fence moves into the Buffer.
3. The application places the request in the camera's queue.
4. When the fence is signaled, the library closes the fence.
5. When all fences are signaled, the request is submitted to the device according to queue order.
6. When processing finishes, the application receives the request completion callback (a function registered in advance that is called when a state changes).

## Buffer registration checks and conditional move

`addBuffer()` of a `Request` object is a function that takes a stream, a Buffer, and an optional fence, and registers the Buffer in the request. It returns `0` on success, and returns a negative error value when it rejects the call.

### Order of checks and registration

1. If the stream pointer `stream` is null (a value that points to no object), it returns the error `-EINVAL`, which means that a value is invalid.
2. If a fence remains on the Buffer, it returns the error `-EEXIST`, which means rejection because an entry already exists.
3. If the same stream already exists in `bufferMap_`, where a request holds the buffer for each stream, it returns `-EEXIST`.
4. It sets the request on the Buffer and inserts the Buffer into `pending_`, the collection of buffers that have not completed.
5. If the fence is not null and has a valid fd, the fence is moved with the Buffer's `setFence()` function. After that, `0` is returned.

The reason for checking for a remaining fence is to avoid waiting on a stale fence, as the code comment states. In the case of rejection, `bufferMap_`, `pending_`, and the fence are not changed.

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

The actual move happens only when execution reaches `setFence(std::move(fence))` inside the function. Therefore, if the caller receives `-EEXIST`, the caller's `fence` variable is not emptied and continues to own the fence.

### addBuffer rejection and acceptance paths

Successfully adding a Buffer and moving the fence are separate conditions.

> addBuffer rejection and acceptance paths  
> Request · Check input  
> addBuffer call  
> No stream  
> Existing entry  
> Checks pass  
> Request · Return  
> EINVAL  
> Null stream  
> Request · Return  
> EEXIST  
> Remaining fence or  
> duplicate stream  
> Request · Register  
> buffer  
> All three checks pass  
> isValid true  
> No fence or invalid  
> FrameBuffer · Own fence,  
> return 0  
> Valid fence  
> Request · Return 0 without  
> move  
> Null or invalid fence  
> Successful buffer registration and fence transfer are separate conditions.  
> v1 · Request · Check input  
> v1 → v2 · No stream  
> v1 → v3 · Existing entry  
> v1 → v4 · Checks pass  
> v2 · Request · Return EINVAL  
> v3 · Request · Return EEXIST  
> v4 · Request · Register buffer  
> v4 → v5 · isValid true  
> v4 → v6 · No fence or invalid  
> v5 · FrameBuffer · Own fence, return 0  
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
> PipelineHandler · prepare call  
> Pass 300ms  
> No fence  
> Fence present  
> Request · Emit prepared  
> immediately  
> No watcher  
> Request · Wait for signals and  
> Timer  
> Watcher exists  
> Timer starts only when a watcher exists.  
> v1 · PipelineHandler · prepare call  
> v1 → v2 · No fence  
> v1 → v3 · Fence present  
> v2 · Request · Emit prepared immediately  
> v3 · Request · Wait for signals and Timer

The `prepared` signal is connected to the `doQueueRequests()` function. This function processes requests in queue order, and stops if the request at the front is not ready.

### Scope of the timeout

There is one timer per request, and it does not restart even if only some fences are signaled. `300ms` applies only to the fence wait, not to device processing time.

If `0ms` is passed to `prepare()`, there is no timer. In this case, it waits until the fence is signaled or the request is cancelled.

When moving the place where the timer is created, the executing Thread must be reviewed as well. Changing the time value also changes the contract with the side that produces the fence signal.

## <a id="d21-dev-signal-cancel"></a>State changes on signal, expiry, and cancellation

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

Therefore, expiry handling and finalization of the status can happen at different times.

### <a id="d21-fig-dev-signal-cancel"></a>Completion paths for signal and expiry

Expiry handling and finalization of the request status can happen at different times.

On expiry, the buffers are cancelled and prepared is emitted. Later, when the cancelled request reaches its turn in the queue, device submission is skipped and RequestCancelled is finalized. These can occur at different times.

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
> PipelineHandler · Finalize RequestCancelled  
> Cancelled request's queue turn  
> Timeout handling and request status finalization can occur at different  
> times.  
> v1 · Request · Watch fence  
> v1 → v2 · Last signal  
> v1 → v3 · Timeout  
> v2 · Request · Close fences, prepared  
> v3 · Request · Cancel buffers, prepared  
> v3 → v4 · Skip device submission  
> v4 · PipelineHandler · Finalize RequestCancelled

### Remaining fences by cancellation cause

The `stop()` function, which stops capture, also does not call `releaseFence()` when it cancels pending requests. So a fence that was not signaled remains in the Buffer.

In contrast, a request canceled because submission to the device failed has already finished waiting on its fences. Do not judge from the canceled status alone whether a fence remains; check the return value of `releaseFence()`.

## <a id="d21-dev-release-reuse"></a>Fence retrieval and request reuse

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

The default reuse() call clears the buffer list when it resets a completed request, so buffers saved in advance must be registered again with addBuffer(). Any remaining fence must be reclaimed before registration. If ReuseBuffers is selected, the buffers are added again without the addBuffer() check, and the remaining fence is monitored by the next prepare(). However, the source explicitly says not to use ReuseBuffers when fences are used.

### Fence checks by reuse mode

ReuseBuffers does not go through the leftover-fence check in addBuffer.

> Fence checks by reuse mode  
> Application · Select reuse  
> Buffer with leftover fence  
> Buffer list cleared  
> Buffer list kept  
> Application · Retrieve, then  
> addBuffer  
> Default reuse  
> Request · Re-add buffers  
> without check  
> ReuseBuffers  
> Fence remains  
> Request · Rewatch leftover fence  
> Next prepare without retrieval  
> ReuseBuffers bypasses addBuffer's leftover fence check.  
> v1 · Application · Select reuse  
> v1 → v2 · Buffer list cleared  
> v1 → v3 · Buffer list kept  
> v2 · Application · Retrieve, then addBuffer  
> v3 · Request · Re-add buffers without check  
> v3 → v4 · Fence remains  
> v4 · Request · Rewatch leftover fence

### Restrictions on using ReuseBuffers

After `ReuseBuffers`, a Buffer for the same stream is already present. So even if `addBuffer()` is called after the fence is taken back, the caller receives `-EEXIST`. A code comment also advises against using this value when fences are used.

Adding fence release to `reuse()` changes when the fd is closed and who is responsible for closing it.

## Fence owner by outcome

The owner of the fence is determined by the results of registration and waiting.

| Result | Code location | Owner | Responsibility for closing and reclaiming |
| --- | --- | --- | --- |
| Addition succeeds | `setFence()` in `addBuffer()` | Buffer | Processing moves on to the library's wait handling. |
| Addition fails | Early return from `addBuffer()` | Object passed as an argument | The caller cleans up. A temporary object is destroyed automatically. |
| Signal | `notifierActivated()` | None | The library takes it out with `releaseFence()` and closes it. |
| Expiry | `timeout()` | Buffer | The application reclaims it. |

When a fence is created, ownership of the file descriptor moves from UniqueFD to Fence and does not return to the original UniqueFD even if registration fails. If registration succeeds and the fence is valid, the std::unique_ptr that owns the fence moves to the buffer; the Fence object itself is neither copied nor moved.

## <a id="d21-dev-fence-test"></a>Coverage of the fence test code

`FenceTest` is a test class that checks fence handling. It creates two `eventfd` instances as stand-ins for fences. An `eventfd` is a Linux fd that produces a read event when a value is written to it.

The expiry scenario is written to check the following items.

- `addBuffer()` returns `0`.
- The status of the expired request is `RequestCancelled`.
- `releaseFence()` returns a valid fence.
- The reclaimed fd number is the same as the original one.

### Branch not reached by the signal scenario

The signal scenario does not go through the intended path. The cause lies in the completion numbers used by the two scenarios. A completion number counts, starting from 1, the order in which a request completed.

The test stores the number of buffers in `nbuffers_`. `expiredRequestId_`, the completion number at which expiry is checked, has the same value as `nbuffers_`. `signalledRequestId_`, the completion number at which the signal is checked, is twice that value.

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

[Start with the relevant section](#d21-dev-fence-test)

<a id="doc-22"></a>

For Developers

# From request preparation to ordered completion signals

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A request that was accepted can still be canceled during device registration. The return value to check and the completion path depend on where the failure occurred.

<details open>
<summary>Terms in this document: Buffer, UVC, Request, Thread, and 5 more</summary>

- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **CameraManager**: CameraManager is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **FrameMetadata**: FrameMetadata holds a Buffer's completion status, sequence number, timestamp, and Bytes used per Plane. Do not judge a Frame's validity from the Request status alone; check the FrameMetadata status too.
- **Event Loop**: An Event Loop repeatedly takes and processes Events and Messages arriving on a Thread. Deferred deletions assigned to that Thread are not processed automatically while its Event Loop is stopped, so check the shutdown order.
- **Fence**: An object that wraps, as an fd, the ready signal announcing that earlier work has finished.

Other terms can be found in the [Glossary](#doc-2).

</details>

If Camera::queueRequest() rejects a request with no buffers, the request does not enter the queue. If buffer slot allocation or device registration fails later in PipelineHandlerUVC::queueRequestDevice(), common processing cancels and completes the request. Trace the subsequent signals as well as the return value.

**If B's buffer and request state are completed first, which request completion signal is emitted to the app first?**

[UVC single-frame request and completion · Request](#d1-fig-frame) · [Signal Emission When B Finishes First](#d22-fig-developers-order)

[Product test assessment of concurrent device registrations and completion signal order](#d11-acceptance)

## Request buffers and acceptance conditions

Imagine that an app submits A and then B to the same camera and observes B's buffer complete first. A is the earlier request and B is the later request, and each has one buffer.

A Request groups per-stream buffers with capture settings, called controls, and holds result information, called metadata. The ControlList of settings must contain only controls supported by the camera. Adding an unsupported control results in undefined behavior.

Start with Camera::queueRequest. A request is rejected if the camera is not Running or is disconnected, the request belongs to another camera or is not Pending, the control list is invalid, no buffer is provided, or an inactive stream is used.

## Buffer completion and ordered request signals

Successful acceptance means Camera::queueRequest returned 0. It does not guarantee device registration or successful capture. In the figure below, submit means submission to the device, not acceptance.

PipelineHandler::completeBuffer emits bufferCompleted and then removes the buffer from the incomplete set. A callback that runs immediately on the same thread can therefore observe the buffer still in the incomplete set and the request still Pending at the time of emission.

A request does not complete automatically when its last buffer finishes. Even if PipelineHandler::completeRequest finalizes B's state first, emission of B's requestCompleted signal is deferred while the earlier request A is Pending.

Once A's state is also finalized, completeRequest emits signals for A and B from the head of the queue and retries submission of waiting requests. This is the order of signal emission and does not guarantee the order of callbacks running on different threads or messages displayed in logs.

### <a id="d22-fig-developers-order"></a>Signal Emission When B Finishes First

Assume A and B each have one buffer, are accepted in order without fences, and are submitted to the device. Even if B's buffer finishes first and completeRequest is called for B first, request completion signals are emitted for A and then B.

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

## <a id="d22-queue"></a>Head request preparation and submission queues

The accepted request pointer is passed to PipelineHandler::queueRequest on the CameraManager thread. The app must manage the lifetime of the Request and associated buffers so they remain valid until it handles the completion notification.

waitingRequests\_ tracks requests that are not yet ready or are waiting because of the device request limit. The prepared signal is connected to PipelineHandler::doQueueRequests, and A and B are prepared immediately because they have no fences.

Submission stops if an earlier request is not ready or the device request limit has been reached. Even if a later request is ready, it cannot overtake the head of the same camera's queue.

Requests are added to Camera::Private's queuedRequests\_ immediately before device submission is attempted. Even after a request's status is finalized, it remains in the list and counts toward the device request limit while it waits for an earlier Pending request's completion signal to be emitted. Requests that fail preparation or registration may also enter this list for completion handling.

### From Acceptance to Submission

> From Acceptance to Submission  
> Processing Scheduled  
> Camera::queueRequest validates the request and  
> schedules processing.  
> 1  
> Accept  
> Queue Entry  
> PipelineHandler::queueRequest queues and prepares A.  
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
> v1 · Accept · Processing Scheduled · Camera::queueRequest validates the request and schedules processing.  
> v2 v1 → v2 · Prepare · Queue Entry · PipelineHandler::queueRequest queues and prepares A. · v1\>v2  
> v3 v2 → v3 · Signal · Preparation Complete · The prepared signal wakes submission processing. · v2\>v3  
> v4 v3 → v4 · Submit · Device Submission · doQueueRequests removes A from the head and attempts device registration. · v3\>v4

## <a id="d22-uvc"></a>UVC buffer registration and error propagation

The common pipeline's default device request limit is 32, and UVC uses this value too. UVC's default buffer count of 4 is a separate resource. At startup, it prepares V4L2 buffer importing using the configured count, so the limit does not mean the actual device can register 32 requests.

PipelineHandlerUVC::queueRequestDevice finds the stream buffer, handles controls, and calls V4L2VideoDevice::queueBuffer. If there is no empty V4L2 cache slot, control handling fails, or VIDIOC_QBUF fails, the error is returned through UVC to the common pipeline.

If registration fails after the higher-level request has already been accepted, common code calls cancelRequest to cancel the remaining buffers and handle completion. This differs from a request rejected by Camera::queueRequest at the outset. If an earlier request is Pending, emission of the request completion signal waits.

UVC connects the video\_ bufferReady signal to UVCCameraData::imageBufferReady. On the normal buffer-ready path, V4L2VideoDevice::bufferAvailable dequeues the buffer and emits this signal. imageBufferReady records the buffer timestamp in SensorTimestamp and calls completeBuffer and completeRequest in order.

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
> request is Pending.  
> 2  
> The request has already been accepted and UVC is attempting to register  
> it with the device.  
> v1 · Attempt · Buffer Registration Attempt · UVC checks the buffer and controls, then attempts registration with queueBuffer.  
> v2 v1 → v2 · Success · Device Registration Succeeds · When VIDIOC_QBUF succeeds, the device holds the buffer and UVC waits for completion. · v1\>v2  
> v3 v1 → v3 · Failure · Error Propagation and Cancellation · If slot acquisition or VIDIOC_QBUF fails, the error returns to the common pipeline. It cancels the remaining buffers and completes the request. Signal emission waits if an earlier request is Pending. · v1\>v3

## Request status and frame validity

RequestComplete means request processing has finished. It does not guarantee valid image data. If any buffer is cancelled, the request becomes RequestCancelled, so check the request status and FrameMetadata status separately.

FrameMetadata::FrameSuccess indicates a valid frame. With FrameError, data may be corrupted or invalid and only sequence and timestamp are valid. With FrameCancelled, fields other than status are invalid.

FrameStartup means capture succeeded but image quality is not suitable for use. UVC's imageBufferReady copies the timestamp without branching on status, so do not treat a FrameCancelled timestamp as a valid SensorTimestamp.

On registration failure, the common cancellation path cancels remaining buffers, emits bufferCompleted directly, and then completes the request. By contrast, when VIDIOC_STREAMOFF succeeds in streamOff called by UVC's stopDevice, streamOff cancels buffers still queued to the device and emits bufferReady, delivering them to imageBufferReady. completeBuffer then records the buffer cancellation in the request.

## Signal emission logs and regression criteria

Request::sequence is a request tracking number assigned by common code immediately before device submission is attempted. The cookie is an identifier chosen by the app, and FrameMetadata::sequence is a stream frame number. Do not assume these numbers are the same.

Completion signals are emitted on the CameraManager thread. The default connection for an Object slot is synchronous on the same thread and asynchronous through the receiving object's event loop on a different thread. Check the actual connection type for direct connections and ordinary function connections as well.

When adding diagnostics, record the event type, cookie, request sequence number, thread, and observation time at both the emission and callback points. Pointers used for asynchronous delivery must remain valid until receipt, callbacks on the CameraManager thread must not block for long, and the pipeline must not access the request after completeRequest returns.

A regression test passes if A and B are controlled as assumed in the figure, B's buffer and state finish first, and requestCompleted is emitted for A and then B. If only displayed logs were compared without observing the emission point, or reverse-order completion could not be reproduced with UVC, defer confirmation on that device. For earlier context on buffers and fences, see chapters 7 and 8.

[Buffer handling](#doc-20) · [Fence ownership and reclamation](#doc-21)

<a id="doc-23"></a>

For Developers

# Cancellation order at stop and request reuse conditions

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Different code handles cancellation for requests already queued to the device and requests not yet queued. Following what completion notification, request reset, and resubmission acceptance each guarantee shows when a request can be used again.

<details open>
<summary>Terms in this document: UVC, Request, EACCES, Thread, and 1 more</summary>

- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **EACCES**: Camera::queueRequest returns -EACCES without queuing the Request when the camera is not in the Running state. It checks for disconnection first, however, and returns -ENODEV if the camera is disconnected.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.

Other terms can be found in the [Glossary](#doc-2).

</details>

**Why does the stop function first move pending requests aside, yet cancel them only after the device stop?**

[UVC single-frame request and completion · Request](#d1-fig-frame) · [Cleanup order of the common stop function](#d23-fig-developers-stop)

## Camera state transitions for stop and restart

The stop function of the Camera class returns 0 immediately if the camera is not running. If running, it changes the state to CameraStopping, waits until the pipeline stop function finishes, and then changes it to CameraConfigured.

The start function proceeds only in the configured state and changes to CameraRunning only when pipeline start succeeds. The caller must synchronize functions that affect state, such as start and stop, so that they do not overlap.

| Stage | Camera state | New request acceptance |
| --- | --- | --- |
| Pre-stop | CameraRunning | Acceptance checks proceed |
| Stop in progress | CameraStopping | Access error |
| Stop return | CameraConfigured | Access error |
| Start success | CameraRunning | Acceptance checks resume |

## <a id="d23-stop"></a>Cancellation responsibility for device and pending requests

The stop function of the PipelineHandler class swaps waitingRequests\_ with a local queue and then calls stopDevice. Requests handed to the device must be completed by stopDevice, and common code clears requests in the local queue by calling cancel and doQueueRequest in turn.

Pending requests also receive a sequence number in doQueueRequest and briefly enter queuedRequests\_. Because they are marked as cancelled, they move to completeRequest without a queueRequestDevice call.

### <a id="d23-fig-developers-stop"></a>Cleanup order of the common stop function

This prevents completion handling from queuing pending requests to the device again, and finishes the requests queued to the device earlier first. This order holds on the condition that stopDevice completes all requests on the device side.

> Cleanup order of the common stop function  
> Queue separation  
> Pending requests are moved to a local queue so that  
> completion handling cannot submit them again.  
> 1  
> Entry  
> stopDevice call  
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
> Function order on the condition that stopDevice completes all requests  
> handed to the device before returning.  
> v1 · Entry · Queue separation · Pending requests are moved to a local queue so that completion handling cannot submit them again.  
> v2 v1 → v2 · Device · stopDevice call · The device-specific implementation first completes the requests handed to the device. · v1\>v2  
> v3 v2 → v3 · Waiting · Sequential cancellation of remaining requests · cancel and doQueueRequest are called in local queue order. · v2\>v3  
> v4 v3 → v4 · Exit · Empty queue check · Both request queues are checked to be empty, and the request sequence number returns to 0. · v3\>v4

## Timing of completion notification and deferred callbacks

The completeRequest function removes a request from queuedRequests\_ and notifies only when the head request has finished. If a callback invoked directly in the same execution flow during stop resets the request and calls queueRequest, it receives -EACCES because the camera is not in the running state.

If the receiver object of a Signal belongs to another thread, the slot can run later. A work queue created by the application can also delay follow-up work, so do not read the return of stop as a guarantee that all application callback work has finished.

In UVC, stopDevice calls streamOff, and on success, cancelled buffers go through imageBufferReady to request completion. If streamOff fails, these cancellation notifications do not occur, yet releaseBuffers is called without checking the return value, and remaining requests can trip the empty queue check.

## Two reuse modes and remaining fences

Calling the reuse function after request completion returns the request status to RequestPending and clears controls and metadata. Move result values out first and set the needed settings again, and do not expect this function to reject a request still in progress.

Specifying ReuseBuffers reattaches the existing buffers, while the default mode clears the attachments and requires addBuffer again. Neither mode reclaims buffer fences, but the check that immediately rejects a remaining fence exists only in addBuffer.

cancel during stop can leave the fence on the buffer even though it removes the watcher and timer. For each buffer to be reused, call releaseFence and manage the lifetime of the returned fence. This call only transfers ownership of the fence, so before submitting, confirm that earlier use of the buffer has ended, for example through the signal of the reclaimed fence. If the next capture also needs a new fence, use the default mode instead of ReuseBuffers and register the buffer and fence together with addBuffer.

### Fence branches on the ReuseBuffers path

> Fence branches on the ReuseBuffers path  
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

The queueRequest function of the Camera class checks the state, the camera of the request, RequestPending status, controls, buffers, and streams. If these checks reject the request, handle the return value instead of waiting for a completion notification for that call.

A 0 return means that the pipeline call was handed over asynchronously. If queueRequestDevice fails later, cancelRequest proceeds with cancellation and completeRequest, and the notification is held back if earlier requests have not finished.

The message arrival order when queueRequest and stop are called concurrently from different threads is not determined from the code checked here alone. The application must coordinate resubmission and stop, and must not drop reclaim responsibility by guessing the internal delivery order of the library.

### Two observation paths for resubmission failure

> Two observation paths for resubmission failure  
> Acceptance checks  
> queueRequest checks the state and request contents.  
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
> v1 · Call · Acceptance checks · queueRequest checks the state and request contents.  
> v2 v1 → v2 · At once · Call error return · If a check fails, a negative value is returned and the completion notification path is not entered. · v1\>v2  
> v3 v1 → v3 · Accepted · Device queuing cancellation · If device queuing fails after a 0 return, it leads to request completion with cancelled status. · v1\>v3

## Regression checks for stop path changes

When changing the stop function, check notification order and emptying of both queues with both device requests and pending requests outstanding. Immediate resubmission from the completion callback, late resubmission, and both reuse modes with a remaining fence also need separate test cases.

UVC stop failure is not covered by success path testing, so keep it as an error injection case. Also check state and buffer release after start failure, but do not assume that a successful restart means automatic reset or resubmission of previous requests.

[Queue check order and index return](#d20-dev-queue-index) · [Fence retrieval and request reuse](#d21-dev-release-reuse) · [UVC buffer registration and error propagation](#d22-uvc) · [Judging missed reclaim right after stop](#d12-stop)

<a id="doc-24"></a>

For Developers

# Tracing Request checks after a failed reconfiguration

Review copy

English translation · human review pending. Review states below refer to the Korean source.

If device apply fails, the Stream of A may remain in activeStreams\_ of the Camera. The possibility of passing internal checks and the object lifetime guaranteed by the API require separate judgments.

<details open>
<summary>Terms in this document: Request, Stream, API, pipeline handler, and 19 more</summary>

- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **EACCES**: Camera::queueRequest returns -EACCES without queuing the Request when the camera is not in the Running state. It checks for disconnection first, however, and returns -ENODEV if the camera is disconnected.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **LOG**: A macro that records a message at a given severity, where Fatal severity aborts the process regardless of whether NDEBUG is defined, unlike a debug assertion.
- **ASSERT**: A debug assertion macro that logs a Fatal message and aborts the process when its condition is false, but does not evaluate the condition in builds that define NDEBUG.
- **NDEBUG**: A build macro that, when defined, disables ASSERT debug checks but does not disable the Fatal abort behavior of LOG.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **QBUF**: A V4L2 operation that queues a Buffer, which the compatibility layer attaches to a Request and either submits immediately or holds until streaming starts.
- **S_FMT**: A V4L2 operation that sets the video format, which the compatibility layer checks and then applies through the Camera configure() function.
- **STREAMON**: A V4L2 operation that starts video streaming, for which the compatibility layer starts the Camera and then submits pending Requests.
- **EBUSY**: In this Android open path, EBUSY is the lower-layer error for a camera that is not in the Available state or for a failed PipelineHandler acquisition.
- **EXDEV**: EXDEV is an error code indicating here that a Request was submitted to a Camera other than the one that created it.
- **EEXIST**: The error code used when an operation is rejected because of an item that already exists.
- **ENOMEM**: An error code indicating that the required memory or Buffer could not be obtained.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.

Other terms can be found in the [Glossary](#doc-2).

</details>

**If a Request of A is submitted after configuration B fails, which check stops it and how far can it pass?**

[Configuration and Request Lifetimes · Camera](#d1-fig-objects) · [Check points met by a Request of A](#d24-fig-developers-validity)

## Conditions behind submitting as is

Assume that configure() for B fails in the pipeline handler after stop() on the Camera has finished. The pipeline handler is responsible for configuration and capture for each device type, and a Camera that succeeded with A remains in the Configured state after this failure.

The Configured state only means that the state check of a start() call can be passed, not that start succeeds or that the A device settings are preserved. The submission analysis below is an assumption for reading the code decisions, not a procedure for reusing old objects on a real device.

## <a id="d24-validity"></a>Order of preceding checks in queueRequest

queueRequest() does not check activeStreams\_ first. An error returned by an earlier check therefore cannot show whether the Stream of A remains.

Even when all preceding checks pass and 0 is returned, this means that the request was handed to the handler thread. If device submission fails afterward, the Request may be cancelled.

### <a id="d24-fig-developers-validity"></a>Check points met by a Request of A

If submitted without start() after A is stopped, a connected Camera returns -EACCES at the state check. Even assuming that start() succeeded, submitting a completed or cancelled Request without reuse() results in -EINVAL at the Pending check. If reuse() and Buffer setup are done and every other condition is met, the Request may be accepted with a return value of 0 because the Stream of A remains in activeStreams\_ after the handler failure. This acceptance does not guarantee that the objects of A are valid or safe.

> Check points met by a Request of A  
> Connection and running check  
> A disconnected Camera returns -ENODEV, and a Camera  
> that is not running returns -EACCES.  
> 1  
> State  
> Creating Camera check  
> A Request created by another Camera returns -EXDEV.  
> 2  
> Owner  
> Pending and controls check  
> A status other than Pending, or a different base map  
> for controls, returns -EINVAL.  
> 3  
> Request  
> Buffer presence check  
> A Request without any Buffer returns -EINVAL.  
> 4  
> Buffer  
> Stream address lookup  
> A Stream pointer missing from activeStreams\_ returns  
> -EINVAL.  
> 5  
> Stream  
> Right after the stop, the first row rejects the Request; later rows  
> assume that start() succeeded and the previous checks passed. Passing  
> does not guarantee the safety of Buffer access.  
> v1 · State · Connection and running check · A disconnected Camera returns -ENODEV, and a Camera that is not running returns -EACCES.  
> v2 v1 → v2 · Owner · Creating Camera check · A Request created by another Camera returns -EXDEV. · v1\>v2  
> v3 v2 → v3 · Request · Pending and controls check · A status other than Pending, or a different base map for controls, returns -EINVAL. · v2\>v3  
> v4 v3 → v4 · Buffer · Buffer presence check · A Request without any Buffer returns -EINVAL. · v3\>v4  
> v5 v4 → v5 · Stream · Stream address lookup · A Stream pointer missing from activeStreams\_ returns -EINVAL. · v4\>v5

## State changes by failure point

After passing the state check, configure() clears the Stream pointers of the input configuration and revalidates it. An Adjusted revalidation result is also rejected, and because input values may have been adjusted, the failed object is not regarded as the valid configuration of A.

UVC returns -EINVAL if the returned format differs from the request after a successful setFormat(), and this function has no handling to revert to the previous format. UVC is a specification for USB video devices, and in this case the A settings held by the Camera may differ from the actual format of the device.

If the handler succeeds but does not attach a Stream, LOG(Camera, Fatal) leads to std::abort(). The list cleanup and -EINVAL return written after it in the code are not reached in this execution, and NDEBUG, which disables ASSERT, is not the same mechanism as LOG(Fatal).

| Failure point | Camera state | activeStreams\_ | Input configuration and result |
| --- | --- | --- | --- |
| Connection or state check | Existing state | No update | Return before pointer reset |
| Revalidation | Acquired or Configured | No update | Pointer reset and possible value adjustment |
| Handler error | Acquired or Configured | No update | Possible change of some values or pointers |
| Missing Stream after success | Process termination | No later observation possible | Fatal log |

### Update boundary inside configure

> Update boundary inside configure  
> State condition check  
> Only a connected Camera in the Acquired or Configured  
> state proceeds.  
> 1  
> Entry  
> Stream pointer removal  
> The Stream links of the input configuration are  
> changed to nullptr.  
> 2  
> Reset  
> Input configuration revalidation  
> Only a Valid result is passed to the handler.  
> 3  
> Validate  
> Handler configuration  
> A nonzero value is returned to the caller unchanged.  
> 4  
> Apply  
> Active list replacement  
> The list and configuration are filled with the Stream  
> objects of the successful handler, then the state  
> changes to Configured.  
> 5  
> Update  
> The success path after passing the state check; an intermediate failure  
> does not reach the later Camera state update.  
> v1 · Entry · State condition check · Only a connected Camera in the Acquired or Configured state proceeds.  
> v2 v1 → v2 · Reset · Stream pointer removal · The Stream links of the input configuration are changed to nullptr. · v1\>v2  
> v3 v2 → v3 · Validate · Input configuration revalidation · Only a Valid result is passed to the handler. · v2\>v3  
> v4 v3 → v4 · Apply · Handler configuration · A nonzero value is returned to the caller unchanged. · v3\>v4  
> v5 v4 → v5 · Update · Active list replacement · The list and configuration are filled with the Stream objects of the successful handler, then the state changes to Configured. · v4\>v5

## Object differences versus configuration differences

Even assuming that A and B use different Stream objects, a failed B handler does not newly register the B object in activeStreams\_. Cases where B succeeds and fails must be separated to read correctly why a Request of A is rejected.

If the same Stream pointer is attached again in B, the ownership check cannot distinguish the configuration change. For example, the UVC success path attaches the same stream\_ object, but this fact is no evidence that the Buffer of A fits the size and format of B.

| Assumption | Stream lookup for A | Limit of interpretation |
| --- | --- | --- |
| Successful B configuration with a different object | -EINVAL | Conditional on passing the preceding checks |
| Failed B handler with a different object | Pass possible | Previous list remaining |
| Successful B configuration with the same object | Pass possible | No size or format comparison |
| Failed B handler with the same object | Pass possible | Uncertainty of actual device settings |

## State and error conversion in the compatibility layer

configure() in V4L2Camera changes the internal config\_ to the new value before calling the Camera and does not restore the previous value on failure. If the UVC handler fails, the Stream in the internal configuration may be nullptr. If QBUF is then called while the previous Buffers are still allocated, qbuf() may read an empty Buffer list out of bounds before addBuffer() performs its checks, and the process may crash. After S_FMT fails, do not call QBUF until a new configuration succeeds and Buffers are allocated again, and check this counterexample only on a test double.

In S_FMT, V4L2CameraProxy converts every configure() error from vcam\_ to -EINVAL and finally sets errno to EINVAL. Errors from earlier acquisition or format checks follow different paths, so not every EINVAL from S_FMT is classified as the same cause.

In streamOn(), the running flag remains set even if submission of pending Request objects fails partway after a successful start(). The next STREAMON may return 0, so do not interpret this as acceptance of all pending Request objects.

| Call boundary | Result before conversion | Category delivered to the app |
| --- | --- | --- |
| configure() in S_FMT | Negative error | EINVAL |
| start() or submission in STREAMON | -EACCES | EBUSY |
| Submission in QBUF | -EACCES | EBUSY |
| Submission in STREAMON or QBUF | -EXDEV or -EINVAL | Kept as EXDEV and EINVAL respectively |
| addBuffer() in QBUF | -EEXIST or another negative error returned by addBuffer() | ENOMEM |

## Code reading to narrow down the cause

First confirm the configure() return value and failure point, then identify which check in queueRequest() fails first. When the libcamera API is called directly, the -EINVAL from addBuffer() rejecting a nullptr Stream is not a result of reaching the Stream lookup in queueRequest(). QBUF on the V4L2 compatibility path may access an empty Buffer list before reaching that rejection, so do not interpret it the same way.

When making changes, use the flow that builds Buffer and Request objects with stream() from the new configuration after a successful new configure(). For further background, continue with the explanations of revalidation in chapter 4, partial application in chapter 6, submission in chapter 9, and reuse in chapter 10.

[Validation of added configurations and configure rechecks](#d17-dev-configure-revalidation) · [Settings left after configuration failure](#d19-dev-state-after-configure-failure) · [Head request preparation and submission queues](#d22-queue) · [Resubmission failure by immediate rejection or cancellation after acceptance](#d23-resubmit-failure) · [Point at which request resumption is allowed](#d13-validity)
