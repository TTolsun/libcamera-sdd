# Camera discovery and handler selection

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You start a preview expecting to choose a camera, but the program can start successfully with none available. A successful start means the initial device discovery and initialization have finished, not that a camera was found or every device is ready. The camera manager prepares the list with help from objects that handle different kinds of devices.

[From Camera Discovery to Capture Start](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [Discovery and Registration Responsibilities](#d1-map-participants)

## Successful startup and an empty list

`CameraManager::start()` starts the manager that discovers cameras and prepares the list. `Camera::start()` starts capture on an individual camera that the app has selected and acquired. These are separate steps, so a started manager does not by itself mean a camera was found, acquired, or started for capture.

To receive the first frame, the app acquires a camera, then validates and applies an output configuration. It prepares buffers to hold images, creates a Request representing one capture operation, and attaches buffers to it. Once `Camera::start()` succeeds, the app submits the request and receives the result through a completion signal. Inspect `CameraSession::start()` and `CameraSession::startCapture()` for the preparation sequence.

`CameraManager::start()` waits for the result from a dedicated manager thread that discovers devices and initializes the system. Failure to create the enumerator, which collects devices, or to enumerate devices returns an error, but finding no cameras during matching does not by itself make startup fail.

A pipeline handler handles a particular kind of device. When it finds a device it can use, it creates a Camera for the application and registers it with the manager. If the list is empty, start at `CameraManager::start()`, then inspect the handler's `match()` and registration. The empty list alone cannot distinguish a missing device, one still being prepared, or a failed match.

### <a id="d1-map-participants"></a>Discovery and Registration Responsibilities

> Discovery and Registration Responsibilities  
> Responsibility  
> Responsibility  
> Camera  
> Enumerator  
> `CameraManager`  
> handler  
> creates  
> registers cameras with  
> delegates device discovery to  
> The connections show discovery and registration responsibilities rather  
> than call order.  
> v2 · Camera  
> v4 · Enumerator  
> v3 · `CameraManager`  
> v1 · handler  
> v1 → v2 · creates  
> v1 → v3 · registers cameras with  
> v3 → v4 · delegates device discovery to

## Factory selection and device ownership

A factory creates handlers, but a registered factory does not mean a device has been found. When `pipelines_match_list` is set, the manager selects factories by its names and order. Otherwise it tries all registered factories in registration order. It skips unknown names and does not try factories outside a configured list.

For each attempt, `pipelineFactoryMatch()` creates a new handler and calls `match()`. It retries on `true` and ends that factory's loop on `false`. A device marked as claimed by a handler is skipped by the next search, but if initialization of a UVC candidate returns `false`, later candidates are not tried in that loop.

Return `true` from `match()` only after claiming the required devices and creating and registering a camera. Return `false` when there are no more devices to handle or a camera cannot be configured.

### Retry or exit based on the match() result

> Retry or exit based on the `match()` result  
> Factory · A / Create new handler  
> Factory selected  
> Call  
> handler · B / match decision  
> Created  
> `true`  
> Go to C  
> `false`  
> Go to D  
> Manager · C / Success log  
> `true`  
> Try again  
> Back to A  
> Manager · D / End repetition  
> `false`  
> v1 · Factory · Create new handler  
> v1 → v2 · Call  
> v2 · handler · match decision  
> v2 → v3 · `true`  
> v2 → v4 · `false`  
> v3 · Manager · Success log  
> v3 → v1 · Try again  
> v4 · Manager · End repetition

[PipelineHandler registration and implementation](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html#vendor-registration)

## Registration timing and duplicate IDs

The handler's `registerCamera()` calls `addCamera()` on the manager thread. Cameras registered during initial matching enter the list before `start()` returns, and `cameras()` returns a copy of the current list under a lock. Reading the list does not restart device discovery.

If the ID used to distinguish a camera is already present, `addCamera()` logs an error and does not add the new camera, but it does not report the rejection to the handler. A `true` result from `match()` therefore does not prove registration succeeded. If every registration is rejected and no other strong reference keeps the handler alive, the device can be released and repeatedly matched again.

A device that becomes ready later can be matched again, so an application that must notice additions should also connect to cameraAdded. The function called by that notification should avoid long blocking work.

### Notification between the calling and manager threads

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
> The order of notification and waiting, and the timing of wake-up, are not  
> guaranteed.  
> v1 · Caller · Manager thread start  
> v1 → v2 · Initialization finished and result published  
> v2 · Manager · Initialization completion notice

## Application acquisition and release

Even after finding a camera in the list, the application must obtain permission to use it with `acquire()`. CameraSession first selects an object by number or ID and attempts acquisition only if it finds one. Selection failure and acquisition failure are therefore different, and a list number can refer to another camera after devices are added or removed.

During matching, `MediaDevice::acquire()` claims a device so other handlers skip it during discovery. During camera acquisition, the handler uses `MediaDevice::lock()` for its first user and rolls the locks back if setup fails. Acquiring one camera may also prevent another libcamera instance from acquiring other cameras belonging to the same handler; this restriction remains until all cameras from that handler are released. An acquisition result of `-EBUSY` can also mean a state rejection or handler setup failure, so it does not identify a single cause.

A capture request submitted through an acquired camera returns to the application through a completion signal. After capture, if the camera is running, call `Camera::stop()` and check that it returns 0. If stopping fails, do not proceed to release. Once stopping succeeds, call `release()` and check its result. Call `CameraManager::stop()` after returning all cameras. To follow the flow further, inspect selection and `acquire()` in CameraSession, then the request submission and completion handling.

### State checks and handler device acquisition

> State checks and handler device acquisition  
> 04 Camera · A / Check connection, state  
> Always  
> Rejected by checks  
> Go to D  
> Checks passed  
> Go to B  
> 05 `PipelineHandler` · B / Lock media devices  
> Checks OK, `useCount_`==0  
> Locking failed  
> Go to E  
> Locking succeeded or existing user  
> present  
> Go to C  
> 06 `PipelineHandler` · C / Call `acquireDevice()`  
> Locked or `useCount_`\>0  
> Failure, `useCount_`==0  
> Go to E  
> Failure, `useCount_`\>0  
> Go to D  
> Success  
> Go to F  
> 09 CameraSession · D / Print failure, return  
> Continuation  
> 07 `PipelineHandler` · E / Unlock media devices  
> Continuation  
> 08 `PipelineHandler` · F / ++`useCount_`, return `true`  
> Continuation  
> v1 · 04 Camera · Check connection, state  
> v1 → v4 · Rejected by checks  
> v1 → v2 · Checks passed  
> v2 · 05 `PipelineHandler` · Lock media devices  
> v2 → v5 · Locking failed  
> v2 → v3 · Locking succeeded or existing user present  
> v3 · 06 `PipelineHandler` · Call `acquireDevice()`  
> v3 → v5 · Failure, `useCount_`==0  
> v3 → v4 · Failure, `useCount_`\>0  
> v3 → v6 · Success  
> v4 · 09 CameraSession · Print failure, return  
> v5 · 07 `PipelineHandler` · Unlock media devices  
> v6 · 08 `PipelineHandler` · ++`useCount_`, return `true`

[From capture roles to a candidate](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html#dev-basic-parts)
