# Tracing Factory Registration, match() Loops and Device Release

Review copy

English translation · human review pending. Review states below refer to the Korean source.

This chapter covers the pipeline handler, the object that takes charge of camera devices, from its registration to the return of the devices. It explains handler creation and device search, claiming and locking, duplicate ID handling, object lifetime, and test coverage.

<details open>
<summary>Terms used in this document: match, pipeline handler, ID, libcamera, and 22 more</summary>

- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Macro**: A name in C++ that is replaced with predefined code before compilation.
- **Shared pointer**: A C++ tool that lets several places point to the same object together. The object does not disappear as long as at least one place still points to it.
- **media link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **Environment variable**: A setting passed to a program as a name and a value when the program is run.
- **Regular expression**: A notation that uses symbols to describe the shape of the string you want to find.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **stats**: The device node that receives the image statistics produced by the RkISP1 ISP. The IPA looks at these statistics and calculates the next setting values.
- **params**: The device node that passes processing setting values to the RkISP1 ISP.
- **Hardware revision**: A value that indicates the version of the hardware. It is read from the media device, and the format of the value differs from driver to driver.
- **DW100**: The model name of a hardware unit used to correct image shapes that a lens has bent or distorted.
- **params block**: A group of the processing settings passed to the RkISP1 ISP, divided by function. The kinds of groups that a driver supports can differ.
- **video node**: A V4L2 device node that a program opens to exchange video data.
- **Event loop**: A repeating task in which a thread takes arriving events and messages one by one and processes them. If this loop is not running, deferred deletions handed to the thread are not processed automatically either.
- **vimc**: A virtual media driver used for testing without a physical camera.
- **Hotplug**: Connecting or disconnecting a device while the system is running.
- **root privileges**: The highest administrator privilege in Linux, which can change all settings and devices on the system.

Other terms can be found in the Glossary.

</details>

## Objects involved and the overall flow

### Objects and their connections

libcamera is a library for handling cameras, and this chapter describes its internal objects. The first object is `CameraManager`, which finds devices and manages the camera list. Below, this object is called the manager, and the manager works on a dedicated thread.

The manager uses an enumerator. An enumerator is an object that examines the devices in the system and keeps them as a list.

The list holds media devices. The kernel is the central part of the operating system, and a `MediaDevice` object represents one of the kernel's media devices inside libcamera.

A media device consists of components called entities. Some entities have a device node. A device node is an access point that the operating system provides so that an entity can be opened and used.

A pipeline handler is an object that takes care of the processing that differs for each kind of device. Below, it is called the handler. The object that creates a new handler is the factory.

When the handler finds a device to take on, it creates a `Camera` object. The application uses the camera through this object.

### Order of normal operation

1. The factory is registered in the list.
2. The manager enumerates devices.
3. The manager selects a factory and creates a handler.
4. The handler finds a device and acquires it. Acquiring means leaving a mark that the device is in use.
5. The handler registers the camera with the manager.
6. The application acquires a camera, uses it, and releases it. To acquire means to obtain the right to use it.
7. As the cameras and the handler are deleted, the claim on the device is released.

## Factory registration

Factory registration means adding an object that can create a handler to a list. Being on the list does not mean that a device to manage has been found.

The trace starts before the step that finds devices. This is because who can create a handler is decided first.

1. The macro `REGISTER_PIPELINE_HANDLER` declares a static factory object. The object's type is `PipelineHandlerFactory`.
2. `PipelineHandlerFactoryBase`, the base class of the factories, calls the registration function in its constructor.
3. The registration function `registerType()` appends the factory to the end of the list.
4. The `factories()` function returns this list.

When a handler is needed later, the factory's `create()` function is called. This function creates a new handler with the internal `createInstance()`. It then attaches the factory name and returns the handler as a shared pointer.

`match()`, the function that finds devices, is not called in the `create()` step.

The list is a static variable inside a function, so it is initialized on first use. According to the source comment, the intent is to have it initialized without depending on link order.

Placing device-specific processing in handlers follows the design intent of separating common parts from device-specific parts.

However, using a static variable does not guarantee the registration order **between** factories. Duplicate factory names are not checked either.

### Factory registration and later lookup

How the manager later looks up the registered factories depends on the configuration. The figure below calls the configuration value that lists the names and order of the handlers to try the priority list.

The diagram below shows only the path where a priority list exists. In this case, factories are looked up by the names in the list. If there is no list, all factories are tried in registration order.

> Factory registration and later lookup  
> UML / Activity  
> Static factory · Request self-registration  
> When the static object is constructed  
> \[Base constructor runs\]  
> Registration function · Append to the  
> factory list  
> Stored at the end of the list  
> \[Later manager initialization with  
> a preferred list\]  
> Manager · Look up a factory by name  
> Uses a name from the preferred list  
> \[Matching name found\]  
> Factory · Create a new handler  
> Returns a shared reference carrying the factory  
> name  
> This path uses a preferred list and finds a factory with a matching name.  
> Without that list, registered factories are iterated without a name lookup.  
> Creation does not perform device matching, and registration does not check  
> for duplicate names.  
> v1 · Static factory · Request self-registration  
> v1 → v2 · Base constructor runs  
> v2 · Registration function · Append to the factory list  
> v2 → v3 · Later manager initialization with a preferred list  
> v3 · Manager · Look up a factory by name  
> v3 → v4 · Matching name found  
> v4 · Factory · Create a new handler

## Factory selection order

Factory selection means that the manager decides which factories to try and in what order.

The manager's initialization function is `CameraManager::Private::init()`. This function first creates an `IPAManager` object. The IPA in the name refers to an image processing algorithm module that calculates image quality settings.

Next, it creates an enumerator and enumerates the devices. If creating the enumerator or enumerating fails, it returns the error value `-ENODEV`.

On success, it calls the `createPipelineHandlers()` function to select factories. After that, it connects the `devicesAdded` signal to the same function. Therefore, when this signal is emitted, the process runs again starting from factory selection.

The selection method depends on whether the configuration value `pipelines_match_list` is present. This value sets the names and order of the handlers to try. It is the priority list mentioned in the earlier diagram.

- **If it has a value**, factories matching the names are looked up in list order. The lookup function is `getFactoryByName()`. A name that is not found is skipped, and the function returns once the list is finished. Factories outside the list are not tried.
- **If it has no value**, all factories are tried in the order of the registration list.

The `GlobalConfiguration` object builds the configuration values. This object first looks for the user configuration file and then for the global candidates. After that, if the environment variable is not empty, it splits it at commas and overwrites the value.

After one factory is selected, the manager attempts matching. Matching is the step in which a handler finds the devices it will be responsible for and tries to set up cameras.

Repeated matching means repeatedly creating a new handler from the same factory and matching with it. When a match fails once, the repetition ends, and processing moves to the next name or the next factory.

### Factory selection

When repeated matching ends, the next name or next factory is tried. The path with a list does not fall back to the all-factories path.

> Factory selection  
> Manager · Check list value  
> Enumeration OK  
> Present  
> A / Name lookup  
> List value set  
> Absent  
> B / Pick by reg. order  
> No list value  
> Not found  
> Found  
> In order  
> Skip name  
> Factory not found  
> Names left  
> Back to A  
> Repeated matching  
> Factory present  
> Names left  
> Back to A  
> Factories left  
> Back to B  
> No names left  
> Nothing left  
> Return  
> No items left  
> When repeated matching ends, the next name or next factory is tried. The  
> path with a list does not fall back to the all-factories path.  
> v1 · Manager · Check list value  
> v1 → v2 · Present  
> v2 · Manager · Name lookup  
> v1 → v3 · Absent  
> v3 · Manager · Pick by reg. order  
> v2 → v5 · Not found  
> v2 → v4 · Found  
> v3 → v4 · In order  
> v5 · Manager · Skip name  
> v5 → v2 · Names left  
> v4 · Manager · Repeated matching  
> v4 → v2 · Names left  
> v4 → v3 · Factories left  
> v5 → v6 · No names left  
> v4 → v6 · Nothing left  
> v6 · Manager · Return

If a configuration file does not exist, it moves on to the next candidate. In contrast, an open error, a parse error, or a version mismatch ends the file search.

`init()` returns 0 even if no matching succeeds.

## Repeated matching

Matching is the step in which a handler finds the devices it will be in charge of and tries to configure cameras. The function that does this is the handler's `match()`, and it returns the result as `true` or `false`.

The manager's `pipelineFactoryMatch()` function takes one factory and repeats matching. On each iteration, it **Create a new handler, and** attempts matching. If the result is `true`, it tries once more, and it stops at the first `false`.

```
Repeat:
    Create a new handler with the factory
    Call the handler's match()
    If false, end the loop
    If true, record success and try again
```

The typical flow is as follows.

1. The first handler reserves a device, registers a camera, and returns `true`.
2. The same factory creates a second handler.
3. The second handler's search skips devices that are already acquired.
4. If no device remains, the result is `false` and the repetition ends.

The reason for repeating is written in a source comment. If there are several devices for the same pipeline, the intent is to create one handler per device to handle them.

### Repetition and exit

There is no upper limit on the number of iterations.

> Repetition and exit  
> Factory · A / Create new handler  
> Factory selected  
> Call  
> handler · B / match decision  
> Created  
> true  
> Go to C  
> false  
> Go to D  
> Manager · C / Success log  
> true  
> Try again  
> Back to A  
> Manager · D / End repetition  
> false  
> There is no upper limit on the number of iterations.  
> v1 · Factory · Create new handler  
> v1 → v2 · Call  
> v2 · handler · match decision  
> v2 → v3 · true  
> v2 → v4 · false  
> v3 · Manager · Success log  
> v3 → v1 · Try again  
> v4 · Manager · End repetition

There is no upper limit on the number of repetitions. Therefore, a handler that keeps returning `true` never lets the repetition end.

Also, if initialization of the first candidate fails and the result is `false`, the loop ends. Even if a device of the same kind comes later, this loop does not try it.

## Device search conditions

Device search means picking, from the enumerator's devices, those that meet the handler's conditions.

The handler's `match()` first calls the `acquireMediaDevice()` function. This function finds the device with the enumerator's `DeviceEnumerator::search()`.

The search function skips, without examining them, devices that are already marked as acquired. The `busy()` function checks whether a device has this mark. The search function then returns the first matching device, and returns `nullptr` if no device matches.

The search conditions are held in a `DeviceMatch` object. The conditions are a driver name and entity conditions. A driver is what the kernel uses to operate hardware. An entity condition is specified by an exact name or a regular expression.

`DeviceMatch::match()` decides in the following order.

1. If the driver name differs, the result is `false`.
2. For each specified exact name, it looks for an entity that has a device node. An entity with the same name but no node is skipped, and the search continues.
3. For each regular expression, the entities are checked one by one. A match on only part of the name counts as a match.
4. If everything passes, the result is `true`.

### Device decision

If there are no more candidates, the search result is nullptr.

> Device decision  
> Enumerator · Check  
> reservation  
> Candidate exists  
> Reserved  
> Unreserved  
> DeviceMatch · Compare driver  
> Not reserved  
> Mismatch  
> Match  
> DeviceMatch · Check entities  
> Driver equal  
> Not met  
> Met  
> Enumerator · Return device  
> All conditions met  
> Enumerator · Next candidate  
> Reserved or mismatch  
> If there are no more candidates, the search result is nullptr.  
> v1 · Enumerator · Check reservation  
> v1 → v5 · Reserved  
> v1 → v2 · Unreserved  
> v2 · DeviceMatch · Compare driver  
> v2 → v5 · Mismatch  
> v2 → v3 · Match  
> v3 · DeviceMatch · Check entities  
> v3 → v5 · Not met  
> v3 → v4 · Met  
> v4 · Enumerator · Return device  
> v5 · Enumerator · Next candidate

If there is no entity condition at all, a matching driver name alone is enough to pass.

In the regular expression check, the result can differ depending on the order, even when the set of matching entities is the same.

| Order of entities matching the regex | Result |
| --- | --- |
| No node, has node | Passed |
| Has node, no node | Fail |
| Only no node | Fail |
| Has node, has node | Fail |

The cause is the order of the checks. The code checks **before the node check** whether a valid match has already been found. Therefore, even if the second matching entity has no node, the result is a duplicate match error. This table was derived from the source and has not been tested by execution.

## Reservation and locking

Claiming and locking have similar names, but they are different steps.

| Stage | When | What it does |
| --- | --- | --- |
| Reservation `MediaDevice::acquire()` | During matching | Opens the device and marks the object as reserved. |
| Lock `MediaDevice::lock()` | During camera acquisition | A lock between processes is taken with the `lockf` function. |

### Acquisition during matching

`acquireMediaDevice()` acquires the device found by the search. Only a successfully acquired device is kept in the handler's device list. When the handler is destroyed, the destructor calls the device's `release()` to release the acquisition.

### Locking during camera acquisition

The lock is intended to prevent other libcamera processes from using the camera while it is in use. It is effective among participants that follow the same scheme.

When the application calls `Camera::acquire()`, this function calls `PipelineHandler::acquire()`. The handler records the number of times it is in use in `useCount_`.

```
If useCount_ is 0, lock all of the handler's devices
    If any one fails, release the locks and return false
Do the camera-specific preparation with acquireDevice()
    On success, increment useCount_
```

If `acquireDevice()` fails, `useCount_` is not incremented. If it fails on first use, the lock is released. If already in use, the lock is kept.

### Camera acquisition

If it fails on first use, the locks are released; if already in use, the existing locks are kept.

> Camera acquisition  
> handler · A / Check use count  
> State check passed  
> First use  
> Go to B  
> In use  
> Go to C  
> B / Device lock  
> Use count 0  
> Success  
> Go to C  
> Failure  
> Go to E  
> C / acquireDevice  
> Locked or in use  
> Success  
> Go to D  
> Failure  
> Go to E  
> D / Increment use count  
> Success  
> E / Return failure  
> Lock or preparation failed  
> If it fails on first use, the locks are released; if already in use, the  
> existing locks are kept.  
> v1 · handler · Check use count  
> v1 → v2 · First use  
> v1 → v3 · In use  
> v2 · handler · Device lock  
> v2 → v3 · Success  
> v2 → v5 · Failure  
> v3 · handler · acquireDevice  
> v3 → v4 · Success  
> v3 → v5 · Failure  
> v4 · handler · Increment use count  
> v5 · handler · Return failure

### Release

When the application calls `Camera::release()`, `PipelineHandler::release()` runs only for an acquired camera. The lock is released only on the last release, where `useCount_` was 1. Even then, the claim is kept.

### Exception

`busy()`, which reads the claim mark, does not check the lock. Therefore, the device search does not check for locks held by other processes.

`acquireMediaDevice()` returns `nullptr` both when the search fails and when the acquisition fails. If the acquisition fails, it does not search again for the next candidate.

On a running camera, `Camera::release()` returns `-EBUSY`.

The `-EBUSY` returned by `Camera::acquire()` does not pin down the cause. The same value can result if the camera state check rejects the call or if `acquireDevice()` fails.

## RkISP1 branches

`PipelineHandlerRkISP1` is the handler in charge of rkisp1 devices. The condition for this handler's `match()` to return `true` is narrower than having found the device.

The terms needed to read the table below are as follows.

- The ISP is a processing unit that turns raw data from the image sensor into usable video.
- stats and params are the names of nodes that this handler opens along with the ISP.
- The main path and the self path are the two output paths of the rkisp1 ISP.
- A sensor is a component that receives light and outputs video data.

| Order | Condition | Result |
| --- | --- | --- |
| 1 | An rkisp1 device with the required entities cannot be reserved. | `false` |
| 2 | There is no hardware revision. | Error log, then `false` |
| 3 | Opening the ISP, stats, or params node, or initializing the main path, fails. | `false` |
| 4 | A self path exists but its initialization fails. | `false` |
| 5 | `createCamera()` is called for each sensor entity. | `true` if any one returns 0 |

The last function in the table, `createCamera()`, creates a camera for one sensor. If it succeeds all the way to the end, it creates a `Camera` that has the sensor's ID. An ID is a name or number that distinguishes a target. It then registers the camera with `registerCamera()` and returns 0.

### RkISP1 decision

Common initialization includes checking the revision, opening nodes, and initializing paths.

> RkISP1 decision  
> RkISP1 · Device reservation  
> Call match  
> Failure  
> Success  
> Common initialization  
> Reservation succeeded  
> Failure  
> Success  
> Create per sensor  
> Initialization succeeded  
> No success  
> One or more  
> Return true  
> At least 1 creation succeeded  
> Return false  
> Failure condition  
> Common initialization includes checking the revision, opening nodes, and  
> initializing paths.  
> v1 · RkISP1 · Device reservation  
> v1 → v5 · Failure  
> v1 → v2 · Success  
> v2 · RkISP1 · Common initialization  
> v2 → v5 · Failure  
> v2 → v3 · Success  
> v3 · RkISP1 · Create per sensor  
> v3 → v5 · No success  
> v3 → v4 · One or more  
> v4 · RkISP1 · Return true  
> v5 · RkISP1 · Return false

A self path being **absence** is not a failure. DW100, the hardware that corrects warping in the video, is not a required condition either.

`createCamera()` returns a nonzero value if any one of the following fails.

- Initialization of the path to the sensor
- Sensor object creation
- IPA loading

In contrast, for some queries, camera creation continues even if they fail. `createCamera()` queries which params blocks are supported. If this query fails, it logs an error and continues creating the camera with default values.

If even one of the two sensors succeeds, the result is `true`. If there is no sensor entity or all of them fail, the result is `false`. If the result is `false` after a device has been acquired, the handler returns the device as it is destroyed.

The comment on `match()` is written as if it allows releasing directly on failure. In contrast, the comment on `acquireMediaDevice()` says not to release directly. RkISP1 leaves the release to the destructor.

## <a id="d1-duplicate-camera-id"></a>Camera registration and duplicate IDs

Camera registration means adding a camera created by a handler to the lists of the handler and the manager. The handler's `registerCamera()` function works in the following order.

1. A weak reference to the camera is added to the handler's list. A weak reference is a reference that points to a target but does not extend the target's lifetime.
2. If the handler has acquired any device, it collects the device numbers of the video nodes that output video. It puts the collected numbers into the camera's `SystemDevices` property.
3. It calls the manager's `addCamera()`.

A virtual handler with no claimed device skips step 2.

On the manager thread, `addCamera()` locks the mutex that protects the list and compares camera IDs. If the ID is new, it stores the camera in the list. After that, it unlocks the mutex and emits the `cameraAdded` signal.

### Duplicate ID branch

Neither branch reports the result to the handler.

> Duplicate ID branch  
> Manager · Compare ID  
> Call registerCamera  
> New ID  
> Duplicate  
> Manager · Store and signal  
> New ID  
> Manager · Error log  
> Duplicate ID  
> Return  
> Return  
> handler · Proceed, result unknown  
> No return value  
> Neither branch reports the result to the handler.  
> v1 · Manager · Compare ID  
> v1 → v2 · New ID  
> v1 → v3 · Duplicate  
> v2 · Manager · Store and signal  
> v3 · Manager · Error log  
> v2 → v4 · Return  
> v3 → v4 · Return  
> v4 · handler · Proceed, result unknown

### Call and return for a duplicate ID

If the ID is a duplicate, `addCamera()` only logs an error and returns.

> Call and return for a duplicate ID  
> UML / Sequence  
> Handler  
> Manager  
> Call camera registration · ID matches a  
> registered camera  
> \[Same ID found in the list\]  
> Return without storing · Logs an error and  
> returns no value  
> This is a direct function call on the manager thread. The manager neither  
> stores the duplicate camera nor emits an addition signal. With no return  
> value, the handler cannot learn of the rejection from this call's return.  
> v1 · Handler · Call camera registration  
> v1 → v2 · Same ID found in the list  
> v2 · Manager · Return without storing

The return type of this function is `void`, so the handler cannot know about a rejection. Even if rejected, `createCamera()` can return 0 and `match()` can be `true`.

The rejected camera was created on the manager thread. So when the last reference disappears, it is deleted immediately without deferring the deletion, and the handler reference held by the camera is released with it.

If all of one handler's cameras are rejected, no camera holds on to that handler anymore. The device is then returned when that loop iteration ends, and the next handler can claim the same device again.

This process could possibly repeat without end. This is **static inference**, that is, a conclusion drawn from reading the code, and it has not been reproduced on a real device. The result may differ if a derived handler holds another strong reference.

## Object lifetime and deferred deletion

Object lifetime depends on who keeps the handler alive. A strong reference is a reference that keeps its target alive, and a weak reference is one that does not.

| Owner | Target | Reference type |
| --- | --- | --- |
| Local variable in `pipelineFactoryMatch()` | handler | Strong reference, for one iteration |
| `CameraManager::Private` | `Camera` | Strong reference |
| Application | `Camera` | A retained shared pointer is a strong reference |
| `Camera::Private` | handler | Strong reference |
| handler | `Camera` | Weak reference |
| handler | Reserved `MediaDevice` | Strong reference |
| Enumerator | `MediaDevice` | Strong reference |

The handler records the camera weakly, so no circular ownership arises between the two. When the last camera is deleted and the last reference to the handler disappears, the handler's destructor releases the acquisition.

The deleter of `Camera` checks the current thread. If it is the thread the camera belongs to, it deletes the camera immediately. Otherwise, it uses `deleteLater()` to request that the owning thread delete it later. This method is deferred deletion.

### Deletion path

If another camera still holds the same handler, the device is not returned.

> Deletion path  
> Deleter · Check thread  
> Last camera reference released  
> Same  
> Different  
> Deleter · Delete immediately  
> Owning thread  
> Deleter · Schedule deletion  
> Other thread  
> Delete  
> Process scheduled deletion  
> Camera · Release handler reference  
> Object deleted  
> If last  
> handler · Return device  
> Last handler reference  
> If another camera still holds the same handler, the device is not returned.  
> v1 · Deleter · Check thread  
> v1 → v2 · Same  
> v1 → v3 · Different  
> v2 · Deleter · Delete immediately  
> v3 · Deleter · Schedule deletion  
> v2 → v4 · Delete  
> v3 → v4 · Process scheduled deletion  
> v4 · Camera · Release handler reference  
> v4 → v5 · If last  
> v5 · handler · Return device

### From last reference to device return

The `cleanup()` function, which cleans up the manager, works in the following order.

1. The `devicesAdded` connection is disconnected.
2. The camera list is cleared.
3. The pending deferred deletions are processed.
4. The enumerator is released.

According to a source comment, this order is meant to ensure that all cameras are deleted before the enumerator deletes the media devices. The event loop is not running at this point, so deferred deletions must be processed directly.

> From last reference to device return  
> UML / Activity  
> Handler · Claim the device  
> Obtained during device matching  
> \[Manager stops after camera  
> registration\]  
> Manager · Drop the camera reference  
> Last reference because none remain outside  
> \[No strong reference remains\]  
> Camera deleter · Delete the camera  
> Immediate on its own thread, deferred otherwise  
> \[Last strong handler reference  
> disappears\]  
> Handler · Destroy the handler  
> Follows release of the camera's strong reference  
> \[Claimed devices are cleaned up\]  
> Handler · Return the claimed device  
> The destructor closes the device  
> This is a normal example with one camera and no external references. The  
> manager and application strongly hold the camera, the camera holds the  
> handler, and the handler holds the claimed device. The handler tracks the  
> camera weakly. A remaining application reference delays deletion and device  
> return even after the manager stops. The device object can remain until the  
> enumerator is released.  
> v1 · Handler · Claim the device  
> v1 → v2 · Manager stops after camera registration  
> v2 · Manager · Drop the camera reference  
> v2 → v3 · No strong reference remains  
> v3 · Camera deleter · Delete the camera  
> v3 → v4 · Last strong handler reference disappears  
> v4 · Handler · Destroy the handler  
> v4 → v5 · Claimed devices are cleaned up  
> v5 · Handler · Return the claimed device

A camera that still has external references is not deleted even by this procedure.

When a device is disconnected, the handler's `disconnect()` function notifies the cameras of the disconnection. This function moves the list of weak references into a local vector and then iterates over it. According to the comment, this is to avoid accessing the member again, because the handler can be destroyed during the iteration. The next chapter continues with the details of disconnection handling.

## Test coverage

Having a test is different from having verified a risk. The table below distinguishes what each test checks.

vimc, which appears in the table, is a virtual media driver used for testing without a real camera. Hotplug means connecting or disconnecting a device while the system is running.

| Test | What it checks | What it does not check | This run |
| --- | --- | --- | --- |
| `CameraIdTest` | Registering the same ID once and three times still yields one camera. | Device reservation, `SystemDevices`, re-reservation of a real device | Passed |
| Initialization in `MediaDeviceTest` | Enumeration and vimc search | In this code range, claiming, locking, and releasing | Not run |
| `HotplugTest` | Arrival of disconnect and reconnect signals | Handler destruction, device release | Not run |

The following three tests are recommended as additions.

- Entity order for regular expressions
- Lock contention
- Duplicate ID in a handler that holds a device

The fake handler in `CameraIdTest` uses no media device and returns `false` once the requested count is reached. So passing this test does not disprove the possibility of infinite repetition.

`HotplugTest` is skipped without the uvcvideo driver or root privileges.

## Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | The handler holds a weak reference to the camera, so no ownership cycle is created, and when the last reference to the handler is gone, its destructor releases the device claim. |
| Code to open first | Check the loop condition for `match()` in `pipelineFactoryMatch()`, then open the duplicate ID handling in `registerCamera()` and `addCamera()`. |
| Example change | If the requirement is that `match()` must return `false` when every registration is rejected, review how to propagate the registration result, which is `void`, from `addCamera()` to `createCamera()`. |
| Scope of impact | Changing the return type of the registration function also requires checking the call sites in other handlers. If the loop ends with `false`, later devices of the same type are not attempted in that loop. |
| Regression tests | As a proposed test, give duplicate IDs to a fake handler that acquires a media device, then verify that the `match()` call terminates in finite time and the device is released. |

[Start with the relevant section](#d1-duplicate-camera-id)
