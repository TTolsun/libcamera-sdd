# Glossary

Review copy

English translation · human review pending. Review states below refer to the Korean source.

**A collection of the meanings of the abbreviations and domain terms that appear in the documents.**

Click an underlined term in the body text to see its meaning right there. You can also search by term name in the document search.

Shortcuts: [A](#d1-term-abi) · [B](#d1-term-bayer-pattern) · [C](#d1-term-cache) · [D](#d1-term-d-phy) · [E](#d1-term-eacces) · [F](#d1-term-facing) · [G](#d1-term-범용-handler) · [H](#d1-term-hal) · [I](#d1-term-id) · [J](#d1-term-jea) · [K](#d1-term-커널) · [L](#d1-term-lc-compliance) · [M](#d1-term-매크로) · [N](#d1-term-ndebug) · [O](#d1-term-object) · [P](#d1-term-packing) · [Q](#d1-term-qbuf) · [R](#d1-term-raw) · [S](#d1-term-s_fmt) · [T](#d1-term-스레드) · [U](#d1-term-udev) · [V](#d1-term-v4l2) · [W](#d1-term-weak-reference) · [X](#d1-term-xdg_config_home) · [Y](#d1-term-yuv)

- <a id="d1-term-abi"></a>**ABI**: Application Binary Interface: the binary-level contract for function calls, data layout and symbol names between compiled programs and libraries.
- <a id="d1-term-acquisition-acquire"></a>**Acquisition (acquire)**: The stage in which you obtain the right to use a camera chosen from the list. A camera that is visible in the list has not thereby been acquired.
- <a id="d1-term-active-route"></a>**Active Route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- <a id="d1-term-activeformat"></a>**ActiveFormat**: This option makes a V4L2 Subdevice Format query or update target the active state. It reads or changes the active Format instead of the trial state selected by TryFormat.  
  Related · [TryFormat](#d1-term-tryformat) · [Format](#d1-term-형식)  
  Code · `V4L2Subdevice::setFormat`
- <a id="d1-term-adapter"></a>**Adapter**: A component that connects different interfaces or components so they can work together.
- <a id="d1-term-af"></a>**AF**: AF, short for Auto Focus, is the function that automatically adjusts focus so that the subject appears sharp.
- <a id="d1-term-agc"></a>**AGC**: An automatic exposure algorithm that sets exposure time and sensor gain to match the scene brightness. Exposure time is the time spent receiving light, and gain is a multiplier applied to the signal.
- <a id="d1-term-ai"></a>**AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- <a id="d1-term-algorithm"></a>**Algorithm**: A procedure for solving a problem or calculating a result. A libcamera image algorithm may calculate image quality settings suited to capture conditions.
- <a id="d1-term-analog-crop"></a>**Analog Crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- <a id="d1-term-android-프레임워크"></a>**Android Framework**: The system code that sits between apps and the HAL on Android. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- <a id="d1-term-api"></a>**API**: A defined interface through which a program requests and uses the functions of other software.
- <a id="d1-term-application"></a>**Application**: A program that performs tasks for a user. A camera application can capture or process images.
- <a id="d1-term-argument"></a>**Argument**: A value passed to a function when it is called.
- <a id="d1-term-assert"></a>**ASSERT**: A debug assertion macro that logs a Fatal message and aborts the process when its condition is false, but does not evaluate the condition in builds that define NDEBUG.  
  Related · [NDEBUG](#d1-term-ndebug) · [LOG](#d1-term-log)
- <a id="d1-term-awb"></a>**AWB**: Short for Auto White Balance, a function that automatically adjusts an image's color balance to suit the color of the lighting.
- <a id="d1-term-bayer-pattern"></a>**Bayer Pattern**: The order in which red, green, and blue pixels are arranged in a RAW sensor.
- <a id="d1-term-bgr888"></a>**BGR888**: A libcamera pixel format name that represents each pixel with 8 bits each of blue, green and red. The order in the name is the reverse of the byte order in memory, so it corresponds to the RGB format in GStreamer.
- <a id="d1-term-bind"></a>**bind**: Connecting a device to a Kernel driver. The Hotplug test uses this operation instead of physically plugging the camera back in.
- <a id="d1-term-binning"></a>**Binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- <a id="d1-term-bit-depth"></a>**Bit Depth**: The number of bits used to represent one pixel value.
- <a id="d1-term-bridge"></a>**Bridge**: An intermediate device placed between the Sensor and the video receiver that carries video data from one to the other. In Raspberry Pi configurations, several of them may be chained.
- <a id="d1-term-버퍼"></a>**Buffer**: A region of memory used to hold data. In capture, it provides space for image data. Do not assume that one Buffer always contains a whole image. Check what it stores and transfers for the chosen use and image format.  
  Related · [FrameBuffer](#d1-term-framebuffer) · [Fence](#d1-term-fence)  
  Code · `FrameBufferAllocator::allocate`
- <a id="d1-term-buffer-cache"></a>**Buffer Cache**: A data structure that records the association between a V4L2 buffer index and a dmabuf, and whether it is in use.
- <a id="d1-term-buffercount"></a>**bufferCount**: A configuration value giving the number of buffers to use for one stream.
- <a id="d1-term-byte"></a>**Byte**: A unit used to express data size or position. In a buffer, a plane's starting position or length can be expressed in bytes.
- <a id="d1-term-cache"></a>**Cache**: A place where information is kept for convenient reuse or lookup. A Buffer Cache records the dmabuf and usage status associated with each device buffer index.
- <a id="d1-term-callback"></a>**Callback**: A function registered in advance to be called when a state change occurs.
- <a id="d1-term-camera-list-snapshot"></a>**Camera List (Snapshot)**: A copy of the list as it was at the moment `cameras()` was called. It is like a photograph: if devices are added or removed later, the copy you already received does not change.
- <a id="d1-term-cameraconfiguration"></a>**CameraConfiguration**: CameraConfiguration holds StreamConfiguration objects in order and validates them together. If CameraConfiguration::validate returns Adjusted, check what changed before applying the configuration.  
  Related · [StreamConfiguration](#d1-term-streamconfiguration) · [CameraConfigured](#d1-term-cameraconfigured)  
  Code · `CameraConfiguration::validate`
- <a id="d1-term-cameraconfigured"></a>**CameraConfigured**: This internal state indicates that the Camera is configured and can be started. start proceeds from this state, and the Camera returns to it after stopping from the running state.  
  Related · [CameraRunning](#d1-term-camerarunning) · [CameraConfiguration](#d1-term-cameraconfiguration)  
  Code · `Camera::start`
- <a id="d1-term-cameramanager"></a>**CameraManager**: CameraManager is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.  
  Related · [CameraSession](#d1-term-camerasession) · [Pipeline Handler](#d1-term-pipeline-handler)  
  Code · `CameraManager::start`
- <a id="d1-term-camerarunning"></a>**CameraRunning**: This internal state indicates that the Camera's Pipeline has started. The Camera enters it when the Pipeline starts successfully during start, and stop begins the stopping procedure.  
  Related · [Capture](#d1-term-capture) · [Request](#d1-term-request)  
  Code · `Camera::start`
- <a id="d1-term-camerasensorhelper"></a>**CameraSensorHelper**: A component that converts between a sensor-specific gain code and the actual gain multiplier.
- <a id="d1-term-camerasession"></a>**CameraSession**: An object in the cam program that selects, acquires, and configures one camera. Choosing a camera from the list and obtaining the right to use it are separate steps. If an operation fails, check the error message to identify the step.  
  Related · [CameraManager](#d1-term-cameramanager) · [Request](#d1-term-request)  
  Code · `CameraSession::start`
- <a id="d1-term-camerastopping"></a>**CameraStopping**: This internal state indicates that a running Camera is being stopped. Once the Pipeline's stop operation finishes, the state changes to CameraConfigured.  
  Related · [CameraRunning](#d1-term-camerarunning) · [CameraConfigured](#d1-term-cameraconfigured)  
  Code · `Camera::stop`
- <a id="d1-term-candidate-path"></a>**Candidate Path**: A connection examined during path discovery. It does not mean the link is enabled or that data is flowing.
- <a id="d1-term-capture"></a>**Capture**: The act of receiving image data from a camera or similar device.
- <a id="d1-term-channel"></a>**Channel**: A path or unit used to distinguish, transmit, or process data.
- <a id="d1-term-class"></a>**Class**: A program construct that defines the data and behavior of objects.
- <a id="d1-term-color-space"></a>**Color Space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- <a id="d1-term-경쟁-링크"></a>**Competing Link**: Other links that are connected to devices on the path to be used but are not used by that path. Some devices cannot enable several links together, so these links must be disabled first.
- <a id="d1-term-constant"></a>**Constant**: A value used as fixed data that does not change.
- <a id="d1-term-constructor"></a>**Constructor**: A special function used to initialize an object when it is created.
- <a id="d1-term-control"></a>**Control**: A value used to represent or adjust camera behavior or capture settings.
- <a id="d1-term-controllist"></a>**ControlList**: This list associates Controls exposed by an object with their values. For a Request, use Controls supported by its Camera; adding unsupported entries results in undefined behavior.  
  Related · [Control](#d1-term-control) · [Request](#d1-term-request)  
  Code · `Request::controls`
- <a id="d1-term-cpu"></a>**CPU**: The central processing unit that executes a computer program's instructions.
- <a id="d1-term-crop"></a>**CROP**: CROP is the current rectangular area selected from a sensor’s full pixel array, which is queried from the driver during RAW sensor initialization.
- <a id="d1-term-crossbar"></a>**Crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- <a id="d1-term-csc"></a>**CSC**: Color space conversion. Here it relates to the flag that requests a color space setting on a source pad.
- <a id="d1-term-csi"></a>**CSI**: CSI is a camera serial interface that carries video signals from a camera sensor to a receiver.
- <a id="d1-term-d-phy"></a>**D-PHY**: A physical layer standard for exchanging video signals between a camera and a chip. It is one of several physical layers defined by MIPI.
- <a id="d1-term-deadlock"></a>**Deadlock**: A state in which two or more execution flows each wait for the other's work to finish and cannot proceed.
- <a id="d1-term-debug"></a>**DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- <a id="d1-term-전용-handler"></a>**Dedicated Handler**: A pipeline handler made separately for a specific hardware platform. It is listed with its target platform in the support list of the official documentation.
- <a id="d1-term-deferred-deletion"></a>**Deferred Deletion**: A method that does not delete an object immediately, but requests that its owning thread delete it later.
- <a id="d1-term-delayedcontrols"></a>**DelayedControls**: This Class helps handle Sensor Controls whose effects are delayed. It considers control delays and Frame starts when managing the relationship between settings and Frames.  
  Related · [Control](#d1-term-control) · [Frame](#d1-term-frame)  
  Code · `DelayedControls`
- <a id="d1-term-의존-노드"></a>**Dependency Node**: A device node that must be ready before a media device is used. Each component of a media device may have a corresponding node, and if any node does not exist yet, libcamera postpones adding that media device.
- <a id="d1-term-descriptor"></a>**Descriptor**: A value or structure used to describe an object or resource, or to refer to a resource.
- <a id="d1-term-destructor"></a>**Destructor**: A special function used for cleanup when an object's lifetime ends.
- <a id="d1-term-device-lock"></a>**Device Lock**: A lock taken while a camera is in use to prevent other libcamera processes from using it. It is effective among participants that follow the same scheme.
- <a id="d1-term-device-node"></a>**Device Node**: A device access point provided by the operating system so that an entity can be opened and used.
- <a id="d1-term-devicematch"></a>**DeviceMatch**: A search condition that describes the wanted media device by driver name and entity conditions.
- <a id="d1-term-dewarper"></a>**Dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- <a id="d1-term-digital-crop"></a>**Digital Crop**: Digital Crop selects a portion of image data.
- <a id="d1-term-dma"></a>**DMA**: Direct Memory Access: a way for devices to transfer data to or from memory with minimal CPU involvement. The CPU debayer measurement includes DMA synchronization.
- <a id="d1-term-dmabuf"></a>**DMA-BUF**: A dmabuf is a Linux Buffer Object that lets devices and Processes share the same Memory through a File Descriptor. Distinguish between exporting a Buffer created by a device and importing an existing dmabuf.  
  Related · [FrameBuffer::Plane](#d1-term-framebuffer-plane) · [File Descriptor](#d1-term-파일-디스크립터)  
  Code · `FrameBuffer::Plane`
- <a id="d1-term-dng"></a>**DNG**: Digital Negative: a TIFF-based raw image file format published by Adobe that stores raw sensor data and the metadata needed to interpret it.
- <a id="d1-term-dqbuf"></a>**DQBUF**: DQBUF is the call an app uses to get back information about a finished video buffer.
- <a id="d1-term-driver"></a>**Driver**: Software that controls a hardware device in the operating system. libcamera requests or registers buffers with drivers to exchange data with video devices.
- <a id="d1-term-dup"></a>**dup**: dup is a call that creates a new fd referring to the same already open item.
- <a id="d1-term-dw100"></a>**DW100**: The model name of a hardware unit used to correct image shapes that a lens has bent or distorted.
- <a id="d1-term-eacces"></a>**EACCES**: Camera::queueRequest returns -EACCES without queuing the Request when the camera is not in the Running state. It checks for disconnection first, however, and returns -ENODEV if the camera is disconnected.  
  Related · [ENODEV](#d1-term-enodev) · [CameraRunning](#d1-term-camerarunning)  
  Code · `Camera::queueRequest`
- <a id="d1-term-eagain"></a>**EAGAIN**: EAGAIN is an error that DQBUF can return on a nonblocking device when no frame is ready yet.
- <a id="d1-term-ebusy"></a>**EBUSY**: EBUSY is an error returned when a request cannot be handled in the current state. In the Android camera open path, it is passed up from a lower layer when the camera is not in the Available state or PipelineHandler fails to acquire the camera. In the V4L2 compatibility layer, for example, it can be returned when a file without buffer control calls QBUF, when S_FMT is called while a file with higher priority exists, or when REQBUFS with count 0 is called while mappings or streaming remain.
- <a id="d1-term-eexist"></a>**EEXIST**: An error code used to reject an operation because an item already exists.
- <a id="d1-term-egl"></a>**EGL**: An interface connecting graphics processing with the display environment. Here it relates to the GPU debayer path; actual use must be verified even when EGL is supported.
- <a id="d1-term-einval"></a>**EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- <a id="d1-term-elf"></a>**ELF**: Short for Executable and Linkable Format, the file format Linux uses for executables and shared objects. Before running an IPA module, libcamera reads the ipaModuleInfo symbol from this format to check its identification data.
- <a id="d1-term-encoded"></a>**ENCODED**: A GstVideoFormat value for compressed video whose pixel layout is not directly described. In this chapter, no video pool for copying is created for an ENCODED format, even if the strides differ.
- <a id="d1-term-enobufs"></a>**ENOBUFS**: An error code meaning that there is not enough buffer space. In the request submission step of this chapter, it is returned as a negative value when a buffer cannot be obtained from a pool and the request is not submitted. Completed request processing also uses it to mean that there is no further completed request ready to process.
- <a id="d1-term-enodev"></a>**ENODEV**: In Camera::queueRequest, -ENODEV is returned when the camera is disconnected. The function checks for disconnection before checking the Running state, so first check the camera connection when you receive this error.  
  Related · [EACCES](#d1-term-eacces) · [Hotplug](#d1-term-hotplug)  
  Code · `Camera::queueRequest`
- <a id="d1-term-enoent"></a>**ENOENT**: ENOENT is an error code indicating that something required could not be found or obtained. It is returned when a request has no matching buffer, when there is no buffer cache or free buffer index, and when RkISP1CameraData::loadIPA receives no IPA proxy.
- <a id="d1-term-enolink"></a>**ENOLINK**: The negative error value that `MediaPipeline::init` returns when it finds no path to the target device.
- <a id="d1-term-enomem"></a>**ENOMEM**: An error code indicating that the required memory or buffers could not be obtained.
- <a id="d1-term-enotty"></a>**ENOTTY**: ENOTTY is the error the compatibility layer returns for an ioctl request it does not support.
- <a id="d1-term-enuminput"></a>**ENUMINPUT**: In this compatibility layer, ENUMINPUT (VIDIOC_ENUMINPUT) reports only one input, at index 0, with the camera type (V4L2_INPUT_TYPE_CAMERA) and the QUERYCAP card value as its name, and fails with EINVAL for any other index.
- <a id="d1-term-환경-변수"></a>**Environment Variable**: A setting passed to a program as a name and a value when the program is run.
- <a id="d1-term-error"></a>**ERROR**: The ERROR flag marks a returned buffer whose frame has an error and should not be used as a good result.
- <a id="d1-term-eshutdown"></a>**ESHUTDOWN**: An error code indicating that an operation was requested on a target that is stopping.
- <a id="d1-term-eusers"></a>**EUSERS**: EUSERS is what the Android open entry point returns in place of EBUSY, and it does not prove that another process is using the camera.
- <a id="d1-term-이벤트-루프"></a>**Event Loop**: An Event Loop repeatedly takes and processes Events and Messages arriving on a Thread. Deferred deletions assigned to that Thread are not processed automatically while its Event Loop is stopped, so check the shutdown order.  
  Related · [Thread](#d1-term-스레드) · [Deferred Deletion](#d1-term-deferred-deletion)  
  Code · `Thread::exec`
- <a id="d1-term-eventfd"></a>**eventfd**: A Linux fd that produces a read event when a value is written to it. Tests use it as a stand-in for a fence.
- <a id="d1-term-exdev"></a>**EXDEV**: EXDEV is an error code indicating here that a Request was submitted to a Camera other than the one that created it.  
  Related · [Request](#d1-term-request) · [EACCES](#d1-term-eacces)  
  Code · `Camera::queueRequest`
- <a id="d1-term-종료-코드"></a>**Exit Code**: A number that a program returns when it ends. Usually, 0 means that it finished without an error.
- <a id="d1-term-expbuf"></a>**EXPBUF**: EXPBUF is a call that asks for a separate fd so a video buffer can be shared with another component.
- <a id="d1-term-export"></a>**Export**: The operation that exports buffers created by the device as dmabufs so that they can be used elsewhere.
- <a id="d1-term-external"></a>**EXTERNAL**: A facing value indicating that a camera is classified as attached outside the device rather than on its front or back.
- <a id="d1-term-facing"></a>**Facing**: A value indicating whether a camera is reported as front, back, or external.
- <a id="d1-term-factory"></a>**Factory**: An object responsible for creating other objects. In libcamera, registered factories are used to create Pipeline Handlers for devices.
- <a id="d1-term-factory-registration"></a>**Factory Registration**: The state of being on the roster of handlers that can be created. Being on the roster does not mean that a device for the handler has been found.
- <a id="d1-term-fd"></a>**fd**: An fd is a number a program uses to refer to an open file or device.
- <a id="d1-term-fence"></a>**Fence**: A Fence is an Object that wraps a File Descriptor carrying a signal that earlier work has finished. Request::addBuffer() can return -EEXIST when a Fence is already present, so check for one before registering the Buffer again.  
  Related · [ReuseBuffers](#d1-term-reusebuffers) · [FrameBuffer](#d1-term-framebuffer)  
  Code · `Request::addBuffer`
- <a id="d1-term-화각"></a>**Field of View**: Field of View is the extent of the scene a camera captures at one time. The same output size can cover a different area of the scene if a different part of the Sensor is read, so do not judge the captured view by Resolution alone.  
  Related · [Digital Crop](#d1-term-digital-crop) · [Sensor](#d1-term-센서)  
  Code · `SensorConfiguration`
- <a id="d1-term-파일-디스크립터"></a>**File Descriptor**: A File Descriptor is a number referring to a file or device opened by a program. When sharing a dmabuf or passing an already opened device, check what the File Descriptor refers to.  
  Related · [DMA-BUF](#d1-term-dmabuf) · [Fence](#d1-term-fence)  
  Code · `UniqueFD`
- <a id="d1-term-flag"></a>**Flag**: A value or indicator that represents a state or selection.
- <a id="d1-term-flip"></a>**Flip**: Flipping the image horizontally or vertically. Depending on the sensor, this can change the Bayer order.
- <a id="d1-term-형식"></a>**Format**: The size and data representation that must match when devices exchange images. The formats of two connected pads must match before images can flow between them.
- <a id="d1-term-포매터"></a>**Formatter**: A device that adjusts the format of pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- <a id="d1-term-fourcc"></a>**FourCC**: A code that identifies a pixel format with four characters.
- <a id="d1-term-frame"></a>**Frame**: A single image captured by a camera. A sequence of frames forms video.
- <a id="d1-term-frame-completion"></a>**Frame Completion**: The state in which one requested image has finished processing and has been returned to the program.
- <a id="d1-term-frame-length"></a>**Frame Length**: The total length of one frame, in lines. It is the sum of the output height and VBLANK.
- <a id="d1-term-frame-rate"></a>**Frame Rate**: The number of frames captured or delivered per second.
- <a id="d1-term-framebuffer"></a>**FrameBuffer**: An object that records the layout of storage regions for one image and the capture result information called Metadata. The storage regions are described by FrameBuffer::Plane. Check the storage layout and capture result separately because they describe different things.  
  Related · [FrameBuffer::Plane](#d1-term-framebuffer-plane) · [FrameMetadata](#d1-term-framemetadata) · [Fence](#d1-term-fence)  
  Code · `FrameBuffer::planes`
- <a id="d1-term-framebuffer-plane"></a>**FrameBuffer::Plane**: FrameBuffer::Plane describes the storage region for one Plane of a Frame using a dmabuf File Descriptor, an Offset, and a Length. When multiple Planes share a dmabuf, their Offsets must differ and the regions defined by their Offsets and Lengths must not overlap.  
  Related · [FrameMetadata::Plane](#d1-term-framemetadata-plane) · [DMA-BUF](#d1-term-dmabuf)  
  Code · `FrameBuffer::planes`
- <a id="d1-term-framebufferallocator"></a>**FrameBufferAllocator**: An optional allocator that creates buffers through the camera when it is difficult for the application to obtain buffers elsewhere.
- <a id="d1-term-framecancelled"></a>**FrameCancelled**: This FrameMetadata status indicates that capture stopped before the Frame completed. The image data and all Metadata fields except status are invalid.  
  Related · [FrameMetadata](#d1-term-framemetadata) · [Frame](#d1-term-frame)  
  Code · `FrameMetadata`
- <a id="d1-term-frameerror"></a>**FrameError**: This FrameMetadata status indicates that Frame data is partly or fully corrupted, missing, or otherwise invalid. The status, sequence, and timestamp fields are valid, but other Metadata fields may be invalid.  
  Related · [FrameMetadata](#d1-term-framemetadata) · [Frame](#d1-term-frame)  
  Code · `FrameMetadata`
- <a id="d1-term-framemetadata"></a>**FrameMetadata**: FrameMetadata holds a Buffer's completion status, sequence number, timestamp, and Bytes used per Plane. Do not judge a Frame's validity from the Request status alone; check the FrameMetadata status too.  
  Related · [FrameSuccess](#d1-term-framesuccess) · [FrameError](#d1-term-frameerror) · [FrameCancelled](#d1-term-framecancelled) · [FrameStartup](#d1-term-framestartup)  
  Code · `FrameBuffer::metadata`
- <a id="d1-term-framemetadata-plane"></a>**FrameMetadata::Plane**: The bytesused field in FrameMetadata::Plane counts the Bytes occupied by a Plane's data, including Line Padding, and can vary between Frames in a compressed Format. Distinguish it from FrameBuffer::Plane, which describes the storage region, and check both whether the field is valid for the FrameMetadata status and whether the FrameBuffer has been reused or deleted.  
  Related · [FrameBuffer::Plane](#d1-term-framebuffer-plane) · [FrameMetadata](#d1-term-framemetadata)  
  Code · `FrameMetadata::planes`
- <a id="d1-term-framestartup"></a>**FrameStartup**: This FrameMetadata status indicates that the Frame was captured while the IPA was in a cold-start or reset phase. All Metadata fields are valid, but applications are advised not to consume the Frame because of its image quality.  
  Related · [FrameMetadata](#d1-term-framemetadata) · [IPA](#d1-term-ipa)  
  Code · `FrameMetadata`
- <a id="d1-term-framesuccess"></a>**FrameSuccess**: This FrameMetadata status indicates that the Frame was captured successfully and contains valid data. All FrameMetadata fields are valid in this state.  
  Related · [FrameMetadata](#d1-term-framemetadata) · [Frame](#d1-term-frame)  
  Code · `FrameMetadata`
- <a id="d1-term-framework"></a>**Framework**: A foundation that provides common functionality and structure for building or running software.
- <a id="d1-term-function"></a>**Function**: A named block of code that performs a specific task.
- <a id="d1-term-범용-handler"></a>**Generic Handler**: A pipeline handler that is not for one specific platform, but handles multiple devices that can be treated in the same way, such as USB cameras.
- <a id="d1-term-globalconfiguration"></a>**GlobalConfiguration**: This component reads and manages global libcamera settings, looking for a configuration file in the user location first. It uses only the first file found without merging, and a nonempty Environment Variable for a particular setting can override the file's value.  
  Related · [Environment Variable](#d1-term-환경-변수) · [Preferred Pipeline List](#d1-term-preferred-pipeline-list)  
  Code · `GlobalConfiguration`
- <a id="d1-term-gpu"></a>**GPU**: Graphics Processing Unit: a device that processes many pieces of data in parallel, such as image data. It can perform debayering here, but a gpu setting alone does not prove it was used.
- <a id="d1-term-graph"></a>**Graph**: A structure representing elements and the connections between them.
- <a id="d1-term-hal"></a>**HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- <a id="d1-term-handler"></a>**Handler**: An object responsible for handling a particular device or task. For example, a Pipeline Handler handles device-specific camera operations.
- <a id="d1-term-hardware"></a>**Hardware**: The physical devices that make up a computer or camera.
- <a id="d1-term-하드웨어-리비전"></a>**Hardware Revision**: A value that indicates the hardware version. It is read from the media device, and the format of the value differs from driver to driver.
- <a id="d1-term-hblank"></a>**HBLANK**: The horizontal blanking added after the visible pixels in one line.
- <a id="d1-term-home"></a>**HOME**: An environment variable containing the user's home directory path. Here, HOME/.config is used to look for user configuration when XDG_CONFIG_HOME is undefined.
- <a id="d1-term-hotplug"></a>**Hotplug**: Connecting or disconnecting a device while the system is running.
- <a id="d1-term-id"></a>**ID**: A name or number assigned to distinguish one particular item from others.
- <a id="d1-term-immutable-link"></a>**Immutable Link**: A link whose enabled state cannot be changed from user space.  
  Related · [MEDIA_LNK_FL_ENABLED](#d1-term-media_lnk_fl_enabled)
- <a id="d1-term-import"></a>**Import**: The operation that prepares buffer management so that the device can receive and use existing dmabufs.
- <a id="d1-term-index"></a>**Index**: A number used to identify an item among others. A Buffer Cache uses device buffer indices to manage associated dmabufs and usage status.
- <a id="d1-term-info"></a>**INFO**: A log level for general operational information. Here, Benchmark:INFO specifies the INFO level for the Benchmark category; unlike HOME, it is not an environment variable containing a directory path.
- <a id="d1-term-상속"></a>**Inheritance**: A C++ method of creating a new class that inherits the functionality of an existing class.
- <a id="d1-term-inode"></a>**inode**: A number that identifies a file object. It is used when comparing whether different fds refer to the same object.
- <a id="d1-term-instance"></a>**Instance**: An individual occurrence of a program or object created to run or be used. Multiple libcamera instances may try to access the same device, so device access rights are checked.
- <a id="d1-term-interface"></a>**Interface**: A defined boundary through which components use functions or exchange information.
- <a id="d1-term-내부-pipe"></a>**Internal Pipe**: In RkISP1, the set of devices and links that video data passes through from the Sensor to the ISP. The pipeline handler propagates the Format set on the Sensor along this path to the ISP.
- <a id="d1-term-ioctl"></a>**ioctl**: ioctl is a call a program uses to send setup or control requests to a device.
- <a id="d1-term-ipa"></a>**IPA**: A software component that uses image statistics from the camera to calculate image quality settings such as exposure and color. Image processing algorithms perform these calculations. Distinguish its role from the ISP, which turns raw image data into images through processing such as color correction and noise reduction.
- <a id="d1-term-ipu3"></a>**IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- <a id="d1-term-ipu6"></a>**IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- <a id="d1-term-isi"></a>**ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- <a id="d1-term-isi-채널"></a>**ISI Channel**: A hardware unit inside the ISI that processes video input. The ISI on i.MX8MP has two of them.
- <a id="d1-term-isp"></a>**ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- <a id="d1-term-jea"></a>**JEA**: The CrOS path that EncoderJea uses for JPEG encoding in ChromeOS builds. EncoderJea calls cros::JpegCompressor.
- <a id="d1-term-jpeg"></a>**JPEG**: A compressed image format. In this chapter, it is the still-image output that post-processing encodes from a captured source into the Android destination buffer.
- <a id="d1-term-커널"></a>**Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- <a id="d1-term-lc-compliance"></a>**lc-compliance**: A libcamera command-line program that tests whether a camera behaves as libcamera expects.
- <a id="d1-term-libcamera"></a>**libcamera**: An open source software library for handling cameras with complex structures on Linux, Android, and ChromeOS. It lets a program find cameras and request capture, while the appropriate Pipeline Handler manages the image processing path for the device.
- <a id="d1-term-libcamera_log_levels"></a>**LIBCAMERA_LOG_LEVELS**: This Environment Variable sets libcamera Log levels by category. Specifying categories and levels lets you select detailed Logs for troubleshooting.  
  Related · [Environment Variable](#d1-term-환경-변수) · [DEBUG](#d1-term-debug)
- <a id="d1-term-libcamerify"></a>**libcamerify**: libcamerify is a script that runs an app with the V4L2 compatibility layer preloaded.
- <a id="d1-term-library"></a>**Library**: Software that provides reusable functionality to other programs.
- <a id="d1-term-line-length"></a>**Line Length**: The length of one line as processed by the sensor, in pixels. It is the sum of the output width and HBLANK.
- <a id="d1-term-linux"></a>**Linux**: An operating system kernel that manages a computer's devices and resources.
- <a id="d1-term-lockf"></a>**lockf**: A function that places or releases a lock on a file or device. libcamera uses it to prevent multiple libcamera instances from using the same media device together.
- <a id="d1-term-log"></a>**LOG**: A macro that records a message at a given severity, where Fatal severity aborts the process regardless of whether NDEBUG is defined, unlike a debug assertion.  
  Related · [ASSERT](#d1-term-assert) · [NDEBUG](#d1-term-ndebug)
- <a id="d1-term-매크로"></a>**Macro**: A name that expands into tokens according to its definition during preprocessing. Macros are used in C and C++ and can represent values or code fragments, or accept arguments.
- <a id="d1-term-main-path-self-path"></a>**Main Path / Self Path**: The two output paths of the rkisp1 ISP; the formats and sizes each can accept may differ.
- <a id="d1-term-mapping"></a>**Mapping**: Connecting a Buffer so that a program or an output device can use it. For example, when cam saves to a file, it maps the Buffer to a memory address of the program so that its contents can be read.
- <a id="d1-term-match"></a>**match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- <a id="d1-term-media-bus-code"></a>**Media Bus Code**: A value representing the data format exchanged between a sensor and hardware blocks.
- <a id="d1-term-media-device"></a>**Media Device**: A Linux device that exposes media components and their connections.
- <a id="d1-term-media-entity"></a>**Media Entity**: A building block of the graph of a media device.
- <a id="d1-term-media-graph"></a>**Media Graph**: A graph showing how the devices, pads and links that make up a camera are connected.
- <a id="d1-term-media-link"></a>**Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- <a id="d1-term-media_lnk_fl_enabled"></a>**MEDIA_LNK_FL_ENABLED**: This Flag indicates that a Media Link is enabled. It can be checked when configuring an image path to see whether the Link is active.  
  Related · [Media Link](#d1-term-media-link) · [Flag](#d1-term-flag)  
  Code · `MediaLink::setEnabled`
- <a id="d1-term-mediadevice"></a>**MediaDevice**: An object that represents one kernel media device inside libcamera.
- <a id="d1-term-memory"></a>**Memory**: Space where programs and devices store data and values needed for their work. Video buffer memory holds image data and can be shared between devices and processes through dmabuf.
- <a id="d1-term-meson"></a>**Meson**: A build tool that configures how source code is turned into executables and libraries. libcamera uses this tool to build and to run tests.
- <a id="d1-term-message"></a>**Message**: Information passed between programs or components.
- <a id="d1-term-metadata"></a>**Metadata**: Information associated with image data, rather than the image data itself. It can include capture time or a frame's processing status.
- <a id="d1-term-mipi"></a>**MIPI**: An industry organization that defines connection standards between components of mobile devices, such as cameras and displays. The name is also used to refer to the standards it defines.
- <a id="d1-term-mmap"></a>**MMAP**: A memory method that uses buffers allocated by the V4L2 driver.
- <a id="d1-term-mode"></a>**Mode**: A set of conditions or a way in which a device or program operates.
- <a id="d1-term-module"></a>**Module**: A software component organized around a particular function.
- <a id="d1-term-mutex"></a>**Mutex**: A synchronization mechanism that prevents multiple threads from accessing a protected resource simultaneously.
- <a id="d1-term-ndebug"></a>**NDEBUG**: A build macro that, when defined, disables ASSERT debug checks but does not disable the Fatal abort behavior of LOG.  
  Related · [ASSERT](#d1-term-assert) · [LOG](#d1-term-log)
- <a id="d1-term-node"></a>**Node**: An element in a graph of connections. A device node can also mean an operating system access point for a device.
- <a id="d1-term-not_present"></a>**NOT_PRESENT**: A status value that tells the framework a camera is gone.
- <a id="d1-term-null"></a>**null**: An expression indicating the absence of a value or reference.
- <a id="d1-term-nv12"></a>**NV12**: This YUV 4:2:0 Pixel Format divides luminance and interleaved Cb and Cr chroma into two logical Planes. Chroma is subsampled horizontally and vertically, and the Planes' storage arrangement in the actual Buffer must be checked separately.  
  Related · [Pixel Format](#d1-term-pixel-format) · [YUV](#d1-term-yuv)  
  Code · `StreamConfiguration`
- <a id="d1-term-nxp"></a>**NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- <a id="d1-term-object"></a>**Object**: A program component that combines data with operations on that data. For example, a video device object represents a V4L2 video device.
- <a id="d1-term-offset"></a>**Offset**: The distance from a reference position to a particular position, usually expressed in bytes for a buffer.
- <a id="d1-term-ok"></a>**OK**: The Android result buffer status CAMERA3_BUFFER_STATUS_OK. It means the adapter recorded the buffer as successful, not that its data is guaranteed to be intact.
- <a id="d1-term-open-source"></a>**Open Source**: An approach that makes source code available for use and modification under a license.
- <a id="d1-term-packing"></a>**Packing**: The way pixel values are stored in memory. There is a method that stores bits contiguously without gaps, a method that stores them compressed, and a method that does not pack them together. Even with the same bit depth, the data layout differs if this method differs.
- <a id="d1-term-pad"></a>**Pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- <a id="d1-term-parameter"></a>**Parameter**: A value that describes an operating condition or setting.
- <a id="d1-term-params"></a>**params**: A device node that passes processing settings to the ISP of RkISP1.
- <a id="d1-term-params-block"></a>**Params Block**: A group of processing settings passed to the ISP of RkISP1, divided by function. The kinds of groups the driver supports can differ.
- <a id="d1-term-pipe"></a>**Pipe**: A channel that carries data from one place to another.
- <a id="d1-term-pipeline"></a>**Pipeline**: The flow of image data from a sensor through devices that process and deliver it. In libcamera, a Pipeline Handler manages this flow for a particular device.
- <a id="d1-term-pipeline-handler"></a>**Pipeline Handler**: An object that manages the image processing path, or Pipeline, for a device type. It finds devices, builds a camera from them, and handles device-specific operations. To investigate behavior, start with the Handler responsible for the device. For example, PipelineHandlerUVC handles UVC cameras.  
  Related · [Factory Registration](#d1-term-factory-registration) · [REGISTER_PIPELINE_HANDLER](#d1-term-register_pipeline_handler)  
  Code · `PipelineHandler::match`
- <a id="d1-term-pisp"></a>**PiSP**: The name of the image processing hardware used in Raspberry Pi 5. libcamera handles it with a pipeline handler separate from the one for the VC4 family.
- <a id="d1-term-pixel"></a>**Pixel**: A small unit of an image that represents color or brightness at a position.
- <a id="d1-term-pixel-array"></a>**Pixel Array**: The grid of all pixels placed on the sensor. It also includes pixels that are not used for the image.
- <a id="d1-term-pixel-format"></a>**Pixel Format**: A Pixel Format describes how an image's Pixel values are represented as data. It affects how color components are arranged in Buffer Planes, so do not assume a Memory layout from the image size alone.  
  Related · [YUYV](#d1-term-yuyv) · [NV12](#d1-term-nv12)  
  Code · `StreamConfiguration`
- <a id="d1-term-pixel-rate"></a>**Pixel Rate**: The number of pixels per second used to calculate sensor output timing.
- <a id="d1-term-plane"></a>**Plane**: A part distinguished when image data is divided for representation or storage. Depending on the image format, brightness and color components may be divided into separate logical Planes. Check the layout of the storage regions in the actual Buffer separately.
- <a id="d1-term-플랫폼"></a>**Platform**: A term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- <a id="d1-term-pointer"></a>**Pointer**: A value that points to an object in memory. A null Stream pointer, for example, points to no object.
- <a id="d1-term-ppm"></a>**PPM**: Portable Pixmap: a simple color image file format that stores RGB pixel values after a short text header.
- <a id="d1-term-preferred-pipeline-list"></a>**Preferred Pipeline List**: A setting that defines the names and order of the handlers to try. If it has a value, handlers outside the list are not tried.
- <a id="d1-term-present"></a>**PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- <a id="d1-term-프로세스"></a>**Process**: A single running program. If you run the same program twice, there are also two processes.
- <a id="d1-term-qbuf"></a>**QBUF**: A V4L2 operation that queues a Buffer, which the compatibility layer attaches to a Request and either submits immediately or holds until streaming starts.  
  Related · [V4L2](#d1-term-v4l2) · [STREAMON](#d1-term-streamon)
- <a id="d1-term-querybuf"></a>**QUERYBUF**: QUERYBUF is a call that reports a buffer's length, offset, and state.
- <a id="d1-term-querycap"></a>**QUERYCAP**: QUERYCAP is a call that reports a device's driver name and capabilities.
- <a id="d1-term-queryctrl"></a>**QUERYCTRL**: QUERYCTRL (VIDIOC_QUERYCTRL) is the V4L2 ioctl for querying control information, but it is not on this compatibility layer's supported list, so calling it on a camera fd opened through the layer fails with ENOTTY.
- <a id="d1-term-queue"></a>**Queue**: A collection of items waiting to be processed. For example, a buffer queued to a device can be used to process image data.
- <a id="d1-term-queueing"></a>**Queueing**: The act of placing an item in a queue for processing.
- <a id="d1-term-raw"></a>**RAW**: RAW is image data from a Sensor before it is processed into a finished image format. Depending on the Sensor, it may contain Bayer or monochrome data.
- <a id="d1-term-reentrancy"></a>**Reentrancy**: Reentrancy occurs when execution enters the same Function or another Function of the same Object before an earlier operation has finished. For example, if CameraHalManager calls a Callback while holding a Mutex and the Callback calls open or getCameraInfo on the same Manager, it can deadlock while waiting for that Mutex.  
  Related · [Mutex](#d1-term-mutex) · [Deadlock](#d1-term-deadlock) · [Callback](#d1-term-callback)  
  Code · `CameraHalManager::open`
- <a id="d1-term-register"></a>**Register**: A small hardware storage location that holds a device setting or status value.
- <a id="d1-term-register_pipeline_handler"></a>**REGISTER_PIPELINE_HANDLER**: This Macro registers a Pipeline Handler implementation with libcamera. Registering a new implementation adds its creation Factory to the list.  
  Related · [Pipeline Handler](#d1-term-pipeline-handler) · [Factory Registration](#d1-term-factory-registration)  
  Code · `PipelineHandler`
- <a id="d1-term-정규식"></a>**Regular Expression**: A notation that uses symbols to describe the shape of the strings you want to find.
- <a id="d1-term-release-release"></a>**Release (release)**: The stage in which the acquired right of use is handed back.
- <a id="d1-term-reqbufs"></a>**REQBUFS**: REQBUFS is a call that requests video buffers, or asks to release them when the count is zero.
- <a id="d1-term-request"></a>**Request**: A unit of work submitted to a camera containing Buffers for capture and Control values for capture settings. The Buffers provide space for the resulting image data. A return value of 0 from Camera::queueRequest means submission succeeded, not that capture has finished. Check the completed Request and the status of each Frame separately.  
  Related · [Stream](#d1-term-stream) · [FrameBuffer](#d1-term-framebuffer) · [RequestComplete](#d1-term-requestcomplete) · [RequestCancelled](#d1-term-requestcancelled)  
  Code · `Camera::queueRequest`
- <a id="d1-term-requestcancelled"></a>**RequestCancelled**: This status indicates that a Request completed after being cancelled because capture stopped. If any associated Buffer was cancelled, the completed Request receives this status instead of RequestComplete.  
  Related · [RequestComplete](#d1-term-requestcomplete) · [FrameCancelled](#d1-term-framecancelled)  
  Code · `Request::status`
- <a id="d1-term-requestcomplete"></a>**RequestComplete**: This status indicates that Request processing completed without a cancelled Buffer. It does not guarantee valid image data, so the status of each Frame must be checked.  
  Related · [FrameMetadata](#d1-term-framemetadata) · [FrameError](#d1-term-frameerror)  
  Code · `Request::status`
- <a id="d1-term-requeueing"></a>**Requeueing**: The act of placing a processed item back in a queue for reuse.
- <a id="d1-term-resizer"></a>**Resizer**: A device on an output path of RkISP1 that crops or resizes the video sent by the ISP. It sits in front of the video node that receives the video. Some chips, such as i.MX8MP, do not support cropping here.
- <a id="d1-term-resolution"></a>**Resolution**: The width and height of an image expressed in pixels.
- <a id="d1-term-자원-비용"></a>**Resource Cost**: An estimate, from 0 to 100, of how much of the shared hardware is taken up when a camera is used. A larger value means more use. The HAL reports it for each camera. If the sum for cameras that are not reported as conflicting devices is 100 or less, Android considers that they can be opened at the same time.
- <a id="d1-term-reusebuffers"></a>**ReuseBuffers**: This option retains Buffers previously added with addBuffer() when reusing a Request. Fences are not reused and may remain attached to Buffers after cancellation, so this option should not be used when Fences are used.  
  Related · [Request](#d1-term-request) · [Fence](#d1-term-fence)  
  Code · `Request::reuse`
- <a id="d1-term-rgb"></a>**RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- <a id="d1-term-rk3399"></a>**RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- <a id="d1-term-rkisp1"></a>**RkISP1**: The name of the ISP found in, for example, some Rockchip chips, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- <a id="d1-term-root-권한"></a>**Root Privileges**: The highest administrator privilege on Linux, which can change every setting and device on the system.
- <a id="d1-term-route"></a>**Route**: A configuration that connects a stream on a sink pad to a stream on a source pad within a subdevice. A route configured for use is called an active route.
- <a id="d1-term-s_fmt"></a>**S_FMT**: A V4L2 operation that sets the video format, which the compatibility layer checks and then applies through the Camera configure() function.  
  Related · [V4L2](#d1-term-v4l2) · [Format](#d1-term-형식)
- <a id="d1-term-scalercropmaximum"></a>**ScalerCropMaximum**: This Camera property describes the maximum rectangle in the Sensor's active pixel array that can be used for controls::ScalerCrop. It is valid only after successful Camera configuration and may change when a new configuration is applied.  
  Related · [Digital Crop](#d1-term-digital-crop) · [Sensor](#d1-term-센서)  
  Code · `properties::ScalerCropMaximum`
- <a id="d1-term-sdd"></a>**SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.
- <a id="d1-term-보안-실행-환경"></a>**Secure Execution Environment**: A state in which Linux restricts some features for security, such as when an executable runs with higher privileges than the user who ran it. In this state, libcamera may not read some environment variables. In environments that do not check for this state, such as Android, it reads them as usual.
- <a id="d1-term-selection-api"></a>**Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- <a id="d1-term-센서"></a>**Sensor**: A component that receives light, converts it into pixel values, and outputs image data.  
  Related · [SensorTimestamp](#d1-term-sensortimestamp) · [SensorConfiguration](#d1-term-sensorconfiguration)
- <a id="d1-term-sensorconfiguration"></a>**SensorConfiguration**: A set of settings with which an application specifies the sensor's bit depth, crop, downscaling method, and output size.  
  Related · [Sensor](#d1-term-센서) · [ScalerCropMaximum](#d1-term-scalercropmaximum)
- <a id="d1-term-sensortimestamp"></a>**SensorTimestamp**: This value is returned in Metadata and represents the time when the first row of the Sensor's active pixel array is exposed. It is expressed in nanoseconds since system boot, and may be invalid if copied from the timestamp of a cancelled Buffer.  
  Related · [Metadata](#d1-term-metadata) · [Sensor](#d1-term-센서)  
  Code · `Request::metadata`
- <a id="d1-term-공유-포인터"></a>**Shared Pointer**: A Shared Pointer is a C++ tool for sharing ownership of an Object. The Object remains alive while a shared owner exists, and its deleter runs when the last owner is gone, so check for retained Shared Pointers if an Object lives longer than expected.  
  Related · [Weak Reference](#d1-term-weak-reference) · [std::unique_ptr](#d1-term-std-unique_ptr)  
  Code · `std::shared_ptr`
- <a id="d1-term-signal"></a>**Signal**: A mechanism that notifies connected slots when an event occurs.
- <a id="d1-term-sink"></a>**Sink**: The receiving side of data flow. In a media graph, a sink pad is a connection point where data enters.
- <a id="d1-term-sink-pad"></a>**Sink Pad**: A connection point where image data enters a device. A Link connects an upstream device's Source Pad to a downstream device's Sink Pad.
- <a id="d1-term-skip"></a>**SKIP**: If a test result is marked skipped (SKIP), it is neither a pass nor a failure. Do not use a skipped test as verification evidence for any behavior.
- <a id="d1-term-skipping"></a>**Skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- <a id="d1-term-slot"></a>**Slot**: A function or action called when a connected signal is emitted.
- <a id="d1-term-soc"></a>**SoC**: A component that brings several functions, such as a processor, an ISP, and video input devices, together on a single chip. It is short for System on Chip.
- <a id="d1-term-software"></a>**Software**: Programs that run on hardware to perform tasks.
- <a id="d1-term-source-pad"></a>**Source Pad**: A connection point where image data leaves a device. A Link can carry data from it to the next device's Sink Pad.
- <a id="d1-term-stats"></a>**stats**: A device node that receives the image statistics produced by the ISP of RkISP1. The IPA looks at these statistics and calculates the next setting values.
- <a id="d1-term-std-move"></a>**std::move**: A cast that turns an object into one that can be moved from. It does not perform the move by itself.
- <a id="d1-term-std-unique_ptr"></a>**std::unique_ptr**: A C++ smart pointer that solely owns one object.
- <a id="d1-term-stream"></a>**Stream**: An object representing one camera output. Preview and recording, for example, are different output uses. A Request is a separate unit of work submitted with capture settings and Buffers for outputs. Distinguish it also from a Subdev Stream, which identifies a flow through a subdev pad.  
  Related · [StreamConfiguration](#d1-term-streamconfiguration) · [Request](#d1-term-request)  
  Code · `Camera::generateConfiguration`
- <a id="d1-term-streamconfiguration"></a>**StreamConfiguration**: This structure holds configuration parameters for one video Stream. Its Pixel Format, size, stride, frameSize, and bufferCount help identify the applied settings and required Buffer configuration.  
  Related · [Stream](#d1-term-stream) · [CameraConfiguration](#d1-term-cameraconfiguration)  
  Code · `StreamConfiguration`
- <a id="d1-term-streaming"></a>**Streaming**: The continuous transfer of data, such as video.
- <a id="d1-term-streamoff"></a>**STREAMOFF**: STREAMOFF is a call that asks video streaming to stop.
- <a id="d1-term-streamon"></a>**STREAMON**: A V4L2 operation that starts video streaming, for which the compatibility layer starts the Camera and then submits pending Requests.  
  Related · [QBUF](#d1-term-qbuf) · [Request](#d1-term-request)
- <a id="d1-term-streamrole"></a>**StreamRole**: A value stating the intended use, such as preview, recording, still image, or Raw.  
  Related · [StreamConfiguration](#d1-term-streamconfiguration)
- <a id="d1-term-stride"></a>**Stride**: The number of bytes in memory from the start of one image line to the start of the next.
- <a id="d1-term-struct"></a>**Struct**: A data type that groups related values together.
- <a id="d1-term-subdev"></a>**subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- <a id="d1-term-subdev-stream"></a>**Subdev Stream**: A unit that distinguishes a data flow passing through one pad of a subdev. It refers to a pad number and a stream number together.
- <a id="d1-term-sync_file"></a>**sync_file**: This is how the Linux Kernel passes a fence as an fd.
- <a id="d1-term-systemdevices"></a>**SystemDevices**: This property contains the major and minor numbers of system devices used by a Camera. The V4L2 compatibility layer uses these numbers to map Device Nodes to Cameras, and multiple Cameras may report the same device.  
  Related · [Device Node](#d1-term-device-node) · [V4L2](#d1-term-v4l2)  
  Code · `CameraManager`
- <a id="d1-term-스레드"></a>**Thread**: A flow of execution within a process that runs tasks in order. One process can have several of them.
- <a id="d1-term-tiff"></a>**TIFF**: Tag Image File Format: a file format that stores image data and its properties in a tagged structure and serves as the basis for DNG.
- <a id="d1-term-timeout"></a>**Timeout**: The situation in which a set waiting time passes and expires.
- <a id="d1-term-transform"></a>**Transform**: A transform to apply to the image orientation, such as rotation or flipping.
- <a id="d1-term-tryformat"></a>**TryFormat**: A configuration mode that tries which format a subdev accepts without changing the active state.  
  Related · [ActiveFormat](#d1-term-activeformat)
- <a id="d1-term-tuning-file"></a>**Tuning File**: A file containing values that tune image processing for a particular sensor and platform.
- <a id="d1-term-udev"></a>**udev**: A system component on Linux that detects when devices are connected or disconnected and manages the nodes used to access them. libcamera uses it to find devices and to be notified of changes.
- <a id="d1-term-unbind"></a>**unbind**: Disconnecting a device from its Kernel driver. The Hotplug test uses this operation instead of physically unplugging the camera.
- <a id="d1-term-uniquefd"></a>**UniqueFD**: An object that solely owns one fd and closes it when destroyed.
- <a id="d1-term-usb"></a>**USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- <a id="d1-term-userptr"></a>**USERPTR**: USERPTR is a method that uses app-provided memory for video buffers, and this compatibility layer does not support it.
- <a id="d1-term-uvc"></a>**UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- <a id="d1-term-v4l2"></a>**V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.  
  Related · [V4L2 Control](#d1-term-v4l2-control) · [Device Node](#d1-term-device-node)
- <a id="d1-term-v4l2-control"></a>**V4L2 Control**: A V4L2 item for reading or changing a driver setting such as exposure or gain.
- <a id="d1-term-v4l2_colorspace_default"></a>**V4L2_COLORSPACE_DEFAULT**: This V4L2 value represents a default Color Space. When a Subdevice returns it, libcamera represents the Color Space as unspecified.  
  Related · [V4L2](#d1-term-v4l2) · [Color Space](#d1-term-color-space)  
  Code · `V4L2Subdevice::getFormat`
- <a id="d1-term-variable"></a>**Variable**: A named location used to store and refer to a value in a program.
- <a id="d1-term-vblank"></a>**VBLANK**: The vertical blanking added after the visible lines in one frame.
- <a id="d1-term-vc4"></a>**VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- <a id="d1-term-video-node"></a>**Video Node**: A V4L2 device node that a program opens to exchange video data.
- <a id="d1-term-vimc"></a>**vimc**: A virtual media driver used for testing without a physical camera.
- <a id="d1-term-virtual-function"></a>**Virtual Function**: A function declared in a base class whose behavior can be overridden in a derived class.
- <a id="d1-term-weak-reference"></a>**Weak Reference**: A Weak Reference points to an Object without extending its lifetime. The Object can disappear when no strong references remain, so do not assume it is still alive merely because a Weak Reference exists.  
  Related · [Shared Pointer](#d1-term-공유-포인터)  
  Code · `std::weak_ptr`
- <a id="d1-term-xdg_config_home"></a>**XDG_CONFIG_HOME**: This Environment Variable specifies the user's configuration directory. If it is present, libcamera uses its value as the user configuration location; otherwise, it derives the location from HOME.  
  Related · [Environment Variable](#d1-term-환경-변수) · [libcamera](#d1-term-libcamera)  
  Code · `GlobalConfiguration::load`
- <a id="d1-term-yuv"></a>**YUV**: A way of representing image color as one brightness component and two color difference components.
- <a id="d1-term-yuyv"></a>**YUYV**: This YUV 4:2:2 Pixel Format stores luminance and chroma together in one logical Plane, with each pair of Pixels sharing a chroma pair. Because Pixels are grouped in pairs, the final group of an odd-width image needs a padded luminance sample.  
  Related · [Pixel Format](#d1-term-pixel-format) · [YUV](#d1-term-yuv)
