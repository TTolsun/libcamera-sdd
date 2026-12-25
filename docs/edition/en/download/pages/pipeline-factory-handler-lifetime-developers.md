# Tracing Factory Registration, match() Loops and Device Release

Review copy

English translation · human review pending. Review states below refer to the Korean source.

In this situation, a code review has pointed out that matching of the same device may repeat if all camera IDs are rejected as duplicates. This possibility is inferred from static analysis and has not been reproduced on a real device.

<details open>
<summary>Terms in this document: match, ID, ISP, DW100, and 3 more</summary>

- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **DW100**: The model name of a hardware unit used to correct image shapes that a lens has bent or distorted.
- **dewarper**: A device that processes video again after the ISP output, for tasks such as lens distortion correction.
- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **vimc**: A virtual media driver used for testing without a physical camera.

Other terms can be found in the Glossary.

</details>

## Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | The handler holds a weak reference to the camera, so no ownership cycle is created, and when the last reference to the handler is gone, its destructor releases the device claim. |
| Code to open first | Check the loop condition for `match()` in `pipelineFactoryMatch()`, then open the duplicate ID handling in `registerCamera()` and `addCamera()`. |
| Example change | If the requirement is that `match()` must return `false` when every registration is rejected, review how to propagate the registration result, which is `void`, from `addCamera()` to `createCamera()`. |
| Scope of impact | Changing the return type of the registration function also requires checking the call sites in other handlers. If the loop ends with `false`, later devices of the same type are not attempted in that loop. |
| Regression tests | As a proposed test, give duplicate IDs to a fake handler that acquires a media device, then verify that the `match()` call terminates in finite time and the device is released. |

[Start with the relevant section](#d1-duplicate-camera-id)

## Factory registration

The trace starts before `match()`, because "who can create a handler" is decided first.

1. `REGISTER_PIPELINE_HANDLER` declares a static `PipelineHandlerFactory` object.
2. The `PipelineHandlerFactoryBase` constructor calls `registerType()`.
3. `registerType()` appends the factory to the end of the `factories()` list.
4. Later, `create()` creates a new handler with `createInstance()`, attaches the factory name, and returns it as a shared pointer.

The `create()` step does not call `match()`.

The `factories()` list is a function-local static variable, so it is initialized on first use. However, this does not guarantee the registration order **between** factories. Name collisions are not checked either.

Placing device-specific processing in handlers follows the design intent of separating common parts from device-specific parts.

### Factory registration and later lookup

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

`CameraManager::Private::init()` creates the `IPAManager` and the enumerator and enumerates devices. If creation or enumeration fails, it returns `-ENODEV`. On success, it calls `createPipelineHandlers()` and then connects the `devicesAdded` signal to that same function. `init()` returns 0 even if no matching succeeds.

The fork in `createPipelineHandlers()` is whether `pipelines_match_list` has a value.

- **If it has a value**, `getFactoryByName()` is called in list order. Names that are not found are skipped, and the function returns when the list is finished.
- **If it has no value**, all are tried in `factories()` order.

The value is built by `GlobalConfiguration`. It looks for the user configuration file first, then the global candidates, and then overrides the result with the non-empty environment variable split on commas. A missing file moves the search to the next candidate, but an open error, parse error, or version mismatch ends the search.

When `devicesAdded` fires, the process is performed again from factory selection.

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

## Repeated matching

`pipelineFactoryMatch()` repeats **creating a new handler and calling `match()`** for one factory. On `true` it tries once more, and it ends at the first `false`.

The typical flow is as follows.

1. The first handler reserves a device, registers a camera, and returns `true`.
2. The same factory creates a second handler.
3. The search skips the reserved device.
4. If no device remains, the result is `false` and the repetition ends.

The reason for repeating is written in a source comment. If there are several devices for the same pipeline, the intent is to create one handler per device to handle them.

There are two pitfalls. There is no upper limit on the number of iterations, so a handler that keeps returning `true` never lets the loop end. Also, if initialization of the first candidate fails and yields `false`, a later device of the same type is not tried in this round.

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

## Device search conditions

The handler's `match()` calls `DeviceEnumerator::search()` via `acquireMediaDevice()`. `search()` skips devices that are `busy()` without checking them, and returns the first matching device.

`DeviceMatch::match()` decides in the following order.

1. If the driver name differs, the result is `false`.
2. For each specified exact name, it looks for an entity with a device node. Same-named entities without a node are skipped and the search continues.
3. For each regular expression, it examines the entities in turn. A partial match counts as a match.
4. If everything passes, the result is `true`.

If there are no entity conditions at all, an equal driver name is enough to pass.

**Here is a puzzle.** If two matching entities have the same composition and differ only in order, is the result the same? With regular expressions, it can differ.

| Order of entities matching the regex | Result |
| --- | --- |
| No node, has node | Passed |
| Has node, no node | Fail |
| Only no node | Fail |
| Has node, has node | Fail |

The cause is the order of checks. Whether a valid match has already been found is checked **before the node check**. So even if the second match has no node, it becomes a duplicate match error. This table was derived from the source and was not tested by execution.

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

## Reservation and locking

There are two stages with similar names that differ from each other.

| Stage | When | What it does |
| --- | --- | --- |
| Reservation `MediaDevice::acquire()` | During matching | Opens the device and marks the object as reserved. |
| Lock `MediaDevice::lock()` | During camera acquisition | Takes an inter-process lock with `lockf`. |

`busy()` reads only the reservation mark. So `search()` does not check locks held by other processes.

`acquireMediaDevice()` returns `nullptr` both when the search fails and when the reservation fails. If reservation fails, it does not search again for the next candidate. Only successfully reserved devices are kept in the list of the handler, and the handler destructor calls `release()`.

`Camera::acquire()` calls `PipelineHandler::acquire()`.

- If `useCount_` is 0, all devices of the handler are locked. If any one fails, the locks are released and `false` is returned.
- `acquireDevice()` must succeed for `useCount_` to increase. A failure on first use releases the lock; if already in use, the lock is kept.
- When the application calls `Camera::release()`, `PipelineHandler::release()` runs only for an acquired camera. Only the last release, where `useCount_` was 1, releases the locks, and the reservation is retained. On a running camera, `Camera::release()` returns `-EBUSY`. The reservation is freed by `MediaDevice::release()` in the handler destructor.

The `-EBUSY` from `Camera::acquire()` does not determine the cause. The same value can result from failing the camera state check or from a `acquireDevice()` failure.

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

## RkISP1 branches

Reading `PipelineHandlerRkISP1::match()` shows that the condition for `true` is narrower than "a device was found".

| Order | Condition | Result |
| --- | --- | --- |
| 1 | An rkisp1 device with the required entities cannot be reserved. | `false` |
| 2 | There is no hardware revision. | Error log, then `false` |
| 3 | Opening ISP, stats, or params, or initializing the main path, fails. | `false` |
| 4 | A self path exists but its initialization fails. | `false` |
| 5 | `createCamera()` is called for each sensor entity. | `true` if any one returns 0 |

The **absence** of a self path is not a failure. The DW100 dewarper is not a required condition either.

`createCamera()` returns a non-zero value if initializing the path to the sensor, creating the sensor object, or loading the IPA fails. If querying the supported params blocks fails, it logs an error and continues with default values. If it reaches the end, it creates a `Camera` with the ID of the sensor, calls `registerCamera()`, and returns 0.

Success of just one of two sensors still yields `true`. If there is no sensor entity or all of them fail, the result is `false`. If the result is `false` after reservation, the handler releases the device as it is destroyed.

Note that the comment on `match()` seems to permit releasing explicitly on failure, while the comment on `acquireMediaDevice()` says not to release explicitly. RkISP1 leaves it to the destructor.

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

## <a id="d1-duplicate-camera-id"></a>Camera registration and duplicate IDs

`registerCamera()` operates in the following order.

1. Adds a weak reference to the camera to the list of the handler.
2. If there are devices, collects the capture video node numbers and puts them in the `SystemDevices` property. Virtual handlers with no device skip this step.
3. Calls `addCamera()`.

`addCamera()` takes a lock on the manager thread and compares IDs. If there is a duplicate, it only logs an error and returns. For a new ID, it stores the camera in the list, releases the lock, and emits the `cameraAdded` signal.

The return type is `void`, so the handler cannot know about a rejection. Even when rejected, `createCamera()` returns 0 and `match()` can be `true`.

A rejected camera was created on the manager thread, so when its last reference disappears it is deleted immediately without deferred deletion, and its handler reference is dropped with it.

**One mystery remains.** If all cameras of a handler are rejected, no camera holds on to that handler. It then releases the device at the end of the iteration, and the next handler can reserve the same device again. This process could repeat endlessly. This is **static inference** and was not reproduced on a real device. The result may differ if a derived handler keeps another strong reference.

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

## Object lifetime and deferred deletion

Finding out who keeps the handler alive explains its lifetime.

| Owner | Target | Reference type |
| --- | --- | --- |
| Local variable in `pipelineFactoryMatch()` | handler | Strong reference, for one iteration |
| `CameraManager::Private` | `Camera` | Strong reference |
| Application | `Camera` | A retained shared pointer is a strong reference |
| `Camera::Private` | handler | Strong reference |
| handler | `Camera` | Weak reference |
| handler | Reserved `MediaDevice` | Strong reference |
| Enumerator | `MediaDevice` | Strong reference |

The handler records cameras weakly, so no ownership cycle forms between the two. When the last camera is deleted and the last reference to the handler disappears, the destructor releases the reservation.

The deleter of `Camera` deletes immediately if the current thread is the owning thread of the camera, and otherwise uses `deleteLater()`.

`cleanup()` disconnects `devicesAdded`, clears the camera list, processes pending deferred deletions, and then releases the enumerator. The event loop is not running at this point, so deferred deletions must be processed explicitly. Cameras with remaining external references are not deleted even by this procedure.

When a device is disconnected, `disconnect()` moves the weak reference list into a local vector and then iterates over it. According to the comment, this is to avoid accessing the member again, since the handler may be destroyed during iteration. Disconnection handling is covered in detail in the next chapter.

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

## Test coverage

Let us separate "there is a test" from "that risk was verified".

| Test | What it checks | What it does not check | This run |
| --- | --- | --- | --- |
| `CameraIdTest` | Registering the same ID once and three times still yields one camera. | Device reservation, `SystemDevices`, re-reservation of a real device | Passed |
| Initialization in `MediaDeviceTest` | Enumeration and vimc search | Within the provided code, reservation, locking, release | Not run |
| `HotplugTest` | Arrival of disconnect and reconnect signals | Handler destruction, device release | Not run |

The fake handler in `CameraIdTest` uses no media device and returns `false` once the requested count is reached. So passing this test does not disprove the possibility of infinite repetition.

`HotplugTest` is skipped without the uvcvideo driver or root privileges.

If tests are added next, we recommend covering regex entity order, lock contention, and duplicate IDs in a handler that holds a device.
