# Glossary

Review copy

English translation · human review pending. Review states below refer to the Korean source.

**A collection of the meanings of the abbreviations and domain terms that appear in the documents.**

Click an underlined term in the body text to see its meaning right there. You can also search by term name in the document search.

Jump to: [A](#d1-term-acquisition-acquire) · [B](#d1-term-bayer-pattern) · [C](#d1-term-callback) · [D](#d1-term-deadlock) · [E](#d1-term-ebusy) · [F](#d1-term-facing) · [H](#d1-term-hal) · [I](#d1-term-id) · [L](#d1-term-line-length) · [M](#d1-term-main-path-self-path) · [N](#d1-term-not_present) · [P](#d1-term-pad) · [R](#d1-term-raw) · [S](#d1-term-sdd) · [T](#d1-term-transform) · [U](#d1-term-usb) · [V](#d1-term-v4l2) · [W](#d1-term-weak-reference) · [Y](#d1-term-yuv) · [ㅂ](#d1-term-버퍼) · [ㅅ](#d1-term-센서) · [ㅋ](#d1-term-커널) · [ㅍ](#d1-term-포매터) · [ㅎ](#d1-term-형식)

- <a id="d1-term-acquisition-acquire"></a>**Acquisition (acquire)**: The stage in which you obtain the right to use a camera chosen from the list. A camera that is visible in the list has not thereby been acquired.
- **active route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- **AI**: Technology that enables computers to perform tasks that call for human intelligence, such as learning, reasoning, and making judgments.
- **analog crop**: Selecting the portion of the pixel array's active area that the sensor reads out.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- <a id="d1-term-bayer-pattern"></a>**Bayer pattern**: The order in which red, green, and blue pixels are arranged in a RAW sensor.
- **binning**: A method that reduces image size by averaging or summing the values of adjacent pixels of the same color.
- **bit depth**: The number of bits used to represent one pixel value.
- **bufferCount**: A configuration value giving the number of buffers to use for one stream.
- <a id="d1-term-callback"></a>**Callback**: A function registered in advance to be called when a state change occurs.
- **Camera list (snapshot)**: A copy of the list as it was at the moment \`cameras()\` was called. It is like a photograph: if devices are added or removed later, the copy you already received does not change.
- **CameraConfiguration**: An object that holds stream configurations in order and validates them together.
- **CameraManager**: The entry point through which a program first talks to libcamera. It finds devices, manages the camera list and works on a dedicated thread.
- **CameraSensorHelper**: A component that converts between a sensor-specific gain code and the actual gain multiplier.
- **CameraSession**: The object that the \`cam\` program creates to select, acquire and configure one camera.
- **candidate path**: A connection examined during path discovery. It does not mean the link is enabled or that data is flowing.
- **color space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **CPU**: A CPU is the central processing unit that executes program instructions in a computer. In this context, IPA is needed only on platforms where the host CPU controls the ISP, which is the image processing unit.
- **crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **CSC**: Color space conversion. Here it relates to the flag that requests a color space setting on a source pad.
- <a id="d1-term-deadlock"></a>**Deadlock**: A state in which two or more execution flows each wait for the other's work to finish and cannot proceed.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- **Deferred deletion**: A method that does not delete an object immediately, but requests that its owning thread delete it later.
- **Device lock**: A lock taken while a camera is in use to prevent other libcamera processes from using it. It is effective among participants that follow the same scheme.
- **Device node**: A device access point provided by the operating system so that an entity can be opened and used.
- **DeviceMatch**: A search condition that describes the wanted media device by driver name and entity conditions.
- **dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **digital crop**: Cropping a region again from the downscaled image data.
- **DW100**: The model name of a hardware unit used to correct image shapes that a lens has bent or distorted.
- <a id="d1-term-ebusy"></a>**EBUSY**: In this Android open path, EBUSY is the lower-layer error for a camera that is not in the Available state or for a failed PipelineHandler acquisition.
- **EINVAL**: An error name indicating that a value or request passed to a function is not valid, often shown with a minus sign when used as a return value.
- **ENOLINK**: The negative error value that \`MediaPipeline::init\` returns when it finds no path to the target device.
- **EUSERS**: EUSERS is what the Android open entry point returns in place of EBUSY, and it does not prove that another process is using the camera.
- **EXTERNAL**: A facing value indicating that a camera is classified as attached outside the device rather than on its front or back.
- <a id="d1-term-facing"></a>**Facing**: A value indicating whether a camera is reported as front, back, or external.
- **Factory registration**: The state of being on the roster of handlers that can be created. Being on the roster does not mean that a device for the handler has been found.
- **flip**: Flipping the image horizontally or vertically. Depending on the sensor, this can change the Bayer order.
- **FourCC**: A code that identifies a pixel format with four characters.
- **Frame completion**: The state in which one requested image has finished processing and has been returned to the program.
- **frame length**: The total length of one frame, in lines. It is the sum of the output height and VBLANK.
- <a id="d1-term-hal"></a>**HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- **HBLANK**: The horizontal blanking added after the visible pixels in one line.
- **Hotplug**: Connecting or disconnecting a device while the system is running.
- <a id="d1-term-id"></a>**ID**: A name or number assigned to distinguish one particular item from others.
- **immutable link**: A link whose enabled state cannot be changed from user space.
- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- **IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- <a id="d1-term-line-length"></a>**line length**: The length of one line as processed by the sensor, in pixels. It is the sum of the output width and HBLANK.
- <a id="d1-term-main-path-self-path"></a>**main path / self path**: The two output paths of the rkisp1 ISP; the formats and sizes each can accept may differ.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **media bus code**: A value representing the data format exchanged between a sensor and hardware blocks.
- **Media entity**: A building block of the graph of a media device.
- **media graph**: A graph showing how the devices, pads and links that make up a camera are connected.
- **media link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **MediaDevice**: An object that represents one kernel media device inside libcamera.
- <a id="d1-term-not_present"></a>**NOT_PRESENT**: A status value that tells the framework a camera is gone.
- **NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- <a id="d1-term-pad"></a>**pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **pixel array**: The grid of all the pixels placed on the sensor. It also includes pixels that are not used in the image.
- **pixel rate**: The number of pixels per second used to calculate sensor output timing.
- **Preferred pipeline list**: A setting that defines the names and order of the handlers to try. If it has a value, handlers outside the list are not tried.
- **PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- <a id="d1-term-raw"></a>**Raw**: Sensor Bayer data before the ISP converts it into a processed video format.
- **Reentrancy**: A function of the same object being called again before the function has finished.
- **Release (release)**: The stage in which the acquired right of use is handed back.
- **Request**: A unit of work that holds the buffers and control values for capture and is queued to the camera.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- <a id="d1-term-sdd"></a>**SDD**: A design document that describes the structure of software, the relationships among its parts, how it behaves, and the reasons behind its design.
- **Selection API**: A V4L2 interface for querying or setting rectangular areas such as a sensor's readable area, active area, and crop area.
- **SensorConfiguration**: A set of settings with which an application specifies the sensor's bit depth, crop, downscaling method, and output size.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.
- **skipping**: A method that reduces image size by skipping some adjacent pixels without reading them.
- **Stream**: An object representing one output through which the camera delivers video.
- **StreamRole**: A value stating the intended use, such as preview, recording, still image, or Raw.
- **stride**: The number of bytes in memory from the start of one image line to the start of the next.
- **subdev**: A V4L2 device that exposes a component of a video device, such as a sensor, so that user space can control it individually.
- <a id="d1-term-transform"></a>**transform**: A transform to apply to the image orientation, such as rotation or flipping.
- **TryFormat**: A configuration mode that tries which format a subdev accepts without changing the active state.
- **tuning file**: A file containing values that tune image processing for a particular sensor and platform.
- <a id="d1-term-usb"></a>**USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- <a id="d1-term-v4l2"></a>**V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **V4L2 control**: A V4L2 item for reading or changing a driver setting such as exposure or gain.
- **VBLANK**: The vertical blanking added after the visible lines in one frame.
- **VC4**: A name for a family of Broadcom graphics and imaging hardware found in some Raspberry Pi models, used in this chapter to identify the camera platform for that family.
- **vimc**: A virtual media driver used for testing without a physical camera.
- <a id="d1-term-weak-reference"></a>**Weak reference**: A reference that points to a target but does not extend the lifetime of the target.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- <a id="d1-term-yuv"></a>**YUV**: A way of representing image color as one brightness component and two color difference components.
- <a id="d1-term-버퍼"></a>**Buffer**: Memory that holds the data of one captured image. The app and the camera take turns using it.
- <a id="d1-term-센서"></a>**Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- <a id="d1-term-커널"></a>**Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- <a id="d1-term-포매터"></a>**Formatter**: A device that adjusts the format of the pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- <a id="d1-term-형식"></a>**Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
