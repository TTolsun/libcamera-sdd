# Product Structure and First Frame

Review copy

English translation · human review pending. Review states below refer to the Korean source.

libcamera provides a common flow in which an Application finds a camera, acquires it, configures Streams, and submits Requests to receive video. Pipeline Handlers take care of processing that differs by device type, while CameraSensorHelper and Tuning Files support sensor-specific gain conversion and image quality tuning. For a new board, rather than building everything from scratch, first check whether an existing Handler and Sensor support can cover the target device, then extend whatever is missing.

<details open>
<summary>Terms in this document: libcamera, Stream, Request, CameraSensorHelper, and 21 more</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **CameraSensorHelper**: A component that converts between a sensor-specific gain code and the actual gain multiplier.
- **CameraManager**: CameraManager is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.
- **Fence**: An object that wraps, as an fd, the ready signal announcing that earlier work has finished.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **libcamerify**: libcamerify is a script that runs an app with the V4L2 compatibility layer preloaded.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Plane**: one of the memory regions that the data of a single image is divided into. Formats that store brightness and color in separate regions have multiple planes.
- **Dedicated Handler**: a pipeline handler made separately for a specific hardware platform. It is listed with its target platform in the support list of the official documentation.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **Generic Handler**: a pipeline handler that is not for one specific platform. It takes care of multiple devices that can be handled in the same way, such as USB cameras.
- **IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- **IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- **RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- **Exit Code**: The number a program returns when it ends. Usually, 0 means it ended without an error.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Process**: A single running program. If you run the same program twice, there are two processes.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

libcamera manages the camera list with CameraManager and delegates device-specific handling to Pipeline Handlers, so as a customer, first check the target device's Kernel Driver, the Handlers included in the build, the pipelines_match_list setting, and device access permissions. For the first run, check the list with cam -l, attempt acquisition and default configuration with cam -c 1, and then check for the completion line of a single Frame with cam -c 1 --capture=1. If there is no suitable Handler or Sensor support, you need to consider extending that part. The first completion line shows only that one Request was processed without being cancelled, so check image content, on-screen display, and continuous capture separately.

[From Camera Discovery to Capture Start · Camera register](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [cam -l startup and list results](#d1-fig-empty-list-verdict)

- [New boards and Handlers](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html) — Decide whether to use an existing Pipeline Handler or implement a new one, and check the matching result.
- [Sensor connection and tuning](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-vendors.html) — Find the information a Sensor Driver must provide and where to implement gain conversion.
- [Output combinations and Streams](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html) — Determine whether the output combination your product needs passes validation and application.
- [External Buffers and Fences](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-vendors.html) — Connect external Buffers and decide Fence responsibilities and how to reclaim them after expiry.
- [Request handling and recovery](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html) — Distinguish acceptance from completion and define the conditions for resuming after a stop or configuration failure.
- [Android notification and opening](https://ttolsun.github.io/libcamera-sdd/en/hotplug-exclusive-access-vendors.html) — Test connection notification and successful opening separately on Android and decide how to handle failures.
- [V4L2 App Connection](https://ttolsun.github.io/libcamera-sdd/en/v4l2-buffer-request-pool-vendors.html) — Covers the call sites to check first, the normal sequence, release, and error checks when connecting an existing V4L2 application through libcamerify.

[Camera discovery](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html)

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

## Success criteria for listing, acquisition and frames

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

Being listed in the documentation does not guarantee that a particular device works. `vimc` is a virtual driver used for testing without a real camera, so keep it separate from product support targets. Success with `vimc` does not prove that real hardware is supported.

## Empty list versus unsupported device

Here we determine whether an empty list alone is enough to judge a device as 'unsupported'. The conclusion is that **An empty list alone is not enough to decide**.

To check, run `cam -l`, which requests the camera list. If all is normal, numbered camera entries appear under the heading `Available cameras:`. If the list is empty, there are no entries under the heading, as follows.

```
Available cameras:
```

The example above is the list portion, without the log lines. A log is a record that a program leaves about what it is doing.

This result means that the camera manager started and the list was empty when queried. An exit code of 0 does not mean a camera was found. The device connection, support status, or other cause of the empty list still needs investigation.

`CamApp` in the figure below is the part that takes care of running the `cam` program. The calling thread is the flow of execution that requests the start and the query. `start()` is the function that starts the camera manager.

### <a id="d1-fig-empty-list-verdict"></a>cam -l startup and list results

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
