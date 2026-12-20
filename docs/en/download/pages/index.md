# libcamera at a Glance

Current edition · Human review pending

Suppose the same app uses a USB camera on a laptop and an image sensor connected to a board. What the app wants is a single preview video stream. But on the board, the sensor's output format must be set, and the link leading to the video processing unit must also be opened. If the app handles this entire process directly, the app changes every time the device changes.

libcamera is an open-source library that handles Linux camera devices through a common API. The app states the purpose of the video it wants, and a per-device pipeline handler turns that purpose into actual hardware configuration. Thanks to this, the app can open the camera and request configuration in the same sequence. Which resolution and output combinations are possible depends on the device.

### Product teams

Check device support and simultaneous output requirements.

[Review adoption criteria →](#d1-section-3)

### New developers

Follow a preview request through the code.

[Trace your first preview →](#d1-section-4)

## Overall Architecture

The Camera that the app sees does not necessarily match one-to-one with a single device on the board. Even when a sensor and an image signal processor (ISP) are separate, the app may see them as one camera. The entity that groups them together and registers them with the app is the PipelineHandler.

Arrows indicate the direction in which control is requested. They do not represent the path that video data travels or the order of function calls. The IPA on the right is the image processing algorithm module used depending on the pipeline.

```mermaid
flowchart TB
  A["Camera App"] --> C["Common API<br/>CameraManager · Camera"]
  G["GStreamer App"] --> S["libcamerasrc"]
  S --> C
  C --> P["PipelineHandler<br/>Per-Device Selection and Configuration"]
  P <-->|Statistics and Control Values| I["IPA<br/>Image Processing Algorithms"]
  P --> V["Media Controller · V4L2<br/>Link and Format Configuration"]
  V --> K["Linux Kernel Driver<br/>Sensor · ISP · Capture Device"]
```

**App and common API.** CameraManager provides the list of available cameras. After the app selects one, Camera becomes the point of contact for configuration and capture. The GStreamer app puts libcamerasrc into the pipeline to access this API.

**Per-device implementation.** PipelineHandler finds supported devices and registers cameras. In the configuration stage, it determines which outputs can be enabled together and applies settings to the device. In pipelines that use an IPA, the work of deciding control values such as exposure based on statistics is shared with the algorithm module.

**Kernel boundary.** The Media Controller is used to determine which devices are connected and to manage the links. Video formats and other parameters are set through the V4L2 interface. Even when a link is open, the formats expected by each side may mismatch. See [Format Propagation](https://ttolsun.github.io/libcamera-sdd/en/chapter-07.html) for why the two conditions are checked separately.

## Core Operation Flow

When the app requests a preview, it first checks whether the desired output is possible. If the size or format changed during validation, the app decides whether to accept the adjusted values. Errors can also occur in the step that applies the configuration.

```mermaid
flowchart TB
  A["Camera acquired successfully"] --> B["Create default Viewfinder configuration"]
  B -->|Return configuration| C["Specify desired size, then validate"]
  C -->|Invalid| D["Review requirements again"]
  C -->|Adjusted| E["Check changed size and format"]
  E -->|Not acceptable| D
  E -->|Accept| F["Call configure"]
  C -->|Valid| F
  F -->|Success| G["Move to buffer preparation stage"]
  F -->|Failure| H["Check return value and device settings"]
```

## <a id="d1-section-3"></a>Customer Adoption Review

For example, if a product needs preview and recording at the same time, it is not enough that each feature is supported separately. The two outputs must be **requested together as one configuration**. Splitting the review into the three steps below makes clear which team checks what.

| Review Item | Result to Verify | Related Chapters |
| --- | --- | --- |
| Device support | Camera is registered on the target board and the app can open it | [Device Discovery](https://ttolsun.github.io/libcamera-sdd/en/chapter-01.html) · Registration and Lifecycle |
| Simultaneous outputs | When two streams are requested, do the count, size, and pixel format match product requirements | [Stream Limits](https://ttolsun.github.io/libcamera-sdd/en/chapter-04.html) · Sensor Configuration |
| App integration | When the output conditions change at runtime in GStreamer, does the desired video continue to be delivered | Renegotiation · [Links and Formats](https://ttolsun.github.io/libcamera-sdd/en/chapter-07.html) |

Using the common API lets device-specific configuration code stay outside the app. When deciding on product adoption, also record the configuration returned by the board and the actual output together. The source analysis covered up to this point alone cannot guarantee frame rate, image quality, or support on a specific board.

## <a id="d1-section-4"></a>First Run for New Developers

Suppose the app requested a preview size of 1920 × 1080. The first values to check in the debugger are the size right after the request and the size after validation is complete.

1. Start CameraManager and check the camera list. If the list is empty, look in [Device Discovery and Acquisition](https://ttolsun.github.io/libcamera-sdd/en/chapter-01.html) and Factory and Handler Lifecycle for the conditions under which a device is selected and registered. If the camera is disconnected and plugged back in, see External Cameras and Buffer Ownership.
2. Acquire the camera and create a default configuration with the Viewfinder role. Specify the desired size and call validate(). See [Stream Candidates and Limits](https://ttolsun.github.io/libcamera-sdd/en/chapter-04.html) to learn how stream candidates are narrowed down.
3. If the result is Adjusted, re-read the changed values. For example, if the size was adjusted to 1280 × 720, the app must decide whether to accept that size. If Invalid, change the request combination. Compare against actual device settings in Sensor and Stream Configuration.
4. If the configuration is acceptable, check the return value of configure(). If it fails, trace links and formats separately in [Link and Format Negotiation](https://ttolsun.github.io/libcamera-sdd/en/chapter-07.html). If GStreamer proposed new conditions during runtime, GStreamer Renegotiation is the starting point.

### Code Entry Points

The same word 'acquire' targets different things depending on who calls it. While searching for a device, the handler securing a MediaDevice and the app obtaining the usage right for an already registered Camera are different stages.

| Observed Symptom | First File and Function to Open | What to Check Next |
| --- | --- | --- |
| Camera is not in the list | src/libcamera/camera_manager.cpp · CameraManager::start | Start from Factory and Registration and trace back to [Device Discovery](https://ttolsun.github.io/libcamera-sdd/en/chapter-01.html). |
| Listed but cannot be opened | src/libcamera/camera.cpp · Camera::acquire | Distinguish between the app's acquisition result and the failure in [Device Acquisition](https://ttolsun.github.io/libcamera-sdd/en/chapter-01.html). |
| Output size changes | src/libcamera/camera.cpp · Camera::generateConfiguration, Camera::configure | Compare [Stream Candidates](https://ttolsun.github.io/libcamera-sdd/en/chapter-04.html) and Sensor Configuration. |
| Resolution change rejected at runtime | src/gstreamer/gstlibcamerasrc.cpp · libcamerasrc | In GStreamer Renegotiation, distinguish the step that asks whether the change is allowed from the step that applies the change. |

## Scope of This Edition

This design document covers 23 chapters, from device discovery to the end of capture, based on source 9b18b4427c28. When using multiple outputs together, start with [Stream Candidates and Limits](https://ttolsun.github.io/libcamera-sdd/en/chapter-04.html); when requests pile up, start with [Queues and Completion Order](https://ttolsun.github.io/libcamera-sdd/en/chapter-11.html); when buffers are not returned, start with [Per-Request Ownership](https://ttolsun.github.io/libcamera-sdd/en/chapter-19.html).

The basis for the reading guide is Documentation/libcamera_architecture.rst and Documentation/guides/application-developer.rst in source 9b18b4427c28.

This edition includes the introduction and 6 of 23 chapters in English. The remaining translations are under review.
