# Camera HAL SDD · Whole document

17 pages

- **Analyzed source commit**: `9b18b4427c28a51ceb895f92847adc5f60cfbdfd`
- **Source site**: [https://ttolsun.github.io/libcamera-sdd/en/](https://ttolsun.github.io/libcamera-sdd/en/)

This file combines every page of the site into one copy. Code and documents changed after it was made are not included, so check the analyzed source commit. Automated checks such as citation checks are not human review approval. Each page ends with its generation and review record.

## Contents

1. Getting started

   1. [Document guide](#doc-1)
   2. [Glossary](#doc-2)
2. For Vendors

   1. [Existing support and additions for a new board](#doc-3)
   2. [Output configuration, external buffer recovery, and capture restart](#doc-4)
   3. [Android camera opening and result delivery](#doc-5)
   4. [Existing V4L2 app integration](#doc-6)
   5. [GStreamer output and sample lifetime](#doc-7)
3. For Developers

   1. [Camera discovery and handler selection](#doc-8)
   2. [Stream candidates and path assignment](#doc-9)
   3. [Buffer allocation and device queueing](#doc-10)
   4. [Request submission and completion](#doc-11)
   5. [Stop, reconfiguration and request reuse](#doc-12)
   6. [Sensor mode selection and application](#doc-13)
   7. [Media links and format propagation](#doc-14)
   8. [Fence waiting and ownership transfer](#doc-15)
   9. [IPA selection and isolated execution boundaries](#doc-16)
   10. [Exposure calculation and sensor control timing](#doc-17)

<a id="doc-1"></a>

Getting started

# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When an app asks for a photo, it might expect an image immediately. In practice, it must first find a camera, acquire it, and prepare a place for the image to return. libcamera handles device-specific work so the app can use cameras through a consistent interface.

## <a id="d1-product-overview"></a>A capture interface that handles device differences

The app selects a camera, chooses how to receive images, and requests a capture. A camera sensor turns light into image data, and an image signal processor, or ISP, converts raw sensor data into a usable image.

When previewing through a USB webcam, the app selects a camera and asks for an image configuration and capture. libcamera separates out device-specific operations, so the app can use the same public interface without implementing a different configuration method for each webcam.

An app can use the public C++ interface directly or use the optional Python bindings. An existing V4L2 app can load the compatibility shared library with `LD_PRELOAD`, but the layer does not guarantee every V4L2 feature or application behavior.

### <a id="d1-fig-stack"></a>Connection Paths from Apps to Cameras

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

## <a id="d1-architecture"></a>Separating device-specific processing for a consistent API

Start with `CameraManager`, which manages the camera list, and inspect `CameraManager::start` and `CameraManager::cameras`. A Camera represents the selected device and is the app's entry point for configuration and capture. The common core passes work to a `PipelineHandler` that handles a particular kind of device, while support classes help with kernel communication and buffer management.

Consider receiving one image from a webcam that follows UVC, a USB video device standard. The app prepares a capture operation and a buffer, the memory that will hold the image, and submits them to Camera. Through the common core, the UVC handler receives the buffer and capture settings, processes them, and passes the buffer to `V4L2VideoDevice`, which manages the video device.

`V4L2VideoDevice` registers the prepared image memory for use by the kernel driver. The driver works with the webcam to process the capture and returns the processed buffer and result information. `V4L2VideoDevice` receives them and notifies the handler, and libcamera then notifies the app of completion. The app can use the returned image after checking its status.

libcamera does not support every camera. The new board needs a kernel driver for the device and a handler for that device included in the build. First check whether existing handler and sensor support covers the device, then extend what is missing. Inspect `CameraSensorHelper` for sensor-specific gain conversion and the tuning files for image quality adjustment.

Other platforms may need an image signal processor, or ISP, to process raw sensor data and an Image Processing Algorithm module, or IPA, to calculate image quality settings. An IPA participates in ISP control on platforms that need it, but it is not needed for every capture. An IPA module does not control a sensor with an integrated ISP.

### <a id="d1-fig-architecture"></a>Public API and Device Responsibilities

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
> The arrows show responsibilities and conditional connections, not  
> necessarily direct calls.  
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

[Checking existing support and the first frame](#d3-support-scope-classification)

## Configuration duration and request processing duration

`Camera::generateConfiguration` creates a candidate configuration for image output. Validate the `StreamConfiguration` in the `CameraConfiguration`, apply it, and check the resulting stream, the configured image output.

A Request represents one capture operation. The buffer holding the image is separate from the Request. The caller owns the Request returned by `Camera::createRequest`. `Request::addBuffer` references at most one `FrameBuffer` per stream, so the buffer must remain valid until the request completes.

Buffers made by the optional `FrameBufferAllocator` become invalid when that stream is freed or the allocator is destroyed. `FrameMetadata`, the buffer completion information, remains valid only until the buffer is reused or deleted.

### <a id="d1-fig-objects"></a>Configuration and Request Lifetimes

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
> Stream capability information may be insufficient. The diagram does not  
> show every state transition.  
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

## Discovery and capture start

When `CameraManager::start` enumerates devices, handlers look for devices they can manage and register cameras. A listed camera may still fail `Camera::acquire`, which obtains exclusive use, so discovery and acquisition must be checked separately.

`CameraConfiguration::validate` returns `Valid` when the candidate is valid unchanged and `Adjusted` when it becomes valid after changes. `Adjusted` can change values or remove streams, so the app must decide whether to accept the result. `Camera::configure` accepts only a configuration that returns `Valid` when validated again; `Invalid` requires another candidate.

Next check `Camera::configure`, buffer preparation, and `Camera::start`. Applying a configuration can fail even after validation succeeds, and validation for a UVC device limits it to one stream.

### <a id="d1-fig-discovery"></a>From Camera Discovery to Capture Start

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
> The diagram alone cannot establish the complete state after configuration  
> fails.  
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

[Successful startup and an empty list](#d8-normal-flow)

## UVC request submission and completion

Consider a running UVC camera with one buffer and no synchronization fence on its single image output. A zero return from `Camera::queueRequest` means the capture operation was passed on for asynchronous processing. It does not yet mean that device registration or capture succeeded. If device registration fails later, unfinished buffers and the request are cancelled and completed.

`V4L2VideoDevice` receives the processed buffer back and signals `bufferReady` to the handler. The handler signals buffer completion with `PipelineHandler::completeBuffer` and completes the request separately with `PipelineHandler::completeRequest`. Completing the last buffer does not automatically complete the request. After `bufferCompleted` and `requestCompleted`, the app must still check the Request status and `FrameBuffer` metadata for cancellation or errors.

When a buffer has a Fence, a synchronization signal that marks when it may be used, requests behind an unprepared request must also wait. After a request cancelled by preparation failure or timeout completes, recover any Fence remaining on its buffer with `FrameBuffer::releaseFence` and handle it. Recovery alone does not mean the previous use of the buffer has ended, so establish that it is safe to use before reusing it.

### <a id="d1-fig-frame"></a>UVC single-frame request and completion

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
> The image arrow does not imply direct DMA, and the completion arrows do  
> not imply direct function calls. DMA lets a device exchange data with  
> memory without the CPU copying each piece.  
> v1 → v2 v1 v2 · attaches a buffer · App · Request  
> v1 → v3 v3 · queues the request · Camera  
> v3 → v4 v4 · hands off asynchronously · Pipeline Handler  
> v4 → v5 v5 · queues the buffer · V4L2 driver  
> v6 → v7 v6 v7 · image ends up in buffer · Camera hardware · FrameBuffer  
> v5 → v4 · dequeue, then bufferReady  
> v4 → v3 · completes the request  
> v3 → v1 · signals completion

[UVC request acceptance and submission](#d11-request)

## RkISP1 statistics and sensor controls

Now consider the RkISP1 non-RAW path where the sensor signal passes through a CSI receiver and a processed image is delivered without a separate distortion correction device. If brightness or color differs from expectations, image statistics show where to trace the controls applied to later images.

`PipelineHandlerRkISP1::statBufferReady` passes the statistics buffer and sensor control history to `IPARkISP1::processStats`. That function runs the active algorithms and sends sensor controls and metadata, the information returned with the request.

DelayedControls applies controls with sensor-specific delays and frame starts in mind, but the exact frame of application cannot be assumed. Completion requires all request buffers, metadata processing, and recovery of non-RAW parameters, so inspect `PipelineHandlerRkISP1::tryCompleteRequest` when tracing a delay.

### <a id="d1-fig-feedback"></a>RKISP1 Non-RAW Control Feedback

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
> Queueing a non-RAW parameter buffer alone does not reveal when settings  
> reach the hardware.  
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

[The current request and the next automatic value](#d17-request-value-path)

## First run and document baseline

First run cam -l to find a numbered camera with the cam test program. An empty list does not prove that the device is unsupported. Check the connection and driver, whether the handler was included and attempted, and device access permissions.

For camera 1, run cam -c 1 and look for the Using camera message to confirm acquisition and session setup. Then run cam -c 1 `--capture=1` and look for a completion line containing seq and bytesused. A start message does not prove completion, and the completion line does not prove image content or display is correct.

This AI-generated unofficial design document describes public libcamera v0.8.0 at commit 9b18b442. API and ABI compatibility between releases is not guaranteed, so verify support and behavior again with the version and device used in the actual product.

## Vendor implementation path

Distinguish the behavior provided by the product from the parts customers implement for their devices.

[Board support and implementation](#doc-3) · [Configuration, external buffer recovery, and restart](#doc-4) · [Android camera integration](#doc-5) · [V4L2 app integration](#doc-6) · [GStreamer output](#doc-7)

## New developer’s one-frame path

Following one frame’s request and buffer reveals each component’s responsibility and the path by which results return.

[Discovery and handlers](#doc-8) · [Streams and paths](#doc-9) · [Buffer allocation and queueing](#doc-10) · [Request submission and completion](#doc-11) · [Stop and request reuse](#doc-12) · [Sensor modes](#doc-13) · [Media links and formats](#doc-14) · [Fences and ownership](#doc-15) · [IPA isolation and boundaries](#doc-16) · [Exposure and control timing](#doc-17)

<a id="doc-2"></a>

Getting started

# Glossary

Review copy

English translation · human review pending. Review states below refer to the Korean source.

**A collection of the meanings of the abbreviations and domain terms that appear in the documents.**

Click an underlined term in the body text to see its meaning right there. You can also search by term name in the document search.

<details open>
<summary>Browse by topic</summary>

<details open>
<summary>Camera architecture · 81</summary>

[Active Route](#d2-term-active-route)[AF](#d2-term-af)[AGC](#d2-term-agc)[Android Framework](#d2-term-android-프레임워크)[AWB](#d2-term-awb)[Bridge](#d2-term-bridge)[bufferCount](#d2-term-buffercount)[Camera List (Snapshot)](#d2-term-camera-list-snapshot)[CameraConfiguration](#d2-term-cameraconfiguration)[CameraManager](#d2-term-cameramanager)[Candidate Path](#d2-term-candidate-path)[Channel](#d2-term-channel)[Competing Link](#d2-term-경쟁-링크)[Control](#d2-term-control)[ControlList](#d2-term-controllist)[Crossbar](#d2-term-crossbar)[CSI](#d2-term-csi)[D-PHY](#d2-term-d-phy)[Dedicated Handler](#d2-term-전용-handler)[DeviceMatch](#d2-term-devicematch)[DQBUF](#d2-term-dqbuf)[EXTERNAL](#d2-term-external)[Facing](#d2-term-facing)[Frame](#d2-term-frame)[Frame Rate](#d2-term-frame-rate)[Generic Handler](#d2-term-범용-handler)[GlobalConfiguration](#d2-term-globalconfiguration)[Graph](#d2-term-graph)[HAL](#d2-term-hal)[Immutable Link](#d2-term-immutable-link)[Internal Pipe](#d2-term-내부-pipe)[IPA](#d2-term-ipa)[IPU3](#d2-term-ipu3)[IPU6](#d2-term-ipu6)[ISI](#d2-term-isi)[ISI Channel](#d2-term-isi-채널)[ISP](#d2-term-isp)[lc-compliance](#d2-term-lc-compliance)[libcamera](#d2-term-libcamera)[Main Path / Self Path](#d2-term-main-path-self-path)[Media Bus Code](#d2-term-media-bus-code)[Media Device](#d2-term-media-device)[Media Entity](#d2-term-media-entity)[Media Graph](#d2-term-media-graph)[Media Link](#d2-term-media-link)[MediaDevice](#d2-term-mediadevice)[Metadata](#d2-term-metadata)[MIPI](#d2-term-mipi)[Mode](#d2-term-mode)[NOT_PRESENT](#d2-term-not_present)[NXP](#d2-term-nxp)[Pad](#d2-term-pad)[params](#d2-term-params)[Params Block](#d2-term-params-block)[Pipe](#d2-term-pipe)[Pipeline](#d2-term-pipeline)[Pipeline Handler](#d2-term-pipeline-handler)[PiSP](#d2-term-pisp)[Preferred Pipeline List](#d2-term-preferred-pipeline-list)[PRESENT](#d2-term-present)[REGISTER_PIPELINE_HANDLER](#d2-term-register_pipeline_handler)[Resource Cost](#d2-term-자원-비용)[RK3399](#d2-term-rk3399)[RkISP1](#d2-term-rkisp1)[Route](#d2-term-route)[Selection API](#d2-term-selection-api)[Sink](#d2-term-sink)[Sink Pad](#d2-term-sink-pad)[SoC](#d2-term-soc)[Source Pad](#d2-term-source-pad)[stats](#d2-term-stats)[StreamConfiguration](#d2-term-streamconfiguration)[Streaming](#d2-term-streaming)[STREAMOFF](#d2-term-streamoff)[Subdev Stream](#d2-term-subdev-stream)[TryFormat](#d2-term-tryformat)[Tuning File](#d2-term-tuning-file)[USB](#d2-term-usb)[UVC](#d2-term-uvc)[V4L2 Control](#d2-term-v4l2-control)[VC4](#d2-term-vc4)

</details>

<details open>
<summary>Capture and requests · 52</summary>

[Acquisition (acquire)](#d2-term-acquisition-acquire)[Algorithm](#d2-term-algorithm)[API](#d2-term-api)[Application](#d2-term-application)[bind](#d2-term-bind)[Callback](#d2-term-callback)[CameraConfigured](#d2-term-cameraconfigured)[CameraRunning](#d2-term-camerarunning)[CameraSession](#d2-term-camerasession)[CameraStopping](#d2-term-camerastopping)[Capture](#d2-term-capture)[CPU](#d2-term-cpu)[DEBUG](#d2-term-debug)[Dependency Node](#d2-term-의존-노드)[Exit Code](#d2-term-종료-코드)[Export](#d2-term-export)[Flag](#d2-term-flag)[Formatter](#d2-term-포매터)[Frame Completion](#d2-term-frame-completion)[Framework](#d2-term-framework)[Handler](#d2-term-handler)[Hardware](#d2-term-hardware)[Hardware Revision](#d2-term-하드웨어-리비전)[ID](#d2-term-id)[Import](#d2-term-import)[Index](#d2-term-index)[Interface](#d2-term-interface)[LIBCAMERA_LOG_LEVELS](#d2-term-libcamera_log_levels)[Library](#d2-term-library)[LOG](#d2-term-log)[match](#d2-term-match)[Meson](#d2-term-meson)[Module](#d2-term-module)[Node](#d2-term-node)[Open Source](#d2-term-open-source)[Parameter](#d2-term-parameter)[Platform](#d2-term-플랫폼)[Queueing](#d2-term-queueing)[Register](#d2-term-register)[Regular Expression](#d2-term-정규식)[Release (release)](#d2-term-release-release)[Request](#d2-term-request)[RequestCancelled](#d2-term-requestcancelled)[RequestComplete](#d2-term-requestcomplete)[Requeueing](#d2-term-requeueing)[SDD](#d2-term-sdd)[Secure Execution Environment](#d2-term-보안-실행-환경)[SKIP](#d2-term-skip)[Software](#d2-term-software)[Stream](#d2-term-stream)[StreamRole](#d2-term-streamrole)[unbind](#d2-term-unbind)

</details>

<details open>
<summary>Memory and buffers · 22</summary>

[Buffer](#d2-term-버퍼)[Buffer Cache](#d2-term-buffer-cache)[Byte](#d2-term-byte)[Cache](#d2-term-cache)[Deferred Deletion](#d2-term-deferred-deletion)[DMA](#d2-term-dma)[DMA-BUF](#d2-term-dmabuf)[Fence](#d2-term-fence)[File Descriptor](#d2-term-파일-디스크립터)[FrameBuffer](#d2-term-framebuffer)[FrameBuffer::Plane](#d2-term-framebuffer-plane)[FrameBufferAllocator](#d2-term-framebufferallocator)[FrameMetadata](#d2-term-framemetadata)[FrameMetadata::Plane](#d2-term-framemetadata-plane)[Mapping](#d2-term-mapping)[Memory](#d2-term-memory)[MMAP](#d2-term-mmap)[Offset](#d2-term-offset)[Plane](#d2-term-plane)[ReuseBuffers](#d2-term-reusebuffers)[Shared Pointer](#d2-term-공유-포인터)[UniqueFD](#d2-term-uniquefd)

</details>

<details open>
<summary>Image processing · 29</summary>

[AI](#d2-term-ai)[Bayer Pattern](#d2-term-bayer-pattern)[Bit Depth](#d2-term-bit-depth)[Color Space](#d2-term-color-space)[CSC](#d2-term-csc)[Dewarper](#d2-term-dewarper)[Digital Crop](#d2-term-digital-crop)[DW100](#d2-term-dw100)[EGL](#d2-term-egl)[Field of View](#d2-term-화각)[Flip](#d2-term-flip)[Format](#d2-term-형식)[FourCC](#d2-term-fourcc)[FrameStartup](#d2-term-framestartup)[FrameSuccess](#d2-term-framesuccess)[NV12](#d2-term-nv12)[Packing](#d2-term-packing)[Pixel](#d2-term-pixel)[Pixel Format](#d2-term-pixel-format)[RAW](#d2-term-raw)[Resizer](#d2-term-resizer)[Resolution](#d2-term-resolution)[RGB](#d2-term-rgb)[ScalerCropMaximum](#d2-term-scalercropmaximum)[Stride](#d2-term-stride)[Transform](#d2-term-transform)[V4L2_COLORSPACE_DEFAULT](#d2-term-v4l2_colorspace_default)[YUV](#d2-term-yuv)[YUYV](#d2-term-yuyv)

</details>

<details open>
<summary>Sensors and exposure · 14</summary>

[Analog Crop](#d2-term-analog-crop)[Binning](#d2-term-binning)[CameraSensorHelper](#d2-term-camerasensorhelper)[DelayedControls](#d2-term-delayedcontrols)[Frame Length](#d2-term-frame-length)[HBLANK](#d2-term-hblank)[Line Length](#d2-term-line-length)[Pixel Array](#d2-term-pixel-array)[Pixel Rate](#d2-term-pixel-rate)[Sensor](#d2-term-센서)[SensorConfiguration](#d2-term-sensorconfiguration)[SensorTimestamp](#d2-term-sensortimestamp)[Skipping](#d2-term-skipping)[VBLANK](#d2-term-vblank)

</details>

<details open>
<summary>Linux media devices · 24</summary>

[ActiveFormat](#d2-term-activeformat)[Descriptor](#d2-term-descriptor)[Device Node](#d2-term-device-node)[Driver](#d2-term-driver)[Environment Variable](#d2-term-환경-변수)[eventfd](#d2-term-eventfd)[Hotplug](#d2-term-hotplug)[inode](#d2-term-inode)[Kernel](#d2-term-커널)[Linux](#d2-term-linux)[lockf](#d2-term-lockf)[MEDIA_LNK_FL_ENABLED](#d2-term-media_lnk_fl_enabled)[QBUF](#d2-term-qbuf)[Root Privileges](#d2-term-root-권한)[S_FMT](#d2-term-s_fmt)[STREAMON](#d2-term-streamon)[subdev](#d2-term-subdev)[sync_file](#d2-term-sync_file)[SystemDevices](#d2-term-systemdevices)[udev](#d2-term-udev)[V4L2](#d2-term-v4l2)[Video Node](#d2-term-video-node)[vimc](#d2-term-vimc)[XDG_CONFIG_HOME](#d2-term-xdg_config_home)

</details>

<details open>
<summary>C++ and programming · 21</summary>

[Adapter](#d2-term-adapter)[Argument](#d2-term-argument)[Class](#d2-term-class)[Constant](#d2-term-constant)[Constructor](#d2-term-constructor)[Destructor](#d2-term-destructor)[Factory](#d2-term-factory)[Factory Registration](#d2-term-factory-registration)[Function](#d2-term-function)[Inheritance](#d2-term-상속)[Instance](#d2-term-instance)[Macro](#d2-term-매크로)[null](#d2-term-null)[Object](#d2-term-object)[Pointer](#d2-term-pointer)[std::move](#d2-term-std-move)[std::unique_ptr](#d2-term-std-unique_ptr)[Struct](#d2-term-struct)[Variable](#d2-term-variable)[Virtual Function](#d2-term-virtual-function)[Weak Reference](#d2-term-weak-reference)

</details>

<details open>
<summary>Concurrency and synchronization · 11</summary>

[Deadlock](#d2-term-deadlock)[Device Lock](#d2-term-device-lock)[Event Loop](#d2-term-이벤트-루프)[Message](#d2-term-message)[Mutex](#d2-term-mutex)[Process](#d2-term-프로세스)[Queue](#d2-term-queue)[Reentrancy](#d2-term-reentrancy)[Signal](#d2-term-signal)[Slot](#d2-term-slot)[Thread](#d2-term-스레드)

</details>

<details open>
<summary>Errors and recovery · 16</summary>

[ASSERT](#d2-term-assert)[EACCES](#d2-term-eacces)[EBUSY](#d2-term-ebusy)[EEXIST](#d2-term-eexist)[EINVAL](#d2-term-einval)[ENODEV](#d2-term-enodev)[ENOENT](#d2-term-enoent)[ENOLINK](#d2-term-enolink)[ENOMEM](#d2-term-enomem)[ESHUTDOWN](#d2-term-eshutdown)[EUSERS](#d2-term-eusers)[EXDEV](#d2-term-exdev)[FrameCancelled](#d2-term-framecancelled)[FrameError](#d2-term-frameerror)[NDEBUG](#d2-term-ndebug)[Timeout](#d2-term-timeout)

</details>

</details>

Shortcuts: [A](#d2-term-abi) · [B](#d2-term-bayer-pattern) · [C](#d2-term-cache) · [D](#d2-term-d-phy) · [E](#d2-term-eacces) · [F](#d2-term-facing) · [G](#d2-term-범용-handler) · [H](#d2-term-hal) · [I](#d2-term-id) · [J](#d2-term-jea) · [K](#d2-term-커널) · [L](#d2-term-lc-compliance) · [M](#d2-term-매크로) · [N](#d2-term-ndebug) · [O](#d2-term-object) · [P](#d2-term-packing) · [Q](#d2-term-qbuf) · [R](#d2-term-raw) · [S](#d2-term-s_fmt) · [T](#d2-term-스레드) · [U](#d2-term-udev) · [V](#d2-term-v4l2) · [W](#d2-term-weak-reference) · [X](#d2-term-xdg_config_home) · [Y](#d2-term-yuv)

- <a id="d2-term-abi"></a>**ABI**: Application Binary Interface: the binary-level contract for function calls, data layout and symbol names between compiled programs and libraries.
- <a id="d2-term-acquisition-acquire"></a>**Acquisition (acquire)**: The stage in which you obtain the right to use a camera chosen from the list. A camera that is visible in the list has not thereby been acquired.
- <a id="d2-term-active-route"></a>**Active Route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- <a id="d2-term-activeformat"></a>**ActiveFormat**: This option makes a V4L2 Subdevice Format query or update target the active state. It reads or changes the active Format instead of the trial state selected by TryFormat.<br>Related · [TryFormat](#d2-term-tryformat) · [Format](#d2-term-형식)<br>Code · `V4L2Subdevice::setFormat`<br>[Format propagation and color space checks →](#d14-dev-format-propagation-and-color-space)
- <a id="d2-term-adapter"></a>**Adapter**: A component that connects different interfaces or components so they can work together.
- <a id="d2-term-af"></a>**AF**: AF, short for Auto Focus, is the function that automatically adjusts focus so that the subject appears sharp.
- <a id="d2-term-agc"></a>**AGC**: An automatic exposure algorithm that sets exposure time and sensor gain to match the scene brightness. Exposure time is the time spent receiving light, and gain is a multiplier applied to the signal.
- <a id="d2-term-ai"></a>**AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- <a id="d2-term-algorithm"></a>**Algorithm**: A procedure for solving a problem or calculating a result. A libcamera image algorithm may calculate image quality settings suited to capture conditions.
- <a id="d2-term-analog-crop"></a>**Analog Crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- <a id="d2-term-android-프레임워크"></a>**Android Framework**: The system code that sits between apps and the HAL on Android. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- <a id="d2-term-api"></a>**API**: A defined interface through which a program requests and uses the functions of other software.
- <a id="d2-term-application"></a>**Application**: A program that performs tasks for a user. A camera application can capture or process images.
- <a id="d2-term-argument"></a>**Argument**: A value passed to a function when it is called.
- <a id="d2-term-assert"></a>**ASSERT**: A debug assertion macro that logs a Fatal message and aborts the process when its condition is false, but does not evaluate the condition in builds that define NDEBUG.<br>Related · [NDEBUG](#d2-term-ndebug) · [LOG](#d2-term-log)<br>[Plane positions and memory contiguity →](#d10-dev-offset-contiguity)
- <a id="d2-term-awb"></a>**AWB**: Short for Auto White Balance, a function that automatically adjusts an image's color balance to suit the color of the lighting.
- <a id="d2-term-bayer-pattern"></a>**Bayer Pattern**: The order in which red, green, and blue pixels are arranged in a RAW sensor.
- **BGR888**: A libcamera pixel format name that represents each pixel with 8 bits each of blue, green and red. The order in the name is the reverse of the byte order in memory, so it corresponds to the RGB format in GStreamer.
- <a id="d2-term-bind"></a>**bind**: Connecting a device to a Kernel driver. The Hotplug test uses this operation instead of physically plugging the camera back in.
- <a id="d2-term-binning"></a>**Binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- <a id="d2-term-bit-depth"></a>**Bit Depth**: The number of bits used to represent one pixel value.
- <a id="d2-term-bridge"></a>**Bridge**: An intermediate device placed between the Sensor and the video receiver that carries video data from one to the other. In Raspberry Pi configurations, several of them may be chained.
- <a id="d2-term-버퍼"></a>**Buffer**: A region of memory used to hold data. In capture, it provides space for image data. Do not assume that one Buffer always contains a whole image. Check what it stores and transfers for the chosen use and image format.<br>Related · [FrameBuffer](#d2-term-framebuffer) · [Fence](#d2-term-fence)<br>Code · `FrameBufferAllocator::allocate`<br>[Memory and slots for a UVC frame →](#d10-dev-allocation)
- <a id="d2-term-buffer-cache"></a>**Buffer Cache**: A data structure that records the association between a V4L2 buffer index and a dmabuf, and whether it is in use.
- <a id="d2-term-buffercount"></a>**bufferCount**: A configuration value giving the number of buffers to use for one stream.
- <a id="d2-term-byte"></a>**Byte**: A unit used to express data size or position. In a buffer, a plane's starting position or length can be expressed in bytes.
- <a id="d2-term-cache"></a>**Cache**: A place where information is kept for convenient reuse or lookup. A Buffer Cache records the dmabuf and usage status associated with each device buffer index.
- <a id="d2-term-callback"></a>**Callback**: A function registered in advance to be called when a state change occurs.
- <a id="d2-term-camera-list-snapshot"></a>**Camera List (Snapshot)**: A copy of the list as it was at the moment \`cameras()\` was called. It is like a photograph: if devices are added or removed later, the copy you already received does not change.
- <a id="d2-term-cameraconfiguration"></a>**CameraConfiguration**: CameraConfiguration holds StreamConfiguration objects in order and validates them together. If CameraConfiguration::validate returns Adjusted, check what changed before applying the configuration.<br>Related · [StreamConfiguration](#d2-term-streamconfiguration) · [CameraConfigured](#d2-term-cameraconfigured)<br>Code · `CameraConfiguration::validate`<br>[From capture roles to a candidate →](#d9-dev-basic-parts)
- <a id="d2-term-cameraconfigured"></a>**CameraConfigured**: This internal state indicates that the Camera is configured and can be started. start proceeds from this state, and the Camera returns to it after stopping from the running state.<br>Related · [CameraRunning](#d2-term-camerarunning) · [CameraConfiguration](#d2-term-cameraconfiguration)<br>Code · `Camera::start`<br>[Cancelling device and waiting requests →](#d12-stop)
- <a id="d2-term-cameramanager"></a>**CameraManager**: CameraManager is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.<br>Related · [CameraSession](#d2-term-camerasession) · [Pipeline Handler](#d2-term-pipeline-handler)<br>Code · `CameraManager::start`<br>[Successful startup and an empty list →](#d8-normal-flow)
- <a id="d2-term-camerarunning"></a>**CameraRunning**: This internal state indicates that the Camera's Pipeline has started. The Camera enters it when the Pipeline starts successfully during start, and stop begins the stopping procedure.<br>Related · [Capture](#d2-term-capture) · [Request](#d2-term-request)<br>Code · `Camera::start`<br>[Cancelling device and waiting requests →](#d12-stop)
- <a id="d2-term-camerasensorhelper"></a>**CameraSensorHelper**: A component that converts between a sensor-specific gain code and the actual gain multiplier.
- <a id="d2-term-camerasession"></a>**CameraSession**: An object in the cam program that selects, acquires, and configures one camera. Choosing a camera from the list and obtaining the right to use it are separate steps. If an operation fails, check the error message to identify the step.<br>Related · [CameraManager](#d2-term-cameramanager) · [Request](#d2-term-request)<br>Code · `CameraSession::start`<br>[cam completion and resubmission →](#d11-app-handoff)
- <a id="d2-term-camerastopping"></a>**CameraStopping**: This internal state indicates that a running Camera is being stopped. Once the Pipeline's stop operation finishes, the state changes to CameraConfigured.<br>Related · [CameraRunning](#d2-term-camerarunning) · [CameraConfigured](#d2-term-cameraconfigured)<br>Code · `Camera::stop`<br>[Cancelling device and waiting requests →](#d12-stop)
- <a id="d2-term-candidate-path"></a>**Candidate Path**: A connection examined during path discovery. It does not mean the link is enabled or that data is flowing.
- <a id="d2-term-capture"></a>**Capture**: The act of receiving image data from a camera or similar device.
- <a id="d2-term-channel"></a>**Channel**: A path or unit used to distinguish, transmit, or process data.
- <a id="d2-term-class"></a>**Class**: A program construct that defines the data and behavior of objects.
- <a id="d2-term-color-space"></a>**Color Space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- <a id="d2-term-경쟁-링크"></a>**Competing Link**: Other links that are connected to devices on the path to be used but are not used by that path. Some devices cannot enable several links together, so these links must be disabled first.
- <a id="d2-term-constant"></a>**Constant**: A value used as fixed data that does not change.
- <a id="d2-term-constructor"></a>**Constructor**: A special function used to initialize an object when it is created.
- <a id="d2-term-control"></a>**Control**: A value used to represent or adjust camera behavior or capture settings.
- <a id="d2-term-controllist"></a>**ControlList**: This list associates Controls exposed by an object with their values. For a Request, use Controls supported by its Camera; adding unsupported entries results in undefined behavior.<br>Related · [Control](#d2-term-control) · [Request](#d2-term-request)<br>Code · `Request::controls`<br>[UVC request acceptance and submission →](#d11-request)
- <a id="d2-term-cpu"></a>**CPU**: The central processing unit that executes a computer program's instructions.
- **CROP**: CROP is the current rectangular area selected from a sensor’s full pixel array, which is queried from the driver during RAW sensor initialization.
- <a id="d2-term-crossbar"></a>**Crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- <a id="d2-term-csc"></a>**CSC**: Color space conversion. Here it relates to the flag that requests a color space setting on a source pad.
- <a id="d2-term-csi"></a>**CSI**: CSI is a camera serial interface that carries video signals from a camera sensor to a receiver.
- <a id="d2-term-d-phy"></a>**D-PHY**: A physical layer standard for exchanging video signals between a camera and a chip. It is one of several physical layers defined by MIPI.
- <a id="d2-term-deadlock"></a>**Deadlock**: A state in which two or more execution flows each wait for the other's work to finish and cannot proceed.
- <a id="d2-term-debug"></a>**DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- <a id="d2-term-전용-handler"></a>**Dedicated Handler**: A pipeline handler made separately for a specific hardware platform. It is listed with its target platform in the support list of the official documentation.
- <a id="d2-term-deferred-deletion"></a>**Deferred Deletion**: A method that does not delete an object immediately, but requests that its owning thread delete it later.
- <a id="d2-term-delayedcontrols"></a>**DelayedControls**: This Class helps handle Sensor Controls whose effects are delayed. It considers control delays and Frame starts when managing the relationship between settings and Frames.<br>Related · [Control](#d2-term-control) · [Frame](#d2-term-frame)<br>Code · `DelayedControls`<br>[Separating device-specific processing for a consistent API →](#d1-architecture)
- <a id="d2-term-의존-노드"></a>**Dependency Node**: A device node that must be ready before a media device is used. Each component of a media device may have a corresponding node, and if any node does not exist yet, libcamera postpones adding that media device.
- <a id="d2-term-descriptor"></a>**Descriptor**: A value or structure used to describe an object or resource, or to refer to a resource.
- <a id="d2-term-destructor"></a>**Destructor**: A special function used for cleanup when an object's lifetime ends.
- <a id="d2-term-device-lock"></a>**Device Lock**: A lock taken while a camera is in use to prevent other libcamera processes from using it. It is effective among participants that follow the same scheme.
- <a id="d2-term-device-node"></a>**Device Node**: A device access point provided by the operating system so that an entity can be opened and used.
- <a id="d2-term-devicematch"></a>**DeviceMatch**: A search condition that describes the wanted media device by driver name and entity conditions.
- <a id="d2-term-dewarper"></a>**Dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- <a id="d2-term-digital-crop"></a>**Digital Crop**: Digital Crop selects a portion of image data.
- <a id="d2-term-dma"></a>**DMA**: Direct Memory Access: a way for devices to transfer data to or from memory with minimal CPU involvement. The CPU debayer measurement includes DMA synchronization.
- <a id="d2-term-dmabuf"></a>**DMA-BUF**: A dmabuf is a Linux Buffer Object that lets devices and Processes share the same Memory through a File Descriptor. Distinguish between exporting a Buffer created by a device and importing an existing dmabuf.<br>Related · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [File Descriptor](#d2-term-파일-디스크립터)<br>Code · `FrameBuffer::Plane`<br>[Plane positions and memory contiguity →](#d10-dev-offset-contiguity)
- **DNG**: Digital Negative: a TIFF-based raw image file format published by Adobe that stores raw sensor data and the metadata needed to interpret it.
- <a id="d2-term-dqbuf"></a>**DQBUF**: DQBUF is the call an app uses to get back information about a finished video buffer.
- <a id="d2-term-driver"></a>**Driver**: Software that controls a hardware device in the operating system. libcamera requests or registers buffers with drivers to exchange data with video devices.
- **dup**: dup is a call that creates a new fd referring to the same already open item.
- <a id="d2-term-dw100"></a>**DW100**: The model name of a hardware unit used to correct image shapes that a lens has bent or distorted.
- <a id="d2-term-eacces"></a>**EACCES**: Camera::queueRequest returns -EACCES without queuing the Request when the camera is not in the Running state. It checks for disconnection first, however, and returns -ENODEV if the camera is disconnected.<br>Related · [ENODEV](#d2-term-enodev) · [CameraRunning](#d2-term-camerarunning)<br>Code · `Camera::queueRequest`<br>[Immediate rejection and cancellation after acceptance →](#d12-resubmit-failure)
- **EAGAIN**: EAGAIN is an error that DQBUF can return on a nonblocking device when no frame is ready yet.
- <a id="d2-term-ebusy"></a>**EBUSY**: EBUSY is an error returned when a request cannot be handled in the current state. In the Android camera open path, it is passed up from a lower layer when the camera is not in the Available state or PipelineHandler fails to acquire the camera. In the V4L2 compatibility layer, for example, it can be returned when a file without buffer control calls QBUF, when S_FMT is called while a file with higher priority exists, or when REQBUFS with count 0 is called while mappings or streaming remain.
- <a id="d2-term-eexist"></a>**EEXIST**: An error code used to reject an operation because an item already exists.
- <a id="d2-term-egl"></a>**EGL**: An interface connecting graphics processing with the display environment. Here it relates to the GPU debayer path; actual use must be verified even when EGL is supported.
- <a id="d2-term-einval"></a>**EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **ELF**: Short for Executable and Linkable Format, the file format Linux uses for executables and shared objects. Before running an IPA module, libcamera reads the ipaModuleInfo symbol from this format to check its identification data.
- **ENCODED**: A GstVideoFormat value for compressed video whose pixel layout is not directly described. In this chapter, no video pool for copying is created for an ENCODED format, even if the strides differ.
- **ENOBUFS**: An error code meaning that there is not enough buffer space. In the request submission step of this chapter, it is returned as a negative value when a buffer cannot be obtained from a pool and the request is not submitted. Completed request processing also uses it to mean that there is no further completed request ready to process.
- <a id="d2-term-enodev"></a>**ENODEV**: In Camera::queueRequest, -ENODEV is returned when the camera is disconnected. The function checks for disconnection before checking the Running state, so first check the camera connection when you receive this error.<br>Related · [EACCES](#d2-term-eacces) · [Hotplug](#d2-term-hotplug)<br>Code · `Camera::queueRequest`<br>[Immediate rejection and cancellation after acceptance →](#d12-resubmit-failure)
- <a id="d2-term-enoent"></a>**ENOENT**: ENOENT is an error code indicating that something required could not be found or obtained. It is returned when a request has no matching buffer, when there is no buffer cache or free buffer index, and when RkISP1CameraData::loadIPA receives no IPA proxy.
- <a id="d2-term-enolink"></a>**ENOLINK**: The negative error value that \`MediaPipeline::init\` returns when it finds no path to the target device.
- <a id="d2-term-enomem"></a>**ENOMEM**: An error code indicating that the required memory or buffers could not be obtained.
- **ENOTTY**: ENOTTY is the error the compatibility layer returns for an ioctl request it does not support.
- **ENUMINPUT**: In this compatibility layer, ENUMINPUT (VIDIOC_ENUMINPUT) reports only one input, at index 0, with the camera type (V4L2_INPUT_TYPE_CAMERA) and the QUERYCAP card value as its name, and fails with EINVAL for any other index.
- <a id="d2-term-환경-변수"></a>**Environment Variable**: A setting passed to a program as a name and a value when the program is run.
- **ERROR**: The ERROR flag marks a returned buffer whose frame has an error and should not be used as a good result.
- <a id="d2-term-eshutdown"></a>**ESHUTDOWN**: An error code indicating that an operation was requested on a target that is stopping.
- <a id="d2-term-eusers"></a>**EUSERS**: EUSERS is what the Android open entry point returns in place of EBUSY, and it does not prove that another process is using the camera.
- <a id="d2-term-이벤트-루프"></a>**Event Loop**: An Event Loop repeatedly takes and processes Events and Messages arriving on a Thread. Deferred deletions assigned to that Thread are not processed automatically while its Event Loop is stopped, so check the shutdown order.<br>Related · [Thread](#d2-term-스레드) · [Deferred Deletion](#d2-term-deferred-deletion)<br>Code · `Thread::exec`<br>[Registration timing and duplicate IDs →](#d8-startup-notification-order)
- <a id="d2-term-eventfd"></a>**eventfd**: A Linux fd that produces a read event when a value is written to it. Tests use it as a stand-in for a fence.
- <a id="d2-term-exdev"></a>**EXDEV**: EXDEV is an error code indicating here that a Request was submitted to a Camera other than the one that created it.<br>Related · [Request](#d2-term-request) · [EACCES](#d2-term-eacces)<br>Code · `Camera::queueRequest`
- <a id="d2-term-종료-코드"></a>**Exit Code**: A number that a program returns when it ends. Usually, 0 means that it finished without an error.
- **EXPBUF**: EXPBUF is a call that asks for a separate fd so a video buffer can be shared with another component.
- <a id="d2-term-export"></a>**Export**: The operation that exports buffers created by the device as dmabufs so that they can be used elsewhere.
- <a id="d2-term-external"></a>**EXTERNAL**: A facing value indicating that a camera is classified as attached outside the device rather than on its front or back.
- <a id="d2-term-facing"></a>**Facing**: A value indicating whether a camera is reported as front, back, or external.
- <a id="d2-term-factory"></a>**Factory**: An object responsible for creating other objects. In libcamera, registered factories are used to create Pipeline Handlers for devices.
- <a id="d2-term-factory-registration"></a>**Factory Registration**: The state of being on the roster of handlers that can be created. Being on the roster does not mean that a device for the handler has been found.
- **fd**: An fd is a number a program uses to refer to an open file or device.
- <a id="d2-term-fence"></a>**Fence**: A Fence is an Object that wraps a File Descriptor carrying a signal that earlier work has finished. Request::addBuffer() can return -EEXIST when a Fence is already present, so check for one before registering the Buffer again.<br>Related · [ReuseBuffers](#d2-term-reusebuffers) · [FrameBuffer](#d2-term-framebuffer)<br>Code · `Request::addBuffer`<br>[Buffer registration and conditional ownership transfer →](#d15-dev-add-buffer)
- <a id="d2-term-화각"></a>**Field of View**: Field of View is the extent of the scene a camera captures at one time. The same output size can cover a different area of the scene if a different part of the Sensor is read, so do not judge the captured view by Resolution alone.<br>Related · [Digital Crop](#d2-term-digital-crop) · [Sensor](#d2-term-센서)<br>Code · `SensorConfiguration`<br>[Selecting and applying sensor configuration →](#d13-developer-sensor-mode-model)
- <a id="d2-term-파일-디스크립터"></a>**File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.<br>Related · [DMA-BUF](#d2-term-dmabuf) · [Fence](#d2-term-fence)<br>Code · `UniqueFD`<br>[Memory and slots for a UVC frame →](#d10-dev-allocation)
- <a id="d2-term-flag"></a>**Flag**: A value or indicator that represents a state or selection.
- <a id="d2-term-flip"></a>**Flip**: Flipping the image horizontally or vertically. Depending on the sensor, this can change the Bayer order.
- <a id="d2-term-형식"></a>**Format**: The size and data representation that must match when devices exchange images. The formats of two connected pads must match before images can flow between them.
- <a id="d2-term-포매터"></a>**Formatter**: A device that adjusts the format of pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- <a id="d2-term-fourcc"></a>**FourCC**: A code that identifies a pixel format with four characters.
- <a id="d2-term-frame"></a>**Frame**: A single image captured by a camera. A sequence of frames forms video.
- <a id="d2-term-frame-completion"></a>**Frame Completion**: The state in which one requested image has finished processing and has been returned to the program.
- <a id="d2-term-frame-length"></a>**Frame Length**: The total length of one frame, in lines. It is the sum of the output height and VBLANK.
- <a id="d2-term-frame-rate"></a>**Frame Rate**: The number of frames captured or delivered per second.
- <a id="d2-term-framebuffer"></a>**FrameBuffer**: An object that records the layout of storage regions for one image and the capture result information called Metadata. The storage regions are described by FrameBuffer::Plane. Check the storage layout and capture result separately because they describe different things.<br>Related · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [FrameMetadata](#d2-term-framemetadata) · [Fence](#d2-term-fence)<br>Code · `FrameBuffer::planes`<br>[Plane positions and memory contiguity →](#d10-dev-offset-contiguity)
- <a id="d2-term-framebuffer-plane"></a>**FrameBuffer::Plane**: FrameBuffer::Plane describes the storage region for one Plane of a Frame using a dmabuf File Descriptor, an Offset, and a Length. When multiple Planes share a dmabuf, their Offsets must differ and the regions defined by their Offsets and Lengths must not overlap.<br>Related · [FrameMetadata::Plane](#d2-term-framemetadata-plane) · [DMA-BUF](#d2-term-dmabuf)<br>Code · `FrameBuffer::planes`<br>[Plane positions and memory contiguity →](#d10-dev-offset-contiguity)
- <a id="d2-term-framebufferallocator"></a>**FrameBufferAllocator**: An optional allocator that creates buffers through the camera when it is difficult for the application to obtain buffers elsewhere.
- <a id="d2-term-framecancelled"></a>**FrameCancelled**: This FrameMetadata status indicates that capture stopped before the Frame completed. The image data and all Metadata fields except status are invalid.<br>Related · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)<br>Code · `FrameMetadata`<br>[Buffer completion and request notification order →](#d11-order)
- <a id="d2-term-frameerror"></a>**FrameError**: This FrameMetadata status indicates that Frame data is partly or fully corrupted, missing, or otherwise invalid. The status, sequence, and timestamp fields are valid, but other Metadata fields may be invalid.<br>Related · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)<br>Code · `FrameMetadata`<br>[Buffer completion and request notification order →](#d11-order)
- <a id="d2-term-framemetadata"></a>**FrameMetadata**: FrameMetadata holds a Buffer's completion status, sequence number, timestamp, and Bytes used per Plane. Do not judge a Frame's validity from the Request status alone; check the FrameMetadata status too.<br>Related · [FrameSuccess](#d2-term-framesuccess) · [FrameError](#d2-term-frameerror) · [FrameCancelled](#d2-term-framecancelled) · [FrameStartup](#d2-term-framestartup)<br>Code · `FrameBuffer::metadata`<br>[Buffer completion and request notification order →](#d11-order)
- <a id="d2-term-framemetadata-plane"></a>**FrameMetadata::Plane**: The bytesused field in FrameMetadata::Plane counts the Bytes occupied by a Plane's data, including Line Padding, and can vary between Frames in a compressed Format. Distinguish it from FrameBuffer::Plane, which describes the storage region, and check both whether the field is valid for the FrameMetadata status and whether the FrameBuffer has been reused or deleted.<br>Related · [FrameBuffer::Plane](#d2-term-framebuffer-plane) · [FrameMetadata](#d2-term-framemetadata)<br>Code · `FrameMetadata::planes`<br>[Completion and valid metadata →](#d10-dev-completion)
- <a id="d2-term-framestartup"></a>**FrameStartup**: This FrameMetadata status indicates that the Frame was captured while the IPA was in a cold-start or reset phase. All Metadata fields are valid, but applications are advised not to consume the Frame because of its image quality.<br>Related · [FrameMetadata](#d2-term-framemetadata) · [IPA](#d2-term-ipa)<br>Code · `FrameMetadata`<br>[Buffer completion and request notification order →](#d11-order)
- <a id="d2-term-framesuccess"></a>**FrameSuccess**: This FrameMetadata status indicates that the Frame was captured successfully and contains valid data. All FrameMetadata fields are valid in this state.<br>Related · [FrameMetadata](#d2-term-framemetadata) · [Frame](#d2-term-frame)<br>Code · `FrameMetadata`<br>[Buffer completion and request notification order →](#d11-order)
- <a id="d2-term-framework"></a>**Framework**: A foundation that provides common functionality and structure for building or running software.
- <a id="d2-term-function"></a>**Function**: A named block of code that performs a specific task.
- <a id="d2-term-범용-handler"></a>**Generic Handler**: A pipeline handler that is not for one specific platform, but handles multiple devices that can be treated in the same way, such as USB cameras.
- <a id="d2-term-globalconfiguration"></a>**GlobalConfiguration**: This component reads and manages global libcamera settings, looking for a configuration file in the user location first. It uses only the first file found without merging, and a nonempty Environment Variable for a particular setting can override the file's value.<br>Related · [Environment Variable](#d2-term-환경-변수) · [Preferred Pipeline List](#d2-term-preferred-pipeline-list)<br>Code · `GlobalConfiguration`
- **GPU**: Graphics Processing Unit: a device that processes many pieces of data in parallel, such as image data. It can perform debayering here, but a gpu setting alone does not prove it was used.
- <a id="d2-term-graph"></a>**Graph**: A structure representing elements and the connections between them.
- <a id="d2-term-hal"></a>**HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- <a id="d2-term-handler"></a>**Handler**: An object responsible for handling a particular device or task. For example, a Pipeline Handler handles device-specific camera operations.
- <a id="d2-term-hardware"></a>**Hardware**: The physical devices that make up a computer or camera.
- <a id="d2-term-하드웨어-리비전"></a>**Hardware Revision**: A value that indicates the hardware version. It is read from the media device, and the format of the value differs from driver to driver.
- <a id="d2-term-hblank"></a>**HBLANK**: The horizontal blanking added after the visible pixels in one line.
- **HOME**: An environment variable containing the user's home directory path. Here, HOME/.config is used to look for user configuration when XDG_CONFIG_HOME is undefined.
- <a id="d2-term-hotplug"></a>**Hotplug**: Connecting or disconnecting a device while the system is running.
- <a id="d2-term-id"></a>**ID**: A name or number assigned to distinguish one particular item from others.
- <a id="d2-term-immutable-link"></a>**Immutable Link**: A link whose enabled state cannot be changed from user space.<br>Related · [MEDIA_LNK_FL_ENABLED](#d2-term-media_lnk_fl_enabled)<br>[State after the second link fails →](#d14-dev-link-activation-callers)
- <a id="d2-term-import"></a>**Import**: The operation that prepares buffer management so that the device can receive and use existing dmabufs.
- <a id="d2-term-index"></a>**Index**: A number used to identify an item among others. A Buffer Cache uses device buffer indices to manage associated dmabufs and usage status.
- **INFO**: A log level for general operational information. Here, Benchmark:INFO specifies the INFO level for the Benchmark category; unlike HOME, it is not an environment variable containing a directory path.
- <a id="d2-term-상속"></a>**Inheritance**: A C++ method of creating a new class that inherits the functionality of an existing class.
- <a id="d2-term-inode"></a>**inode**: A number that identifies a file object. It is used when comparing whether different fds refer to the same object.
- <a id="d2-term-instance"></a>**Instance**: An individual occurrence of a program or object created to run or be used. Multiple libcamera instances may try to access the same device, so device access rights are checked.
- <a id="d2-term-interface"></a>**Interface**: A defined boundary through which components use functions or exchange information.
- <a id="d2-term-내부-pipe"></a>**Internal Pipe**: In RkISP1, the set of devices and links that video data passes through from the Sensor to the ISP. The pipeline handler propagates the Format set on the Sensor along this path to the ISP.
- **ioctl**: ioctl is a call a program uses to send setup or control requests to a device.
- <a id="d2-term-ipa"></a>**IPA**: A software component that uses image statistics from the camera to calculate image quality settings such as exposure and color. Image processing algorithms perform these calculations. Distinguish its role from the ISP, which turns raw image data into images through processing such as color correction and noise reduction.
- <a id="d2-term-ipu3"></a>**IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- <a id="d2-term-ipu6"></a>**IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- <a id="d2-term-isi"></a>**ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- <a id="d2-term-isi-채널"></a>**ISI Channel**: A hardware unit inside the ISI that processes video input. The ISI on i.MX8MP has two of them.
- <a id="d2-term-isp"></a>**ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- <a id="d2-term-jea"></a>**JEA**: The CrOS path that EncoderJea uses for JPEG encoding in ChromeOS builds. EncoderJea calls cros::JpegCompressor.
- **JPEG**: A compressed image format. In this chapter, it is the still-image output that post-processing encodes from a captured source into the Android destination buffer.
- <a id="d2-term-커널"></a>**Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- <a id="d2-term-lc-compliance"></a>**lc-compliance**: A libcamera command-line program that tests whether a camera behaves as libcamera expects.
- <a id="d2-term-libcamera"></a>**libcamera**: An open source software library for handling cameras with complex structures on Linux, Android, and ChromeOS. It lets a program find cameras and request capture, while the appropriate Pipeline Handler manages the image processing path for the device.
- <a id="d2-term-libcamera_log_levels"></a>**LIBCAMERA_LOG_LEVELS**: This Environment Variable sets libcamera Log levels by category. Specifying categories and levels lets you select detailed Logs for troubleshooting.<br>Related · [Environment Variable](#d2-term-환경-변수) · [DEBUG](#d2-term-debug)
- **libcamerify**: libcamerify is a script that runs an app with the V4L2 compatibility layer preloaded.
- <a id="d2-term-library"></a>**Library**: Software that provides reusable functionality to other programs.
- <a id="d2-term-line-length"></a>**Line Length**: The length of one line as processed by the sensor, in pixels. It is the sum of the output width and HBLANK.
- <a id="d2-term-linux"></a>**Linux**: An operating system kernel that manages a computer's devices and resources.
- <a id="d2-term-lockf"></a>**lockf**: A function that places or releases a lock on a file or device. libcamera uses it to prevent multiple libcamera instances from using the same media device together.
- <a id="d2-term-log"></a>**LOG**: A macro that records a message at a given severity, where Fatal severity aborts the process regardless of whether NDEBUG is defined, unlike a debug assertion.<br>Related · [ASSERT](#d2-term-assert) · [NDEBUG](#d2-term-ndebug)<br>[Streams retained after reconfiguration failure →](#d12-configure-failures)
- <a id="d2-term-매크로"></a>**Macro**: A name that expands into tokens according to its definition during preprocessing. Macros are used in C and C++ and can represent values or code fragments, or accept arguments.
- <a id="d2-term-main-path-self-path"></a>**Main Path / Self Path**: The two output paths of the rkisp1 ISP; the formats and sizes each can accept may differ.
- <a id="d2-term-mapping"></a>**Mapping**: Connecting a Buffer so that a program or an output device can use it. For example, when cam saves to a file, it maps the Buffer to a memory address of the program so that its contents can be read.
- <a id="d2-term-match"></a>**match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- <a id="d2-term-media-bus-code"></a>**Media Bus Code**: A value representing the data format exchanged between a sensor and hardware blocks.
- <a id="d2-term-media-device"></a>**Media Device**: A Linux device that exposes media components and their connections.
- <a id="d2-term-media-entity"></a>**Media Entity**: A building block of the graph of a media device.
- <a id="d2-term-media-graph"></a>**Media Graph**: A graph showing how the devices, pads and links that make up a camera are connected.
- <a id="d2-term-media-link"></a>**Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- <a id="d2-term-media_lnk_fl_enabled"></a>**MEDIA_LNK_FL_ENABLED**: This Flag indicates that a Media Link is enabled. It can be checked when configuring an image path to see whether the Link is active.<br>Related · [Media Link](#d2-term-media-link) · [Flag](#d2-term-flag)<br>Code · `MediaLink::setEnabled`<br>[State after the second link fails →](#d14-dev-link-activation-callers)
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
- <a id="d2-term-ndebug"></a>**NDEBUG**: A build macro that, when defined, disables ASSERT debug checks but does not disable the Fatal abort behavior of LOG.<br>Related · [ASSERT](#d2-term-assert) · [LOG](#d2-term-log)
- <a id="d2-term-node"></a>**Node**: An element in a graph of connections. A device node can also mean an operating system access point for a device.
- <a id="d2-term-not_present"></a>**NOT_PRESENT**: A status value that tells the framework a camera is gone.
- <a id="d2-term-null"></a>**null**: An expression indicating the absence of a value or reference.
- <a id="d2-term-nv12"></a>**NV12**: This YUV 4:2:0 Pixel Format divides luminance and interleaved Cb and Cr chroma into two logical Planes. Chroma is subsampled horizontally and vertically, and the Planes' storage arrangement in the actual Buffer must be checked separately.<br>Related · [Pixel Format](#d2-term-pixel-format) · [YUV](#d2-term-yuv)<br>Code · `StreamConfiguration`
- <a id="d2-term-nxp"></a>**NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- <a id="d2-term-object"></a>**Object**: A program component that combines data with operations on that data. For example, a video device object represents a V4L2 video device.
- <a id="d2-term-offset"></a>**Offset**: The distance from a reference position to a particular position, usually expressed in bytes for a buffer.
- **OK**: The Android result buffer status CAMERA3_BUFFER_STATUS_OK. It means the adapter recorded the buffer as successful, not that its data is guaranteed to be intact.
- <a id="d2-term-open-source"></a>**Open Source**: An approach that makes source code available for use and modification under a license.
- <a id="d2-term-packing"></a>**Packing**: The way pixel values are stored in memory. There is a method that stores bits contiguously without gaps, a method that stores them compressed, and a method that does not pack them together. Even with the same bit depth, the data layout differs if this method differs.
- <a id="d2-term-pad"></a>**Pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- <a id="d2-term-parameter"></a>**Parameter**: A value that describes an operating condition or setting.
- <a id="d2-term-params"></a>**params**: A device node that passes processing settings to the ISP of RkISP1.
- <a id="d2-term-params-block"></a>**Params Block**: A group of processing settings passed to the ISP of RkISP1, divided by function. The kinds of groups the driver supports can differ.
- <a id="d2-term-pipe"></a>**Pipe**: A channel that carries data from one place to another.
- <a id="d2-term-pipeline"></a>**Pipeline**: The flow of image data from a sensor through devices that process and deliver it. In libcamera, a Pipeline Handler manages this flow for a particular device.
- <a id="d2-term-pipeline-handler"></a>**Pipeline Handler**: An object that manages the image processing path, or Pipeline, for a device type. It finds devices, builds a camera from them, and handles device-specific operations. To investigate behavior, start with the Handler responsible for the device. For example, PipelineHandlerUVC handles UVC cameras.<br>Related · [Factory Registration](#d2-term-factory-registration) · [REGISTER_PIPELINE_HANDLER](#d2-term-register_pipeline_handler)<br>Code · `PipelineHandler::match`<br>[Successful startup and an empty list →](#d8-normal-flow)
- <a id="d2-term-pisp"></a>**PiSP**: The name of the image processing hardware used in Raspberry Pi 5. libcamera handles it with a pipeline handler separate from the one for the VC4 family.
- <a id="d2-term-pixel"></a>**Pixel**: A small unit of an image that represents color or brightness at a position.
- <a id="d2-term-pixel-array"></a>**Pixel Array**: The grid of all pixels placed on the sensor. It also includes pixels that are not used for the image.
- <a id="d2-term-pixel-format"></a>**Pixel Format**: A Pixel Format describes how an image's Pixel values are represented as data. It affects how color components are arranged in Buffer Planes, so do not assume a Memory layout from the image size alone.<br>Related · [YUYV](#d2-term-yuyv) · [NV12](#d2-term-nv12)<br>Code · `StreamConfiguration`<br>[Video node trial and sensor application →](#d13-developer-try-versus-set-format)
- <a id="d2-term-pixel-rate"></a>**Pixel Rate**: The number of pixels per second used to calculate sensor output timing.
- <a id="d2-term-plane"></a>**Plane**: A part distinguished when image data is divided for representation or storage. Depending on the image format, brightness and color components may be divided into separate logical Planes. Check the layout of the storage regions in the actual Buffer separately.
- <a id="d2-term-플랫폼"></a>**Platform**: A term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- <a id="d2-term-pointer"></a>**Pointer**: A value that points to an object in memory. A null Stream pointer, for example, points to no object.
- **PPM**: Portable Pixmap: a simple color image file format that stores RGB pixel values after a short text header.
- <a id="d2-term-preferred-pipeline-list"></a>**Preferred Pipeline List**: A setting that defines the names and order of the handlers to try. If it has a value, handlers outside the list are not tried.
- <a id="d2-term-present"></a>**PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- <a id="d2-term-프로세스"></a>**Process**: A single running program. If you run the same program twice, there are also two processes.
- <a id="d2-term-qbuf"></a>**QBUF**: A V4L2 operation that queues a Buffer, which the compatibility layer attaches to a Request and either submits immediately or holds until streaming starts.<br>Related · [V4L2](#d2-term-v4l2) · [STREAMON](#d2-term-streamon)<br>[Supported Applications and Capture Sequence →](#d6-normal-capture-flow)
- **QUERYBUF**: QUERYBUF is a call that reports a buffer's length, offset, and state.
- **QUERYCAP**: QUERYCAP is a call that reports a device's driver name and capabilities.
- **QUERYCTRL**: QUERYCTRL (VIDIOC_QUERYCTRL) is the V4L2 ioctl for querying control information, but it is not on this compatibility layer's supported list, so calling it on a camera fd opened through the layer fails with ENOTTY.
- <a id="d2-term-queue"></a>**Queue**: A collection of items waiting to be processed. For example, a buffer queued to a device can be used to process image data.
- <a id="d2-term-queueing"></a>**Queueing**: The act of placing an item in a queue for processing.
- <a id="d2-term-raw"></a>**RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- <a id="d2-term-reentrancy"></a>**Reentrancy**: Reentrancy occurs when execution enters the same Function or another Function of the same Object before an earlier operation has finished. For example, if CameraHalManager calls a Callback while holding a Mutex and the Callback calls open or getCameraInfo on the same Manager, it can deadlock while waiting for that Mutex.<br>Related · [Mutex](#d2-term-mutex) · [Deadlock](#d2-term-deadlock) · [Callback](#d2-term-callback)<br>Code · `CameraHalManager::open`<br>[Removal and locking risks →](#d5-dev-removal-branches)
- <a id="d2-term-register"></a>**Register**: A small hardware storage location that holds a device setting or status value.
- <a id="d2-term-register_pipeline_handler"></a>**REGISTER_PIPELINE_HANDLER**: This Macro registers a Pipeline Handler implementation with libcamera. Registering a new implementation adds its creation Factory to the list.<br>Related · [Pipeline Handler](#d2-term-pipeline-handler) · [Factory Registration](#d2-term-factory-registration)<br>Code · `PipelineHandler`<br>[Factory selection and device ownership →](#d8-match-loop)
- <a id="d2-term-정규식"></a>**Regular Expression**: A notation that uses symbols to describe the shape of the strings you want to find.
- <a id="d2-term-release-release"></a>**Release (release)**: The stage in which the acquired right of use is handed back.
- **REQBUFS**: REQBUFS is a call that requests video buffers, or asks to release them when the count is zero.
- <a id="d2-term-request"></a>**Request**: A unit of work submitted to a camera containing Buffers for capture and Control values for capture settings. The Buffers provide space for the resulting image data. A return value of 0 from Camera::queueRequest means submission succeeded, not that capture has finished. Check the completed Request and the status of each Frame separately.<br>Related · [Stream](#d2-term-stream) · [FrameBuffer](#d2-term-framebuffer) · [RequestComplete](#d2-term-requestcomplete) · [RequestCancelled](#d2-term-requestcancelled)<br>Code · `Camera::queueRequest`<br>[UVC request acceptance and submission →](#d11-request)
- <a id="d2-term-requestcancelled"></a>**RequestCancelled**: This status indicates that a Request completed after being cancelled because capture stopped. If any associated Buffer was cancelled, the completed Request receives this status instead of RequestComplete.<br>Related · [RequestComplete](#d2-term-requestcomplete) · [FrameCancelled](#d2-term-framecancelled)<br>Code · `Request::status`<br>[Buffer completion and request notification order →](#d11-order)
- <a id="d2-term-requestcomplete"></a>**RequestComplete**: This status indicates that Request processing completed without a cancelled Buffer. It does not guarantee valid image data, so the status of each Frame must be checked.<br>Related · [FrameMetadata](#d2-term-framemetadata) · [FrameError](#d2-term-frameerror)<br>Code · `Request::status`<br>[Buffer completion and request notification order →](#d11-order)
- <a id="d2-term-requeueing"></a>**Requeueing**: The act of placing a processed item back in a queue for reuse.
- <a id="d2-term-resizer"></a>**Resizer**: A device on an output path of RkISP1 that crops or resizes the video sent by the ISP. It sits in front of the video node that receives the video. Some chips, such as i.MX8MP, do not support cropping here.
- <a id="d2-term-resolution"></a>**Resolution**: The width and height of an image expressed in pixels.
- <a id="d2-term-자원-비용"></a>**Resource Cost**: An estimate, from 0 to 100, of how much of the shared hardware is taken up when a camera is used. A larger value means more use. The HAL reports it for each camera. If the sum for cameras that are not reported as conflicting devices is 100 or less, Android considers that they can be opened at the same time.
- <a id="d2-term-reusebuffers"></a>**ReuseBuffers**: This option retains Buffers previously added with addBuffer() when reusing a Request. Fences are not reused and may remain attached to Buffers after cancellation, so this option should not be used when Fences are used.<br>Related · [Request](#d2-term-request) · [Fence](#d2-term-fence)<br>Code · `Request::reuse`<br>[Late completion notifications and buffer reuse →](#d12-reuse-fence)
- <a id="d2-term-rgb"></a>**RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- <a id="d2-term-rk3399"></a>**RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- <a id="d2-term-rkisp1"></a>**RkISP1**: The name of the ISP found in, for example, some Rockchip chips, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- <a id="d2-term-root-권한"></a>**Root Privileges**: The highest administrator privilege on Linux, which can change every setting and device on the system.
- <a id="d2-term-route"></a>**Route**: A configuration that connects a stream on a sink pad to a stream on a source pad within a subdevice. A route configured for use is called an active route.
- <a id="d2-term-s_fmt"></a>**S_FMT**: A V4L2 operation that sets the video format, which the compatibility layer checks and then applies through the Camera configure() function.<br>Related · [V4L2](#d2-term-v4l2) · [Format](#d2-term-형식)<br>[Supported Applications and Capture Sequence →](#d6-normal-capture-flow)
- <a id="d2-term-scalercropmaximum"></a>**ScalerCropMaximum**: This Camera property describes the maximum rectangle in the Sensor's active pixel array that can be used for controls::ScalerCrop. It is valid only after successful Camera configuration and may change when a new configuration is applied.<br>Related · [Digital Crop](#d2-term-digital-crop) · [Sensor](#d2-term-센서)<br>Code · `properties::ScalerCropMaximum`
- <a id="d2-term-sdd"></a>**SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.
- <a id="d2-term-보안-실행-환경"></a>**Secure Execution Environment**: A state in which Linux restricts some features for security, such as when an executable runs with higher privileges than the user who ran it. In this state, libcamera may not read some environment variables. In environments that do not check for this state, such as Android, it reads them as usual.
- <a id="d2-term-selection-api"></a>**Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- <a id="d2-term-센서"></a>**Sensor**: A component that receives light, converts it into pixel values, and outputs image data.<br>Related · [SensorTimestamp](#d2-term-sensortimestamp) · [SensorConfiguration](#d2-term-sensorconfiguration)<br>[Output size and sensor mode →](#d13-developer-sensor-format-overview)
- <a id="d2-term-sensorconfiguration"></a>**SensorConfiguration**: A set of settings with which an application specifies the sensor's bit depth, crop, downscaling method, and output size.<br>Related · [Sensor](#d2-term-센서) · [ScalerCropMaximum](#d2-term-scalercropmaximum)<br>[Selecting and applying sensor configuration →](#d13-developer-sensor-mode-model)
- <a id="d2-term-sensortimestamp"></a>**SensorTimestamp**: This value is returned in Metadata and represents the time when the first row of the Sensor's active pixel array is exposed. It is expressed in nanoseconds since system boot, and may be invalid if copied from the timestamp of a cancelled Buffer.<br>Related · [Metadata](#d2-term-metadata) · [Sensor](#d2-term-센서)<br>Code · `Request::metadata`<br>[Completion and valid metadata →](#d10-dev-completion)
- <a id="d2-term-공유-포인터"></a>**Shared Pointer**: A Shared Pointer is a C++ tool for sharing ownership of an Object. The Object remains alive while a shared owner exists, and its deleter runs when the last owner is gone, so check for retained Shared Pointers if an Object lives longer than expected.<br>Related · [Weak Reference](#d2-term-weak-reference) · [std::unique_ptr](#d2-term-std-unique_ptr)<br>Code · `std::shared_ptr`<br>[Registration timing and duplicate IDs →](#d8-startup-notification-order)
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
- <a id="d2-term-stream"></a>**Stream**: An object representing one camera output. Preview and recording, for example, are different output uses. A Request is a separate unit of work submitted with capture settings and Buffers for outputs. Distinguish it also from a Subdev Stream, which identifies a flow through a subdev pad.<br>Related · [StreamConfiguration](#d2-term-streamconfiguration) · [Request](#d2-term-request)<br>Code · `Camera::generateConfiguration`<br>[From capture roles to a candidate →](#d9-dev-basic-parts)
- <a id="d2-term-streamconfiguration"></a>**StreamConfiguration**: This structure holds configuration parameters for one video Stream. Its Pixel Format, size, stride, frameSize, and bufferCount help identify the applied settings and required Buffer configuration.<br>Related · [Stream](#d2-term-stream) · [CameraConfiguration](#d2-term-cameraconfiguration)<br>Code · `StreamConfiguration`<br>[From capture roles to a candidate →](#d9-dev-basic-parts)
- <a id="d2-term-streaming"></a>**Streaming**: The continuous transfer of data, such as video.
- <a id="d2-term-streamoff"></a>**STREAMOFF**: STREAMOFF is a call that asks video streaming to stop.
- <a id="d2-term-streamon"></a>**STREAMON**: A V4L2 operation that starts video streaming, for which the compatibility layer starts the Camera and then submits pending Requests.<br>Related · [QBUF](#d2-term-qbuf) · [Request](#d2-term-request)<br>[Partial Failure and Two Release Paths →](#d6-release-and-errors)
- <a id="d2-term-streamrole"></a>**StreamRole**: A value stating the intended use, such as preview, recording, still image, or Raw.<br>Related · [StreamConfiguration](#d2-term-streamconfiguration)<br>[From capture roles to a candidate →](#d9-dev-basic-parts)
- <a id="d2-term-stride"></a>**Stride**: The number of bytes in memory from the start of one image line to the start of the next.
- <a id="d2-term-struct"></a>**Struct**: A data type that groups related values together.
- <a id="d2-term-subdev"></a>**subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- <a id="d2-term-subdev-stream"></a>**Subdev Stream**: A unit that distinguishes a data flow passing through one pad of a subdev. It refers to a pad number and a stream number together.
- <a id="d2-term-sync_file"></a>**sync_file**: This is how the Linux Kernel passes a fence as an fd.
- <a id="d2-term-systemdevices"></a>**SystemDevices**: This property contains the major and minor numbers of system devices used by a Camera. The V4L2 compatibility layer uses these numbers to map Device Nodes to Cameras, and multiple Cameras may report the same device.<br>Related · [Device Node](#d2-term-device-node) · [V4L2](#d2-term-v4l2)<br>Code · `CameraManager`<br>[Supported Applications and Capture Sequence →](#d6-normal-capture-flow)
- <a id="d2-term-스레드"></a>**Thread**: A flow of execution within a process that runs tasks in order. One process can have several of them.
- **TIFF**: Tag Image File Format: a file format that stores image data and its properties in a tagged structure and serves as the basis for DNG.
- <a id="d2-term-timeout"></a>**Timeout**: The situation in which a set waiting time passes and expires.
- <a id="d2-term-transform"></a>**Transform**: A transform to apply to the image orientation, such as rotation or flipping.
- <a id="d2-term-tryformat"></a>**TryFormat**: A configuration mode that tries which format a subdev accepts without changing the active state.<br>Related · [ActiveFormat](#d2-term-activeformat)<br>[Video node trial and sensor application →](#d13-developer-try-versus-set-format)
- <a id="d2-term-tuning-file"></a>**Tuning File**: A file containing values that tune image processing for a particular sensor and platform.
- <a id="d2-term-udev"></a>**udev**: A system component on Linux that detects when devices are connected or disconnected and manages the nodes used to access them. libcamera uses it to find devices and to be notified of changes.
- <a id="d2-term-unbind"></a>**unbind**: Disconnecting a device from its Kernel driver. The Hotplug test uses this operation instead of physically unplugging the camera.
- <a id="d2-term-uniquefd"></a>**UniqueFD**: An object that solely owns one fd and closes it when destroyed.
- <a id="d2-term-usb"></a>**USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **USERPTR**: USERPTR is a method that uses app-provided memory for video buffers, and this compatibility layer does not support it.
- <a id="d2-term-uvc"></a>**UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- <a id="d2-term-v4l2"></a>**V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.<br>Related · [V4L2 Control](#d2-term-v4l2-control) · [Device Node](#d2-term-device-node)<br>[A capture interface that handles device differences →](#d1-product-overview)
- <a id="d2-term-v4l2-control"></a>**V4L2 Control**: A V4L2 item for reading or changing a driver setting such as exposure or gain.
- <a id="d2-term-v4l2_colorspace_default"></a>**V4L2_COLORSPACE_DEFAULT**: This V4L2 value represents a default Color Space. When a Subdevice returns it, libcamera represents the Color Space as unspecified.<br>Related · [V4L2](#d2-term-v4l2) · [Color Space](#d2-term-color-space)<br>Code · `V4L2Subdevice::getFormat`<br>[Format propagation and color space checks →](#d14-dev-format-propagation-and-color-space)
- <a id="d2-term-variable"></a>**Variable**: A named location used to store and refer to a value in a program.
- <a id="d2-term-vblank"></a>**VBLANK**: The vertical blanking added after the visible lines in one frame.
- <a id="d2-term-vc4"></a>**VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- <a id="d2-term-video-node"></a>**Video Node**: A V4L2 device node that a program opens to exchange video data.
- <a id="d2-term-vimc"></a>**vimc**: A virtual media driver used for testing without a physical camera.
- <a id="d2-term-virtual-function"></a>**Virtual Function**: A function declared in a base class whose behavior can be overridden in a derived class.
- <a id="d2-term-weak-reference"></a>**Weak Reference**: A Weak Reference points to an Object without extending its lifetime. The Object can disappear when no strong references remain, so do not assume it is still alive merely because a Weak Reference exists.<br>Related · [Shared Pointer](#d2-term-공유-포인터)<br>Code · `std::weak_ptr`<br>[Registration timing and duplicate IDs →](#d8-startup-notification-order)
- <a id="d2-term-xdg_config_home"></a>**XDG_CONFIG_HOME**: This Environment Variable specifies the user's configuration directory. If it is present, libcamera uses its value as the user configuration location; otherwise, it derives the location from HOME.<br>Related · [Environment Variable](#d2-term-환경-변수) · [libcamera](#d2-term-libcamera)<br>Code · `GlobalConfiguration::load`
- <a id="d2-term-yuv"></a>**YUV**: A way of representing image color as one brightness component and two color difference components.
- <a id="d2-term-yuyv"></a>**YUYV**: This YUV 4:2:2 Pixel Format stores luminance and chroma together in one logical Plane, with each pair of Pixels sharing a chroma pair. Because Pixels are grouped in pairs, the final group of an odd-width image needs a padded luminance sample.<br>Related · [Pixel Format](#d2-term-pixel-format) · [YUV](#d2-term-yuv)<br>[Device differences and frame verification →](#d9-limits)

<a id="doc-3"></a>

For Vendors

# Existing support and additions for a new board

Review copy

English translation · human review pending. Review states below refer to the Korean source.

To obtain the first frame on a new board, check the existing device and sensor support and implement only what is missing. Start with camera discovery, prepare sensor information and image calculations, and then use actual images to verify the mode and control response.

[Connection Paths from Apps to Cameras](#d1-fig-stack) · [cam -l startup and list results](#d3-fig-empty-list-verdict)

## <a id="d3-support-scope-classification"></a>Checking existing support and the first frame

First check whether an existing pipeline handler, which manages device-specific camera processing, supports the board's device. The official documentation lists dedicated handlers for Intel IPU3 and Raspberry Pi 3, 4, and Zero, and generic handlers including uvcvideo for USB video class cameras and simple for devices including i.MX7. An unlisted device needs further investigation, and a listing does not guarantee operation on the target board.

If cam -l lists a numbered camera, use cam -c 1 to attempt acquisition and create a default configuration. Using camera … as cam0 indicates that both steps succeeded. Failed to get default stream configuration means acquisition succeeded but configuration creation failed, so investigate configuration before creating a new handler.

Then check for a completion line from cam -c 1 `--capture=1`. Do not count the start message or a cancelled request as completion. One completion line proves only that one uncancelled request completed, so check image content, display, and continuous capture separately.

An empty list or exit code 0 alone does not establish that the device is unsupported. Check the device and kernel driver, whether the handler was built and allowed to run, and device permissions before testing again.

### <a id="d3-fig-empty-list-verdict"></a>cam -l startup and list results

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
> v1 · CamApp (calling thread) · Call to start()  
> v1 → v2 · Startup failed  
> v1 → v3 · Startup OK, -l specified  
> v2 · CamApp (calling thread) · Startup error and failure  
> v3 · CamApp (calling thread) · Heading and list lookup  
> v3 → v4 · No entries  
> v3 → v5 · Entries present  
> v4 · CamApp (calling thread) · Empty list with no entries  
> v5 · CamApp (calling thread) · Number and name per entry

[Successful startup and an empty list](#d8-normal-flow)

## <a id="d3-vendor-registration"></a>PipelineHandler registration and implementation

Once an existing handler is confirmed unable to manage the device, derive from `PipelineHandler`, implement `match()`, and register a name with `REGISTER_PIPELINE_HANDLER`.

UVC registers PipelineHandlerUVC under the name uvcvideo. Check that the new name does not duplicate an existing registration name.

If the same device is repeatedly tried, check device claims and camera registration, and inspect the logs for registration rejected due to a duplicate camera ID.

### Factory iteration by list presence and return value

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

[Factory selection and device ownership](#d8-match-loop)

## <a id="d3-vendor-driver-requirements"></a>RAW sensor driver requirements

For RAW, the sensor data before image processing, check whether the sensor log names `CameraSensorRaw` after matched by. If initialization fails before that message appears, inspect earlier errors for the same sensor before Failed to create sensor.

`CameraSensorRaw` queries CROP_BOUNDS for the pixel array crop limits, CROP_DEFAULT for the default area, and CROP for the current area. Initialization stops if any query fails, so ask the driver supplier to support all three.

Exposure controls how long the sensor receives light, and analogue gain controls signal amplification. Horizontal and vertical blanking, pixel rate, and camera orientation are also required. Missing any of V4L2_CID_EXPOSURE, V4L2_CID_ANALOGUE_GAIN, V4L2_CID_HBLANK, V4L2_CID_VBLANK, V4L2_CID_PIXEL_RATE, or V4L2_CID_CAMERA_ORIENTATION causes an error and requires a kernel driver fix.

The check only verifies that the exposure control exists, so also ask the supplier to confirm that exposure is expressed in image lines. If flipping is needed, confirm that its controls are writable and that the driver correctly reports changes to the colour pixel arrangement. CameraSensorLegacy does not fail solely for a missing orientation control and uses defaults when crop queries fail, so do not apply the same failure criteria to it.

### RAW sensor crop query and control checks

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
> v1 · CameraSensorRaw · Query crop areas  
> v1 → v2 · Query OK  
> v1 → v3 · Query failed  
> v2 · CameraSensorRaw · Check mandatory controls  
> v3 · CameraSensorRaw · Init failed  
> v2 → v4 · All present  
> v2 → v5 · Any missing  
> v4 · CameraSensorRaw · Continue init  
> v5 · CameraSensorRaw · Return error

## CameraSensorHelper and tuning

The gain code written to a sensor is not the signal amplification multiplier, and the conversion differs by sensor. `CameraSensorHelper` converts in both directions, so check whether the model is registered in the libcamera version in use and implement the conversion if it is absent.

Tuning adjusts image quality separately from gain conversion. Prepare a tuning file for the target platform and sensor, then evaluate image quality under the lighting and modes intended for the product. Support for the same sensor on another platform does not by itself justify reusing its tuning file.

A model in the supported sensor list does not establish that the desired mode, tuning, or target board has been verified. A sensor absent from the list may still be added if the Linux kernel supports it, but the integration effort needs separate assessment.

## <a id="d3-vendor-ipa"></a>IPA implementation and installation

An IPA is a separate module that calculates values such as exposure and colour from image statistics. Use an existing module if its name and version match the handler and it meets product requirements. If only the sensor has changed, first check gain conversion in `CameraSensorHelper` and the tuning file, and implement or modify the IPA for the handler's interface if the required calculations are missing.

The shared object must export ipaModuleInfo and ipaCreate with C linkage. Register a new handler in pipeline_ipa_mojom_mapping, and connect a new IPA to supported_ipas and the ipas choices so it can be selected for the build. Configure shared_module installation and ipa_names, then call `IPAManager::createIPA` from the handler with the proxy class and minimum and maximum versions.

Check ipa.module_paths and the module name and version to confirm that the installed copy is selected. When signature verification is available and succeeds, the IPA runs in a separate thread in the same process. It is nevertheless isolated if ipa.force_isolation is `true`; it is also isolated in a separate process when the build does not support signature verification or when the signature is missing or invalid. The installation-time re-signing shown below applies to modules included in signing and built together with libcamera. Recheck the signature if the installed binary changes. Separately built modules are not signed automatically, so also prepare an executable worker and the user and network namespace environment needed for isolation.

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
> ipa_sign_module is true.  
> v1 · Install · RPATH cleanup · The binary changes during installation, which invalidates the signature made at build time.  
> v2 v1 → v2 · After · Re-sign installed module · The .sign file is generated again for the installed module. · v1\>v2  
> v3 v2 → v3 · Package · Compare outputs · If the binary was changed afterward, check that the signature still matches. · v2\>v3  
> v4 v3 → v4 · Run · Signature verification · The verification result decides the execution mode. · v3\>v4

[Signature verification and execution mode](#d16-proxy-decision)

## Sensor mode checks and failure response

Do not judge the field of view and sensor mode required by the product from configuration success alone. After success, compare the size and format code returned by the driver and the crop, which selects the sensor area to read, with the request. Verify binning, which combines neighbouring pixels, and skipping, which skips pixels, against the driver information.

If configuration fails, identify whether validation, flip, or format setting failed and inspect the actual device state before configuring again.

### Bit depth and size matching to apply format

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
> v1 · Sensor implementation · Basic validity check  
> v1 → v2 · Pass  
> v1 → v3 · Reject  
> v2 · Sensor implementation · Match bit depth and output size  
> v3 · Sensor implementation · Return -EINVAL: validity check failed  
> v2 → v4 · Match  
> v2 → v5 · Mismatch  
> v4 · Sensor implementation · Try flip and format setup  
> v5 · Sensor implementation · Return -EINVAL: no match

[Selecting and applying sensor configuration](#d13-developer-sensor-mode-model)

## Result delivery and actual device state

On normal paths, the RkISP1 IPA must return results with the requested frame number. For non-RAW frames that produce processed images, computeParams returns paramsComputed with bytesused, and processStats returns metadataReady with metadata. For RAW frames, check that processStats handles bufferId 0 without a statistics buffer and returns metadataReady.

A missing result signal can leave a request incomplete, so compare each frame's returned signals and completion during repeated capture. When a statistics buffer is cancelled, there is no IPA call or metadataReady signal, so request completion alone does not prove successful IPA processing. Signal delivery and completion also do not prove that image and statistics belong to the same frame or that metadata is accurate.

Check the ISI path separately. Read the crossbar route from the device after successful acquisition, then read media links, which connect devices, and each pad's format after configure succeeds. Common format propagation compares only code and size, so also compare any required colour space. A disabled link before configuration is not by itself evidence of a defect.

If ISI configuration fails partway through, previously applied links and formats can remain. Check actual links with media-ctl -p, compare them with `flags()`, which returns cached state, and then decide how to retry. The disableLinks approach used on the separate RkISP1 path turns off changeable links before setting them again, but affects the whole media device, so check whether another camera is using it before considering that approach.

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

[Format propagation and color space checks](#d14-dev-format-propagation-and-color-space)

## <a id="d3-vendor-control-delay"></a>Frame timing and control response

A frame is one image. In an example without separate digital cropping, calculate its duration by multiplying output width plus horizontal blanking by output height plus vertical blanking, then dividing by pixel rate. Read the current V4L2_CID_HBLANK, V4L2_CID_VBLANK, and V4L2_CID_PIXEL_RATE, calculate the duration, and compare it with measured intervals between consecutive images. For other modes, check the dimensions and conditions used in the calculation against the driver information. The `CameraSensorRaw` timing range uses minimum and maximum blanking values, not the current blanking.

Fix the lighting and other automatic controls, change exposure and gain one at a time, and use the image buffer sequence to find the frame where brightness changes. Measure the total delay from request to change separately from the number of frames between the sensor write attempt and the change, then compare the total delay with the product limit.

In the DelayedControls DEBUG log, use the frame start sequence immediately before Setting to locate the write attempt, but do not treat Setting as proof of a successful write. If the delay after writing repeatedly differs, check write success first. When the sensor specification agrees with measurement, adjust the model exposureDelay or gainDelay in CameraSensorProperties and test again.

If sensor delay information is absent or all four values are zero, the defaults are exposure 2, gain 1, VBLANK 2, and HBLANK 2, but those values are not verified. RkISP1 does not register HBLANK for delayed control, and exposure and gain metadata alone cannot identify the frame where a change took effect. Check image brightness changes again after dropped frames, restart, and mode reconfiguration.

### From request records to frame interval measurement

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

[Sequence numbers and history limits](#d17-history-read)

<a id="doc-4"></a>

For Vendors

# Output configuration, external buffer recovery, and capture restart

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Before reusing a buffer held by the display for the next preview capture, the product must establish whether the display has finished using it. The product defines its required outputs and external memory conditions, checks capture results and buffer recovery, and then decides whether to reuse the buffer or restart.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Test paths by candidate and check results](#d4-fig-vendor-raw-and-preview)

[Streams retained after reconfiguration failure](#d12-configure-failures)

## <a id="d4-vendor-basics"></a>Accepting preview and RAW outputs

If the product requires preview and RAW, the unprocessed sensor data, it needs both outputs. If `Camera::generateConfiguration()` returns `nullptr` for the combination, stop using that combination. Run the direct addition test shown in the figure only if candidates are available for every required individual role, and skip it if any candidate is unavailable.

Keep the original request and compare the number of outputs, formats and sizes before and after `CameraConfiguration` `validate()`. Stop if the result is `Invalid` or a required output is missing. If it is `Adjusted`, decide whether the changed values meet product requirements. Compare a `Valid` result with the original request as well because values may already have changed during candidate creation. Obtain camera access with `acquire()`, revalidate the accepted configuration to confirm it is `Valid`, and then check that `Camera::configure()` returns 0.

The current RkISP1 and imx8-isi configurations do not provide processed video and RAW simultaneously. If the product requires this combination, check device path support and `PipelineHandlerRkISP1::configure()` or `PipelineHandlerISI::configure()`. On the target board, test the requested and final output counts, formats and sizes, the `configure()` return value and each buffer's frame status.

### <a id="d4-fig-vendor-raw-and-preview"></a>Test paths by candidate and check results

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

[RkISP1 output path assignment](#d9-dev-rkisp1-paths)

## <a id="d4-vendor-plane-layout"></a>External buffer plane layout

Before handing a display buffer to the camera, confirm that the previous use has ended or pass a signal that indicates when it ends. Agree with the supplier on who provides and deletes buffers. Specify in the supply contract who takes external buffers back and when. Recovering a Fence is separate from returning the memory. Before returning memory to the supplier, confirm that the camera and all other users are done with the buffer and that the contractual return conditions are met. If either is unclear, defer the return.

Compare the fd, starting offset and length of each plane, a region holding part of the image memory, with the device format. If the buffer has two planes and the device requires one, the first offset must be 0, the second offset must equal the first length, and both fd values must refer to the same memory.

If the device also requires two planes, the contiguity check is skipped, but offsets are not passed when the buffer is queued to the device. Ask the supplier for the actual plane values, the device plane count and support for nonzero offsets.

### Memory positions of planes and a gap within one fd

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

[Plane positions and memory contiguity](#d10-dev-offset-contiguity)

## <a id="d4-vendor-partial-signal"></a>Recovering fences after a partial signal

Pass a Fence, a signal indicating that display use has ended, to `Request::addBuffer()` in a named variable. The buffer takes responsibility for the Fence only when the return value is 0 and the Fence is valid. If the call is rejected, the caller must reuse or close the remaining Fence. Even on success, an invalid Fence is not transferred to the buffer.

Run the following test with a configuration that permits a buffer to be registered for each of two outputs. Do not assume that the preview and RAW combination above meets that condition. If only one of the two buffers signals within 300 ms after the Request begins waiting for its Fences, the entire Request is cancelled. The 300 ms limit applies to Fence waiting, not to delivery of the completion notification.

The library closes the Fence that signalled. After Request completion, the application calls `FrameBuffer::releaseFence()` on each buffer to recover any unsignalled Fence. Do not recover it while it is being monitored, and do not treat recovery alone as proof that display use has ended. Clear the buffer list with the default `Request::reuse()` or create a new Request before registering the buffers again. If the previous use is still active, pass the recovered valid Fence with the buffer.

In the product test, signal only one Fence and leave the other unsignalled for 300 ms, then check Request cancellation and completion, recovery of the remaining Fence and registration for reuse. Before the application writes directly to the memory, also confirm that the buffer has returned and its previous use has ended.

### Differing fence states of two buffers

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

[Who takes back external buffers?](#d4-vendor-plane-layout)

[Signal arrival, expiry and cancellation](#d15-dev-signal-cancel)

## <a id="d4-outcome"></a>Capture success and concurrent capacity

A return value of 0 from `Camera::queueRequest()` means the capture Request, which contains buffers and capture controls, was accepted. If the call immediately returns a negative error, handle the return value without waiting for a completion notification for that call. If accepted, the application keeps the Request and registered buffers valid until the completion callback.

The application counts a usable image only after the `requestCompleted` notification shows both RequestComplete and FrameSuccess for the buffer being used. Device registration can fail after acceptance and cancel the Request. Do not use metadata other than the status of a `FrameCancelled` buffer, and do not treat a FrameError image as valid.

In product tests, check the number of Requests registered with the device at the same time and their valid frame results as well as the number accepted. The UVC default of four buffers and the common pipeline limit of 32 Requests are different resources and do not establish that a device accepts 32.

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

[Buffer completion and request notification order](#d11-order)

## <a id="d4-stop"></a>Restart after stopping or changing configuration

Before restarting preview, check the `stop()` return value and device error logs, then confirm completion and recover any remaining Fences from each buffer for every accepted Request. If stopping or recovery is uncertain, hold off on reusing the Requests and buffers. Also confirm that the previous display use has ended, prepare the Requests again and submit them only after `start()` returns 0. The caller must keep start and stop from overlapping.

Store the capture run identifier with work placed on the product's queue at submission time. Immediately before resubmission, discard work whose identifier differs from the current run so that delayed work from an earlier capture cannot enter the new preview. In a product test, run work from the previous capture late and confirm that it is not resubmitted.

A failed configuration change does not mean the device returned to its previous configuration. Keep capture stopped and check the logs. If applying the configuration failed, read back the affected links and formats and correct the cause if the path differs from the intended one. If the camera was disconnected, do not retry with the old Camera. Find the reconnected camera and obtain access with `acquire()`.

Choose and revalidate a recovery configuration and check its required outputs. Once `configure()` returns 0, prepare new streams, buffers and Requests, confirm that `start()` succeeds and then submit them. In product tests, check this sequence after configuration application failure and disconnection.

In the product recovery test after a failed switch, withhold Request submission if either `configure()` or `start()` fails. Check that each required output is produced and compare its actual size and pixel format with its own applied configuration. Treat recovery as unsuccessful if any required output is missing or its size or pixel format does not match, even if the Request completes.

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

[Streams retained after reconfiguration failure](#d12-configure-failures)

<a id="doc-5"></a>

For Vendors

# Android camera opening and result delivery

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You connect an external camera to take a picture, but opening it can fail even after the connection notification arrives. The adapter between Android and libcamera releases the access it briefly acquired for registration and must acquire it again when the camera is opened. After capture, the picture may still have to wait for conversion and delivery of earlier results.

[Connection Paths from Apps to Cameras](#d1-fig-stack) · [Notification timing and open outcomes](#d5-fig-vendor-present-not-open)

## External classification and connection notification

The adapter classifies a camera as new if registration has never succeeded for it in the current process. Even a camera reported as external is classified as internal when its HAL configuration location is front or back, while a missing or internal location makes it an internal candidate. Internal registration requires a valid configuration file and a matching camera entry.

When the same libcamera ID reconnects after successful registration, the adapter reuses its previous classification and Android number. If the framework has registered a callback, a function invoked for status changes, the adapter sends PRESENT immediately after successful registration. An external camera registered earlier is reported by setCallbacks if it remains in the list, but the notification can be duplicated if registration overlaps or the callback is registered again.

If no notification arrives, check registration and configuration logs. `Invalid` configuration content produces HAL configuration file is not valid and causes camera manager initialization to fail, even though module init returns 0.

### <a id="d5-fig-vendor-present-not-open"></a>Notification timing and open outcomes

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

## Access for registration and opening

`CameraDevice::initialize()` briefly acquires access to prepare camera characteristics and video output configurations, then releases it. If acquisition or initialization fails, the camera is not added to the list and no PRESENT notification is sent. For an internal camera, the configuration needs facing when the location property is absent and rotation when the rotation property is absent.

On opening, `CameraHalManager::open()` checks the callback and camera list, and `CameraDevice::open()` reacquires access and holds it until close. Opening fails if the device is removed after notification or access cannot be acquired, and the adapter neither retries automatically nor withdraws the notification.

For `-ENODEV`, check callback registration, the ID, and whether the camera was removed. Do not assign a single cause to `-EUSERS`, which can indicate an already open camera, use by another process, or failure to acquire device resources. The vendor should record the error and logs and define product behavior for retries and user guidance.

### Registration and open paths by acquire result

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

[Application acquisition and release](#d8-ownership-release-duty)

## <a id="d5-dev-removal-branches"></a>Removal and locking risks

`CameraHalManager::cameraRemoved()` returns if the camera is absent from its list and deletes an internal camera without notification regardless of whether a callback exists. In the figure, the callback-present and callback-absent branches apply only to external cameras. For an external camera it sends NOT_PRESENT before deletion, but does not check whether the callback exists, so removal before callback registration can cause invalid memory access. It also does not check whether the camera is open or capturing, leaving a risk that the framework points to a deleted `CameraDevice`.

The adapter invokes callbacks while holding mutex\_, the lock protecting its list. Reentry occurs when a callback calls the same object before the original call finishes, and a synchronous call to open or getCameraInfo there is unsafe. A deadlock can also occur if opening holds the lock while waiting for an acquisition on the manager thread and that thread is waiting for the same lock.

Temporary acquisition during registration runs directly on the manager thread, so it does not follow that deadlock sequence, but the reentry risk remains. The vendor should test removal without a callback, removal of an open device, and overlapping open and removal, then examine both callback checks and object lifetime.

### Removal by registration, class and callback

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
> v1 · CameraHalManager · Search list  
> v1 → v2 · Not registered  
> v2 · CameraHalManager · Return immediately  
> v1 → v3 · Internal  
> v3 · CameraHalManager · Delete without notification  
> v1 → v4 · Callback exists  
> v4 · CameraHalManager · NOT_PRESENT, then delete  
> v1 → v5 · No callback  
> v5 · CameraHalManager · Null dereference

## <a id="d5-jpeg-post-processing"></a>Capture completion and JPEG output

When a Request representing one capture completes successfully, the adapter reports the shutter, creates result metadata, and starts any required post-processing. Camera3RequestDescriptor records each output buffer and its status and waits until all output work is finished. PostProcessorWorker handles JPEG conversion, so picture data may still be unavailable when the shutter notification arrives.

A Direct output captures into the Android buffer, while Internal and Mapped outputs read a source and write to a destination buffer. For the latter outputs, a Fence signals when the destination can be used. The adapter waits up to 300 ms before processing and returns a remaining Fence as release_fence if the wait fails.

If the source is missing or fence waiting, destination preparation, or encoding fails, the adapter marks that buffer as erroneous and reports CAMERA3_MSG_ERROR_BUFFER. Other output buffers retain their individual statuses, but the request descriptor is also marked as erroneous and partial_result is not set to 1. On the libjpeg path, insufficient space may not be reported as an error, so the vendor should check JPEG size and actual decoding as well as buffer status. The ChromeOS JEA encoder uses a separate path and needs its own check.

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

[Buffer completion and request notification order](#d11-order)

## Result ordering and lifetime during stop

If A needs JPEG and B needs only preview, B's result waits for A's post-processing even when B finishes first. `CameraDevice::sendCaptureResults()` returns the ready result metadata and output buffers to the Android camera framework in submission order through the process_capture_result callback. B's shutter notification is sent when B's capture completes and can arrive before A's result. If the whole Request fails, the adapter reports a request error and returns all output buffers as erroneous without shutter notification or post-processing. However, the adapter does not check the return value of `Camera::queueRequest` after placing the descriptor in the queue. If the request is rejected immediately, its descriptor and later results may remain waiting.

`flush()` stops the camera but does not call `CameraStream::flush`, so its return alone does not establish that all post-processing results were delivered. `CameraDevice::stop` clears the descriptors and then releases the streams, with internal buffers also released before the worker is joined. Access by active post-processing to a freed descriptor or buffer is a risk identified by code inspection, not a defect reproduced at runtime.

The vendor should repeatedly test flush, close, and reconfiguration during post-processing, checking each request result, buffer return, and remaining fence. When changing the shutdown path, check the sequence for blocking new work, finishing active work and result handling, and then releasing descriptors and buffers.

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

[Restart after stopping or changing configuration](#d4-stop)

<a id="doc-6"></a>

For Vendors

# Existing V4L2 app integration

Review copy

English translation · human review pending. Review states below refer to the Korean source.

An application that already shows a preview may not produce the same image as soon as it is connected to another camera. A compatibility layer connects the application's device calls to libcamera, but the capture method and call sequence must fall within its supported range.

[Connection Paths from Apps to Cameras](#d1-fig-stack) · [Capture Flow on One Original fd](#d6-fig-vendors-normal-capture-flow)

## <a id="d6-normal-capture-flow"></a>Supported Applications and Capture Sequence

The compatibility layer supports single-plane VIDEO_CAPTURE, MMAP memory, and one stream. Applications requiring USERPTR, DMABUF input, multi-plane capture, or multiple streams cannot use it unchanged. With the VIDIOC\_ prefix omitted, the supported ioctls are QUERYCAP, ENUMINPUT, G_INPUT, S_INPUT, G_PRIORITY, S_PRIORITY, ENUM_FMT, ENUM_FRAMESIZES, G_FMT, TRY_FMT, `S_FMT`, `REQBUFS`, QUERYBUF, PREPARE_BUF, `QBUF`, `DQBUF`, EXPBUF, `STREAMON`, `STREAMOFF`, G_PARM, and S_PARM. Ioctls outside this list, including QUERYCTRL, G_CTRL, and S_CTRL, fail with ENOTTY.

The meson v4l2 option defaults to auto and can be explicitly enabled with -Dv4l2=enabled. After installation, place the application command after libcamerify -d to enable logging. Inspect `V4L2CompatManager::openat` for the compatibility layer's device connection. If the opened node's device number does not match the SystemDevices list associated with a camera, the real device is opened unchanged and the log reports No camera found for followed by the path.

After checking that the QUERYCAP driver is libcamera, use one original file descriptor to configure the format and prepare buffers. `S_FMT` may adjust the requested format and size, so check what it returns. After QUERYBUF and mmap, queue buffers with `QBUF` from index 0 and then call `STREAMON`.

A successful open and the QUERYCAP result do not establish that the camera was acquired. If the log reports Failed to acquire camera, stop configuring the device, exit the process, and start it again.

### <a id="d6-fig-vendors-normal-capture-flow"></a>Capture Flow on One Original fd

> Capture Flow on One Original fd  
> Device and format setup  
> Call open, QUERYCAP, format and size enumeration,  
> and S_FMT in that order.  
> 1  
> Prepare  
> MMAP buffer setup  
> After REQBUFS, call QUERYBUF and mmap for each  
> buffer, specifying PROT_READ and MAP_SHARED.  
> 2  
> Buffers  
> Buffer queuing and start  
> QBUF from index 0, then call STREAMON.  
> 3  
> Start  
> Frame reception and return  
> Repeat poll, DQBUF, frame processing, and QBUF of  
> the same index.  
> 4  
> Loop  
> Stop and resource release  
> Call STREAMOFF, every munmap, REQBUFS with count  
> 0, and close in that order.  
> 5  
> Teardown  
> This shows the case where every call succeeds, and the return value of  
> each step must be checked separately.  
> v1 · Prepare · Device and format setup · Call open, QUERYCAP, format and size enumeration, and S_FMT in that order.  
> v2 v1 → v2 · Buffers · MMAP buffer setup · After REQBUFS, call QUERYBUF and mmap for each buffer, specifying PROT_READ and MAP_SHARED. · v1\>v2  
> v3 v2 → v3 · Start · Buffer queuing and start · QBUF from index 0, then call STREAMON. · v2\>v3  
> v4 v3 → v4 · Loop · Frame reception and return · Repeat poll, DQBUF, frame processing, and QBUF of the same index. · v3\>v4  
> v5 v4 → v5 · Teardown · Stop and resource release · Call STREAMOFF, every munmap, REQBUFS with count 0, and close in that order. · v4\>v5

## Per-File Control and the Shared Pool

A file descriptor is a number referring to an open file object. If a process opens A, duplicates it with dup, and separately opens the same camera as B, it has three descriptors and two file objects sharing one pool of buffers and Requests, each Request representing one capture.

V4L2CameraProxy manages buffer control by file object, so a duplicate of A shares A's control when A is the owner. `QBUF` on B can return `EBUSY` even after passing the index check, and another file with higher priority can cause the owner to receive `EBUSY` on calls such as `S_FMT` or `STREAMON`.

`S_FMT` acquires control before validating the format, so control can remain held even if configuration fails. Completion notification uses the original descriptor stored in the file object, so avoid closing it while retaining only a duplicate. Duplication through dup2 or fcntl is not intercepted and should also be avoided.

### Changes in File Objects and Reference Count

> Changes in File Objects and Reference Count  
> First file object creation  
> The refcount\_ of Proxy becomes 1, and at this point  
> the open of V4L2Camera acquires the camera.  
> 1  
> Open A  
> Sharing of the same object  
> The duplicate fd points to the file object of A, and  
> refcount\_ remains 1.  
> 2  
> Dup A  
> Separate object creation  
> B has a new file object and eventfd, and the refcount\_  
> of the same Proxy becomes 2.  
> 3  
> Open B  
> This is the case where camera acquisition succeeds, and A and B are  
> names used to aid understanding.  
> v1 · Open A · First file object creation · The refcount\_ of Proxy becomes 1, and at this point the open of V4L2Camera acquires the camera.  
> v2 v1 → v2 · Dup A · Sharing of the same object · The duplicate fd points to the file object of A, and refcount\_ remains 1. · v1\>v2  
> v3 v2 → v3 · Open B · Separate object creation · B has a new file object and eventfd, and the refcount\_ of the same Proxy becomes 2. · v2\>v3

[Memory and slots for a UVC frame](#d10-dev-allocation)

## Returned Buffer Count and Result Handoff

Even if `REQBUFS` requests four buffers, size the application's arrays and loops using the returned count. Perform QUERYBUF and mmap for that count, and requeue or release a buffer only after any downstream consumer has finished using it. `V4L2CameraProxy::vidioc_reqbufs` is the entry point for buffer setup.

For `QBUF` before streaming starts, `V4L2Camera::qbuf` attaches a buffer to the Request for its index and places it in the pending list. During streaming, it submits the Request immediately. On completion, `V4L2Camera::requestComplete` records the result and notifies the application, but `DQBUF` returns indices in sequence rather than selecting the actual completed index.

Requeue the same indices in the order received and test that each returned index matches its image. If `DQBUF` returns `EAGAIN` on a nonblocking file, wait again with poll. Do not use an image marked with the ERROR flag as a valid result.

### Path of a Request Result to the Application

> Path of a Request Result to the Application  
> Holding in the pending list  
> QBUF attaches the Buffer to the Request for the  
> index and puts it in pendingRequests\_.  
> 1  
> Queue  
> Submission to Camera  
> streamOn starts the Camera and then calls  
> queueRequest.  
> 2  
> Start  
> Result storage and notification  
> requestComplete stores the result, writes to the  
> eventfd, calls reuse, and wakes waiters in turn.  
> 3  
> Done  
> Return of the cycling index  
> DQBUF applies the result to the state array and  
> returns the entry at currentBuf\_.  
> 4  
> Reclaim  
> This is the flow of one Buffer queued before STREAMON and completed  
> normally.  
> v1 · Queue · Holding in the pending list · QBUF attaches the Buffer to the Request for the index and puts it in pendingRequests\_.  
> v2 v1 → v2 · Start · Submission to Camera · streamOn starts the Camera and then calls queueRequest. · v1\>v2  
> v3 v2 → v3 · Done · Result storage and notification · requestComplete stores the result, writes to the eventfd, calls reuse, and wakes waiters in turn. · v2\>v3  
> v4 v3 → v4 · Reclaim · Return of the cycling index · DQBUF applies the result to the state array and returns the entry at currentBuf\_. · v3\>v4

## <a id="d6-release-and-errors"></a>Partial Failure and Two Release Paths

If the second Request submission fails during `STREAMON`, the camera can remain running and the first Request can remain in the pending list. A later `STREAMON` returning 0 does not mean the remaining requests were recovered, so check the results of `STREAMOFF` and the release calls.

For reconfiguration, call `STREAMOFF`, munmap every mapping, and issue `REQBUFS` with count 0 before `S_FMT` and preparation of new buffers. `REQBUFS` with count 0 returns `EBUSY` while mappings or streaming remain, and `STREAMOFF` alone does not clear the pending list if buffers were queued before `STREAMON`.

Close does not replace that release sequence. A duplicate or mapping can keep the file object alive, and closing the last file while streaming does not guarantee a stop, so clean up explicitly first.

If a buffer-allocation `REQBUFS` fails, stop buffer ioctls and MMAP on every descriptor for that camera and restart the process. Old completion records can survive a stop and reallocation, and a smaller new count creates a risk of accessing beyond the internal array. In a restart test, keep the buffer count unchanged and use different visual markers before and after the stop. In a test build of the compatibility layer, record the run identifier when each Request is submitted, attach it to the completion record in requestComplete, and trace the index updated by updateBuffers. The test passes only if the record for the index returned by the first `DQBUF` belongs to the current run and the image shows the new marker. An old record or old marker is a failure; if the record's origin cannot be established, leave the result undetermined.

### Residual State After a Second Submission Failure

> Residual State After a Second Submission Failure  
> Successful Camera start  
> isRunning\_ becomes true.  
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
> STREAMON returns 0 but does not submit the  
> remaining Request.  
> 4  
> Retry  
> Running state cleanup  
> STREAMOFF clears the pending list and calls stop,  
> and the result must be checked.  
> 5  
> Stop  
> This is a hypothetical case traced by reading the code, not an execution  
> result.  
> v1 · Start · Successful Camera start · isRunning\_ becomes true.  
> v2 v1 → v2 · 1st · Successful first submission · The first Request is delivered to the Camera. · v1\>v2  
> v3 v2 → v3 · 2nd · Submission error return · The running state and the two entries in the pending list remain as they were. · v2\>v3  
> v4 v3 → v4 · Retry · Response that looks like success · STREAMON returns 0 but does not submit the remaining Request. · v3\>v4  
> v5 v4 → v5 · Stop · Running state cleanup · STREAMOFF clears the pending list and calls stop, and the result must be checked. · v4\>v5

[Cancelling device and waiting requests](#d12-stop)

<a id="doc-7"></a>

For Vendors

# GStreamer output and sample lifetime

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A preview can remain blank even after the next element accepts the proposed video format. The camera must still start, capture requests must be submitted, and frames must reach the application. If the application retains a frame, its original memory can remain allocated after the preview is shut down.

[Connection Paths from Apps to Cameras](#d1-fig-stack) · [Negotiation order for an adjusted configuration](#d7-fig-developers-adjusted-result-acceptance)

## Adjusted output conditions and acceptance

Set caps, which describe conditions such as video format and size, after each pad, the connection point on an element. Select the camera with camera-name and the use of each pad with stream-role, and use a src\_%u request pad for each additional output. Set the same framerate on every pad.

The negotiation entry point, gst_libcamera_src_negotiate, queries each connected peer for supported conditions and converts a candidate into a stream configuration. A candidate with both width and height fixed takes priority over a range, so specify both when the required size is known. Format names can differ, and GStreamer RGB maps to libcamera BGR888.

When validation returns `Adjusted`, the element applies the adjusted camera configuration before checking whether each peer accepts it. A later pad can reject the conditions after an earlier pad has received them, and rejection does not guarantee that the camera returns to its previous configuration. Buffer preparation and capture still follow acceptance, so check that frames with acceptable conditions keep arriving on every pad.

If validation removes output configurations and leaves fewer than the number of pads, later access has undefined behavior and normal error reporting is not guaranteed. Support only combinations that retain the required number of outputs after validation, and verify them on the target device.

### <a id="d7-fig-developers-adjusted-result-acceptance"></a>Negotiation order for an adjusted configuration

> Negotiation order for an adjusted configuration  
> Candidate adjustment  
> validate changes some requested values.  
> 1  
> Validate  
> Camera configuration  
> Camera::configure applies the adjusted configuration.  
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
> The case where the validate result is Adjusted.  
> v1 · Validate · Candidate adjustment · validate changes some requested values.  
> v2 v1 → v2 · Apply · Camera configuration · Camera::configure applies the adjusted configuration. · v1\>v2  
> v3 v2 → v3 · Query · Pad acceptance · Query each pad for acceptance. A later pad may reject after an earlier pad has received the event. · v2\>v3  
> v4 v3 → v4 · Send · caps event delivery · Immediately after acceptance, send new caps to that pad, then repeat the query and delivery for the next pad. · v3\>v4  
> v5 v4 → v5 · Allocate · Buffer and pool setup · Allocation must succeed for negotiation to finish. · v4\>v5

[Accepting preview and RAW outputs](#d4-vendor-basics)

## Renegotiation failure and capture requests

A request to change conditions during streaming does not immediately stop the camera. The source queries the peer using the current conditions and stops the camera, clears pending requests, and renegotiates only if the result is empty or its first structure differs from the current one.

If initial negotiation fails, the source reports an error, stops the task, and returns. If renegotiation fails during streaming, it reports an error and requests a task stop, but the same iteration continues to `Camera::start` and submission of a Request, which represents one capture. The start return value is not checked, so the call alone does not establish that the camera restarted.

`GstLibcameraSrcState::queueRequest` obtains a buffer from the pool that prepares buffers for each pad. If any buffer is unavailable, it releases those already obtained and may wait. `Pending` capture settings such as exposure time remain available for a retry. Only after obtaining all buffers does it transfer the settings to the Request and consume them from the pending list. If Request creation fails, it reports a resource error and stops. Because the return value of `Camera::queueRequest` is not checked, do not assume the settings will be retried automatically if submission is rejected. When frames are missing, inspect both submission rejection logs and completion signals. After an error, rebuild the pipeline with verified conditions and set the required controls again.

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
> The case where the negotiation function returns false at runtime.  
> v1 · Stop · Capture stop · The camera is stopped and the completion queue is emptied.  
> v2 v1 → v2 · Failure · Error and stop request · The error is reported and a task stop is requested. · v1\>v2  
> v3 v2 → v3 · Start · Camera start call · The return value is not checked. · v2\>v3  
> v4 v3 → v4 · Submit · Request creation and submission · The task function keeps running. · v3\>v4

[Adjustment and revalidation before application](#d9-dev-configure-revalidation)

## Retained samples and original buffer handoff

A sample received by the application refers to a GstBuffer, which holds one or more GstMemory objects containing image data. On the original path, that memory wraps the camera frame planes. Retaining samples for too long can reduce the frames available for reuse and leave new requests waiting.

When preparing a request, RequestWrap uses `attachBuffer()` to add the frame buffer to the Request and stores the GstBuffer pointer in its cookie for later retrieval. After completion, `processRequest()` retrieves the pointer with `detachBuffer()` and clears the cookie. For a cancelled request or one not submitted because a buffer was unavailable, RequestWrap releases the remaining buffer references.

The source copies into a separate pool when the camera and GStreamer row strides differ, downstream video metadata support has not been confirmed, and the format is not ENCODED. It releases the original buffer reference after copying, so retaining the copy does not hold the original frame. For long retention, copy pixels into application-owned memory and release the original sample. Verify that the chosen copy API actually creates separate memory.

### GstBuffer pointer handoff across a Request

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
> requestCompleted handling  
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
> v3 v2 → v3 · Complete · requestCompleted handling · The RequestWrap moves to the completed queue. · v2\>v3  
> v4 v3 → v4 · Process · detachBuffer call · The pointer is taken over and the cookie is changed to 0. · v3\>v4

## Reference release and read limits after shutdown

When the source element transitions to NULL, it stops the camera and releases the allocator references held by the pools and source. Memory held by a retained sample can still reference the allocator, so the NULL transition alone does not establish that the original memory has been freed.

All memory planes of a frame must be returned before that frame can be reused. A buffer shell returning to its pool or the last plane being returned can make the frame reusable, but neither alone establishes that the memory has been freed. Check whether other samples or buffers still hold the same memory.

The existing test checks for a crash when a retained sample is released after the transition to NULL. It does not read pixels after the transition or measure reclaimed memory. Test any required post-shutdown reading and pixel preservation separately on the product. To assess reclamation, confirm that all holders have released their references, then compare usage repeatedly with a metric validated on the target device.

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

[Recovering fences after a partial signal](#d4-vendor-partial-signal)

<a id="doc-8"></a>

For Developers

# Camera discovery and handler selection

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You start a preview expecting to choose a camera, but the program can start successfully with none available. A successful start means the initial device discovery and initialization have finished, not that a camera was found or every device is ready. The camera manager prepares the list with help from objects that handle different kinds of devices.

[From Camera Discovery to Capture Start](#d1-fig-discovery) · [Discovery and Registration Responsibilities](#d8-map-participants)

## <a id="d8-normal-flow"></a>Successful startup and an empty list

`CameraManager::start()` starts the manager that discovers cameras and prepares the list. `Camera::start()` starts capture on an individual camera that the app has selected and acquired. These are separate steps, so a started manager does not by itself mean a camera was found, acquired, or started for capture.

To receive the first frame, the app acquires a camera, then validates and applies an output configuration. It prepares buffers to hold images, creates a Request representing one capture operation, and attaches buffers to it. Once `Camera::start()` succeeds, the app submits the request and receives the result through a completion signal. Inspect `CameraSession::start()` and `CameraSession::startCapture()` for the preparation sequence.

`CameraManager::start()` waits for the result from a dedicated manager thread that discovers devices and initializes the system. Failure to create the enumerator, which collects devices, or to enumerate devices returns an error, but finding no cameras during matching does not by itself make startup fail.

A pipeline handler handles a particular kind of device. When it finds a device it can use, it creates a Camera for the application and registers it with the manager. If the list is empty, start at `CameraManager::start()`, then inspect the handler's `match()` and registration. The empty list alone cannot distinguish a missing device, one still being prepared, or a failed match.

### <a id="d8-map-participants"></a>Discovery and Registration Responsibilities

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

## <a id="d8-match-loop"></a>Factory selection and device ownership

A factory creates handlers, but a registered factory does not mean a device has been found. When `pipelines_match_list` is set, the manager selects factories by its names and order. Otherwise it tries all registered factories in registration order. It skips unknown names and does not try factories outside a configured list.

For each attempt, `pipelineFactoryMatch()` creates a new handler and calls `match()`. It retries on `true` and ends that factory's loop on `false`. A device marked as claimed by a handler is skipped by the next search, but if initialization of a UVC candidate returns `false`, later candidates are not tried in that loop.

Return `true` from `match()` only after claiming the required devices and creating and registering a camera. Return `false` when there are no more devices to handle or a camera cannot be configured.

### Retry or exit based on the match() result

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
> v1 · Factory · Create new handler  
> v1 → v2 · Call  
> v2 · handler · match decision  
> v2 → v3 · true  
> v2 → v4 · false  
> v3 · Manager · Success log  
> v3 → v1 · Try again  
> v4 · Manager · End repetition

[PipelineHandler registration and implementation](#d3-vendor-registration)

## <a id="d8-startup-notification-order"></a>Registration timing and duplicate IDs

The handler's `registerCamera()` calls `addCamera()` on the manager thread. Cameras registered during initial matching enter the list before `start()` returns, and `cameras()` returns a copy of the current list under a lock. Reading the list does not restart device discovery.

If the ID used to distinguish a camera is already present, `addCamera()` logs an error and does not add the new camera, but it does not report the rejection to the handler. A `true` result from `match()` therefore does not prove registration succeeded. If every registration is rejected and no other strong reference keeps the handler alive, the device can be released and repeatedly matched again.

A device that becomes ready later can be matched again, so an application that must notice additions should also connect to cameraAdded. The function called by that notification should avoid long blocking work.

### Notification between the calling and manager threads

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

## <a id="d8-ownership-release-duty"></a>Application acquisition and release

Even after finding a camera in the list, the application must obtain permission to use it with `acquire()`. CameraSession first selects an object by number or ID and attempts acquisition only if it finds one. Selection failure and acquisition failure are therefore different, and a list number can refer to another camera after devices are added or removed.

During matching, `MediaDevice::acquire()` claims a device so other handlers skip it during discovery. During camera acquisition, the handler uses `MediaDevice::lock()` for its first user and rolls the locks back if setup fails. Acquiring one camera may also prevent another libcamera instance from acquiring other cameras belonging to the same handler; this restriction remains until all cameras from that handler are released. An acquisition result of `-EBUSY` can also mean a state rejection or handler setup failure, so it does not identify a single cause.

A capture request submitted through an acquired camera returns to the application through a completion signal. After capture, if the camera is running, call `Camera::stop()` and check that it returns 0. If stopping fails, do not proceed to release. Once stopping succeeds, call `release()` and check its result. Call `CameraManager::stop()` after returning all cameras. To follow the flow further, inspect selection and `acquire()` in CameraSession, then the request submission and completion handling.

### State checks and handler device acquisition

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

[From capture roles to a candidate](#d9-dev-basic-parts)

<a id="doc-9"></a>

For Developers

# Stream candidates and path assignment

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A request for preview and raw photo data together may produce no configuration candidate, depending on the device. Even after a candidate is returned or entries are added directly, validation may remove an output or change its format. Before capture, the camera checks the combination against the device's capabilities and assigns output paths.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Branches from role-list trials to configuration storage](#d9-fig-dev-candidate-flow)

## <a id="d9-dev-basic-parts"></a>From capture roles to a candidate

A stream represents one video output from the camera. The application passes desired uses as StreamRole values to `Camera::generateConfiguration()`, such as Viewfinder for preview and Raw for sensor data. Camera checks its state and stream count, then asks the device-specific handler to create a candidate.

The candidate is a `CameraConfiguration` containing values such as format and size, and it is not yet a final configuration. The rkisp1 and imx8-isi handlers may already validate and adjust it during creation, so keep the original request separately. If no candidate is available, the call returns `nullptr`.

When no stream option is supplied, the cam example program tries Viewfinder first and then tries Raw separately if that fails. With stream options it tries only the resulting role list, and a matching number of entries does not mean their formats and sizes match the request.

### <a id="d9-fig-dev-candidate-flow"></a>Branches from role-list trials to configuration storage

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

## <a id="d9-dev-configure-revalidation"></a>Adjustment and revalidation before application

The application can edit the candidate or add entries with `addConfiguration()` before calling `validate()`. Addition itself performs no check, and an `Invalid` result means the application must stop. Compare an `Adjusted` result with the original request, and make the same comparison for `Valid` because candidate creation may already have changed values.

Revalidate the accepted configuration to confirm it is `Valid`, then call `Camera::configure()` on an acquired camera. Camera checks its state, clears the existing stream associations and validates again. An `Adjusted` or `Invalid` result at this point returns `-EINVAL` before device configuration begins.

A disconnected camera returns `-ENODEV`, while a state that does not permit configuration returns `-EACCES`. After revalidation the handler applies the configuration, and a failure may leave the device partly changed, so inspect its logs and state. Camera updates the active streams only after the handler succeeds.

### Rejection paths and active stream updates in configure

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

[Streams retained after reconfiguration failure](#d12-configure-failures)

[Accepting preview and RAW outputs](#d4-vendor-basics)

## <a id="d9-dev-rkisp1-paths"></a>RkISP1 output path assignment

The rkisp1 handler assigns configurations to Main Path and Self Path on the image processing device. There are two paths when the device graph contains rkisp1_selfpath and one otherwise. Two streams registered with Camera do not guarantee two simultaneous outputs.

RkISP1 returns no candidate when preview and Raw are requested together as roles. For a configuration created or modified directly, `RkISP1CameraConfiguration::validate()` first removes trailing entries beyond the path count, then resolves the raw and processed mixture. With two paths, a processed, Raw, processed sequence loses its last entry first and then loses Raw, leaving one processed output. If the first entry is Raw, only that entry remains.

Each remaining entry is tested on Main Path and then Self Path. Validation first tries without adjustment and, if necessary, repeats in the same order with adjustment allowed. Without the Dewarper, a no-adjustment attempt fails if the path check changes a value. With the Dewarper, a change in the path check alone does not fail the attempt; a change in the Dewarper output check does. If the first of two entries fits both paths, the second is evaluated first. Rejection by every remaining path yields `Invalid`. Earlier assignments are not undone to search for another combination, so evaluation order affects the result.

### Path acceptance, adjustment, and rejection branches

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

[Video node trial and sensor application](#d13-developer-try-versus-set-format)

## <a id="d9-limits"></a>Device differences and frame verification

In imx8-isi, a raw first entry causes the other entries to use the same raw format and size, while a processed first entry converts raw entries to YUYV. Two or more entries limit input width to 2048, and the result is `Invalid` if no suitable sensor size exists. Raspberry Pi VC4 and PiSP allow one raw and one processed entry through their count checks, but later format checks must also pass.

After configuration succeeds, the application queues a Request containing capture buffers and controls. In imx8-isi, `bufferReady()` receives each completed buffer and reports the Request complete only after the last buffer finishes. When checking frames from two outputs, one arriving buffer does not mean the whole capture is complete.

Start with `RkISP1CameraConfiguration::validate()` and follow the removal and path assignment order, then inspect `PipelineHandlerRkISP1::configure()` for application to the device. To change an imx8-isi combination, inspect both `ISICameraConfiguration::validate()` and `PipelineHandlerISI::configure()`, and check the device's path support. On the target board, compare the request with the final entry count, formats and sizes, check the `configure()` return value and inspect each buffer's frame status.

[State after the second link fails](#d14-dev-link-activation-callers)

<a id="doc-10"></a>

For Developers

# Buffer allocation and device queueing

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A webcam preview may look as though each image goes straight to the screen, but receiving memory created by the device does not mean it is ready to capture. Different components have separate jobs as they hand that memory back to the device and receive the result.

[UVC single-frame request and completion](#d1-fig-frame) · [Device buffer bookkeeping cleared after export](#d10-fig-dev-allocation)

## <a id="d10-dev-allocation"></a>Memory and slots for a UVC frame

For UVC, the USB video device standard used by webcams, `FrameBuffer` holds the memory layout and result for one frame. A stream is one video output, and a Request is a unit of work containing the buffer and controls for that output. `FrameBufferAllocator::allocate()` optionally prepares buffers. It must be called after configuration while the camera is stopped, but it does not check that state itself.

The video device exports its allocated memory as DMA-BUF, a Linux buffer that can be shared with other devices. `exportBuffers()` clears the device buffer slots while leaving the exported `FrameBuffer` available, so slots must be prepared again for capture.

If the allocator already has a list for the same stream, `allocate()` returns `-EBUSY` and keeps it. After changing the configuration, remove the old list with `free()` before reusing the allocator, and note that `free()` does not check whether buffers are in use.

### <a id="d10-fig-dev-allocation"></a>Device buffer bookkeeping cleared after export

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
> v1 · Video device · Request MMAP buffers  
> v1 → v2 · Buffers obtained  
> v2 · Video device · Create FrameBuffer  
> v2 → v3 · Creation succeeded  
> v3 · Video device · Clear device buffer management

## <a id="d10-dev-offset-contiguity"></a>Plane positions and memory contiguity

A plane is a region holding part of an image. Its fd is a descriptor referring to a DMA-BUF, while offset and length give its starting position and size in bytes.

The `FrameBuffer` constructor checks that the first plane has an offset of 0 and that each later offset equals the sum of the preceding lengths. All descriptors must also match or refer to the same inode, which identifies a file object, so even a single plane is noncontiguous when its first offset is not 0.

The constructor asserts that each offset it visits is initialized, but stops at the first mismatch and does not check for overlap or out of bounds regions. A contiguous classification alone does not guarantee successful device queueing.

### Plane contiguity: offset and memory checks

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

[External buffer plane layout](#d4-vendor-plane-layout)

## Import and device queueing

When capture starts, `PipelineHandlerUVC::start` calls `importBuffers()` to prepare device slots for existing DMA-BUFs. The function allocates no memory, and on success the memory type becomes DMABUF and an empty cache is created to track slot associations. It then applies any start controls and calls `streamOn()` to start streaming. If applying controls or starting streaming fails after a successful import, it releases the device buffer bookkeeping.

An existing cache causes `-EINVAL`, while too few available slots cause a request for zero slots followed by `-ENOMEM`. If the count request fails or supplies too few slots, `memoryType_` remains DMABUF without a cache, and UVC start returns immediately after the import failure.

Next, `queueRequestDevice()` finds the buffer in the Request and registers it with the device through `queueBuffer()`. Separating import preparation from queueing helps narrow down which cache and queue records to inspect when a step fails. If plane validation or `QBUF` fails after an index is acquired, the index is marked free again, but its associations and usage order are not restored. DMABUF queueing does not pass the offset.

Even if `Camera::queueRequest()` returns 0, later device queueing can fail. Unfinished buffers and the request are then cancelled, so check for `RequestCancelled` and `requestCompleted`, and allow for the completion notification to be delayed by an earlier pending request.

### Cache index return and device queueing

> Cache index return and device queueing  
> Cache index · Occupied  
> Free index lookup succeeds  
> Failure  
> Success  
> Cache index · Return to free  
> Plane check or QBUF fails  
> Cache index · Queued to device  
> QBUF succeeds  
> v1 · Cache index · Occupied  
> v1 → v2 · Failure  
> v1 → v3 · Success  
> v2 · Cache index · Return to free  
> v3 · Cache index · Queued to device

[Buffer registration and conditional ownership transfer](#d15-dev-add-buffer)

## <a id="d10-dev-completion"></a>Completion and valid metadata

After device processing, `dequeueBuffer()` retrieves the buffer, clears its cache index and queue record, and records the result status, sequence, timestamp, and bytes used per plane. UVC `imageBufferReady()` receives the completion signal and completes the request. The application learns that the Request is complete through the `requestCompleted` notification. Ownership of the Request created by `Camera::createRequest()` belongs to the caller, so the application can delete it in the completion handler or reset it with `Request::reuse()` and use it again.

A completed Request still requires a separate buffer status check. All fields are valid for FrameSuccess, only status, sequence, and timestamp are valid for FrameError, and only status is valid for `FrameCancelled`. FrameStartup has all fields valid, but use of the image is discouraged.

Because `imageBufferReady()` copies timestamp into `SensorTimestamp` without checking status, it reads an invalid value for a buffer cancelled during stop. If `DQBUF` fails or returns an index absent from the queue record, `dequeueBuffer()` returns `nullptr` without emitting a completion signal.

### From completed buffer cleanup to request completion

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
> v1 · video device · Dequeue completed buffer  
> v1 → v2 · Valid  
> v2 · video device · Clear index and queue record  
> v2 → v3 · Next  
> v3 · video device · Record status and timestamp  
> v3 → v4 · Completion signal  
> v4 · UVC handler · Complete request

[UVC request acceptance and submission](#d11-request)

## Stop failure and the remaining queue

When stopping succeeds, `streamOff()` cancels remaining buffers and clears their cache occupancy and queue records. If the stop request fails, it returns an error and leaves the previous state, queue records, cache occupancy, and completion notification unchanged without emitting cancellation signals.

UVC `stopDevice()` calls `releaseBuffers()` without checking that result. If buffers remained queued when stopping failed, the cache can disappear while the queue records and previous state remain, so the device cannot be considered normally stopped.

In that state, a late completion or a later successful `streamOff()` cleanup can reach cache\_-\>put without checking whether the cache exists. Start with the `importBuffers()` call in `PipelineHandlerUVC::start`, then inspect `stopDevice()` and `dequeueBuffer()` to see where the cache and queue records can diverge.

### State transitions through stop results and UVC release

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
> v1 · video device · Streaming with buffers queued  
> v1 → v2 · Success  
> v1 → v3 · Failure  
> v2 · video device · Normal stop  
> v3 · video device · Stop-failure state persists  
> v3 → v4 · UVC release  
> v4 · video device · Queue records remain without cache

<a id="doc-11"></a>

For Developers

# Request submission and completion

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A later preview frame may be ready first, yet its completion notification can wait for an earlier capture. The camera pipeline separates device processing from the ordering of capture completion notifications.

[UVC single-frame request and completion](#d1-fig-frame) · [From Acceptance to Submission](#d11-fig-developers-queue)

## <a id="d11-request"></a>UVC request acceptance and submission

A Request groups stream buffers and capture controls for one capture and holds its result metadata. A zero return from the Camera `queueRequest` method means acceptance, not successful device registration or capture. The application must keep the Request and its associated buffers valid until it processes the completion notification.

The `PipelineHandler` `queueRequest` method then places the request in a waiting queue. If a Fence, the signal that a buffer's previous use has ended, has not signalled or the device request limit is reached, a later ready request waits behind the head request.

The doQueueRequests method passes ready requests from the head of the queue to queueRequestDevice. For UVC, that method handles the stream buffer and controls before calling queueBuffer on `V4L2VideoDevice`. If registration fails, the common code cancels the request and processes its completion.

### <a id="d11-fig-developers-queue"></a>From Acceptance to Submission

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

[Fence monitoring and the request timer](#d15-dev-prepare-timeout)

## <a id="d11-order"></a>Buffer completion and request notification order

When a UVC buffer returns through the normal path, `UVCCameraData::imageBufferReady` records its timestamp and calls completeBuffer followed by `completeRequest`. The completeBuffer method signals buffer completion, but even the last buffer does not automatically complete the request. RequestComplete means processing has finished, but it does not guarantee a valid image. Check the Request status and each buffer's `FrameMetadata` status separately.

On the cancellation path, cancelRequest cancels each remaining buffer and signals its completion before completing the request. A device registration failure after acceptance takes this path, while a request rejected during initial acceptance does not.

If A and B are submitted in order without Fences, B may finish first, but its request completion signal is emitted after A's. This guarantee covers signal emission, not the order of callbacks running on different threads or the order of displayed log lines.

### Signal Emission When B Finishes First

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

[Capture success and concurrent capacity](#d4-outcome)

## <a id="d11-app-handoff"></a>cam completion and resubmission

To find where cam receives completion, start with `CameraSession::start`. It connects the `Camera::requestCompleted` signal to `CameraSession::requestComplete`. The common pipeline calls `Camera::requestComplete` in submission order. That Camera method emits the signal, and cam receives the completed request in `CameraSession::requestComplete`.

`CameraSession::requestComplete` returns immediately for a cancelled request. Otherwise, it uses `EventLoop::callLater` to defer `CameraSession::processRequest` to the event loop so that the `CameraManager` thread is not blocked by the subsequent processing. The event loop runs work submitted to it.

`CameraSession::processRequest` examines the buffer information and passes the request to a sink if one exists. A sink is a component that delivers frames to a destination such as a file or display. If the sink returns `true`, or there is no sink, the request can be reused immediately. If the sink returns `false`, cam waits until it releases the request.

During normal preview, the display device may still be showing an earlier buffer. Resubmitting that buffer to the camera at once could overwrite the image while it is being displayed. The display sink holds the request while the buffer is in use and returns it through the requestProcessed signal when it releases the buffer. `CameraSession::start` connects that signal to `CameraSession::sinkRelease`, allowing the session to reuse the returned request and its buffers.

When the number of processed frames reaches the capture limit, processRequest emits captureDone and does not resubmit the request. If the limit has not been reached and the sink permits immediate reuse, it resets the request with `Request::ReuseBuffers` to retain the buffers and passes it to `CameraSession::queueRequest`. When a sink returns a request later, sinkRelease reuses it in the same way. If the number of submissions has reached the configured limit, `queueRequest` does not send it to the camera again. A limit of zero applies no such count limit.

### cam request completion

> cam request completion  
> requestCompleted  
> Camera signals the completed request to the session  
> 1  
> Signal  
> requestComplete  
> CameraSession receives the completed request  
> 2  
> Receive  
> callLater  
> The event loop takes over processing to avoid blocking  
> the manager thread  
> 3  
> Defer  
> processRequest  
> CameraSession processes request information and passes  
> the request to the sink  
> 4  
> Process  
> processRequest  
> If the sink returns the request immediately the  
> session can reuse it  
> 5  
> Release  
> queueRequest  
> The session reuses the buffers and queues the request  
> if the capture limit permits  
> 6  
> Requeue  
> Cancelled requests are ignored and requests held by the sink are released  
> later  
> v1 · Signal · requestCompleted · Camera signals the completed request to the session  
> v2 v1 → v2 · Receive · requestComplete · CameraSession receives the completed request · v1\>v2  
> v3 v2 → v3 · Defer · callLater · The event loop takes over processing to avoid blocking the manager thread · v2\>v3  
> v4 v3 → v4 · Process · processRequest · CameraSession processes request information and passes the request to the sink · v3\>v4  
> v5 v4 → v5 · Release · processRequest · If the sink returns the request immediately the session can reuse it · v4\>v5  
> v6 v5 → v6 · Requeue · queueRequest · The session reuses the buffers and queues the request if the capture limit permits · v5\>v6

[Late completion notifications and buffer reuse](#d12-reuse-fence)

## <a id="d11-why-request-remains"></a>RkISP1 completion after the image

On the normal non-RAW RkISP1 path, a capture can remain pending after its image buffer returns. Start with tryCompleteRequest, which checks that no request buffers remain, the image processing parameter buffer has returned, and metadata processing has finished.

For example, a statistics buffer may arrive, trigger processing by the image processing algorithm module IPA, and produce metadata before the parameter buffer returns. The request waits until all conditions are met, then the handler removes the internal frame information and calls `completeRequest`.

RAW does not wait for a parameter buffer and waits for metadataReady when the image completes normally. On the non-RAW path, a cancelled statistics buffer can satisfy the metadata processing condition without passing through IPA, so RequestComplete alone does not establish valid metadata.

### Join case where the parameter return is last

> Join case where the parameter return is last  
> Image buffer completes  
> No buffers remain, but both states are false.  
> 1  
> First  
> Statistics buffer arrives  
> It only requests processStats, and the states are  
> unchanged.  
> 2  
> Second  
> IPA metadata arrives  
> Only metadataProcessed becomes true, so the Request  
> still remains.  
> 3  
> Third  
> Parameter buffer returns  
> paramDequeued becomes true and all conditions are  
> satisfied.  
> 4  
> Fourth  
> One possible order for non-RAW without the dewarper is assumed.  
> v1 · First · Image buffer completes · No buffers remain, but both states are false.  
> v2 v1 → v2 · Second · Statistics buffer arrives · It only requests processStats, and the states are unchanged. · v1\>v2  
> v3 v2 → v3 · Third · IPA metadata arrives · Only metadataProcessed becomes true, so the Request still remains. · v2\>v3  
> v4 v3 → v4 · Fourth · Parameter buffer returns · paramDequeued becomes true and all conditions are satisfied. · v3\>v4

[Boundary between device control and image calculations](#d16-call-boundary)

## File output and buffer return

If cam reports capture completion but no file appears, check capture completion and file output separately. The file sink FileSink reports open or write failures to standard error but still returns `true` from processing, so the exit code can be zero even when no file exists.

First check the `--file` option, the working directory, and file open or write errors. A partial write can also leave an incomplete file behind. KMSSink displays frames through a separate output path and holds a request while the display device uses its buffer, returning it later.

### Request retention and return in the display sink

> Request retention and return in the display sink  
> Display request  
> processRequest returns false and the sink retains the  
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
> v1 · Accept · Display request · processRequest returns false and the sink retains the Request.  
> v2 v1 → v2 · Display · Display update completion · That Request remains as the buffer of the current screen. · v1\>v2  
> v3 v2 → v3 · Replace · Completion of the next display update · The sink sends requestProcessed for the previous Request. · v2\>v3  
> v4 v3 → v4 · Return · Request requeue · If the limit has not been reached, it is queued to the camera again through sinkRelease. · v3\>v4

[Capture completion and JPEG output](#d5-jpeg-post-processing)

<a id="doc-12"></a>

For Developers

# Stop, reconfiguration and request reuse

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Stopping a preview does not necessarily make the buffer used for the last frame ready for reuse. Even when a Request representing one capture has completed, the application must separately check whether the device and the buffer's previous user have finished with it.

[UVC single-frame request and completion](#d1-fig-frame) · [Cleanup order of the common stop function](#d12-fig-developers-stop)

## <a id="d12-stop"></a>Cancelling device and waiting requests

A frame's Request may already have reached the device or may still be waiting its turn. Start with `PipelineHandler::stop()` in the pipeline handler, which handles device-specific configuration and capture, to see where responsibility for the two cases divides.

The common code moves `waitingRequests_` into a local queue and calls `stopDevice()`. Separating the waiting queue first prevents waiting Requests from being submitted to the device while `stopDevice()` handles completions. Once the device-specific implementation completes the Requests already passed to the device, the common code calls cancel and doQueueRequest on the waiting Requests in order.

A cancelled waiting Request receives a sequence number and enters `queuedRequests_`, but `completeRequest` completes it without submitting it to the device. The ordering in which earlier device Requests are cleared first depends on `stopDevice` completing all Requests on the device side.

### <a id="d12-fig-developers-stop"></a>Cleanup order of the common stop function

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

[Restart after stopping or changing configuration](#d4-stop)

## <a id="d12-reuse-fence"></a>Late completion notifications and buffer reuse

`completeRequest` removes and reports a Request only when it is at the front of `queuedRequests_` and has finished. A callback in the same execution flow that calls `queueRequest` during stopping receives `-EACCES` because the camera is no longer running.

A callback on another thread or in an application work queue may run after `stop()` returns. After a restart, compare the capture session that scheduled the work with the one executing it and discard stale work without resubmitting its Request. The camera returns to the running state only after a successful start, and the caller must keep start and stop from overlapping.

After completion, `Request::reuse()` returns the state to `Pending` and clears controls and metadata, so save the results first and restore the required controls. `ReuseBuffers` retains the buffer connections, while the default mode requires `addBuffer` to reconnect them. Do not rely on reuse to reject a Request that is still being processed.

A Fence signals whether a buffer's previous use has finished, and it may remain in either reuse mode. Take any remaining Fence from each buffer with `releaseFence()` and verify that the previous use has ended. If the next capture needs a new Fence, use the default mode and register the buffer and Fence together with `addBuffer`.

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

[Recovering remaining fences and reusing buffers](#d15-dev-release-reuse)

## <a id="d12-configure-failures"></a>Streams retained after reconfiguration failure

After capture stops, a handler failure while applying configuration B may leave the streams from configuration A in the active list. A stream is an output path. `Camera::configure()` replaces the list only after the handler succeeds, so the failed input configuration must not be treated as a valid copy of A.

With a test handler, a subsequent successful `start()` and an old Request that passes the other checks can lead `queueRequest()` to return 0. A matching stream pointer does not guarantee compatible dimensions and format or that configuration A remains on the device.

In UVC, the USB video device standard, a returned format that differs from the requested format causes an error even if `setFormat()` succeeded, and the function does not restore the previous format. Do not resubmit the old objects to a real device. After `configure()` succeeds for the intended configuration, prepare new buffers and Requests for its streams and submit them only after `start()` succeeds.

[Check actual outputs after capture restarts](#d4-stop)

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

[Adjustment and revalidation before application](#d9-dev-configure-revalidation)

## <a id="d12-resubmit-failure"></a>Immediate rejection and cancellation after acceptance

`Camera::queueRequest` checks the camera state, the Request's camera and `Pending` state, its control list, buffers, and streams. The control list holds capture settings such as exposure time. If its infoMap does not point to this camera's control information map, the call rejects the Request with `-EINVAL`. Set the required values in the Request's existing control list instead of replacing the list. If the call immediately returns a negative error, handle the return value rather than waiting for a completion notification for that call.

[Point at which request resumption is allowed](#d4-stop)

A return value of 0 means the Request was passed asynchronously to the pipeline. If queueRequestDevice later fails, cancelRequest cancels and completes it through `completeRequest`, and the notification waits if an earlier Request has not finished.

In UVC, `streamOff` can fail without producing cancellation notifications, yet releaseBuffers is still called. Do not reuse an uncompleted Request or its buffers until the device has stopped and its use of those buffers has ended. Inspect `stopDevice` and `imageBufferReady` next, and coordinate stopping and resubmission in the application.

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

<a id="doc-13"></a>

For Developers

# Sensor mode selection and application

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A 1920×1080 preview request can still make the sensor output a larger image. Sensor mode selection determines the size and format of the image data used to produce each frame, independently of the final size requested by the application.

[Configuration and Request Lifetimes](#d1-fig-objects) · [Image area changes from pixel array to frame output](#d13-fig-developer-sensor-mode-model)

## <a id="d13-developer-sensor-format-overview"></a>Output size and sensor mode

A stream is one camera output delivered to the application. A sensor mode describes the conditions, such as size and format, of each frame the sensor outputs. The image signal processor, or ISP, turns raw sensor data into a usable image, so the stream size alone does not establish the sensor mode.

In the common reference model for sensor areas, the sensor can select a region of its pixel array, reduce it by combining neighboring pixels or skipping pixels, and crop the result again. For example, combining a 3840×2160 region in 2×2 groups produces 1920×1080. This is an illustrative example, not a measurement of a particular sensor.

The current application function does not configure every stage in this model. SensorConfiguration has fields for analog crop, binning, and skipping, but `applyConfiguration()` does not set those values on the sensor.

### <a id="d13-fig-developer-sensor-mode-model"></a>Image area changes from pixel array to frame output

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

[RAW sensor driver requirements](#d3-vendor-driver-requirements)

## <a id="d13-developer-sensor-mode-model"></a>Selecting and applying sensor configuration

The application can use SensorConfiguration to specify a bit depth, the number of bits used for a pixel value, and an output size. RkISP1 and Raspberry Pi call `applyConfiguration()` when that configuration is present. Otherwise, the pipeline handler, which manages device-specific processing, passes its chosen format to `setFormat()`. imx8-isi does not read that field and instead passes a sensor format calculated from the stream to `setFormat()`.

Start with `CameraSensorRaw::applyConfiguration`, then read `CameraSensorLegacy::applyConfiguration`, which follows the same sequence. Both check some fields with `isValid()`, then look for a Bayer format with the same bit depth and an exact output size. Bayer describes the sensor's arrangement of red, green, and blue pixels. An invalid configuration or a missing candidate produces `-EINVAL`. The flip setting shown below is applied only when supported; otherwise, the format is set without configuring the flip.

Separating the handler's selection from `CameraSensor`'s application helps narrow down whether a problem arose while choosing a candidate or configuring the device. The application function does not compare the size and format returned by `setFormat()` with the selected values, so inspect `sensorFormat` after success and account for a possible change in Bayer order caused by flipping.

### Setup and error paths by format availability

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
> v1 · CameraSensor · Check configuration  
> v1 → v2 · Valid  
> v2 · CameraSensor · Select code and size  
> v2 → v3 · Candidate found  
> v2 → v5 · No candidate  
> v3 · CameraSensor · Set flip  
> v5 · CameraSensor · Return -EINVAL  
> v3 → v4 · Continue setup  
> v4 · subdev · Set format

## <a id="d13-developer-try-versus-set-format"></a>Video node trial and sensor application

The application should first call `validate()` and inspect any adjusted settings. `Camera::configure()` validates again and accepts only `Valid`, so it rejects `Adjusted` with `-EINVAL` as well. Passing validation does not establish that device configuration will succeed.

In RkISP1, the video node passed to `tryFormat()` is the device access point that receives images for delivery to the application. The trial leaves the current configuration unchanged, and validation does not compare the returned size or FourCC, the pixel format identifier. Later, application fails with `-EINVAL` if the video node's `setFormat()` returns a different size or FourCC from the request.

Raspberry Pi uses the sensor configuration as the reference for `findBestFormat()` when one is present. Otherwise it uses the largest RAW stream, or the largest output stream if there is no RAW stream. RAW is sensor data before conversion to a processed image. Platform validation and a video node `tryFormat()` follow, and a supplied sensor configuration must match the selected bit depth and size exactly.

### Flow from reference selection to video node trial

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
> v1 · Validate configuration · Choose reference: sensor configuration, then largest RAW, then largest output  
> v1 → v2 · Requested conditions  
> v2 · CameraData · findBestFormat  
> v2 → v3 · Selected format  
> v3 · Validate configuration · Check configuration match  
> v3 → v4 · Continue validation  
> v4 · Platform · platformValidate  
> v4 → v5 · Stream trial  
> v5 · video device · tryFormat and update

[RkISP1 output path assignment](#d9-dev-rkisp1-paths)

## Device state after application failure

RkISP1's `PipelineHandlerRkISP1::configure` first sets up media links, the data connections between devices, and then configures the sensor. If the sensor step fails, the function shows no code that restores the links it already changed. Check the last successful log and the media link state together to locate the stopping point.

When supported, the sensor's `setFormat()` configures flipping before setting the format, so a later format failure can leave the flip changed. If RkISP1 reaches path configuration, the sensor and ISP have already been configured. A failure in the video node's final comparison can also leave the earlier resizer configuration in place.

Raspberry Pi's `PipelineHandlerBase::configure` releases buffers, the memory holding image data, and clears the External flag before configuring the sensor. The code shows no restoration of those resources on failure, so do not assume the old buffers remain usable. Check the path that configures the pipeline and allocates buffers again. A later bridge configuration failure can also leave sensor and platform settings and some link changes in place.

### Sensor success and failure flows after link setup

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
> v1 · pipeline · initLinks  
> v1 → v2 · Sensor after links  
> v2 · CameraSensor · Apply to sensor  
> v2 → v3 · Failure  
> v2 → v4 · Pass  
> v3 · pipeline · Abort, no link restore seen  
> v4 · pipeline · Set up pipe and ISP  
> v4 → v5 · Format propagation  
> v5 · RkISP1Path · Configure paths

[Format propagation and color space checks](#d14-dev-format-propagation-and-color-space)

<a id="doc-14"></a>

For Developers

# Media links and format propagation

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When preview configuration fails, it is easy to expect that nothing has changed. In practice, some connections or image formats may already have been applied, so their state needs checking before another attempt.

[Public API and Device Responsibilities](#d1-fig-architecture) · [Image Data Path](#d14-map-parts-and-connections)

## Image connections in imx8-isi

A preview frame starts at the sensor, which turns light into image data. In this example it passes through a formatter, which adjusts the pixel format, and reaches the crossbar, which connects sensor inputs to processing paths. Some configurations have no formatter.

Behind the crossbar, the ISI processes the size and format of the incoming image. A pad is a point where data enters or leaves a device, and a media link connects one device's output pad to the next device's input pad.

The ISI cannot convert raw Bayer data, which represents the sensor's arrangement of red, green, and blue pixels, into a processed image. When a processed image is requested, configuration therefore fails if the sensor cannot output a compatible YUV or RGB format. YUV and RGB are ways of representing color. Check this condition in `ISICameraData::getYuvMediaBusFormat` and `ISICameraConfiguration::validateYuv`.

### <a id="d14-map-parts-and-connections"></a>Image Data Path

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

[Selecting and applying sensor configuration](#d13-developer-sensor-mode-model)

## Discovery candidates and route application

Start with PipelineHandlerISI and its match function. `MediaPipeline::init()` searches outward from each sensor and records a path as far as the crossbar. The search neither enables media links nor checks whether they are enabled, so disabled links remain candidates.

A route connects input and output pads inside a device. Beyond the sensor, routedSourcePads narrows the candidates using active routes, but retains all output pads when none are active or routing cannot be queried. If a wrong active route leads away from the target, discarded candidates are not reconsidered.

If no path is found, `MediaPipeline::init()` returns `-ENOLINK` and match skips that sensor. Otherwise, the handler collects crossbar routes and acquireDevice applies them when `useCount()` is 0. If application fails, acquisition fails and configuration does not proceed.

### imx8-isi discovery, acquisition, and configuration order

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
> v1 · PipelineHandlerISI · Discover and record path in match  
> v1 → v2 · Camera acquisition request  
> v2 · PipelineHandlerISI · Apply crossbar route in acquireDevice  
> v2 → v3 · Acquisition succeeds  
> v3 · MediaPipeline · Enable links with initLinks  
> v3 → v4 · Success  
> v4 · CameraSensor · Set sensor format  
> v4 → v5 · Success  
> v5 · MediaPipeline · Propagate format from first link

## <a id="d14-dev-link-activation-callers"></a>State after the second link fails

After acquisition succeeds, `PipelineHandlerISI::configure` calls `initLinks()`. Starting at the sensor, it skips links recorded as enabled and calls setEnabled on disabled ones. The stored state changes only after the kernel request succeeds.

If the second link fails, the first can remain enabled and sensor format setup does not begin. Before retrying, use media-ctl -p to read the kernel's current connections and check both the selected and competing paths. If stored and actual states differ, safely re-enumerate the devices and do not resume capture while the discrepancy remains.

### First link left enabled after second-link failure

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

[Streams retained after reconfiguration failure](#d12-configure-failures)

## <a id="d14-dev-format-propagation-and-color-space"></a>Format propagation and color space checks

Once the links are ready, sensor-\>`setFormat` sets the sensor's image size and data representation, and `MediaPipeline::configure()` propagates the result. After applying the actual format to each input pad, it compares the size and the media bus code, which describes the data representation between devices. If either differs, it returns `-EINVAL` and leaves the adjusted format in place.

The comparison does not reject a difference in color space, the information that describes how colors and their value ranges are interpreted. The color space returned by the last link remains in the format used to request the first ISI input pad's format. Subsequent ISI input pads use the same format variable in turn without comparing their adjusted results.

After a failure, read the enabled links and the sensor and earlier pad formats from the devices, keeping them distinct from values held by callers. When considering a color space check, also examine the shared `MediaPipeline::configure()` path used by rkisp1 and the separate comparison in simple's setupFormats.

### Continuation or -EINVAL return after format comparison

> Continuation or -EINVAL return after format  
> comparison  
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
> v1 · MediaPipeline · Set format on sink pad  
> v1 → v2 · Match  
> v1 → v3 · Mismatch  
> v2 · MediaPipeline · Allow color space difference and continue  
> v3 · MediaPipeline · Leave adjusted format, return -EINVAL

<a id="doc-15"></a>

For Developers

# Fence waiting and ownership transfer

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A buffer handed back for the next preview frame may not reach the camera device immediately. An earlier operation may still be using it, so libcamera waits for a fence that signals the end of that operation before submitting the request.

[Configuration and Request Lifetimes](#d1-fig-objects) · [addBuffer rejection and acceptance paths](#d15-fig-dev-add-buffer)

## <a id="d15-dev-add-buffer"></a>Buffer registration and conditional ownership transfer

A Request holds the buffers and controls for one capture. `Request::addBuffer()` associates a buffer with a stream, meaning one video output, and optionally accepts a fence. It returns `-EINVAL` if the stream is null and `-EEXIST` if the buffer still has a fence or the stream is already registered.

After the checks pass, the buffer is registered, but `setFence()` transfers ownership to the `FrameBuffer` only when a fence exists and its file descriptor is valid. A return value of 0 can therefore mean that processing will proceed without a fence. If registration is rejected, the caller retains ownership of the supplied fence.

`std::move()` permits a move but does not itself transfer ownership. A temporary fence created in the call and not moved is destroyed at the end of the expression. The Request stores only a buffer pointer, so the caller must keep the buffer alive until the completion callback.

### <a id="d15-fig-dev-add-buffer"></a>addBuffer rejection and acceptance paths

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

[Recovering fences after a partial signal](#d4-vendor-partial-signal)

## <a id="d15-dev-prepare-timeout"></a>Fence monitoring and the request timer

When the application queues the request, `PipelineHandler::queueRequest()`, which handles device-specific processing, adds it to `waitingRequests_` and calls prepare(300ms). For each unfinished buffer with a fence, `prepare()` creates an EventNotifier to report a read event on its file descriptor.

If there are no fences to monitor, preparation is reported complete immediately. Otherwise, one timer is started for the request and the call returns without blocking the calling thread. Signals from only some fences do not restart the timer, and the 300ms limit applies to fence waits rather than device processing.

If `prepare()` is called with 0ms, it waits for signals or cancellation without a timer. When notified that preparation is complete, `doQueueRequests()` processes requests in queue order and stops if the first request is not ready. A wait on an earlier request can therefore delay submission of later requests.

### Monitoring branches in prepare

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
> v1 · PipelineHandler · prepare call  
> v1 → v2 · No fence  
> v1 → v3 · Fence present  
> v2 · Request · Emit prepared immediately  
> v3 · Request · Wait for signals and Timer

## <a id="d15-dev-signal-cancel"></a>Signal arrival, expiry and cancellation

When a fence signals, `notifierActivated()` takes it from the buffer with `releaseFence()`, closes it and removes its notifier. Once the last notifier is gone, it removes the timer and reports preparation complete. A fence signal alone does not complete the buffer, which is handled separately by `completeBuffer()`. After the prepared Request has been processed by the device, the application receives the result through the Request completion callback.

When time expires, `timeout()` removes the notifiers, calls `cancel()` and reports preparation complete. Every buffer still in pending\_ is cancelled and emits `bufferCompleted`, including buffers whose fences have already signalled and buffers without fences.

The request's final status is not set at that point. When its turn in the queue arrives, `doQueueRequest()` skips device submission and calls `completeRequest()`, after which `Private::complete()` sets `RequestCancelled`. A fence that has not signalled can also remain on a buffer when `stop()` cancels a waiting request.

### Completion paths for signal and expiry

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
> v1 · Request · Watch fence  
> v1 → v2 · Last signal  
> v1 → v3 · Timeout  
> v2 · Request · Close fences, prepared  
> v3 · Request · Cancel buffers, prepared  
> v3 → v4 · Skip device submission  
> v4 · PipelineHandler · Finalize RequestCancelled

## <a id="d15-dev-release-reuse"></a>Recovering remaining fences and reusing buffers

After the request completes, `FrameBuffer::releaseFence()` transfers ownership of any remaining fence to the caller and returns null on a subsequent call. Recovery does not guarantee that the earlier use of the buffer has ended. Do not recover the fence while it is being monitored, as its file descriptor could be closed.

The default `reuse()` clears the buffer list, allowing the caller to recover any remaining fence and register the buffer again with `addBuffer()`. If another wait is needed, the recovered fence can be passed into the new registration. `ReuseBuffers` keeps the buffers attached and monitors a remaining fence in the next `prepare()`, but it bypasses the `addBuffer()` checks, so use the default `reuse()` when using fences.

Start with the order in which `notifierActivated()` closes the fence, then inspect the fence attachment condition in FenceTest. The supplied test does not reach the fence attachment branch in its signal scenario, so a passing result alone does not verify the signal handling path.

### Fence checks by reuse mode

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
> v1 · Application · Select reuse  
> v1 → v2 · Buffer list cleared  
> v1 → v3 · Buffer list kept  
> v2 · Application · Retrieve, then addBuffer  
> v3 · Request · Re-add buffers without check  
> v3 → v4 · Fence remains  
> v4 · Request · Rewatch leftover fence

[Late completion notifications and buffer reuse](#d12-reuse-fence)

<a id="doc-16"></a>

For Developers

# IPA selection and isolated execution boundaries

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When the brightness of a preview changes, it is easy to assume that the code controlling the camera also calculates the image settings. In RkISP1, however, device control and calculations based on image statistics are separate, and failure to prepare the calculation module can stop that camera from being registered before capture begins.

[Public API and Device Responsibilities](#d1-fig-architecture) · [Proxy selection branches for RkISP1](#d16-fig-developers-proxy-decision)

## <a id="d16-call-boundary"></a>Boundary between device control and image calculations

For a frame, the pipeline handler controls the device, while the IPA calculates settings such as exposure from image statistics. IPA stands for Image Processing Algorithm and is a separate module responsible for image calculations.

A proxy connects calls between the handler and the IPA. It handles the difference between calls on a thread in the same process and calls across processes, so the handler does not need a separate calling implementation for each mode.

Start with `IPAManager::createIPA` and `RkISP1CameraData::loadIPA` to follow proxy creation and initialization handling. For frame processing, inspect IPARkISP1's `queueRequest`, computeParams, and processStats, along with the paramsComputed, setSensorControls, and metadataReady signals that return results to the handler. A vendor implementing this IPA implements IPARkISP1Interface and returns its object from ipaCreate.

[IPA implementation and installation](#d3-vendor-ipa)

## Module search order and selection conditions

Before an IPA is requested, the manager builds a list of candidate modules. It searches the paths in ipa.module_paths in order, followed by the build path for an uninstalled execution and IPA_MODULE_DIR, sorting the paths found by each search call.

Discovery checks the executable format, bit width, byte order, ipaModuleInfo and its size, the API version, and the characters in the name. It does not check ipaCreate, the entry point that creates the object, so inclusion in the list does not guarantee a successful load.

RkISP1 uses the proxy's `T::name()` and a version range from 1 to 1, and the manager selects the first matching module. It does not compare later candidates or try the next one if the selected proxy fails, so inspect `IPAManager::module` and `IPAModule::match` to verify the selection.

## <a id="d16-proxy-decision"></a>Signature verification and execution mode

Once a matching module is found, the manager chooses a proxy mode based on signature verification and execution conditions. A valid signature selects Threaded execution in the same process, while forced isolation, lack of verification support, a file read failure, or failed verification selects Isolated execution in a separate process.

A Threaded proxy is valid only if both module loading and interface creation succeed. It runs init on the calling thread, then moves the object to the IPA thread, which starts at start.

Inspect `IPAManager::isSignatureValid` and the proxy's isValid check. The log message is signed means the signature file was opened, so verify the validation result and execution mode separately.

### <a id="d16-fig-developers-proxy-decision"></a>Proxy selection branches for RkISP1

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

## Initialization failure after isolated proxy creation

A valid isolated proxy does not guarantee that the worker loaded the module. The parent confirms only that clone3 succeeded during worker creation, so a later init request can return an error after waiting two seconds for a response.

If there is no proxy, `RkISP1CameraData::loadIPA` returns `-ENOENT`. If ipa\_-\>`init()` returns a negative value, it logs IPA initialization failure and returns that error unchanged. Both cases stop before registration of the camera for that sensor, so check proxy creation, initialization, and camera ID registration separately.

For an isolated execution failure, check the Call timeout! and Failed to call init logs together with the worker's standard error, then inspect worker execution and ipaCreate loading. Next check the hardware revision, sensor support, and tuning file, and do not treat the successfully initialized log alone as proof of success.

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

[The current request and the next automatic value](#d17-request-value-path)

<a id="doc-17"></a>

For Developers

# Exposure calculation and sensor control timing

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When you increase exposure while watching a preview, the very next image may still look unchanged. Brightness is calculated and written to the sensor at different times, and the sensor itself needs time to apply the new values.

[RKISP1 Non-RAW Control Feedback](#d1-fig-feedback) · [Creation and Use Points of Exposure Values](#d17-fig-developers-request-value-path)

## <a id="d17-request-value-path"></a>The current request and the next automatic value

In RkISP1, automatic exposure control, or AGC, uses image brightness statistics to calculate exposure time and analogue gain. Exposure time is how long the sensor gathers light, while analogue gain is the multiplier applied to the sensor signal.

RAW is the original image from the sensor. In a non-RAW capture with AGC enabled, queueRequestDevice accepts a request and then runs prepare. The prepare step reads activeState, which holds automatic state across requests, and sets values in frameContext, the record for this request.

When processStats later calculates the next automatic values from valid statistics, requests already prepared do not change. In the same call, the values sent as sensor controls are the values already set in this request's frameContext, not the newly calculated values. Missing statistics leave the previous automatic values in place, while a cancelled statistics buffer skips processStats entirely.

### <a id="d17-fig-developers-request-value-path"></a>Creation and Use Points of Exposure Values

> Creation and Use Points of Exposure Values  
> Control state recording  
> queueRequest applies the modes and manual values.  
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
> v1 · Intake · Control state recording · queueRequest applies the modes and manual values.  
> v2 v1 → v2 · Prepare · Current value finalization · prepare fills the auto items with the auto values in activeState. · v1\>v2  
> v3 v2 → v3 · Stats · Auto state update · processStats computes the next values and sends the current values to metadata and sensor controls. · v2\>v3  
> v4 v3 → v4 · Later · Updated value use · A prepare that runs afterward reads the new auto values. · v3\>v4

[Boundary between device control and image calculations](#d16-call-boundary)

## Choosing automatic and manual control

Exposure time and gain have separate modes. Setting only ExposureTimeMode to Manual fixes exposure, but AGC continues to adjust gain while AnalogueGainMode is Auto, so image brightness can still change.

`Camera::patchControlList` translates AeEnable into advertised modes while preserving modes explicitly set in the same request. A manual value is accepted only when its corresponding mode is Manual, and a value sent in Auto is not saved for later.

When a request switches from Auto to Manual without a value, prepare copies the automatic value available at that point. If the switch occurs on the first request after a fresh configuration and no statistics have been processed, it copies the initial value. When switching from Manual back to Auto, it uses the stored automatic state instead of copying the last manual value, so the control contract to start from the last manual value may not hold. A RAW session advertises only Manual for both modes and does not perform automatic calculation.

### Value Copy in a Manual Transition without Values

> Value Copy in a Manual Transition without Values  
> Transition flag recording  
> queueRequest records in frameContext that this is a  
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
> v1 · Intake · Transition flag recording · queueRequest records in frameContext that this is a transition without values.  
> v2 v1 → v2 · Prepare · Auto value copy · prepare writes the current auto values to the manual state and the current frame. · v1\>v2  
> v3 v2 → v3 · Next · Manual value retention · Following Requests use the copied values until new values are given. · v2\>v3

## Frame start and sensor writes

In RkISP1, DelayedControls queues sensor controls sent by the image processing algorithm module, or IPA. Start with `PipelineHandlerRkISP1::createCamera`, which registers sensor-specific delays and connects the frame start signal to `DelayedControls::applyControls`.

For example, assume an imx219 exposure delay of two frames and a gain delay of one frame, and queue exposure 2000 and gain 200 after sequence 0 starts. The applyControls function writes exposure at sequence 1 and gain at sequence 2, so both are calculated to take effect at sequence 3.

This calculation assumes consecutive sequences and delays that match the actual sensor. It is not a device observation. Controls queued faster than frames can be applied later, and VBLANK is written separately before other values because it can affect the exposure range.

### Write and effect order of exposure 2000 and gain 200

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

[Frame timing and control response](#d3-vendor-control-delay)

## <a id="d17-history-read"></a>Sequence numbers and history limits

The control number frame\_ connects request processing with IPA calls, while `Request::sequence` records the order in which requests enter the camera queue. A device sequence comes with frame events and buffers, and a DelayedControls history index identifies a stored entry, so these numbers are not interchangeable.

Next, inspect statBufferReady and `imageBufferReady`. In the non-RAW path, history is looked up using the device sequence of an uncancelled statistics buffer; in the RAW path, it is looked up using the device sequence of an uncancelled image buffer. If the relevant buffer is cancelled, both the lookup and the processStats call are skipped. The get function does not read the sensor again, and the returned values are inputs to processStats rather than the source of exposure and gain metadata.

If a sequence is skipped, a pending write can be missed and history can differ from the last values requested from the sensor. Pushing the same control again makes it eligible for writing, but history and sensor values can also differ if setControls fails. History is a 16-entry ring buffer, so values are not guaranteed for sequences that are too old or have not yet been filled. Neither history nor metadata alone confirms the frame where the sensor actually applied it.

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

[RkISP1 completion after the image](#d11-why-request-remains)
