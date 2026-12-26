# Tracing factory registration, match() loops and device release

Review copy

English translation · human review pending. Review states below refer to the Korean source.

This chapter covers the process from the point where the objects in charge of handling each device type are registered and created, through acquiring devices, until returning them. It explains object creation and device search, acquisition and locking, duplicate ID handling, object lifetime, and test coverage.

<details open>
<summary>Terms in this document: match, ID, API, libcamera, and 23 more</summary>

- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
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

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

**Why create another handler after match() succeeds?**

[Public API and Device Responsibilities · Pipeline Handler](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-architecture) · [Retry or exit based on the match() result](#d1-fig-match-loop)

## Handler-related objects and processing flow

### Roles of the manager, enumerator and handler

libcamera is a library that handles cameras. Within it, the object that finds devices and manages the camera list is `CameraManager`, called the manager below. The manager works on a dedicated thread. A thread is a flow that runs tasks in order inside a running program.

The manager uses an enumerator. An enumerator is an object that examines the devices in the system and keeps them as a list.

What the list contains are media devices. The central part of an operating system is called the Kernel. The object that represents one Kernel media device within libcamera is `MediaDevice`.

A media device consists of components called entities. Some entities have a device node. A device node is an access point that the operating system provides so that an entity can be opened and used.

The object in charge of the handling that differs for each device type is the pipeline handler, called the handler below. The object that creates a new handler is a factory.

When the handler finds a device to take on, it creates a `Camera` object. The application uses the camera through this object.

### Normal flow of registration, use and release

1. The factory is registered in the factory list.
2. The manager enumerates devices. Enumeration is the task of examining the system's devices and making a list of them.
3. The manager selects a factory and creates a handler.
4. The handler finds a device and acquires it. Acquiring means leaving a mark that the device is in use.
5. The handler registers the camera with the manager.
6. The application acquires a camera, uses it, and releases it. To acquire means to obtain the right to use it.
7. As the cameras and the handler are deleted, the claim on the device is released.

## Factory registration

Factory registration means adding an object that can create a handler to a list. Being on the list does not mean that a device to manage has been found.

Who can create handlers is decided first, so registration comes before the step that finds devices.

1. A Macro declares a static factory object. A Macro is a C++ name that is replaced with predefined code before compilation, and the one used here is `REGISTER_PIPELINE_HANDLER`.
2. The base class of the factory calls the registration function in its constructor. The name of this class is `PipelineHandlerFactoryBase`.
3. The registration function `registerType()` appends the factory to the end of the list.
4. The `factories()` function returns this list.

The type of the declared object is `PipelineHandlerFactory`.

When a handler is needed later, the factory's `create()` function is called. This function creates a new handler with the internal `createInstance()`. It then attaches the factory name and returns the handler as a Shared pointer. A Shared pointer is a C++ tool that lets several places point to the same object together, and keeps the object from disappearing while any of them still points to it.

`match()`, the function that finds devices, is not called in the `create()` step.

The factory list is a static variable inside a function, so it is initialized on first use. According to the source comment, this is so that it is initialized without depending on link order.

Placing device-specific processing in handlers follows the design intent of separating common parts from device-specific parts.

However, using a static variable does not guarantee the registration order **between** factories. Duplicate factory names are not checked either.

### Handler creation by registration and lookup

How the manager later looks up the registered factories depends on the settings. The setting value that lists the names and order of the handlers to try is called the priority list below.

If there is a priority list, factories are looked up by the names in the list. If there is no list, all factories are tried in registration order. The figure below shows only the path with a priority list.

> Handler creation by registration and lookup  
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

On success, it calls the `createPipelineHandlers()` function, which selects factories. After that, it connects the enumerator's signal to the same function. A signal is a notification that runs the functions connected to it, and the one connected here is `devicesAdded`. Therefore, when this signal is emitted, the process is performed again starting from factory selection.

The selection method depends on whether there is a priority list. The setting value that corresponds to the priority list is `pipelines_match_list`.

- **If it has a value**, factories matching the names are looked up in list order. The lookup function is `getFactoryByName()`. A name that is not found is skipped, and the function returns once the list is finished. Factories outside the list are not tried.
- **If it has no value**, all factories are tried in the order of the registration list.

The object that creates the setting values is `GlobalConfiguration`. This object first looks for the user configuration file and then looks for the global candidates. After that, if the Environment variable is not empty, it splits it at commas and overwrites the value. An Environment variable is a setting passed as a name and a value when a program is run.

If a configuration file does not exist, it moves on to the next candidate. In contrast, an open error, a parse error, or a version mismatch ends the file search.

After one factory is selected, the manager attempts matching. Matching is the step in which a handler finds the devices it will be responsible for and tries to set up cameras.

Repeated matching means repeatedly creating a new handler from the same factory and matching with it. When a match fails once, the repetition ends, and processing moves to the next name or the next factory.

### Attempt paths with or without a preference list

When repeated matching ends, the next name or next factory is tried. The path with a list does not fall back to the all-factories path.

> Attempt paths with or without a preference list  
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

`init()` returns 0 even if no matching succeeds.

## Repeated matching with new handlers

Matching is performed by the handler's `match()` function, which returns the result as `true` or `false`.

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

### <a id="d1-fig-match-loop"></a>Retry or exit based on the match() result

There is no upper limit on the number of iterations.

When match() returns true, a new handler is created and tried again. The loop ends when it returns false. There is no limit on the number of iterations.

> Retry or exit based on the match() result  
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

There is no upper limit on the number of iterations. Therefore, if there is a handler that keeps returning `true`, the loop does not end.

Also, if initialization of the first candidate fails and the result is `false`, the loop ends. Even if a device of the same kind comes later, this loop does not try it.

## Device search conditions

Device search means picking, from the enumerator's devices, those that meet the handler's conditions.

The handler's `match()` first calls the `acquireMediaDevice()` function, which finds and occupies a device. When this function looks for a device, it uses the enumerator's search function `DeviceEnumerator::search()`.

The search function skips devices that are already marked as occupied, without examining them. It checks for the mark with the `busy()` function. It then returns the first matching device, and returns `nullptr` if no device matches.

The object that holds the search conditions is `DeviceMatch`. The conditions are a driver name and entity conditions. A driver is what the Kernel uses to operate hardware. An entity condition is specified with an exact name or a Regular expression. A Regular expression is a notation that uses symbols to describe the shape of the string to find.

`DeviceMatch::match()` decides in the following order.

1. If the driver name differs, the result is `false`.
2. For each specified exact name, it looks for an entity that has a device node. An entity with the same name but no node is skipped, and the search continues.
3. For each regular expression, the entities are checked one by one. A match on only part of the name counts as a match.
4. If everything passes, the result is `true`.

### Branches for busy, driver and entity checks

If there are no more candidates, the search result is nullptr.

> Branches for busy, driver and entity checks  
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

The Regular expression check follows different rules from the exact name check. Here, finding an entity whose name matches the Regular expression and which also has a device node is called a valid match. The following rules apply to each Regular expression.

- Entities without a node that appear before a valid match is found are skipped.
- If there is no valid match to the end, it is `false`.
- If another entity with a matching name appears after a valid match has been found, it is a duplicate match error and the result is `false`.

The last rule applies even if the second entity has no node. This is because it checks **before the node check** whether a valid match has already been found. Therefore, even when the set of matching entities is the same, the result can differ depending on their order.

| Order of entities matching the regex | Result of this Regular expression check |
| --- | --- |
| No node, has node | Passed |
| Has node, no node | Fails with a duplicate match error |
| Only no node | Fails because there is no valid match |
| Has node, has node | Fails with a duplicate match error |

## Device reservation and process locking

Acquisition and locking have similar names but are different steps. Acquisition means leaving a mark during matching that the device is in use. Locking means preventing use by another Process when a camera is acquired. A Process is one running program.

The function in charge of acquisition is `MediaDevice::acquire()`. This function opens the device and leaves an acquired mark on the object.

The function in charge of locking is `MediaDevice::lock()`. This function places a lock between Processes. It uses the `lockf` function, which locks or unlocks a file or device.

### Device reservation during matching

`acquireMediaDevice()` acquires the device found by the search. Only a successfully acquired device is kept in the handler's device list. When the handler is destroyed, the destructor calls the device's `release()` to release the acquisition.

### Locking during camera acquisition

The lock is intended to prevent other libcamera processes from using the camera while it is in use. It is effective among participants that follow the same scheme.

When the application calls `Camera::acquire()`, this function calls `PipelineHandler::acquire()`. The handler records in `useCount_` the number of times it is in use. After locking, it calls the `acquireDevice()` function, which does the per-camera preparation.

```
If useCount_ is 0, lock all of the handler's devices
    If any one fails, release the locks and return false
Do the camera-specific preparation with acquireDevice()
    On success, increment useCount_
```

If `acquireDevice()` fails, `useCount_` is not incremented. If it fails on first use, the lock is released. If already in use, the lock is kept.

### Locking and camera preparation by use count

If it fails on first use, the locks are released; if already in use, the existing locks are kept.

> Locking and camera preparation by use count  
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

### Unlocking on the final camera release

When the application calls `Camera::release()`, `PipelineHandler::release()` runs only for an acquired camera. The lock is released only on the last release, where `useCount_` was 1. Even then, the claim is kept.

### Limits of lock checks and failure return values

`busy()`, which reads the claim mark, does not check the lock. Therefore, the device search does not check for locks held by other processes.

`acquireMediaDevice()` returns `nullptr` both when the search fails and when the acquisition fails. If the acquisition fails, it does not search again for the next candidate.

On a running camera, `Camera::release()` returns `-EBUSY`.

The `-EBUSY` returned by `Camera::acquire()` does not pin down the cause. The same value can result if the camera state check rejects the call or if `acquireDevice()` fails.

## RkISP1 match success conditions

`PipelineHandlerRkISP1` is the handler in charge of rkisp1 devices. This handler's `match()` does not return `true` just by finding a device; it must create at least one camera.

The terms needed for the content below are as follows.

- The ISP is a processing unit that turns raw data from the image sensor into usable video.
- stats is a device node that receives the image statistics produced by the ISP.
- params is a device node that passes processing settings to the ISP.
- The main path and the self path are the two output paths of the rkisp1 ISP.
- A sensor is a component that receives light and outputs video data.

The Hardware revision in step 2 is a value that indicates the version of the hardware.

| Order | Condition | Result |
| --- | --- | --- |
| 1 | An rkisp1 device with the required entities cannot be reserved. | `false` |
| 2 | There is no hardware revision. | Error log, then `false` |
| 3 | Opening the ISP, stats, or params node, or initializing the main path, fails. | `false` |
| 4 | A self path exists but its initialization fails. | `false` |
| 5 | `createCamera()` is called for each sensor entity. | `true` if any one returns 0 |

The last function in the table, `createCamera()`, creates the camera for one sensor. If it succeeds to the end, it creates a `Camera` that has the sensor's ID. An ID is a name or number that distinguishes a target. It then calls the `registerCamera()` function, which registers the camera, and returns 0.

### Common initialization and per-sensor creation outcomes

Common initialization includes checking the revision, opening nodes, and initializing paths.

> Common initialization and per-sensor creation outcomes  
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

In contrast, there is a query whose failure does not stop camera creation. `createCamera()` queries which params block types are supported. A params block is a group of the processing settings passed to the ISP, divided by function. If this query fails, it logs an error and continues camera creation using default values.

If even one of the two sensors succeeds, the result is `true`. If there is no sensor entity or all of them fail, the result is `false`. If the result is `false` after a device has been acquired, the handler returns the device as it is destroyed.

The comment on `match()` is written as if it allows releasing directly on failure. In contrast, the comment on `acquireMediaDevice()` says not to release directly. RkISP1 leaves the release to the destructor.

## <a id="d1-duplicate-camera-id"></a>Camera registration and duplicate IDs

Camera registration means adding a camera created by a handler to the lists of the handler and the manager. The handler's `registerCamera()` function works in the following order.

1. A weak reference to the camera is added to the handler's list. A weak reference is a reference that points to a target but does not extend the target's lifetime.
2. If there are devices occupied by the handler, it collects the device numbers of the video nodes. A video node is a device node that a program opens to exchange video data. Here, it collects only the capture nodes, from which the program receives video. It puts the collected numbers into the camera's `SystemDevices` property.
3. It calls the `addCamera()` function, which adds a camera to the manager.

A virtual handler with no claimed device skips step 2.

On the manager thread, `addCamera()` locks the mutex that protects the list and compares camera IDs. If the ID is new, it stores the camera in the list. After that, it unlocks the mutex and emits the `cameraAdded` signal.

### ID check and return without a result

Neither branch reports the result to the handler.

> ID check and return without a result  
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

### Rejected duplicate cameras and apparent success

If the ID is a duplicate, `addCamera()` only logs an error and returns.

> Rejected duplicate cameras and apparent success  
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

In this case, the same process could possibly repeat endlessly. However, the result may differ if a derived handler keeps another strong reference. A strong reference is a reference that keeps its target alive.

## Object lifetime and deferred deletion

Object lifetime is determined by who keeps the handler alive. A strong reference keeps its target alive, and a weak reference does not.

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

### Thread-dependent deletion and handler reference release

If another camera still holds the same handler, the device is not returned.

> Thread-dependent deletion and handler reference release  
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

### From manager stop to device return

The `cleanup()` function, which cleans up the manager, works in the following order.

1. The `devicesAdded` connection is disconnected.
2. The camera list is cleared.
3. The pending deferred deletions are processed.
4. The enumerator is released.

According to a source comment, this order is intended to ensure that all cameras are deleted before the enumerator deletes the media devices. The Event loop is not running at this point, so deferred deletion must be processed directly. An Event loop is a repeated task in which a thread takes arriving events and messages one by one and processes them.

> From manager stop to device return  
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

When a device is disconnected, the handler's `disconnect()` function notifies the cameras of the disconnection. This function moves the list of weak references into a local vector and then iterates over it. According to the comment, this is to avoid accessing the member again, because the handler can be destroyed during the iteration.

## Coverage of duplicate ID, device initialization and hotplug tests

Having a test is different from having verified a risk. The table below distinguishes what each test checks.

vimc, which appears in the table, is a virtual media driver used for testing without a real camera. Hotplug means connecting or disconnecting a device while the system is running.

| Test | What it checks | What it does not check |
| --- | --- | --- |
| `CameraIdTest` | Registering the same ID once and three times still yields one camera. | Device reservation, `SystemDevices`, re-reservation of a real device |
| Initialization in `MediaDeviceTest` | Enumeration and vimc search | Acquisition, locking and release within the scope of the initialization code |
| `HotplugTest` | Arrival of disconnect and reconnect signals | Handler destruction, device release |

The following three tests are recommended as additions.

- Entity order for regular expressions
- Lock contention
- Duplicate ID in a handler that holds a device

The fake handler of `CameraIdTest` does not use a media device, and returns `false` once the number of requests is reached. Therefore, the result of this test does not disprove the possibility of an infinite loop.

Verifying with `HotplugTest` requires the uvcvideo driver and root privileges. root privileges are the highest administrator privileges on Linux, which allow changing all settings and devices of the system.

## Impact and regression testing of duplicate ID changes

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | The handler holds a weak reference to the camera, so no ownership cycle is created, and when the last reference to the handler is gone, its destructor releases the device claim. |
| Code to open first | Check the loop condition for `match()` in `pipelineFactoryMatch()`, then open the duplicate ID handling in `registerCamera()` and `addCamera()`. |
| Example change | If the requirement is that `match()` must return `false` when every registration is rejected, review how to propagate the registration result, which is `void`, from `addCamera()` to `createCamera()`. |
| Scope of impact | Changing the return type of the registration function also requires checking the call sites in other handlers. If the loop ends with `false`, later devices of the same type are not attempted in that loop. |
| Regression tests | As a proposed test, give duplicate IDs to a fake handler that acquires a media device, then verify that the `match()` call terminates in finite time and the device is released. |

[Start with the relevant section](#d1-duplicate-camera-id)
