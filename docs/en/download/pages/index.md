# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When an app asks for a photo, it might expect an image immediately. In practice, it must first find a camera, acquire it, and prepare a place for the image to return. libcamera handles device-specific work so the app can use cameras through a consistent interface.

## A capture interface that handles device differences

The app selects a camera, chooses how to receive images, and requests a capture. A camera sensor turns light into image data, and an image signal processor, or ISP, converts raw sensor data into a usable image.

When previewing through a USB webcam, the app selects a camera and asks for an image configuration and capture. libcamera separates out device-specific operations, so the app can use the same public interface without implementing a different configuration method for each webcam.

An app can use the public C++ interface directly or use the optional Python bindings. An existing V4L2 app can load the compatibility shared library with `LD_PRELOAD`, but the layer does not guarantee every V4L2 feature or application behavior.

### Connection Paths from Apps to Cameras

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

## Separating device-specific processing for a consistent API

Start with `CameraManager`, which manages the camera list, and inspect `CameraManager::start` and `CameraManager::cameras`. A Camera represents the selected device and is the app's entry point for configuration and capture. The common core passes work to a `PipelineHandler` that handles a particular kind of device, while support classes help with kernel communication and buffer management.

Consider receiving one image from a webcam that follows UVC, a USB video device standard. The app prepares a capture operation and a buffer, the memory that will hold the image, and submits them to Camera. Through the common core, the UVC handler receives the buffer and capture settings, processes them, and passes the buffer to `V4L2VideoDevice`, which manages the video device.

`V4L2VideoDevice` registers the prepared image memory for use by the kernel driver. The driver works with the webcam to process the capture and returns the processed buffer and result information. `V4L2VideoDevice` receives them and notifies the handler, and libcamera then notifies the app of completion. The app can use the returned image after checking its status.

libcamera does not support every camera. The new board needs a kernel driver for the device and a handler for that device included in the build. First check whether existing handler and sensor support covers the device, then extend what is missing. Inspect `CameraSensorHelper` for sensor-specific gain conversion and the tuning files for image quality adjustment.

Other platforms may need an image signal processor, or ISP, to process raw sensor data and an Image Processing Algorithm module, or IPA, to calculate image quality settings. An IPA participates in ISP control on platforms that need it, but it is not needed for every capture. An IPA module does not control a sensor with an integrated ISP.

### Public API and Device Responsibilities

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

[Checking existing support and the first frame](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html#support-scope-classification)

## Configuration duration and request processing duration

`Camera::generateConfiguration` creates a candidate configuration for image output. Validate the `StreamConfiguration` in the `CameraConfiguration`, apply it, and check the resulting stream, the configured image output.

A Request represents one capture operation. The buffer holding the image is separate from the Request. The caller owns the Request returned by `Camera::createRequest`. `Request::addBuffer` references at most one `FrameBuffer` per stream, so the buffer must remain valid until the request completes.

Buffers made by the optional `FrameBufferAllocator` become invalid when that stream is freed or the allocator is destroyed. `FrameMetadata`, the buffer completion information, remains valid only until the buffer is reused or deleted.

### Configuration and Request Lifetimes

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

## Discovery and capture start

When `CameraManager::start` enumerates devices, handlers look for devices they can manage and register cameras. A listed camera may still fail `Camera::acquire`, which obtains exclusive use, so discovery and acquisition must be checked separately.

`CameraConfiguration::validate` returns `Valid` when the candidate is valid unchanged and `Adjusted` when it becomes valid after changes. `Adjusted` can change values or remove streams, so the app must decide whether to accept the result. `Camera::configure` accepts only a configuration that returns `Valid` when validated again; `Invalid` requires another candidate.

Next check `Camera::configure`, buffer preparation, and `Camera::start`. Applying a configuration can fail even after validation succeeds, and validation for a UVC device limits it to one stream.

### From Camera Discovery to Capture Start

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

[Successful startup and an empty list](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html#normal-flow)

## UVC request submission and completion

Consider a running UVC camera with one buffer and no synchronization fence on its single image output. A zero return from `Camera::queueRequest` means the capture operation was passed on for asynchronous processing. It does not yet mean that device registration or capture succeeded. If device registration fails later, unfinished buffers and the request are cancelled and completed.

`V4L2VideoDevice` receives the processed buffer back and signals `bufferReady` to the handler. The handler signals buffer completion with `PipelineHandler::completeBuffer` and completes the request separately with `PipelineHandler::completeRequest`. Completing the last buffer does not automatically complete the request. After `bufferCompleted` and `requestCompleted`, the app must still check the Request status and `FrameBuffer` metadata for cancellation or errors.

When a buffer has a Fence, a synchronization signal that marks when it may be used, requests behind an unprepared request must also wait. After a request cancelled by preparation failure or timeout completes, recover any Fence remaining on its buffer with `FrameBuffer::releaseFence` and handle it. Recovery alone does not mean the previous use of the buffer has ended, so establish that it is safe to use before reusing it.

### UVC single-frame request and completion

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

[UVC request acceptance and submission](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html#request)

## RkISP1 statistics and sensor controls

Now consider the RkISP1 non-RAW path where the sensor signal passes through a CSI receiver and a processed image is delivered without a separate distortion correction device. If brightness or color differs from expectations, image statistics show where to trace the controls applied to later images.

`PipelineHandlerRkISP1::statBufferReady` passes the statistics buffer and sensor control history to `IPARkISP1::processStats`. That function runs the active algorithms and sends sensor controls and metadata, the information returned with the request.

DelayedControls applies controls with sensor-specific delays and frame starts in mind, but the exact frame of application cannot be assumed. Completion requires all request buffers, metadata processing, and recovery of non-RAW parameters, so inspect `PipelineHandlerRkISP1::tryCompleteRequest` when tracing a delay.

### RKISP1 Non-RAW Control Feedback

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

[The current request and the next automatic value](https://ttolsun.github.io/libcamera-sdd/en/frame-control-history-developers.html#request-value-path)

## First run and document baseline

First run cam -l to find a numbered camera with the cam test program. An empty list does not prove that the device is unsupported. Check the connection and driver, whether the handler was included and attempted, and device access permissions.

For camera 1, run cam -c 1 and look for the Using camera message to confirm acquisition and session setup. Then run cam -c 1 `--capture=1` and look for a completion line containing seq and bytesused. A start message does not prove completion, and the completion line does not prove image content or display is correct.

This AI-generated unofficial design document describes public libcamera v0.8.0 at commit 9b18b442. API and ABI compatibility between releases is not guaranteed, so verify support and behavior again with the version and device used in the actual product.

## Vendor implementation path

Distinguish the behavior provided by the product from the parts customers implement for their devices.

[Board support and implementation](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html) · [Configuration, external buffer recovery, and restart](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html) · [Android camera integration](https://ttolsun.github.io/libcamera-sdd/en/hotplug-exclusive-access-vendors.html) · [V4L2 app integration](https://ttolsun.github.io/libcamera-sdd/en/v4l2-buffer-request-pool-vendors.html) · [GStreamer output](https://ttolsun.github.io/libcamera-sdd/en/gstreamer-negotiation-developers.html)

## New developer’s one-frame path

Following one frame’s request and buffer reveals each component’s responsibility and the path by which results return.

[Discovery and handlers](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html) · [Streams and paths](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html) · [Buffer allocation and queueing](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) · [Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) · [Stop and request reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html) · [Sensor modes](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-developers.html) · [Media links and formats](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html) · [Fences and ownership](https://ttolsun.github.io/libcamera-sdd/en/fence-ownership-developers.html) · [IPA isolation and boundaries](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html) · [Exposure and control timing](https://ttolsun.github.io/libcamera-sdd/en/frame-control-history-developers.html)
