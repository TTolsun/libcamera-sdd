# Camera HAL SDD · Whole document

4 pages

This copy reflects the documentation at export time. Automated checks do not imply human approval.

## Contents

1. Getting started

   1. [Document guide](#doc-1)
   2. [Glossary](#doc-2)
2. For Vendors

   1. [Empty camera list and first success](#doc-3)
3. For Developers

   1. [Empty camera list and first success](#doc-4)

<a id="doc-1"></a>

Getting started

# Document guide

Review copy

English translation · human review pending. Review states below refer to the Korean source.

This chapter covers what you can and cannot learn when the camera list from `cam -l` is empty. It also verifies first success in three separate stages: "visible in the list, acquired, frame completed". You can follow it if you know how to run commands in a terminal.

<details open>
<summary>Terms in this document: WSL</summary>

- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.

Other terms can be found in the [Glossary](#doc-2).

</details>

Read it in this order:

1. If you are evaluating adoption or support, read **For Vendors**.
2. If you want to narrow down the cause by following the code, continue through **For Developers**.

The statements in this chapter rest on evidence of differing strength.

| Term | Meaning |
| --- | --- |
| Measured | libcamera v0.8.0 was run on WSL Ubuntu and its output was checked. |
| Code path | Behavior confirmed by reading the source. It does not mean that the branch was executed. |
| Official documentation | The support scope and intent stated by the project. |
| Unverified | The material gathered this time does not support a conclusion. |

No physical camera device was tested. Successful acquisition, capture, and device connection and disconnection were not executed either.

<a id="doc-2"></a>

Getting started

# Glossary

Review copy

English translation · human review pending. Review states below refer to the Korean source.

**A collection of the meanings of the abbreviations and domain terms that appear in the documents.**

Click an underlined term in the body text to see its meaning right there. You can also search by term name in the document search.

Shortcuts: [A](#d2-term-acquisition-acquire) · [C](#d2-term-camera-list-snapshot) · [D](#d2-term-debug) · [F](#d2-term-factory-registration) · [I](#d2-term-id) · [M](#d2-term-match) · [N](#d2-term-nxp) · [P](#d2-term-pipeline-handler) · [R](#d2-term-release-release) · [U](#d2-term-usb) · [V](#d2-term-v4l2) · [W](#d2-term-wsl)

- <a id="d2-term-acquisition-acquire"></a>**Acquisition (acquire)**: The stage in which you obtain the right to use a camera chosen from the list. A camera that is visible in the list has not thereby been acquired.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- <a id="d2-term-camera-list-snapshot"></a>**Camera list (snapshot)**: A copy of the list as it was at the moment \`cameras()\` was called. It is like a photograph: if devices are added or removed later, the copy you already received does not change.
- **CameraManager**: The entry point through which a program first talks to libcamera. It finds devices, manages the camera list and works on a dedicated thread.
- **CameraSession**: The object that the \`cam\` program creates to select, acquire and configure one camera.
- <a id="d2-term-debug"></a>**DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- <a id="d2-term-factory-registration"></a>**Factory registration**: The state of being on the roster of handlers that can be created. Being on the roster does not mean that a device for the handler has been found.
- **Frame completion**: The state in which one requested image has finished processing and has been returned to the program.
- <a id="d2-term-id"></a>**ID**: A name or number assigned to distinguish one particular item from others.
- **IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- **IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.
- <a id="d2-term-match"></a>**match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **MediaDevice**: An object that represents one kernel media device inside libcamera.
- <a id="d2-term-nxp"></a>**NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- <a id="d2-term-pipeline-handler"></a>**pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- <a id="d2-term-release-release"></a>**Release (release)**: The stage in which the acquired right of use is handed back.
- **RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- <a id="d2-term-usb"></a>**USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- <a id="d2-term-v4l2"></a>**V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **vimc**: A virtual media driver used for testing without a physical camera.
- <a id="d2-term-wsl"></a>**WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.

<a id="doc-3"></a>

For Vendors

# Empty camera list and first success

Review copy

English translation · human review pending. Review states below refer to the Korean source.

<details open>
<summary>Terms in this document: pipeline handler, API, IPU3, NXP, and 3 more</summary>

- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **IPU3**: The third generation of Intel hardware that processes camera image signals on certain processor platforms.
- **NXP**: The name of a company that makes processors and other semiconductors for products such as vehicles and industrial equipment.
- **RK3399**: A Rockchip processor model that combines computing and imaging functions on a single chip.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **IPU6**: The sixth generation of Intel hardware that processes camera image signals on certain processor platforms.

Other terms can be found in the [Glossary](#doc-2).

</details>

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
> CamApp (calling thread) ·  
> Call to start()  
> Always  
> Startup failed  
> CamApp (calling thread) · Startup  
> error and failure  
> Startup OK, -l specified  
> CamApp (calling thread) · Heading  
> and list lookup  
> CamApp (calling thread) ·  
> Startup error and failure  
> Negative return value  
> CamApp (calling thread) ·  
> Heading and list lookup  
> Startup OK, -l specified  
> No entries  
> CamApp (calling thread) · Empty  
> list with no entries  
> Entries present  
> CamApp (calling thread) · Number  
> and name per entry  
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

## Classifying the support scope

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
> CameraSession · Lookup by  
> number or ID  
> ID if number lookup fails  
> No object  
> CameraSession · Selection failure  
> message  
> Object found  
> CameraSession · Call to acquire()  
> CameraSession · Selection  
> failure message  
> acquire() not called  
> CameraSession · Call to  
> acquire()  
> Camera object found  
> Acquisition failed  
> CameraSession · Acquire failure  
> message  
> Acquired, config failed  
> CameraSession · Config failure  
> message  
> Acquired, config succeeded  
> CamApp · Using camera message  
> CameraSession · Acquire  
> failure message  
> Acquisition failed  
> CameraSession · Config  
> failure message  
> Config failed after acquire  
> CamApp · Using camera  
> message  
> Acquire and session setup OK  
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

<a id="doc-4"></a>

For Developers

# Empty camera list and first success

Review copy

English translation · human review pending. Review states below refer to the Korean source.

<details open>
<summary>Terms in this document: CameraManager, UVC, ID, DEBUG, and 3 more</summary>

- **CameraManager**: The entry point through which a program first talks to libcamera. It finds devices, manages the camera list and works on a dedicated thread.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.

Other terms can be found in the [Glossary](#doc-2).

</details>

## How an empty snapshot is produced

An empty list from `cam -l` means that `cameras()` returned an empty vector. This function does not search for devices again; it only **copies the current list** while holding a lock.

> CamApp::init -\> CameraManager::start()
>
> CamApp::run -\> print header -\> print the entries of cameras()

With no entries, the loop does not run even once, so only the header remains. If `start()` fails, execution does not reach `run()` and an error is printed instead.

The reason the list can be empty even though `start()` succeeded lies in the success condition of initialization. `init()` returns `-ENODEV` if it cannot create an enumerator or if `enumerate()` fails. By contrast, `createPipelineHandlers()`, which matches the handlers, has no return value, so `init()` returns 0 even if not a single camera is created.

| Possible branch | Effect on the list |
| --- | --- |
| There is no suitable device, or it cannot be read and is skipped. | A handler has nothing to match. |
| In udev enumeration, a device is waiting for its dependent nodes. | It is not there yet at the time of the query and may be added later. |
| The configured handler list lacks the required name. | That handler is not tried. |
| `match()` returns `false`. | No camera is created in that attempt. |
| The camera is removed before the query. | It is not included in the copy. |

This table does not cover every cause. An empty list alone does not tell you which branch was taken.

There is one more caveat for the UVC handler. If initialization of a candidate device fails and `match()` returns `false`, the loop for the `uvcvideo` factory ends. Later UVC candidates are therefore not tried in that call.

### Boundaries up to an empty list

Even when startup succeeds, the list is empty if no camera has been registered. This diagram shows the code path; it does not indicate which cause made the list empty in the measured run.

> Startup wait and enumeration  
> 01 CamApp caller thread ·  
> Call start()  
> Always  
> Calling thread waits  
> 02 CamApp caller thread · Begin  
> waiting  
> Start manager thread  
> 03 manager thread · Create  
> enumerator, scan  
> 02 CamApp caller thread ·  
> Begin waiting  
> Always  
> Check condition  
> 07 CamApp caller thread · End wait,  
> read status\_  
> 03 manager thread · Create  
> enumerator, scan  
> Always  
> Enumeration succeeded, factory available  
> 04 manager thread · Repeat match()  
> attempts  
> Enumeration failed or no factory  
> 06 manager thread · Set, unlock,  
> then notify  
> 07 CamApp caller thread ·  
> End wait, read status\_  
> Continuation  
> 04 manager thread · Repeat  
> match() attempts  
> Continuation  
> 06 manager thread · Set,  
> unlock, then notify  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 01 CamApp caller thread · Call start()  
> v1 → v2 · Calling thread waits  
> v1 → v3 · Start manager thread  
> v2 · 02 CamApp caller thread · Begin waiting  
> v2 → v4 · Check condition  
> v3 · 03 manager thread · Create enumerator, scan  
> v3 → v5 · Enumeration succeeded, factory available  
> v3 → v6 · Enumeration failed or no factory  
> v4 · 07 CamApp caller thread · End wait, read status\_  
> v5 · 04 manager thread · Repeat match() attempts  
> v6 · 06 manager thread · Set, unlock, then notify

> Handler matching and registration  
> 04 manager thread · Repeat  
> match() attempts  
> Scan OK, factory exists  
> Register camera (optional)  
> 05 pipeline handler · Register  
> camera  
> Returns without registering, next attempt  
> remains  
> 04 manager thread · Repeat match()  
> attempts  
> false, no factory remaining (possibly  
> with no registration)  
> 06 manager thread · Set, unlock,  
> then notify  
> 05 pipeline handler ·  
> Register camera  
> Configured, unique ID, 0+  
> Additional registration  
> 05 pipeline handler · Register  
> camera  
> match() returns, next attempt remains  
> 04 manager thread · Repeat match()  
> attempts  
> false, no factory remaining  
> 06 manager thread · Set, unlock,  
> then notify  
> 06 manager thread · Set,  
> unlock, then notify  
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

> Initialization result handling  
> 06 manager thread · Set,  
> unlock, then notify  
> Fail -ENODEV, success 0  
> Completion condition met  
> 07 CamApp caller thread · End wait,  
> read status\_  
> Initialization failed  
> 08 manager thread · Notify,  
> cleanup(), exit  
> Initialization succeeded  
> 14 manager thread · Notify, then run  
> exec()  
> 07 CamApp caller thread ·  
> End wait, read status\_  
> initialized\_ is true  
> status is negative  
> 09 CamApp caller thread · Call  
> exit() and wait()  
> Success, -l specified  
> 11 CamApp caller thread · Print  
> list heading  
> Success, -l not specified (after the rest  
> of run())  
> 15 CamApp caller thread · stop():  
> exit(), wait()  
> 08 manager thread ·  
> Notify, cleanup(), exit  
> Continuation  
> 14 manager thread ·  
> Notify, then run exec()  
> Continuation  
> 09 CamApp caller thread ·  
> Call exit() and wait()  
> Continuation  
> 11 CamApp caller thread ·  
> Print list heading  
> Continuation  
> 15 CamApp caller thread ·  
> stop(): exit(), wait()  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 06 manager thread · Set, unlock, then notify  
> v1 → v2 · Completion condition met  
> v1 → v3 · Initialization failed  
> v1 → v4 · Initialization succeeded  
> v2 · 07 CamApp caller thread · End wait, read status\_  
> v2 → v5 · status is negative  
> v2 → v6 · Success, -l specified  
> v2 → v7 · Success, -l not specified (after the rest of run())  
> v3 · 08 manager thread · Notify, cleanup(), exit  
> v4 · 14 manager thread · Notify, then run exec()  
> v5 · 09 CamApp caller thread · Call exit() and wait()  
> v6 · 11 CamApp caller thread · Print list heading  
> v7 · 15 CamApp caller thread · stop(): exit(), wait()

> Initialization failure path  
> 08 manager thread ·  
> Notify, cleanup(), exit  
> Init failed, has scanner  
> Manager thread terminates  
> 10 CamApp caller thread · Print  
> error and fail  
> 09 CamApp caller thread ·  
> Call exit() and wait()  
> Read status is negative  
> Return after wait completes  
> 10 CamApp caller thread · Print  
> error and fail  
> 10 CamApp caller thread ·  
> Print error and fail  
> start() returns nonzero  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 08 manager thread · Notify, cleanup(), exit  
> v1 → v3 · Manager thread terminates  
> v2 · 09 CamApp caller thread · Call exit() and wait()  
> v2 → v3 · Return after wait completes  
> v3 · 10 CamApp caller thread · Print error and fail

> Camera list output  
> 11 CamApp caller thread ·  
> Print list heading  
> Init OK, -l given  
> Request list  
> 12 CamApp caller thread · Get  
> cameras() copy  
> 12 CamApp caller thread ·  
> Get cameras() copy  
> -l given  
> Iterate over copy  
> 13 CamApp caller thread · Print  
> each number, name  
> 13 CamApp caller thread ·  
> Print each number, name  
> Zero times if empty  
> After the rest of run()  
> 15 CamApp caller thread · stop():  
> exit(), wait()  
> 15 CamApp caller thread ·  
> stop(): exit(), wait()  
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

> Run and shutdown after success  
> 14 manager thread ·  
> Notify, then run exec()  
> Initialization succeeded  
> exec() ends  
> 16 manager thread · End exec(),  
> clean, exit  
> 15 CamApp caller thread ·  
> stop(): exit(), wait()  
> Init OK, run() done  
> Exit request  
> 16 manager thread · End exec(),  
> clean, exit  
> 16 manager thread · End  
> exec(), clean, exit  
> Exit request received  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 14 manager thread · Notify, then run exec()  
> v1 → v3 · exec() ends  
> v2 · 15 CamApp caller thread · stop(): exit(), wait()  
> v2 → v3 · Exit request  
> v3 · 16 manager thread · End exec(), clean, exit

## Initialization notification and query timing

The thread that calls `start()` and the manager thread that initializes devices are different. So that the calling thread does not read the list too early, `start()` **waits for the notification that initialization is complete.**

> Calling thread Manager thread
>
> Thread::start() --------------\> run()
>
> Waits on condition variable init(): enumeration and matching
>
> sets status\_ and initialized\_ under the lock
>
> \<----------------- notify_one()
>
> Checks status and returns

It is not a problem if the notification happens before the wait. The waiting side checks the value of `initialized_` as its condition, not the notification itself, and this value is protected by `mutex_`.

`registerCamera()` calls `addCamera()` directly on the manager thread. A camera registered successfully during the initial matching is therefore in the list before `start()` returns. A duplicate ID is the exception: an error is logged and the camera is not added to the list.

However, success of `start()` does not mean that "all devices are ready". A device that becomes ready late can be matched again later on the manager thread. A program that must not miss added devices should therefore also consider the `cameraAdded` notification. The code that handles this notification must not perform work that blocks for a long time.

## Registered handlers and an empty list

The DEBUG log showed two handler names, yet there was not a single camera.

```
Found registered pipeline handler 'uvcvideo'
Found registered pipeline handler 'vimc'
Available cameras:
```

This is not a contradiction. `Found registered` records that **a factory that can be tried was found**, and it is logged before `match()` is called. This message is printed on the path where no preferred handler list is configured.

> factory registration != successful match != camera registration

The supplied output had no `matched` line reporting a successful match and no `Adding camera` line reporting that a camera was added. However, this log does not reveal why `match()` did not succeed. The `No IPA found` warning printed alongside has not been proven to be the cause of the empty list either.

Read the measured data with the following distinctions:

| Item | Result checked |
| --- | --- |
| Run 1: list query with DEBUG enabled | 2 handlers logged, empty list, exit code 0 |
| Run 2: `cam -c 1` | `Camera 1 not found`, exit code 1 |
| Separate API observation | `start()` was 0, `cameras().size()` was 0, `stop()` returned |

The build condition recorded for the API observation was `uvcvideo`, while the DEBUG log also includes `vimc`. Do not combine the two records as results from the same build. The fact that `vimc` was registered does not mean that a `vimc` device was tested either.

## Camera selection and acquisition failure

`CameraSession` **first selects a camera object, and acquires it only after selecting it.** The two stages have different failure messages.

Selection proceeds in this order:

1. If the entire input is a number greater than 0, it is interpreted as a 1-based index and looked up in the `cameras()` copy.
2. If it is not found, `get()` is called with the same string as an ID.
3. If there is still no camera, `Camera … not found` is printed and the constructor ends.

The measured run of `cam -c 1` is exactly case 3. The list was empty, so there was no number 1, and there was no camera with the ID `1` either. **Because `acquire()` was not called,** the accompanying `Failed to create camera session` must not be used as evidence of an acquisition failure. In execution order the cause message comes first, but collecting `cerr` and `cout` together can make the order appear changed. It did appear changed in the measured run too.

If `acquire()` returns a nonzero value after the object is found, `Failed to acquire camera …` is printed. `cam` does not include the error number in this message, so check the surrounding cause messages in the full output as well.

| Point of rejection | Return value | Log that helps distinguish it |
| --- | --- | --- |
| Disconnected camera | `-ENODEV` | This check leaves no log of its own. |
| Camera whose state is not `Available` | `-EBUSY` | Of the form `Camera in … state trying … requiring state Available` |
| Acquisition failure in the handler | `-EBUSY` | `Pipeline handler in use by another process` |

Do not take the last message literally. If the handler returns `false`, this message is logged whatever the reason. For UVC, this covers not only a failure to lock the device but also a failure to open the video device. The opening process includes opening the device, querying its capabilities, and checking the V4L2 version and streaming support. Therefore **`-EBUSY` alone cannot establish that another process holds the camera.** These failures were not reproduced this time.

The number is not a fixed identifier. When devices are added or removed, the same number can refer to a different camera. Also, having obtained an object from the list does not guarantee that a later acquisition will succeed.

### Where selection failure and acquisition failure diverge

The measured cam -c 1 run ended in the 'no object' branch. The acquisition branch is a code path and was not executed.

> Camera selection and acquire call  
> 01 CameraSession · Find  
> by number or ID  
> Try ID if number fails  
> No object  
> 02 CameraSession · Print not found,  
> return  
> Object present  
> 03 CameraSession · Call acquire()  
> 02 CameraSession · Print  
> not found, return  
> Not found; no acquire()  
> Session creation failed (no object to  
> release)  
> 13 CamApp · Print error, -EINVAL  
> 03 CameraSession · Call  
> acquire()  
> Camera object found  
> Start checks  
> 04 Camera · Check connection, state  
> 04 Camera · Check  
> connection, state  
> Continuation  
> 13 CamApp · Print error,  
> -EINVAL  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 01 CameraSession · Find by number or ID  
> v1 → v2 · No object  
> v1 → v3 · Object present  
> v2 · 02 CameraSession · Print not found, return  
> v2 → v5 · Session creation failed (no object to release)  
> v3 · 03 CameraSession · Call acquire()  
> v3 → v4 · Start checks  
> v4 · 04 Camera · Check connection, state  
> v5 · 13 CamApp · Print error, -EINVAL

> State check and device acquisition  
> 04 Camera · Check  
> connection, state  
> Always  
> Rejected by checks  
> 09 CameraSession · Print failure,  
> return  
> Checks passed  
> 05 PipelineHandler · Lock media  
> devices  
> 05 PipelineHandler · Lock  
> media devices  
> Checks OK, useCount\_==0  
> Locking failed  
> 07 PipelineHandler · Unlock media  
> devices  
> Locking succeeded or existing user  
> present  
> 06 PipelineHandler · Call  
> acquireDevice()  
> 06 PipelineHandler · Call  
> acquireDevice()  
> Locked or useCount\_\>0  
> Failure, useCount\_==0  
> 07 PipelineHandler · Unlock media  
> devices  
> Failure, useCount\_\>0  
> 09 CameraSession · Print failure,  
> return  
> Success  
> 08 PipelineHandler · ++useCount\_,  
> return true  
> 09 CameraSession · Print  
> failure, return  
> Continuation  
> 07 PipelineHandler ·  
> Unlock media devices  
> Continuation  
> 08 PipelineHandler ·  
> ++useCount\_, return true  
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

> Acquisition result handling  
> 07 PipelineHandler ·  
> Unlock media devices  
> Lock fail/acq fail at 0  
> Return false  
> 09 CameraSession · Print failure,  
> return  
> 08 PipelineHandler ·  
> ++useCount\_, return true  
> acquireDevice() succeeds  
> Return true  
> 10 Camera · Set Acquired, return 0  
> 09 CameraSession · Print  
> failure, return  
> Link/state/handler fail  
> Session creation failed  
> 13 CamApp · Print error, -EINVAL  
> 10 Camera · Set Acquired,  
> return 0  
> Handler acquire succeeds  
> Acquisition succeeded  
> 11 CameraSession · Create, apply,  
> validate  
> 11 CameraSession ·  
> Create, apply, validate  
> Continuation  
> 13 CamApp · Print error,  
> -EINVAL  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 07 PipelineHandler · Unlock media devices  
> v1 → v3 · Return false  
> v2 · 08 PipelineHandler · ++useCount\_, return true  
> v2 → v4 · Return true  
> v3 · 09 CameraSession · Print failure, return  
> v3 → v6 · Session creation failed  
> v4 · 10 Camera · Set Acquired, return 0  
> v4 → v5 · Acquisition succeeded  
> v5 · 11 CameraSession · Create, apply, validate  
> v6 · 13 CamApp · Print error, -EINVAL

> Configuration and session validity  
> 11 CameraSession ·  
> Create, apply, validate  
> Acquisition succeeded  
> Configuration failed  
> 12 CameraSession · Print config  
> fail, return  
> Configuration succeeded  
> 14 CamApp · Print cam0, continue  
> 12 CameraSession · Print  
> config fail, return  
> Create/apply/check fails  
> Session creation failed  
> 13 CamApp · Print error, -EINVAL  
> 13 CamApp · Print error,  
> -EINVAL  
> Session is not valid  
> Destroy if camera\_ is present  
> 15 CameraSession dtor · release():  
> by state  
> 14 CamApp · Print cam0,  
> continue  
> Session is valid  
> Execution finishes and the session is  
> destroyed  
> 15 CameraSession dtor · release():  
> by state  
> 15 CameraSession dtor ·  
> release(): by state  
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

## Right of use and responsibility for release

Three stages can be called "holding" something, so do not mix them up.

| Stage | What it does |
| --- | --- |
| `MediaDevice::acquire()` | During matching, a handler claims the device so that it is excluded from other handlers' searches. |
| `MediaDevice::lock()` | When a camera is acquired, locks the device to prevent overlap with other libcamera instances. It does not wait and returns success or failure immediately. |
| `Camera::acquire()` | If the lock above and the handler's work succeed, changes the camera state to `Acquired`. |

`Camera::acquire()` hands the work to the handler's thread and waits for the result. If it is already on that thread, it runs the work directly. The official description "non-blocking" is interpreted to mean that it does not wait for another holder to let go.

The handler locks the device for its first user and increments the use count on each success. On release, it unlocks only for the last user. If the first acquisition fails partway, the lock is undone. Within the same process, cameras of one handler can be acquired together.

Check the responsibilities for release and shutdown in the following order. The identically named `Camera::stop()` stops capture on one camera, and `CameraManager::stop()` shuts down the manager.

1. If the camera is running (`Running`), the program code that controls capture first calls `Camera::stop()` and checks that the return value is 0.
2. The party that acquired successfully calls `release()` and checks the return value. Releasing a camera that is `Running` is rejected with `-EBUSY`.
3. Drop the camera references that the program holds.
4. After all cameras have been returned to the manager, call `CameraManager::stop()`.

The caller must synchronize `Camera::stop()` and `release()` so that they do not overlap with other functions that affect the camera state.

`Camera::stop()` called in `Running` waits until the handler's stop work finishes. Pending requests are cancelled and completed with an error status, and the camera becomes `Configured`. If the camera is not running, it returns 0 before checking for disconnection and does nothing. A return value of 0 alone therefore does not show that this call stopped capture. The function comment also lists `-EACCES` for the case where the camera is not running, but the implementation that was checked returns 0.

When an error is returned, do not treat the call as successful. If `Camera::stop()` failed, do not consider the capture stop complete, and if `release()` failed, do not consider the camera released. The function comment specifies `-ENODEV` as the error of `Camera::stop()` for a disconnected camera. As described above, however, 0 is returned first when the camera is not running. The state check in `release()` is passed an argument that allows disconnection, but this does not mean that it also allows release in `Running`. How the camera state changes on disconnection was not checked this time.

In `cam`, in the normal flow, `CameraSession::stop()` calls `Camera::stop()`. After that, the destructor of `CameraSession` calls `release()`. The session is a local object in `run()`, so it is cleaned up before `CameraManager::stop()`.

However, do not take the error handling of `cam` as the standard for ordinary programs. Even if `Camera::stop()` fails, `cam` only prints a message and continues cleaning up resources, and it does not check the return value of `release()`. Also, if starting one session fails and `run()` returns early, the `CameraSession::stop()` calls for the sessions started earlier are skipped. An ordinary program should stop the already started cameras on such failure paths too and check each return value.

This destructor calls `release()` based on whether there is a camera object, not on whether acquisition succeeded. In the `Available` state, where the camera was not acquired, it returns 0 and finishes. In a program where several users share the same `Camera` object, however, it is safer to design it so that a party whose acquisition failed does not call release. This is a recommendation based on the code structure, not a reproduced problem. The behavior when several threads acquire the same object concurrently was not checked this time either.

`CameraManager::stop()` asks the manager thread to exit and waits for it. That thread clears the list, processes deferred object deletions and then removes the enumerator. After `CameraManager::stop()`, do not use a camera through any remaining reference.
