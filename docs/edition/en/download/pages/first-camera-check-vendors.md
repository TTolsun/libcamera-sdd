# Support Criteria and Next Steps for an Empty Camera List

Review copy

English translation · human review pending. Review states below refer to the Korean source.

An empty camera list is a result in which not a single item appears when you ask a camera test program for the camera list. This explains the conditions for judging whether a device that gave this result is supported, the conditions that count as a first success, and what to do on failure.

<details open>
<summary>Terms in this document: libcamera, API, Kernel, pipeline handler, and 14 more</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Exit code**: The number a program returns when it ends. Usually, 0 means it ended without an error.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Dedicated handler**: a pipeline handler made separately for a specific hardware platform. It is listed with its target platform in the support list of the official documentation.
- **Platform**: a term that refers collectively to the chip and board on which the camera will be used, and the drivers that run on them.
- **Generic handler**: a pipeline handler that is not for one specific platform. It takes care of multiple devices that can be handled in the same way, such as USB cameras.
- **IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- **IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- **RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **plane**: one of the memory regions that the data of a single image is divided into. Formats that store brightness and color in separate regions have multiple planes.
- **Buffer**: Memory that holds the data of one captured image. The app and the camera take turns using it.
- **Process**: A single running program. If you run the same program twice, there are two processes.

Other terms can be found in the Glossary.

</details>

## Components and connections needed for the judgment

libcamera is an open source library for handling structurally complex cameras on Linux, Android, and ChromeOS. A library is a bundle of functionality that other programs take and use. libcamera provides a single API to higher-level programs. An API is a point of contact through which a program requests functionality of other software in a defined way.

The Kernel, the central part of the operating system, operates the camera hardware through drivers. A driver is software in the Kernel that handles a specific device. Within libcamera, a pipeline handler takes charge of the processing that differs for each type of device. The stage in which a handler finds the devices it is to take charge of and tries to set up cameras is called matching.

`cam` is a command-line program that uses libcamera to query and test cameras. `cam` starts libcamera's camera manager. The camera manager (`CameraManager`) is the point of access that finds devices and manages the camera list. `cam` receives from this manager the list as of the time of the query and prints it.

If a camera appears in the list, select that camera and acquire it. Acquisition is the step of obtaining the right to use the camera. Then configure how to receive images, and receive frames. A frame is a single image.

Therefore, even if the name of a candidate device for adoption does not appear in the table of supported targets, do not exclude it right away. Classify such a device as one that needs further checking.

## Interpreting an empty list

Here we determine whether an empty list alone is enough to judge a device as 'unsupported'. The conclusion is that **this alone is not enough to make that judgment**.

The check command is `cam -l`, which requests the camera list. If all is well, numbered camera entries appear under the heading `Available cameras:`. In the actual measurement, there was not a single camera line under the heading. The Exit code, the number a program returns when it ends, was 0.

```
Available cameras:
```

The example above is the list portion, without the log lines. A log is a record that a program leaves about what it is doing.

The following table summarizes the meaning of this result. The left column is what you can learn from this result, and the right column is what you cannot.

| What this result tells you | What this result does not tell you |
| --- | --- |
| The camera manager started. | Whether a device is connected |
| The list was empty at the time of the query. | Whether the hardware is supported |
| `cam` finished without an error. | Why the list is empty |

Exit code 0 does not mean 'a camera was found'. This is because initialization, that is, preparing the camera manager to start, can succeed even if 0 cameras are found.

`CamApp` in the figure below is the part that takes care of running the `cam` program. The calling thread is the flow of execution that requests the start and the query. `start()` is the function that starts the camera manager.

### cam -l: startup and list result

These are conditional branches, not concurrent execution. The list can be empty even when startup succeeds, and this diagram does not show why it is empty.

> cam -l: startup and list result  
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

If the list is empty, do not conclude that the device is 'unsupported'. Go on to check the support conditions and observed results below.

## <a id="d1-support-scope-classification"></a>Classifying the support scope

Here we determine **whether there is a handler to take on the target device**. libcamera leaves the processing that differs between devices to a handler, so check this first when you evaluate adoption.

A Dedicated handler is a handler made separately for a specific hardware platform. A platform refers collectively to the chip and board that will use the camera, and the drivers that run on them. A Generic handler takes charge of multiple devices that can be handled in the same way.

Find the name of your target device in the following table. The first column is the category, the second column is the targets listed in the official documentation, and the third column is the judgment. The English names in the second column refer to companies, chips, boards, image processing hardware, and so on. For example, IPU3 and IPU6 are hardware that processes camera image signals on some Intel platforms. The USB video class is a standard that defines how video devices such as webcams communicate with a computer over a USB connection. `uvcvideo` and `simple` in parentheses are the names of the handling that takes care of the corresponding targets.

| Category | Targets listed in the official documentation | Judgment |
| --- | --- | --- |
| Dedicated handler | Arm Mali-C55, Intel IPU3, NXP i.MX8MP, Raspberry Pi 3·4·Zero, Rockchip RK3399 | Verify on the actual device. |
| Generic handler | USB Video Class cameras (`uvcvideo`), i.MX7, IPU6 and Allwinner Sun6i (`simple`) | Verify on the actual device. |
| Not listed | Targets not named above | **Further verification** is required. |

To confirm whether a device is supported, you need to check the following conditions together. A build is the process of turning source code into executables and libraries, or the result of that process.

1. Check that the target device and its kernel driver are present on the system.
2. Check that your build includes the corresponding handler.
3. Check whether there is a setting (`pipelines_match_list`) that restricts which handlers are tried. If this setting has a value, handlers outside the list are not tried.
4. Check that the account running the program can access the device.

This chapter does not cover the specific methods for checking the four conditions.

Being listed in the documentation does not guarantee that a particular device works. `vimc` is a virtual driver used for testing without a real camera, so keep it separate from the product support targets. Success on `vimc` does not prove support for real hardware either. The effect of access permissions on an empty list was not reproduced in this material.

## The three stages of the first success

Here we determine whether you have reached the first success. The first success is **At least one camera appears in the list, acquisition succeeds, and one frame is completed**. Record the three stages separately, because success at an earlier stage does not guarantee success at the next one.

Session configuration follows acquisition. Session configuration is the work of preparing the settings for receiving images from the selected camera. A stream is one output through which the camera sends images, and a default configuration is created for this output. Capture is the work of receiving images from the camera.

The columns of the following table are, in order, the step, the command to run, the sign of success, and the result measured this time. `-c 1` means selecting camera number 1, and `--capture=1` means capturing one frame.

| Stage | How to check | Success signal | Measured this time |
| --- | --- | --- | --- |
| 1. List | `cam -l` | A numbered camera entry | There were no entries. |
| 2. Acquisition | `cam -c 1` | Successful acquisition | It failed at the selection stage, before acquisition was called. |
| 3. Frame | `cam -c 1 --capture=1` | Completion line for 1 frame | Not executed. No capture was made on a real device. |

If the list is empty, do not proceed to the capture stage.

### Reading the acquisition result

`cam -c 1` selects a camera and then attempts acquisition and default configuration. When you use the API directly in a program, success means that the acquisition function `acquire()` returns 0. `cam` has no message that reports only a successful acquisition, so use the following messages to tell them apart.

- `Using camera … as cam0` means that both acquisition and session configuration succeeded.
- `Failed to get default stream configuration` means that acquisition succeeded and session configuration failed. In this case, record step 2 split as "acquisition succeeded, configuration failed".

`Using camera …` is printed when the session's configuration object, meaning the object that holds the configuration contents, is ready. This output does not mean that the configuration was applied to the camera or that a frame was received.

`CameraSession` in the diagram below is an object that `cam` creates to select, acquire, and configure one camera. An ID is a name or number that distinguishes one camera from among several.

### cam -c 1: select to configure

These are conditional branches, not concurrent execution. The measured run ended at selection failure; the acquisition branches are unexecuted code paths.

> cam -c 1: select to configure  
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
> These are conditional branches, not concurrent execution. The measured run  
> ended at selection failure; the acquisition branches are unexecuted code  
> paths.  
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

### Reading frame completion

In step 3, run `cam -c 1 --capture=1` and check that the completion line appears. The completion line has the following form. This form is not measured output. It is **Code path**, meaning it was confirmed by reading the code.

```
<seconds>.<6-digit microseconds> (<fps> fps) cam0-stream0 seq: <6-digit number> bytesused: <byte count>
```

A plane is one of the memory regions that the data of a single image is divided into. When there are multiple planes, the byte counts are separated by `/`.

In capture, you submit units of work called requests to the camera. A request holds a Buffer, which is memory to hold the image, and setting values. `cam0: Capture 1 frames` is a notice that capture has started, so do not count it as a completion line. Do not count a cancelled request (`RequestCancelled`) as a frame completion either.

Even if session configuration succeeds, starting capture can fail. Even after capture has started, the completion line may not appear. To record these two cases, follow the table of observed results below.

### Exceptions and limitations

The first completion line proves only that 1 request that was not cancelled completed and that `cam` processed it. This line does not prove that the image content is correct. Nor does it prove that saving to a file, displaying on screen, or continuous capture succeeds. This output path also does not check the error status of the Buffer.

`Failed to create camera session` alone does not tell you which step failed: selection, acquisition, or configuration. Therefore, you also need to check the surrounding cause messages in the full output.

In execution order, the cause message comes first. However, `cam` sends messages to two output channels, `cerr` and `cout`. If you collect the two channels together, the order can appear changed, and it did appear changed in the actual measurement.

## Observed results and next actions

Here we decide what to do next based on the output you observed. First, check the list again while recording detailed logs. `LIBCAMERA_LOG_LEVELS` in the command below is a value that sets the libcamera log level. `DEBUG` is the level that records even internal operations in detail so that you can find the cause.

```
LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l
```

Find what you observed in the left column of the following table, and follow the action in the right column. '(code path)' in the table marks content that was confirmed by reading the code. A process is one running program. Ctrl-C is the key you press to stop a running `cam`.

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
| `Failed to start camera session` is printed. Look before and after it in the full output for a cause message such as `Can't allocate buffers`, `Can't create request`, `Can't set buffer for request`, `Failed to start capture` or `Can't queue request`. (Code path) | Record it as "acquisition and session configuration succeeded, stage 3 failed", and preserve the full output including the cause messages. |
| After `cam0: Capture 1 frames` is printed, the program does not finish and no completion line appears, or you press Ctrl-C and `Exiting` is printed. (Code path) | Record it as "frame not completed", together with the waiting time chosen by the tester. Do not regard exit code 0 after ending with Ctrl-C as success. |
| A completion line containing `seq:` and `bytesused:` is printed. (Code path) | Record it as completion of one frame. A cancelled request does not count as a frame completion. |

When you ask about support, send the following materials with your inquiry.

- Command run
- Full output
- Exit code
- Device model
- Handlers included in the build

This chapter does not cover the specific methods for checking the device discovery environment, access permissions, and so on. The order of checks above is a suggestion for narrowing down the cause, not a table for determining the cause.

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | libcamera delegates device-specific camera processing to a pipeline handler and provides a single API to higher-level programs. |
| Applicability conditions | The target device and kernel driver must be present on the system, and you must also check whether the relevant handler is included in the build, the handler restriction settings, and the access permissions of the executing account. |
| Where to start | First, use the support coverage table to classify whether the target device falls under a dedicated handler, a generic handler, or is not listed. |
| Success criteria | First success is the state in which the camera entry in `cam -l`, successful acquisition, and completion of one frame have each been separately verified and recorded. |
| Next checks | If the list is empty, run `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l` and include the command, full output, exit code, device model, and handlers included in the build with your support inquiry. |

[Start with the relevant section](#d1-support-scope-classification)
