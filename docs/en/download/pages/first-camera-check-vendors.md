# Product Structure and First Frame

Review copy

English translation · human review pending. Review states below refer to the Korean source.

An app uses libcamera to find and acquire a camera, configure streams, and submit Requests to receive video. A Pipeline Handler handles device-specific processing. `CameraSensorHelper` and tuning files support sensor-specific gain conversion and image quality tuning.

For a new board, rather than building everything from scratch, first check whether an existing Handler and Sensor support can cover the target device, then extend whatever is missing.

`CameraManager` maintains the camera list. If it is empty, check the kernel driver and device permissions. Check which handlers were built and whether `pipelines_match_list` restricts which ones run. A nonempty list excludes even built-in handlers that it does not name.

For the first run, check the list with cam -l, attempt acquisition and default configuration with cam -c 1, and then check for the completion line of a single frame with cam -c 1 `--capture=1`.

The first completion line shows only that one Request was processed without being cancelled, so check image content, on-screen display, and continuous capture separately.

[From Camera Discovery to Capture Start · Camera register](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [cam -l startup and list results](#d1-fig-empty-list-verdict)

- [New boards, handlers, and IPA](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html) — This chapter covers when a handler is tried and registers cameras on a new board, and what to check when implementing and deploying a vendor IPA.
- [Sensor connection and tuning](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-vendors.html) — Find the information a Sensor Driver must provide and where to implement gain conversion.
- [Output combinations and Streams](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html) — Determine whether the output combination your product needs passes validation and application.
- [External Buffers and Fences](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-vendors.html) — Connect external Buffers and decide Fence responsibilities and how to reclaim them after expiry.
- [Request handling and recovery](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-vendors.html) — Distinguish acceptance from completion and define the conditions for resuming after a stop or configuration failure.
- [Android notification and opening](https://ttolsun.github.io/libcamera-sdd/en/hotplug-exclusive-access-vendors.html) — Test connection notification and successful opening separately on Android and decide how to handle failures.
- [V4L2 App Connection](https://ttolsun.github.io/libcamera-sdd/en/v4l2-buffer-request-pool-vendors.html) — Covers the call sites to check first, the normal sequence, release, and error checks when connecting an existing V4L2 application through libcamerify.

[Camera discovery](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html)

## Roles of cam, camera manager and handlers

libcamera is an open source library for working with cameras on Linux, Android, and other platforms. It provides an API, a common interface through which programs request functionality. The kernel, the core of the operating system, controls the hardware through device-specific drivers.

In libcamera, a pipeline handler handles device-specific processing. Below, it is called a handler. The step in which it finds a device to manage and tries to set up a camera is called matching.

`cam` is a command-line program for querying and testing cameras with libcamera. `cam` first starts the camera manager (`CameraManager`), which discovers devices and manages the camera list. `cam` then retrieves and prints the list as it stands at the time of the query.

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

After acquiring the camera, configure the session to receive video from it. This creates default settings for a stream, an output through which the camera sends video.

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
> `acquire()` not called  
> CameraSession · Call to  
> `acquire()`  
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
> v1 · CameraSession · Lookup by number or ID  
> v1 → v2 · No object  
> v1 → v3 · Object found  
> v2 · CameraSession · Selection failure message  
> v3 · CameraSession · Call to `acquire()`  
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

Capture can fail to start even if session configuration succeeds. A completion line may also fail to appear even after capture has started. Record these two cases according to the observed results. If the start message is not followed by a completion line, record the wait time. Check application logs for acceptance of the request, then look for its completion notification and check for cancellation.

### Limits of completion and failure messages

The first completion line shows only that 1 request completed without being cancelled and that `cam` processed it. It does not show whether the image content is correct. It also does not show whether saving to a file, displaying on screen, or continuous capture succeeded. The code that produces this output does not check the buffer's error status either.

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

Being listed in the documentation does not guarantee that a particular device works. `vimc` is a virtual driver used for testing without a real camera, so keep it separate from product support targets. Success with `vimc` does not prove that real hardware is supported. Success through libcamerify applies to that compatibility path; separately verify native direct acquisition and the first frame in the product.

## Empty list versus unsupported device

An empty `cam -l` list alone **does not establish that the device is unsupported**.

To check, run `cam -l`, which requests the camera list. If all is normal, numbered camera entries appear under the heading `Available cameras:`. If the list is empty, there are no entries under the heading, as follows.

```
Available cameras:
```

The example above is the list portion, without the log lines.

In this example the manager started and the program exited with code 0. No cameras were registered at the time of the query.

`CamApp` in the figure below is the part that takes care of running the `cam` program. The calling thread is the flow of execution that requests the start and the query. `start()` is the function that starts the camera manager.

### <a id="d1-fig-empty-list-verdict"></a>cam -l startup and list results

These are conditional branches, not concurrent execution. The list can be empty even when startup succeeds, and this diagram does not show why it is empty.

> cam -l startup and list results  
> CamApp (calling thread) · Call to `start()`  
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
> v1 · CamApp (calling thread) · Call to `start()`  
> v1 → v2 · Startup failed  
> v1 → v3 · Startup OK, -l specified  
> v2 · CamApp (calling thread) · Startup error and failure  
> v3 · CamApp (calling thread) · Heading and list lookup  
> v3 → v4 · No entries  
> v3 → v5 · Entries present  
> v4 · CamApp (calling thread) · Empty list with no entries  
> v5 · CamApp (calling thread) · Number and name per entry

Check the device connection, then compare the handlers included in the build with those actually tried. · [Compare exit codes and camera IDs](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html#same-exit-code)

## Follow-up actions by observed output

Here, you decide what to do next according to the output you observed.

First, check the list again while recording detailed logs. `LIBCAMERA_LOG_LEVELS` in the command below is a value that sets the log level of libcamera. `DEBUG` is a level that records even internal behavior in detail so that you can find the cause.

```
LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l
```

Find what you observed in the table's left column and follow the action in the right column. Press Ctrl-C to stop `cam`.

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

## Integration language, version, and save test

When choosing the integration language, also pin the libcamera version to be used. The declared version of the examined source is 0.8.0, and ABI and API compatibility between releases is not guaranteed.

Run each save test in a new folder whose name does not collide with an earlier one. The command below does not run the capture if the folder cannot be created. Choose the camera number and folder name to suit the target environment.

mkdir cam-save-test-01 && cam -c 1 `--capture=1` `--file=cam-save-test-01/frame-`#.bin

Do not judge a pass from the completion line and exit code alone. Check that the error output has no messages about opening, writing or size, that a file was created for each stream, and that its size matches the sum of the bytesused values of its planes. Finally, interpret the file with the configured resolution and pixel format and check the content. If any item does not match, record it as a save failure and investigate the cause.

| Integration method | Confirmed facts | Decision to make |
| --- | --- | --- |
| C++ | libcamera is built with C++20 | Version pinning, plus rebuild and revalidation on upgrade |
| Python | Bindings are a work in progress and the API may change; completed Requests are received through eventfd and get_ready_requests | Version pinning, plus completion handling and save verification |

[cam calls and file output](https://ttolsun.github.io/libcamera-sdd/en/native-app-cam-output-developers.html)

## Fixed settings and latency acceptance tests

For the first-frame test, the customer should define the measurement start and end, number of repetitions, and product acceptance criteria before testing. For example, the interval can run from the app's capture start request to the app's observation of the first successful frame. Record both timestamps in the app using the same clock, and do not count cancelled or error frames as the first successful frame.

Verify the target product's configuration and actual processing path, then repeat under the same conditions. Do not treat public libcamera results alone as a substitute for internal HAL validation or interpret libcamera as setting product acceptance values. For details on configuration selection and measurement boundaries, refer to the developer document Configuration Precedence and Reproducible Latency Measurement.

| Test item | Record and assessment |
| --- | --- |
| Fixed conditions | Record the product and build, camera, resolution, format, frame rate, input scene, exposure, buffer count, power, and temperature conditions. |
| Configuration check | Record the selected configuration file, relevant environment variables, and evidence used to verify application. |
| Actual path | Verify the requested processing method and actual CPU or EGL path separately. If either cannot be verified, record it as unverified. |
| Measurement interval | Define the app start point and first successful frame observation point, and record the clock and measurement method. |
| Failure separation | Record the counts and causes of configuration errors, cancellations, frame errors, and processing failures separately from successful measurements. |
| Repetition and assessment | Measure the predetermined number of times, retain individual and summary values, and compare them with the product acceptance criteria set by the customer. |

[Settings and latency measurement](https://ttolsun.github.io/libcamera-sdd/en/runtime-diagnostics-developers.html)

## Product Version and Build Choices and Change Impact

First, pin the libcamera version, full commit, product patches, and Meson options for the product whose first frame you will check. Record the handlers and IPAs actually included according to the configuration summary and compare them with the contents of the product image. The customer should define product-specific acceptance criteria in advance and compare actual test results against them. If a required check fails or remains unverified, hold adoption, resolve the cause, and retest. This is the customer's product adoption decision, not libcamera policy.

To check whether a product change is reflected in the public project, check commit ancestry on the target public branch and compare patch equivalence when commits differ, as with cherry-picks. To check whether a public change is applied to the product, separately examine the product baseline commit's ancestry and product patches. In both directions, inspect later changes and reverts, and record the result as unverified if the evidence is inconclusive.

| Change | Product action |
| --- | --- |
| API change | Modify and rebuild affected application source, then run tests for the first frame and changed behavior. |
| ABI change | Rebuild affected binaries against the new library, then test linking and execution. |
| Behavior change with API and ABI preserved | Determine whether rebuilding is necessary for the product configuration, then run tests for the first frame and changed behavior. |

[Build, contribution, and code index](https://ttolsun.github.io/libcamera-sdd/en/build-contribution-code-index-developers.html)
