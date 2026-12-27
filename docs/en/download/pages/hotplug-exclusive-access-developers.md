# Connection Notifications and the Right to Use a Camera

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Receiving a PRESENT notification after plugging an external camera into an Android device does not mean that the subsequent open has also succeeded. On removal too, the time at which the camera disappears from the list may differ from the time at which the camera Object disappears.

<details open>
<summary>Terms in this document: PRESENT, Callback, NOT_PRESENT, HAL, and 14 more</summary>

- **PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- **Callback**: A function registered in advance to be called when a state change occurs.
- **NOT_PRESENT**: A status value that tells the framework a camera is gone.
- **HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Android Framework**: The system code in Android that sits between apps and the HAL. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **EBUSY**: EBUSY is an error returned when a request cannot be handled in the current state. In the Android camera open path, it is passed up from a lower layer when the camera is not in the Available state or PipelineHandler fails to acquire the camera. In the V4L2 compatibility layer, for example, it can be returned when a file without buffer control calls QBUF, when S_FMT is called while a file with higher priority exists, or when REQBUFS with count 0 is called while mappings or streaming remain.
- **EUSERS**: EUSERS is what the Android open entry point returns in place of EBUSY, and it does not prove that another process is using the camera.
- **unbind**: Disconnecting a Kernel driver from a device. The Hotplug test uses this operation instead of physically unplugging the camera.
- **bind**: Connecting a device to a Kernel driver. The Hotplug test uses this operation instead of physically plugging the camera back in.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

In the Android Adapter, start reading from CameraHalManager::cameraAdded(). This function classifies the camera, creates a CameraDevice and adds it to the list if initialize() succeeds. If a Callback is registered, it then reports PRESENT, which signifies that the camera exists. The actual open goes through CameraHalManager::open() and is handled by CameraDevice::open(), so the temporary acquisition made while preparing information must be distinguished from the acquisition made for opening. Removal is handled by cameraRemoved(), and the current code deletes the CameraDevice from the list without checking whether the camera is open or capturing. The Camera Object may remain if the application holds a reference to it, but the lifetime of the CameraDevice is separate, so unplugging a camera in use cannot be guaranteed to be safe. The PRESENT and NOT_PRESENT notifications are behavior specific to Android.

[Connection Paths from Apps to Cameras · Android HAL](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-stack) · [Removal by registration, class and callback](#d1-fig-dev-removal-branches)

[Android notification and opening](https://ttolsun.github.io/libcamera-sdd/en/hotplug-exclusive-access-vendors.html)

## Object responsibilities between libcamera and Android

First, let’s see which objects manage the list and notifications in the adapter between the Android framework and libcamera.

The object that manages the camera list in libcamera is `CameraManager`. This object works on a dedicated Thread. A Thread is a flow that executes tasks in order within a running program.

One camera is represented by a `Camera` object. Processing that differs by device type is handled by a responsible object called the pipeline handler.

The camera list for the whole adapter is managed by `CameraHalManager`. The adapter wraps each `Camera` in a `CameraDevice` object and keeps it.

`CameraManager` sends a signal when a camera is added or removed. A signal is a notification mechanism that calls functions connected to it in advance. `CameraHalManager` connects its own functions to this signal when it starts.

The Android framework registers callbacks with the adapter. A callback is a function registered in advance so that it is called when a state change occurs.

The adapter uses this callback to report `PRESENT` or `NOT_PRESENT`. `PRESENT` is a status value meaning that the camera is present, and `NOT_PRESENT` is a status value meaning that the camera is gone. When reporting, it refers to the camera by an integer ID, a number that tells cameras apart.

The addition and removal signals belong to libcamera's common API. An API is the point of contact through which other code uses a feature. In contrast, `PRESENT`, `NOT_PRESENT`, and the integer ID belong to libcamera's Android adapter.

The representative flow is as follows. Here, an external camera is a camera connected outside the device.

1. The framework registers the callback.
2. An external camera is connected.
3. The adapter announces the camera.
4. The framework opens the camera.
5. The camera is removed.

When reading the code, start with the functions in the table below. `CameraManager::Private` is the class that implements the internal behavior of `CameraManager`, and `PipelineHandler` is the class of the pipeline handler.

| Class | Functions to read first | Role |
| --- | --- | --- |
| `CameraManager::Private` | `addCamera`, `removeCamera` | Changes the list, then emits the `cameraAdded` and `cameraRemoved` signals. |
| `CameraHalManager` | `cameraAdded`, `cameraRemoved`, `setCallbacks`, `open` | Assigns IDs and reports status to Android. |
| `CameraDevice` | `initialize`, `open`, `close` | It prepares the information queried before opening and handles the actual open. |
| `Camera` | `acquire`, `release`, `disconnect` | Manages usage rights and the disconnected state. |
| `PipelineHandler` | `acquire`, `release`, `disconnect` | Handles device locking and disconnection notices. |

## Conditions for camera addition and PRESENT notification

When a camera is added, the adapter prepares the camera, puts it in the list, and sends `PRESENT`. To send the notification, initialization and registration in the list must succeed, and the stored callback `callbacks_` must exist.

1. First, the `addCamera` function on the `CameraManager` side checks whether the camera's ID string is a duplicate and puts it into the list. An ID string is the name by which libcamera distinguishes cameras.
2. This function releases the list lock and then emits the `cameraAdded` signal.
3. `CameraHalManager` classifies it as internal or external and creates a `CameraDevice`.
4. Next, it calls the `initialize` function of this object to prepare the camera information.
5. On success, it is added to the adapter's list `cameras_`, and if there are callbacks, `PRESENT` is sent.

```
Add to list: check for a duplicate ID string
Unlock, then send the added signal
Adapter: decide the classification and create CameraDevice
On successful initialization, register in the adapter list
If a callback exists, notify PRESENT
```

### Add paths by init result and callback

The notification at addition time has no condition that the ID be 1000 or higher.

> Add paths by init result and callback  
> CameraManager · Add to list, then signal  
> No duplicate ID  
> cameraAdded  
> CameraHalManager · Classify and initialize  
> Required config satisfied  
> Success  
> Failure  
> CameraHalManager · Register  
> in cameras\_  
> Init succeeds  
> CameraHalManager · Return  
> without notification  
> Init fails  
> Callback exists  
> No callback  
> CameraHalManager · Call  
> PRESENT  
> callbacks\_ exists  
> CameraHalManager · Keep  
> registration only  
> No callbacks\_  
> The notification at addition time has no condition that the ID be 1000 or  
> higher.  
> v1 · CameraManager · Add to list, then signal  
> v1 → v2 · cameraAdded  
> v2 · CameraHalManager · Classify and initialize  
> v2 → v3 · Success  
> v2 → v4 · Failure  
> v3 · CameraHalManager · Register in cameras\_  
> v4 · CameraHalManager · Return without notification  
> v3 → v5 · Callback exists  
> v3 → v6 · No callback  
> v5 · CameraHalManager · Call PRESENT  
> v6 · CameraHalManager · Keep registration only

The exceptions and cautions are as follows.

- The notification at this point has no condition on the ID number. Therefore, a built-in camera added after callback registration also receives `PRESENT`.
- Without a callback, the camera stays in the list and only the notification is not sent.
- If initialization fails, there is neither list registration nor notification.

## Rules for integer IDs and facing

The adapter determines the integer ID and facing of an added camera. Facing is a value indicating which direction the camera is reported as: front, back, or external. ID classification and the facing decision are separate steps.

Two kinds of data are used for the decision. One is the properties that the camera has: the location is `Location` and the rotation angle is `Rotation`. The other is the entries written for each camera in the HAL configuration file.

IDs are classified in the following order.

1. If the same ID string has been seen, the previous integer ID and classification are reused.
2. If the new camera's `Location` is External, it is a candidate for an external camera. Otherwise, including when the property is absent, it is a candidate for an internal camera.
3. If a new external candidate has a configuration entry that specifies facing, it is changed to internal.
4. Internal cameras must have a configuration file and an entry. External cameras do not need them.
5. Internal cameras are numbered from 0, and external cameras from 1000.

The reason for changing the classification, as in item 3, is that a camera that libcamera reports as external may actually be built into the device. This case is common with UVC cameras built into laptops. UVC is the standard for USB video devices.

### ID reuse and external or internal number candidates

A candidate number is stored as a new mapping only if initialization succeeds.

> ID reuse and external or internal number candidates  
> CameraHalManager · Look up ID string  
> Camera added  
> Seen before  
> First seen  
> CameraHalManager · Reuse  
> previous ID  
> Existing entry  
> CameraHalManager · Check  
> location and config  
> New camera  
> From 1000  
> From 0  
> CameraHalManager · External  
> number candidate  
> External location, no config  
> CameraHalManager · Internal  
> number candidate  
> Otherwise, or config specified  
> A candidate number is stored as a new mapping only if initialization  
> succeeds.  
> v1 · CameraHalManager · Look up ID string  
> v1 → v2 · Seen before  
> v1 → v3 · First seen  
> v2 · CameraHalManager · Reuse previous ID  
> v3 · CameraHalManager · Check location and config  
> v3 → v4 · From 1000  
> v3 → v5 · From 0  
> v4 · CameraHalManager · External number candidate  
> v5 · CameraHalManager · Internal number candidate

The facing and orientation are determined by the following conditions. Here, orientation is the angle that compensates for screen rotation. In the table, Front is the front side and Back is the rear side, and `EXTERNAL` is the value for a camera classified as connected outside the device.

| Condition | Result |
| --- | --- |
| `Location` is Front or Back | The property takes precedence. If it differs from the configuration, only a warning is logged. |
| `Location` is External | The facing in the configuration is used; if there is none, it is `EXTERNAL`. |
| No `Location` | The configured value is used. |
| `Rotation` present | Uses `(360 - 값) % 360`. |
| No `Rotation` | The configured value is used; 0 if there is no configuration. |

The reason for subtracting the `Rotation` value from 360 is that the reference for the rotation direction differs. The libcamera property is counterclockwise, and the value that Android requires is clockwise.

The exceptions and cautions are as follows.

- The configuration accepts only front and back as location values, and rotation must be at least 0 and less than 360. If any one of these is violated, the whole file is invalid.
- Even if the configuration file exists, it is treated like a missing file if it cannot be opened.
- An error log saying that it is "not described in the configuration" is also left for an external camera that has no configuration entry. This log alone is not enough to conclude that registration failed.
- The mapping between ID strings and integer IDs exists only in Process memory, and it remains even when a camera is removed. A Process is one running program. There is no guarantee that the number stays the same after you change ports or restart.
- If initialization of the new camera fails, the mapping and the camera count are not updated.

## External camera re-notification on callback registration

`setCallbacks` is the function that the framework calls to register callbacks with the adapter. This function stores the callbacks and then sends `PRESENT` again only for those cameras already in the list whose ID is 1000 or higher.

`mutex_` is locked when the list is checked. `mutex_` is the lock shared by the functions that access the adapter's list.

```
Store the passed callback
Acquire the adapter lock
Check the cameras in the list one by one
If the ID is 1000 or higher, resend PRESENT
```

The reason for reporting again only for external cameras is written in the code's explanation. The Android framework assumes that built-in cameras already exist when it loads the module (adapter). External cameras, in contrast, can be discovered before the callback is registered, so they are reported explicitly.

For example, if you plug in an external camera first and register the callback later, you receive the notification within the registration call.

### Callback storage, traversal, resend targets

Callbacks are stored before the lock is taken.

> Callback storage, traversal, resend targets  
> Framework · setCallbacks call  
> Prepare module for use  
> Entry  
> CameraHalManager · Store callbacks\_  
> Before lock  
> Lock acquired  
> CameraHalManager · Iterate list  
> Acquire mutex\_  
> External  
> Internal  
> CameraHalManager · Resend  
> PRESENT  
> ID 1000 or higher  
> CameraHalManager · Skip  
> resend  
> ID below 1000  
> Callbacks are stored before the lock is taken.  
> v1 · Framework · setCallbacks call  
> v1 → v2 · Entry  
> v2 · CameraHalManager · Store callbacks\_  
> v2 → v3 · Lock acquired  
> v3 · CameraHalManager · Iterate list  
> v3 → v4 · External  
> v3 → v5 · Internal  
> v4 · CameraHalManager · Resend PRESENT  
> v5 · CameraHalManager · Skip resend

The exceptions and cautions are as follows.

- The `callbacks_` assignment happens **before** `mutex_` is locked. If it overlaps with an addition, removal, or open on another Thread, it becomes an unsynchronized access.
- If it overlaps with the add processing, `PRESENT` for the same camera may be sent twice. Therefore, you cannot assume that the notification arrives exactly once.
- Registering the callback again can repeat the notifications for external cameras.

## Temporary registration acquire and open-time ownership

`acquire` is the function that obtains the right to use a camera, and `release` is the function that returns that right. The adapter also obtains the right to use a camera when it registers it, but this is not an open.

The temporary acquisition during registration happens in the capability information initialization step that follows from `initialize`. This step creates the stream (video output) configurations and the static metadata, and then returns the right to use the camera. Static metadata is information that is queried before the camera is opened. Creating this information requires brief access to the device, so a temporary acquisition is performed.

The actual open is done in `CameraDevice::open`. After obtaining the right to use the camera, this function fills in the device structure and keeps that right until `close`. The device structure is the object passed to the framework, and the `priv` pointer inside it points to the corresponding `CameraDevice`.

```
Registration: temporarily acquire, create info, return usage right
Open: acquire the usage right again
On success, fill the device struct and keep the usage right
Close: stop video processing, then return the usage right
```

### Registration and open paths by acquire result

The acquisition made during registration is released, and the camera is acquired again on open.

> Registration and open paths by acquire result  
> CameraDevice · Temporary acquire  
> During registration  
> Success  
> Failure  
> Initialize capabilities ·  
> release after info creation  
> Acquisition succeeded  
> CameraHalManager · Abort  
> registration  
> Acquisition failed  
> Later open  
> CameraDevice · acquire in open  
> Open request after registration  
> Success  
> Failure  
> CameraDevice · Keep  
> acquisition  
> Acquisition succeeded  
> CameraDevice · Return error  
> Acquisition failed  
> The acquisition made during registration is released, and the camera is  
> acquired again on open.  
> v1 · CameraDevice · Temporary acquire  
> v1 → v2 · Success  
> v1 → v3 · Failure  
> v2 · Initialize capabilities · release after info creation  
> v3 · CameraHalManager · Abort registration  
> v2 → v4 · Later open  
> v4 · CameraDevice · acquire in open  
> v4 → v5 · Success  
> v4 → v6 · Failure  
> v5 · CameraDevice · Keep acquisition  
> v6 · CameraDevice · Return error

The exceptions and cautions are as follows.

- If another process has the device locked at registration time, the temporary acquisition fails. In this case, the camera is not registered, and there is no `PRESENT` either.
- Even if the temporary acquisition succeeded, a later open may fail to obtain the right to use the camera.
- `close` calls `stop` and then calls `release`. The case where the object is deleted first falls under the risk described in [Camera removal](#d1-dev-removal-branches).

## Open-failure errors across layers

If the open fails, the error value is passed from the lower layer to the upper layer. In this process, the original causes are merged or discarded.

The open entry point is the function that first receives Android's open request. This function goes down through the adapter's `CameraHalManager::open` to `CameraDevice::open` and `Camera::acquire`. `Camera::acquire` in turn delegates the acquisition to the pipeline handler.

`-ENODEV` is the error value used when there is no camera to use or the camera has been disconnected. `-EBUSY` indicates that, on this path, the camera is not in a state where it can be acquired, or that the handler's acquisition failed. Available in the table is the state in which the camera can be acquired.

| Layer | Condition | Return |
| --- | --- | --- |
| `CameraHalManager::open` | No callback or no such ID | `-ENODEV` |
| `Camera::acquire` | Disconnected | `-ENODEV` |
| `Camera::acquire` | Not in the Available state | `-EBUSY` |
| `PipelineHandler::acquire` | Device lock failure or `acquireDevice` failure | `false`, `-EBUSY` at the upper level |
| Android open entry point | `-EBUSY` | `-EUSERS` |
| Android open entry point | Other errors | Passed through as is |

On this path, `-EBUSY` is first created in `Camera::acquire`. The adapter's two `open` functions pass this value up without changing it. The `-EUSERS` returned by the open entry point is not enough on its own to conclude that another process is using the camera.

The figure below shows only the last step, in which `-EBUSY` arrives at the open entry point. `HAL` in the figure refers to this open entry point. `Manager` in the figure is the adapter's `CameraHalManager`, not libcamera's `CameraManager`.

### -EBUSY returned to the open entry point

A case where Manager returns -EBUSY to HAL. HAL passes it to its caller as -EUSERS, while other errors are passed through unchanged.

> -EBUSY returned to the open entry point  
> UML / Sequence  
> HAL  
> Manager  
> Request camera open · Passes camera ID and  
> module  
> \[Device open yields -EBUSY\]  
> Return -EBUSY · HAL maps it to -EUSERS for  
> its caller; other errors stay unchanged  
> A case where Manager returns -EBUSY to HAL. HAL passes it to its  
> caller as -EUSERS, while other errors are passed through unchanged.  
> v1 · HAL · Request camera open  
> v1 → v2 · Device open yields -EBUSY  
> v2 · Manager · Return -EBUSY

Another libcamera process following the same locking scheme may be unable to acquire the shared device. Within the same process, the acquisition count useCount\_ is shared, and the lock is released on the final release.

The exceptions and cautions are as follows.

- Even if the log says that another process is using it, the actual cause may be a `acquireDevice` failure. This function is where the handler prepares the resources needed for acquisition.
- If the open fails, no value is written to `*device`, which would return the result, and there is no notification withdrawal or retry.
- The initialization function `hal_init` discards the initialization return value and always returns 0. Configuration errors and startup failures must be checked in the logs.
- The open entry point does not check the result of `atoi`, which converts a string to a number. Therefore, a non-numeric name can be interpreted as 0.

## <a id="d1-dev-removal-branches"></a>Camera removal notification conditions and deletion risks

When a camera is disconnected, libcamera and the adapter each remove the camera from their own lists. However, removing an external camera from the adapter's list while there is no callback dereferences a null pointer. The result is not merely a missed notification but an invalid memory access.

1. `Camera::disconnect` changes the running state to `Configured` (the configured state), marks it as disconnected, and then sends the `disconnected` signal.
2. The `removeCamera` function deletes the camera from the list in `CameraManager` and sends the `cameraRemoved` signal.
3. The adapter looks for the camera in its own list and returns immediately if it is not there.
4. If the ID is 1000 or higher, `NOT_PRESENT` is reported without checking whether the callback is null.
5. The adapter deletes `CameraDevice`.

```
Mark the camera as disconnected
Erase it from the manager list and send the removed signal
If it is not in the adapter list, exit
If external, notify NOT_PRESENT without checking the callback
Delete CameraDevice
```

### <a id="d1-fig-dev-removal-branches"></a>Removal by registration, class and callback

It does not check whether the camera is open or running before deletion.

If the external camera is registered in the CameraHalManager list, a null pointer is dereferenced when no callback is set. If it is not in the list, the function returns immediately.

> Removal by registration, class and callback  
> CameraHalManager · Search list  
> cameraRemoved received  
> Not registered  
> Return immediately  
> Not in list  
> Internal  
> Delete without notification  
> ID below 1000  
> Callback exists  
> NOT_PRESENT, then delete  
> External, callbacks set  
> No callback  
> Null dereference  
> External, no callbacks  
> It does not check whether the camera is open or running before deletion.  
> v1 · CameraHalManager · Search list  
> v1 → v2 · Not registered  
> v2 · CameraHalManager · Return immediately  
> v1 → v3 · Internal  
> v3 · CameraHalManager · Delete without notification  
> v1 → v4 · Callback exists  
> v4 · CameraHalManager · NOT_PRESENT, then delete  
> v1 → v5 · No callback  
> v5 · CameraHalManager · Null dereference

The exceptions and cautions are as follows.

- If the ID is below 1000, it is deleted without calling the callback.
- The order in which an external camera is removed before the callback is registered cannot be considered safe.
- The deletion happens without checking whether the camera is open or running. There is a risk that the device structure handed to the framework and its `priv` pointer point to a deleted object.
- Removal can also intervene after the adapter's `open` releases the lock and before the entry point uses the returned object.
- Newly calling `acquire` on a disconnected `Camera` results in `-ENODEV`. In contrast, `release` is allowed even in the disconnected state. Therefore, you cannot generalize that every call fails after disconnection.
- The handling of pending requests (video capture jobs) is marked as a remaining task.

## Adapter lock deadlock and callback reentrancy risks

While holding `mutex_`, the adapter waits for work on another Thread or calls the framework's callbacks. Because of this, there are risks of deadlock and reentrancy.

The first risk is deadlock. Deadlock is a state in which two or more execution flows cannot proceed because each waits for the other's work to finish. Deadlock can occur in the following order.

1. The adapter's `open` acquires `mutex_`.
2. `Camera::acquire` sends a blocking call (a call that waits until it finishes) to the `CameraManager` thread.
3. If that thread is waiting for the same `mutex_` in `cameraAdded` or `cameraRemoved`, the two threads end up waiting for each other.

```
Calling thread: acquire the adapter lock
Manager thread: wait for the same lock while handling an add or removal
Calling thread: wait for the manager thread to finish the acquire work
Result: each waits for the other
```

### Mutual wait between mutex\_ and blocking acquire

> Mutual wait between mutex\_ and blocking acquire  
> Calling thread · Acquire mutex\_  
> Enter open  
> Events overlap  
> Open continues  
> CameraManager thread · Wait  
> for mutex\_  
> Addition or removal overlaps open  
> Calling thread · Wait in  
> blocking acquire  
> Other thread  
> Lock not released  
> No response  
> Two threads · Mutual wait  
> Both conditions above hold at once  
> v1 · Calling thread · Acquire mutex\_  
> v1 → v2 · Events overlap  
> v1 → v3 · Open continues  
> v2 · CameraManager thread · Wait for mutex\_  
> v3 · Calling thread · Wait in blocking acquire  
> v2 → v4 · Lock not released  
> v3 → v4 · No response  
> v4 · Two threads · Mutual wait

The second risk is reentrancy. Reentrancy is when a function of the same object is called again before a function has finished. The callbacks for addition, removal, and re-notification are called inside the lock. `mutex_` is not a recursive lock that the same thread can acquire repeatedly. Therefore, it is not safe for a callback to synchronously call `open` or `getCameraInfo`, a function that queries camera information, on the same Thread.

There is an exception to the deadlock sequence. The temporary acquisition during registration already runs on the `CameraManager` Thread, so the blocking call becomes a direct call. Because there is no step that waits for another Thread to finish, the temporary acquisition does not fall under the deadlock sequence above. This exception concerns deadlock; it is not an exception to the reentrancy risk.

## Existing test coverage and adapter integration tests

libcamera's `hotplug-cameras` test performs an unbind on a UVC device and then a bind again, and checks that the removal signal and the addition signal from `CameraManager` are each received within 1000ms. An unbind disconnects the Kernel driver from the device, and a bind connects the device to the driver.

The `statemachine` test checks camera state transitions and calls made in the wrong state.

To run the `hotplug-cameras` test, the `uvcvideo` driver must be loaded. This driver is the Kernel driver that handles UVC devices. The `statemachine` test requires a device to test.

Neither of the two tests verifies the adapter's `PRESENT` notification, ID classification, the case with no callbacks, concurrency, or removal of an open device. Therefore, the following integration tests should be added first.

1. Adding and removing an external camera before callback registration
2. Classification by configuration and ID on reconnection
3. Return values on open failure
4. Race between open and removal (a situation where multiple execution flows overlap)
5. Removal of an open device

In in-house code, you must first check whether `cameraRemoved` checks if `callbacks_` is null before calling `NOT_PRESENT`.

## Change scope and regression test for callback-free removal

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | `CameraHalManager` handles IDs and notifications, `Camera` handles usage rights and disconnection state, and `CameraDevice` handles the actual opening, so you can trace a failure by separating the layer in which it occurred. |
| Code to open first | Open `cameraRemoved` of `CameraHalManager` first, then check `setCallbacks` and `open`. |
| Example change | If removal must also be safe when there is no callback, review both the `callbacks_` null check before the `NOT_PRESENT` call and the `callbacks_` assignment that occurs before `mutex_` is acquired. |
| Scope of impact | Even if a null check is added, the risk of deleting `CameraDevice` without checking whether it is open remains, so object lifetime must be reviewed separately. |
| Regression tests | Add a test that connects and then removes an external camera before callback registration and then registers the callback, with the expected result being no invalid memory access and no `PRESENT` for that camera. |

[Start with the relevant section](#d1-dev-removal-branches)
