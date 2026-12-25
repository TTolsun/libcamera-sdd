# CameraManager List Creation and Acquisition Failure Paths

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You may be asked to modify the acquisition code because `Failed to create camera session` appears. This message alone does not indicate whether the failure occurred during selection, acquisition, or configuration.

<details open>
<summary>Terms in this document: CameraManager, ID, UVC, DEBUG, and 2 more</summary>

- **CameraManager**: The entry point through which a program first talks to libcamera. It finds devices, manages the camera list and works on a dedicated thread.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.

Other terms can be found in the Glossary.

</details>

## Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Selecting a camera object and acquiring the selected object are separate steps, so the different failure messages let you narrow down where execution stopped. |
| Code to open first | First check the order in `CameraSession` in which an object is selected by number or ID and then `acquire()` is called. |
| Example change | If the request is to add an error number to the acquisition failure message, check whether the code that prints `Failed to acquire camera …` also records the return value of `acquire()`. |
| Scope of impact | Even if the error number is printed, `-EBUSY` is used both for state rejection and for a handler's acquisition failure, so you still need to check the surrounding logs for the cause. |
| Regression tests | As a proposed test, verify that running `cam -c 1` with an empty list produces `Camera 1 not found`, and that when acquisition is rejected, the failure message includes the return value. |

[Start with the relevant section](#d1-selection-acquire-fork)

## How an empty snapshot is produced

An empty list from `cam -l` means that `cameras()` returned an empty vector. This function does not search for devices again; it only **copies the current list** while holding a lock.

### Output path for an empty camera list

> Output path for an empty camera list  
> UML / Activity  
> CamApp · Camera manager startup  
> Successful start call during initialization  
> \[Successful startup and list  
> option set\]  
> CamApp · List heading output  
> Printed by run when listing is requested  
> \[List query after the heading\]  
> CameraManager · Current camera list copy  
> Locked cameras copy without new device discovery  
> \[No entries in the copy\]  
> CamApp · Empty list traversal end  
> Heading only, with no camera entries  
> A cam -l run with successful manager startup and an empty copied list.  
> Only the heading remains, and this path alone does not identify why the  
> list is empty.  
> v1 · CamApp · Camera manager startup  
> v1 → v2 · Successful startup and list option set  
> v2 · CamApp · List heading output  
> v2 → v3 · List query after the heading  
> v3 · CameraManager · Current camera list copy  
> v3 → v4 · No entries in the copy  
> v4 · CamApp · Empty list traversal end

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
> 01 CamApp caller thread · Call start()  
> Always  
> Calling thread waits  
> Start manager thread  
> 02 CamApp caller thread ·  
> Begin waiting  
> Always  
> 03 manager thread · Create  
> enumerator, scan  
> Always  
> Check condition  
> Enumeration succeeded,  
> factory available  
> Enumeration failed or no  
> factory  
> 07 CamApp caller  
> thread · End wait,  
> read status\_  
> Continuation  
> 04 manager thread ·  
> Repeat match()  
> attempts  
> Continuation  
> 06 manager thread ·  
> Set, unlock, then  
> notify  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 01 CamApp caller thread · Call start()  
> v1 → v2 · Calling thread waits  
> v1 → v3 · Start manager thread  
> v2 · 02 CamApp caller thread · Begin waiting  
> v3 · 03 manager thread · Create enumerator, scan  
> v2 → v4 · Check condition  
> v3 → v5 · Enumeration succeeded, factory available  
> v3 → v6 · Enumeration failed or no factory  
> v4 · 07 CamApp caller thread · End wait, read status\_  
> v5 · 04 manager thread · Repeat match() attempts  
> v6 · 06 manager thread · Set, unlock, then notify

> Handler matching and registration  
> 04 manager thread · A / Repeat match() attempts  
> Scan OK, factory exists  
> Register camera  
> (optional)  
> Go to B  
> Returns without  
> registering, next attempt  
> remains  
> Back to A  
> false, no factory  
> remaining (possibly with  
> no registration)  
> Go to C  
> 05 pipeline handler · B / Register camera  
> Configured, unique ID, 0+  
> Additional registration  
> Back to B  
> match() returns, next  
> attempt remains  
> Back to A  
> false, no factory  
> remaining  
> Go to C  
> 06 manager thread · C / Set, unlock, then notify  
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
> 06 manager thread · Set, unlock, then notify  
> Fail -ENODEV, success 0  
> Completion condition met  
> Initialization failed  
> Initialization succeeded  
> 07 CamApp caller  
> thread · End wait,  
> read status\_  
> initialized\_ is true  
> 08 manager thread ·  
> Notify, cleanup(),  
> exit  
> Continuation  
> 14 manager thread ·  
> Notify, then run  
> exec()  
> Continuation  
> status is negative  
> Success, -l specified  
> Success, -l not specified  
> (after the rest of run())  
> 09 CamApp caller  
> thread · Call  
> exit() and wait()  
> Continuation  
> 11 CamApp caller  
> thread · Print  
> list heading  
> Continuation  
> 15 CamApp caller  
> thread · stop():  
> exit(), wait()  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 06 manager thread · Set, unlock, then notify  
> v1 → v2 · Completion condition met  
> v1 → v3 · Initialization failed  
> v1 → v4 · Initialization succeeded  
> v2 · 07 CamApp caller thread · End wait, read status\_  
> v3 · 08 manager thread · Notify, cleanup(), exit  
> v4 · 14 manager thread · Notify, then run exec()  
> v2 → v5 · status is negative  
> v2 → v6 · Success, -l specified  
> v2 → v7 · Success, -l not specified (after the rest of run())  
> v5 · 09 CamApp caller thread · Call exit() and wait()  
> v6 · 11 CamApp caller thread · Print list heading  
> v7 · 15 CamApp caller thread · stop(): exit(), wait()

> Initialization failure path  
> 08 manager thread · Notify,  
> cleanup(), exit  
> Init failed, has scanner  
> 09 CamApp caller thread ·  
> Call exit() and wait()  
> Read status is negative  
> Manager thread terminates  
> Return after wait completes  
> 10 CamApp caller thread · Print error and fail  
> start() returns nonzero  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 08 manager thread · Notify, cleanup(), exit  
> v2 · 09 CamApp caller thread · Call exit() and wait()  
> v1 → v3 · Manager thread terminates  
> v2 → v3 · Return after wait completes  
> v3 · 10 CamApp caller thread · Print error and fail

> Camera list output  
> UML / Activity  
> 11 CamApp caller thread · Print list heading  
> Init OK, -l given  
> \[Request list\]  
> 12 CamApp caller thread · Get cameras() copy  
> -l given  
> \[Iterate over copy\]  
> 13 CamApp caller thread · Print each number,  
> name  
> Zero times if empty  
> \[After the rest of run()\]  
> 15 CamApp caller thread · stop(): exit(),  
> wait()  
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
> 14 manager thread · Notify,  
> then run exec()  
> Initialization succeeded  
> 15 CamApp caller thread ·  
> stop(): exit(), wait()  
> Init OK, run() done  
> exec() ends  
> Exit request  
> 16 manager thread · End exec(), clean, exit  
> Exit request received  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 14 manager thread · Notify, then run exec()  
> v2 · 15 CamApp caller thread · stop(): exit(), wait()  
> v1 → v3 · exec() ends  
> v2 → v3 · Exit request  
> v3 · 16 manager thread · End exec(), clean, exit

## Initialization notification and query timing

The thread that calls `start()` and the manager thread that initializes devices are different. So that the calling thread does not read the list too early, `start()` **waits for the notification that initialization is complete.**

### Initialization completion notification

> Initialization completion notification  
> UML / Sequence  
> Caller  
> Manager  
> Manager thread start · Then a locked completion  
> check, with a conditional wait if incomplete  
> \[Initialization finished and result published\]  
> Initialization completion notice · Result and  
> completion flag published under lock,  
> notification after unlock  
> The caller uses a lock and condition variable to check initialization  
> completion, then reads the result once complete. Neither  
> notification-before-wait ordering nor wake-up timing is guaranteed. A  
> negative result leads to a manager-thread exit request, a wait and an error  
> return; otherwise the return value is zero.  
> v1 · Caller · Manager thread start  
> v1 → v2 · Initialization finished and result published  
> v2 · Manager · Initialization completion notice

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

### Factory discovery versus camera registration

> Factory discovery versus camera registration  
> UML / Activity  
> CameraManager · Registered UVC factory  
> discovery  
> Candidate found, camera presence not yet  
> established  
> \[Handler created and match called\]  
> UVC handler · Device acquisition and data  
> initialization  
> Both succeed while match is running  
> \[Acquisition and initialization  
> succeeded\]  
> UVC handler · Camera registration request  
> Added to the manager list in this new-ID example  
> \[Remaining setup after the  
> registration request\]  
> UVC handler · Successful match return  
> Returns true after hotplug setup  
> A successful UVC example on the path without a preferred list. Factory  
> discovery, camera registration and match success are separate facts. Device  
> acquisition or data initialization failure returns false before  
> registration is attempted. A duplicate ID is not added to the list, so  
> match success alone does not prove successful registration.  
> v1 · CameraManager · Registered UVC factory discovery  
> v1 → v2 · Handler created and match called  
> v2 · UVC handler · Device acquisition and data initialization  
> v2 → v3 · Acquisition and initialization succeeded  
> v3 · UVC handler · Camera registration request  
> v3 → v4 · Remaining setup after the registration request  
> v4 · UVC handler · Successful match return

The supplied output had no `matched` line reporting a successful match and no `Adding camera` line reporting that a camera was added. However, this log does not reveal why `match()` did not succeed. The `No IPA found` warning printed alongside has not been proven to be the cause of the empty list either.

Read the measured data with the following distinctions:

| Item | Result checked |
| --- | --- |
| Run 1: list query with DEBUG enabled | 2 handlers logged, empty list, exit code 0 |
| Run 2: `cam -c 1` | `Camera 1 not found`, exit code 1 |
| Separate API observation | `start()` was 0, `cameras().size()` was 0, `stop()` returned |

The build condition recorded for the API observation was `uvcvideo`, while the DEBUG log also includes `vimc`. Do not combine the two records as results from the same build. The fact that `vimc` was registered does not mean that a `vimc` device was tested either.

## <a id="d1-selection-acquire-fork"></a>Camera selection and acquisition failure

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
> 01 CameraSession · Find by number or ID  
> Try ID if number fails  
> No object  
> Object present  
> 02 CameraSession · Print not  
> found, return  
> Not found; no acquire()  
> 03 CameraSession · Call  
> acquire()  
> Camera object found  
> Session creation failed (no object to  
> release)  
> Start checks  
> 13 CamApp · Print error,  
> -EINVAL  
> Continuation  
> 04 Camera · Check connection,  
> state  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 01 CameraSession · Find by number or ID  
> v1 → v2 · No object  
> v1 → v3 · Object present  
> v2 · 02 CameraSession · Print not found, return  
> v3 · 03 CameraSession · Call acquire()  
> v2 → v5 · Session creation failed (no object to release)  
> v3 → v4 · Start checks  
> v5 · 13 CamApp · Print error, -EINVAL  
> v4 · 04 Camera · Check connection, state

> State check and device acquisition  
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
> 07 PipelineHandler · Unlock  
> media devices  
> Lock fail/acq fail at 0  
> 08 PipelineHandler ·  
> ++useCount\_, return true  
> acquireDevice() succeeds  
> Return false  
> Return true  
> 09 CameraSession · Print  
> failure, return  
> Link/state/handler fail  
> 10 Camera · Set Acquired,  
> return 0  
> Handler acquire succeeds  
> Session creation failed  
> Acquisition succeeded  
> 13 CamApp · Print error,  
> -EINVAL  
> Continuation  
> 11 CameraSession · Create,  
> apply, validate  
> Continuation  
> Panel order is not time order. Follow link conditions and target event  
> numbers.  
> v1 · 07 PipelineHandler · Unlock media devices  
> v2 · 08 PipelineHandler · ++useCount\_, return true  
> v1 → v3 · Return false  
> v2 → v4 · Return true  
> v3 · 09 CameraSession · Print failure, return  
> v4 · 10 Camera · Set Acquired, return 0  
> v3 → v6 · Session creation failed  
> v4 → v5 · Acquisition succeeded  
> v6 · 13 CamApp · Print error, -EINVAL  
> v5 · 11 CameraSession · Create, apply, validate

> Configuration and session validity  
> 11 CameraSession · A / Create, apply, validate  
> Acquisition succeeded  
> Configuration failed  
> Go to B  
> Configuration succeeded  
> Go to D  
> 12 CameraSession · B / Print config fail, return  
> Create/apply/check fails  
> Session creation failed  
> 13 CamApp · C / Print error, -EINVAL  
> Session is not valid  
> Destroy if camera\_ is present  
> Go to E  
> 14 CamApp · D / Print cam0, continue  
> Session is valid  
> Execution finishes and the session is destroyed  
> 15 CameraSession dtor · E / release(): by state  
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

### From capture stop to access release

> From capture stop to access release  
> UML / State machine  
> Running  
> Camera · Capture stop initiation / Stop call on a  
> running camera  
> Stopping  
> Camera · Capture stop completion \[Handler stop  
> operation returned\] / Handler stop complete with no  
> pending requests  
> Configured  
> Camera · Camera access release \[Release requested by  
> the caller\] / State change after handler release during  
> release  
> Available  
> Normal stop of a running camera followed by release. The caller must  
> synchronize stop and release with other functions that affect the camera  
> state. Stop on a non-running camera returns zero without a transition.  
> Release while running is rejected with -EBUSY. Disconnection and error  
> paths are omitted.  
> v1 · Camera · Capture stop initiation  
> v1 → v2 · Handler stop operation returned  
> v2 · Camera · Capture stop completion  
> v2 → v3 · Release requested by the caller  
> v3 · Camera · Camera access release
