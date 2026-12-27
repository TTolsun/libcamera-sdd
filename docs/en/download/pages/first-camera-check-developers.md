# Camera Discovery and the First Frame

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A program may start the manager successfully and still find the camera list empty. A successful start, the discovery and registration of a camera, and that camera becoming available for use are three different things.

<details open>
<summary>Terms in this document: CameraManager, match, Request, UVC, and 13 more</summary>

- **CameraManager**: CameraManager is the entry point a program uses to find cameras and manage the camera list in libcamera, and it runs on a dedicated Thread. Initialization can succeed even when the list is empty, so check device matching and camera registration when no cameras appear.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **Request**: A Request is a unit of work containing the Buffers and control values for capture, which is queued to the camera. A return value of 0 from Camera::queueRequest does not mean processing has finished, so check the completion result separately.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Stream**: A Stream is an Object representing one camera output. A Request is a separate unit of work that holds the Buffer and control values for that output, so distinguish the two.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **CameraSession**: The object that the \`cam\` program creates to select, acquire and configure one camera.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **udev**: A system component on Linux that detects when devices are connected or disconnected, and manages the nodes used to access devices. libcamera uses it to find devices and to be notified of changes.
- **Dependency Node**: A device node that must be ready before a media device can be used. Each component of a media device may have a corresponding node, and if any node does not exist yet, libcamera postpones adding that media device.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **Process**: A single running program. If you run the same program twice, there are two processes.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

A good place to begin is CameraManager::start(). This function waits until the dedicated manager Thread reports that it has enumerated the devices and finished initialization. In the meantime, each Pipeline Handler, which is responsible for one kind of device, finds the devices it handles in match(), then creates and registers a Camera. An application receives a copy of the current list through cameras() and then obtains the right to use a camera with acquire(), which is called acquiring it. After acquiring it, create a candidate configuration, apply it with configure(), prepare Buffers and add them to Requests. Next, connect the completion Signal requestCompleted, call start(), and submit a Request with queueRequest(). When the completion notification arrives, check that the Request status is successful before concluding that you have received the first Frame. When capture is finished, stop with stop() and give the right of use back with release(), which is called releasing the camera. CameraManager manages the list and each Handler manages the configuration of its devices, so when investigating an empty list, look at the matching and registration stages that come before the query function.

[From Camera Discovery to Capture Start · Handler matching](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [From UVC factory discovery to match success](#d1-view-registered-handler-paradox)

[Stream candidates and paths](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html) → [Buffer allocation and registration](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) → [Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html)

[Product Structure and First Frame](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-vendors.html)

## Object relationships for camera discovery, registration, and use

`CameraManager` is the entry point object through which a program makes its first request to libcamera. libcamera is an open source library for handling cameras. This object finds devices and manages the camera list.

This work is done on a dedicated thread called the manager thread. A thread is a flow that runs tasks in order inside a running program.

The enumerator is in charge of finding devices. An enumerator is an object that checks the devices in the system one by one and collects them.

Among the devices found, a media device is represented by an object called `MediaDevice`. A media device is the unit through which the Kernel reports how a video device is composed. The Kernel is the central part of the operating system.

A pipeline handler is an object that takes charge of the processing that differs for each kind of device. From here on, it is called a handler. For example, the `uvcvideo` handler takes charge of cameras that follow the USB video device standard (UVC).

A factory is an object that creates handler objects. A registered factory does not mean that a device for it to handle has been found.

When a handler finds a device to take charge of, it creates a `Camera` object and registers it in the manager's list. `Camera` is the object a program uses to work with one camera.

CamApp runs cam, while CameraSession selects and uses a single camera.

### Discovery and Registration Responsibilities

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

## Normal flow from manager startup to shutdown

After the manager starts, if a camera selection option is present, the program selects a camera, acquires exclusive access, and prepares the output configuration. Appearing in the list and being acquired successfully are separate outcomes. If the capture option is present, the program starts capture and stops it when finished. It then releases access and shuts down the manager.

```
Start manager: wait until initialization finishes
List cameras: copy the current camera list
Select and acquire: choose by number or ID, then obtain the right to use it
Configure and capture: set output conditions and receive video
Clean up: stop capture, then return the right to use it
Shut down: stop the manager last
```

Here, an ID is a name that distinguishes one camera from other cameras.

## Initialization notification and list query timing

`start()` is the function that starts the manager. The thread that calls this function is different from the manager thread that initializes the devices.

So `start()` waits for a notification that initialization has finished. This is to keep the calling thread from reading the list too early.

### Notification between the calling and manager threads

The management Thread in the diagram below refers to the manager Thread.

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
> The caller uses a lock and condition variable to check initialization  
> completion, then reads the result once complete. Neither  
> notification-before-wait ordering nor wake-up timing is guaranteed. A  
> negative result leads to a manager-thread exit request, a wait and an error  
> return; otherwise the return value is zero.  
> v1 · Caller · Manager thread start  
> v1 → v2 · Initialization finished and result published  
> v2 · Manager · Initialization completion notice

It is not a problem if the notification happens before the wait. This is because the waiting side checks a value called `initialized_` as its condition, not the notification itself. A lock object called `mutex_` protects this value.

The handler registers a camera with the `registerCamera()` function. This function directly calls `addCamera()`, which puts the camera into the list, on the manager Thread.

Therefore, a camera that is registered successfully during the initial matching enters the list before `start()` returns. Matching is the stage in which a handler finds the device it will be responsible for and tries to set up cameras.

The exception is when the ID duplicates that of an existing camera. In this case, an error is logged and the camera is not added to the list.

A successful `start()` does not mean that all devices are ready. A device that becomes ready late can be matched again later on the manager thread.

Therefore, a program that must not miss added devices should also consider the `cameraAdded` notification. With this notification, a function connected in advance is called when a camera is added. That function should not do work that blocks for a long time.

## Conditions for an empty camera list

`cameras()` is the function that returns the manager's camera list. This function does not search for devices again. It only copies the current list while holding a lock.

Giving `cam` the `-l` option prints this copy. If the list in this output is empty, it means that `cameras()` returned an empty vector.

### Empty-list output after successful startup

If the manager starts successfully, `CamApp` prints the list heading and then prints the items of the copy one by one.

> Empty-list output after successful startup  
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

If there are no entries, the loop does not run even once, so only the header remains. In contrast, if `start()` fails, execution does not reach the `run()` function that prints the list, and an error is printed.

The reason the list can be empty even when `start()` succeeds lies in the success condition of initialization. The initialization function `init()` returns a negative error value, `-ENODEV`, if it cannot create the enumerator. It returns the same value if `enumerate()`, which checks the devices, fails. The diagram calls this checking work device enumeration.

In contrast, `createPipelineHandlers()`, which carries out handler matching, has no return value. So `init()` returns 0 even if not a single camera is created.

The manager Thread stores the result of `init()` in a value called `status_`, and sends the notification after releasing the lock. The calling Thread finishes waiting and reads this value.

### Camera list initialization, query, and shutdown flow

Even if the start succeeds, the list is empty if there is no registered camera. This diagram is a code path.

> Startup wait and device enumeration  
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

The function that attempts matching is `match()`. The manager takes one factory, creates a new handler on each attempt, and calls this function. If `true` is returned, it creates yet another handler and tries again. If `false` is returned, it ends the loop for that factory.

> Handler matching and camera registration  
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

After the notification, the manager thread behaves differently depending on the result. On success, it enters `exec()`, a loop that processes arriving messages. On failure, it runs `cleanup()`, which cleans up the list and the enumerator, and ends.

The calling thread calls `exit()` when it requests the manager thread to exit, and `wait()` when it waits for it to end. It calls them inside `start()` when initialization has failed, and inside `CameraManager::stop()` during normal shutdown.

> Execution branches by initialization result  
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

If initialization fails, the error is printed after confirming that the manager thread has ended.

> Thread exit and error output on init failure  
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

If it succeeds and `-l` was specified, it prints the number and name for each item of the copy.

> List copy and entry output  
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

When an exit request is received, `exec()` ends, and the manager thread runs `cleanup()` and then terminates.

> Shutdown request handling in the manager thread  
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

The branches that lead to an empty list include the following. udev is a Linux system component that detects when devices are connected and disconnected, and libcamera uses it to find devices. A Dependency node is a device access point that must be ready before the media device can be used.

| Possible branch | Effect on the list |
| --- | --- |
| There is no suitable device, or it cannot be read and is skipped. | A handler has nothing to match. |
| In udev enumeration, a device is waiting for its dependent nodes. | It is not there yet at the time of the query and may be added later. |
| The configured handler list lacks the required name. | That handler is not tried. |
| `match()` returns `false`. | No camera is created in that attempt. |
| The camera is removed before the query. | It is not included in the copy. |

This table does not cover all causes. An empty list alone does not tell you which branch was taken.

There is one more caveat for the UVC handler. If initialization of a candidate device fails and `match()` returns `false`, the loop for the `uvcvideo` factory ends. Later UVC candidates are therefore not tried in that call.

## Handler factory discovery logs and an empty list

DEBUG is a log level that records the program's internal behavior in detail. Logs at this level may show handler names even though there is not a single camera.

```
Found registered pipeline handler 'uvcvideo'
Found registered pipeline handler 'vimc'
Available cameras:
```

This result is not a contradiction. `Found registered` is a record that a factory that can be tried was found, and it is logged before `match()` is called. This message is printed on the path where no preference list, which sets the names and order of the handlers to try, is configured.

### <a id="d1-view-registered-handler-paradox"></a>From UVC factory discovery to match success

For a camera to come into existence, several steps must succeed even after the factory is found. Inside `match()`, the UVC handler takes charge of the device, initializes the data, and then requests camera registration.

Finding the factory is separate from registering a camera. If device acquisition or initialization fails, false is returned before registration. A duplicate ID is not added to the list.

> From UVC factory discovery to match success  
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

If matching succeeds, a line containing `matched` is left. When a camera is added to the list, a line starting with `Adding camera` is left. Therefore, when investigating an empty list, you need to distinguish the `Found registered` line from these two lines.

The absence of the two lines alone does not tell you why `match()` did not succeed.

`vimc` is a virtual media driver used for testing without a real camera. A record that a factory with this name was found does not mean that a `vimc` device exists.

## <a id="d1-selection-acquire-fork"></a>Camera object selection and access acquisition failure

`CameraSession` first selects a camera object, and acquires it only after selecting it. The two stages have different failure messages.

Selection proceeds in this order:

1. If the entire input is a number greater than 0, it is interpreted as a 1-based index and looked up in the `cameras()` copy.
2. If it was not found, the same string is used as the ID to search with the `get()` function.
3. If there is still no camera, `Camera … not found` is printed and the constructor ends.

When the object is found, `acquire()` is called to obtain the right to use the camera. If this function returns a nonzero value, `Failed to acquire camera …` is printed.

```
If it parses as a number, look it up in the list copy
If not there, look up the same string as an ID
If still not there, end with selection failure
If found, try to acquire it
If acquisition fails, leave a failure message and end
```

`acquire()` first checks the camera's connection and state. If the checks pass, it hands the acquisition work to the handler.

The handler locks the media devices when it has its first user. It then performs the preparation work specific to the handler type. On success, it increments the use count, `useCount_`, and returns `true`.

If the first acquisition fails partway, the lock is rolled back. When the handler returns `true`, the camera state becomes `Acquired` (acquired), and `CameraSession` goes on to create, apply and validate the output configuration.

If session creation fails, `CamApp` prints `Failed to create camera session` and returns `-EINVAL`. `-EINVAL` is an error value indicating that a value or request is not valid. On success, it prints the first camera under the name `cam0`.

The destructor of `CameraSession` calls `release()`, which gives back the right of use, if there is a camera object in `camera_`.

### Selection, acquisition, and configuration failure branches

The acquisition branch is a code path.

> Camera lookup and acquire call  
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

> Follow-up processing by acquisition result  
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

> Stream configuration results and session cleanup  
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

The message `Failed to create camera session` alone does not tell whether the failure occurred at the selection, acquisition, or configuration stage.

For example, if the list is empty and there is also no camera whose ID is `1`, running `cam -c 1` ends at step 3 of the selection order. `acquire()` is not called, so do not use the accompanying `Failed to create camera session` as evidence that acquisition failed.

In execution order, the cause message comes first. However, if standard error output (`cerr`) and standard output (`cout`) are collected together, the order may appear changed.

`cam` does not include the error number in the acquisition failure message. Therefore, you need to check the surrounding cause messages in the full output as well.

The points where acquisition is refused are as follows. `Available` represents the state in which the camera has not yet been acquired. `-EBUSY` is an error value that tells the caller that it cannot acquire the camera.

| Point of rejection | Return value | Log that helps distinguish it |
| --- | --- | --- |
| Disconnected camera | `-ENODEV` | This check leaves no log of its own. |
| Camera whose state is not `Available` | `-EBUSY` | Of the form `Camera in … state trying … requiring state Available` |
| Acquisition failure in the handler | `-EBUSY` | `Pipeline handler in use by another process` |

The last message must not be taken literally. If the handler returns `false`, this message is left regardless of the reason.

In UVC, this covers not only a failure to lock the device but also a failure to open the video device. The open process includes opening the device and querying its capabilities. It also includes the version check and the streaming support check of V4L2, the Linux video device interface.

Therefore, `-EBUSY` alone cannot establish that another Process has occupied the camera. A Process means one running program.

A number in the list is not a fixed identifier. When devices are added or removed, the same number can refer to a different camera. Also, even if you have already obtained an object from the list, a later successful acquisition is not guaranteed.

## Camera access stages and release responsibility

Three stages can each be called "occupancy", so do not mix them up.

| Stage | What it does |
| --- | --- |
| `MediaDevice::acquire()` | During matching, a handler claims the device so that it is excluded from other handlers' searches. |
| `MediaDevice::lock()` | When acquiring a camera, the device is locked so that it does not overlap with other libcamera instances. It returns success or failure immediately, without waiting. |
| `Camera::acquire()` | If the lock above and the handler's work succeed, changes the camera state to `Acquired`. |

`Camera::acquire()` hands the work to the handler's Thread and waits until the result is available. If it is already on that Thread, it runs the work immediately. The phrase "does not block" in this function's comment is interpreted to mean that it does not wait for an occupation to be released.

The handler increments the use count each time acquisition succeeds, and on release it unlocks only for the last user. Therefore, the cameras belonging to one handler can be acquired together within the same Process.

Some of the functions that deal with release and shutdown share the same name. `Camera::stop()` stops capture on one camera. `CameraManager::stop()` stops the manager.

The function that gives back the right of use is `release()`. Check the cleanup responsibilities in the following order.

1. If the camera is running capture (`Running`), the program code that controls capture first calls `Camera::stop()` and checks that the return value is 0.
2. The party that acquired successfully calls `release()` and checks the return value. Releasing a camera that is `Running` is rejected with `-EBUSY`.
3. Drop the camera references that the program holds.
4. After all cameras have been returned to the manager, call `CameraManager::stop()`.

### From capture stop to access release

`Camera::stop()`, called in `Running`, waits until the handler's stop work is finished.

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

A Request is a unit of work that holds the memory and settings used for capture and is put into the camera. When capture is stopped, pending Requests are cancelled and completed with an error status. After that, the camera becomes `Configured`, the state in which output configuration is complete.

In the normal flow of `cam`, `CameraSession::stop()` calls `Camera::stop()`. After that, the destructor of `CameraSession` calls `release()`. session is a local object of `run()`, so it is cleaned up before `CameraManager::stop()`.

`CameraManager::stop()` asks the manager thread to exit and waits for it. That thread empties the list, processes the deferred object deletions, and then removes the enumerator. After calling this function, cameras must not be used through any remaining references.

The exceptions and cautions are as follows.

The caller must synchronize `Camera::stop()` and `release()` so that they do not overlap with other functions that affect the camera state.

If `Camera::stop()` is called on a camera that is not running, it returns 0 before checking for disconnection and does nothing. Therefore, a return value of 0 alone does not let you conclude that this call stopped capture. The function comment also lists a `-EACCES` error for when the camera is not running, but the implementation in this code returns 0.

If an error is returned, do not treat the operation as successful. If `Camera::stop()` failed, do not consider the capture stop complete. If `release()` failed, do not consider the camera released.

The function comment specifies `-ENODEV` as the error of `Camera::stop()` for a disconnected camera. However, if the camera is not running, 0 is returned first.

The state check in `release()` is passed an argument that allows disconnection. However, this does not mean that release from `Running` is also allowed.

Do not take the error handling of `cam` as the standard for general programs. Even if `Camera::stop()` fails, `cam` only prints a message and continues cleaning up resources. It does not check the return value of `release()`.

Also, if one session fails to start and `run()` returns early, the `CameraSession::stop()` calls for the sessions started earlier are skipped. A typical program should stop the cameras already started, even on such failure paths, and check each return value.

The destructor of `CameraSession` calls `release()` based on whether a camera object exists, not on whether acquisition succeeded. In the `Available` state, where the camera has not been acquired, it returns 0 and finishes.

However, in a program where several users share the same `Camera` object, it is safer to design it so that the side that failed to acquire does not call release.

## Checks for changing acquisition error logs

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | Selecting a camera object and acquiring the selected object are separate steps, so the different failure messages let you narrow down where execution stopped. |
| Code to open first | First check the order in `CameraSession` in which an object is selected by number or ID and then `acquire()` is called. |
| Example change | If the request is to add an error number to the acquisition failure message, check whether the code that prints `Failed to acquire camera …` also records the return value of `acquire()`. |
| Scope of impact | Even if the error number is printed, `-EBUSY` is used both for state rejection and for a handler's acquisition failure, so you still need to check the surrounding logs for the cause. |
| Regression tests | As a proposed test, verify that running `cam -c 1` with an empty list produces `Camera 1 not found`, and that when acquisition is rejected, the failure message includes the return value. |

[Start with the relevant section](#d1-selection-acquire-fork)
