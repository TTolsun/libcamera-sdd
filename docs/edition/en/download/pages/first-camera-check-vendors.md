# Support Criteria and Next Steps for an Empty Camera List

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When evaluating a candidate device, its name may not appear in the supported-target table. In this case, do not exclude it immediately; classify it as requiring further verification.

<details open>
<summary>Terms in this document: libcamera, pipeline handler, API, Kernel, and 6 others</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- **NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- **RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- **Buffer**: Memory that holds the data of one captured image. The app and the camera take turns using it.

Other terms can be found in the Glossary.

</details>

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | libcamera delegates device-specific camera processing to a pipeline handler and provides a single API to higher-level programs. |
| Applicability conditions | The target device and kernel driver must be present on the system, and you must also check whether the relevant handler is included in the build, the handler restriction settings, and the access permissions of the executing account. |
| Where to start | First, use the support coverage table to classify whether the target device falls under a dedicated handler, a generic handler, or is not listed. |
| Success criteria | First success is the state in which the camera entry in `cam -l`, successful acquisition, and completion of one frame have each been separately verified and recorded. |
| Next checks | If the list is empty, run `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l` and include the command, full output, exit code, device model, and handlers included in the build with your support inquiry. |

[Start with the relevant section](#d1-support-scope-classification)

## Interpreting an empty list

Running `cam -l` showed not a single camera line under `Available cameras:` and the exit code was 0, but **this alone does not let you judge the device "unsupported".**

```
Available cameras:
```

The example above is the list portion, excluding log lines.

| What this result tells you | What this result does not tell you |
| --- | --- |
| The camera manager started. | Whether a device is connected |
| The list was empty at the time of the query. | Whether the hardware is supported |
| `cam` finished without an error. | Why the list is empty |

Exit code 0 does not mean "a camera was found". Initialization can succeed even when zero cameras are found.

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

## <a id="d1-support-scope-classification"></a>Classifying the support scope

libcamera is a library that delegates the device-specific camera processing to pipeline handlers and offers a single API to the programs above it. When you evaluate adoption, therefore, first check **whether there is a handler to take on the target device**.

| Category | Targets listed in the official documentation | Judgment |
| --- | --- | --- |
| Dedicated handler | Arm Mali-C55, Intel IPU3, NXP i.MX8MP, Raspberry Pi 3·4·Zero, Rockchip RK3399 | Verify on the actual device. |
| Generic handler | USB Video Class cameras (`uvcvideo`), i.MX7, IPU6 and Allwinner Sun6i (`simple`) | Verify on the actual device. |
| Not listed | Targets not named above | **Further verification** is required. |

`vimc` is a virtual driver for testing, so keep it separate from supported product targets. Success with `vimc` does not prove support for real hardware.

To settle whether a device is supported, check all of the following conditions:

1. Check that the target device and its kernel driver are present on the system.
2. Check that your build includes the corresponding handler.
3. Check for a setting that restricts the handlers (`pipelines_match_list`).
4. Check that the account running the program can access the device.

Being listed in the documentation does not guarantee that a particular device works. The effect of access permissions on an empty list was not reproduced with this material.

## The three boundaries of first success

First success is defined as **at least one camera visible in the list, a successful acquisition and one completed frame**. Record the three stages separately, because success at one stage does not guarantee success at the next.

| Stage | How to check | Success signal | Measured this time |
| --- | --- | --- | --- |
| 1. List | `cam -l` | A numbered camera entry | There were no entries. |
| 2. Acquisition | `cam -c 1` | In the API, `acquire()` returns 0. `cam` has no message that reports only a successful acquisition. `Using camera … as cam0` means that both acquisition and session configuration succeeded. `Failed to get default stream configuration` means that acquisition succeeded and session configuration failed. | It failed at the selection stage, before acquisition was called. |
| 3. Frame | `cam -c 1 --capture=1` | A completion line for one frame (code path below) | Not executed. No capture was made on a real device. |

If the list is empty, do not proceed to the capture stage.

The completion line for stage 3 has the following form. This form was confirmed from the **Code path**, not from measured output.

```
<seconds>.<6-digit microseconds> (<fps> fps) cam0-stream0 seq: <6-digit number> bytesused: <byte count>
```

With multiple planes, the byte counts are separated by `/`. `cam0: Capture 1 frames` announces that capture has started, so do not count it as a completion line. A cancelled request (`RequestCancelled`) does not count as a frame completion either.

Capture can fail to start even when session configuration succeeds, and no completion line may appear even after capture has started. Follow the observation table to record both cases.

The first completion line proves only that one request that was not cancelled completed and was processed by `cam`. It does not prove that the image content is correct, that saving to a file or display on screen works, or that continuous capture is possible. This output path does not check the error status of the buffer either.

After selecting a camera, `cam -c 1` goes on to attempt acquisition and default configuration. `Failed to create camera session` alone does not tell you whether selection, acquisition or configuration failed, so check the surrounding cause messages in the full output as well. In execution order the cause message comes first, but collecting `cerr` and `cout` together can make the order appear changed. It did appear changed in the measured run too. If configuration fails, record stage 2 in two parts as "acquisition succeeded, configuration failed". `Using camera …` is printed when the session's configuration object is ready. This output does not mean that the configuration was applied to the camera or that a frame was received.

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

## Observed results and next actions

First, check the list again while keeping detailed logs.

```
LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l
```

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

The order of checks above is a suggestion for narrowing down the cause, not a table that determines the cause. When you ask about support, include the command you ran, the full output, the exit code, the device model and the handlers included in the build.
