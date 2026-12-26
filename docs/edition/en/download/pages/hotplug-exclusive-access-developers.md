# CameraHalManager notification and open flows with failure causes

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The Android camera adapter is the code that reports cameras found by libcamera to Android and passes Android's open requests to libcamera. This chapter explains the execution order of camera registration, notification, opening, and removal, the state after a failure, and the scope that has not been verified.

<details open>
<summary>Terms in this document: libcamera, Android framework, HAL, thread, and 15 more</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Android framework**: The system code in Android that sits between apps and the HAL. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- **HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **EBUSY**: In this Android open path, EBUSY is the lower-layer error for a camera that is not in the Available state or for a failed PipelineHandler acquisition.
- **EUSERS**: EUSERS is what the Android open entry point returns in place of EBUSY, and it does not prove that another process is using the camera.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **File descriptor**: A number that refers to a file or device opened by a program. The program uses this number to request reads, writes, and locks.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **unbind**: Disconnecting a Kernel driver from a device. The Hotplug test uses this operation instead of physically unplugging the camera.
- **bind**: Connecting a device to a Kernel driver. The Hotplug test uses this operation instead of physically plugging the camera back in.

Other terms can be found in the Glossary.

</details>

## Objects involved and the overall flow

libcamera is software that handles cameras. The Android framework is the Android-side code that requests cameras from the adapter and receives notifications from the adapter. This adapter operates in the position of the HAL (the hardware abstraction layer that connects the Android framework and the camera implementation).

In libcamera, the object that manages the camera list is `CameraManager`. This object works on a dedicated thread.

One camera is represented by a `Camera` object.

A responsible object called a pipeline handler takes care of the processing that differs by device type.

The adapter-wide camera list is managed by `CameraHalManager`.

The adapter wraps each `Camera` in a `CameraDevice` object and keeps it.

`CameraManager` sends a signal when a camera is added or removed. A signal is a notification mechanism that calls functions connected to it in advance. `CameraHalManager` connects its own functions to this signal when it starts.

The Android framework registers callbacks. A callback is a function registered in advance so that it is called when a state change occurs.

Through this callback, the adapter reports `PRESENT` (a status value meaning the camera is present) or `NOT_PRESENT` (a status value meaning the camera is gone). The camera is referred to by an integer ID, that is, a number that tells cameras apart.

The notification signals belong to libcamera's common API (the point of contact through which other code uses its functionality). In contrast, `PRESENT`, `NOT_PRESENT`, and the integer ID belong to libcamera's Android adapter.

| Class | Functions to read first | Role |
| --- | --- | --- |
| `CameraManager::Private` | `addCamera`, `removeCamera` | Changes the list, then emits the `cameraAdded` and `cameraRemoved` signals. |
| `CameraHalManager` | `cameraAdded`, `cameraRemoved`, `setCallbacks`, `open` | Assigns IDs and reports status to Android. |
| `CameraDevice` | `initialize`, `open`, `close` | It prepares the information queried before opening and handles the actual open. |
| `Camera` | `acquire`, `release`, `disconnect` | Manages usage rights and the disconnected state. |
| `PipelineHandler` | `acquire`, `release`, `disconnect` | Handles device locking and disconnection notices. |

The representative flow is as follows. An external camera is a camera connected from outside the device.

1. The framework registers the callback.
2. An external camera is connected.
3. The adapter announces the camera.
4. The framework opens the camera.
5. The camera is removed.

The description of the Android adapter in this chapter is the result of static comparison, that is, of examining the code without running it. No Android build or hardware run was performed.

## Camera addition and the PRESENT notification

When a camera is added, the adapter prepares the camera, puts it in the list, and sends `PRESENT`. The conditions for the notification are that initialization and list registration succeed and that the saved callback `callbacks_` exists.

1. First, the `addCamera` function checks whether the camera's ID string is a duplicate and adds it to the list. The ID string is the name libcamera uses to tell cameras apart.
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

### From addition to PRESENT

The notification at addition time has no condition that the ID be 1000 or higher.

> From addition to PRESENT  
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

## How the integer ID and facing are determined

The adapter determines the integer ID and facing of an added camera. Facing is a value indicating which direction the camera is reported as: front, back, or external. ID classification and the facing decision are separate steps.

Two kinds of data are used for the decision. One is the properties that the camera has: the location is `Location` and the rotation angle is `Rotation`. The other is the entries written for each camera in the HAL configuration file.

IDs are classified in the following order.

1. If the same ID string has been seen, the previous integer ID and classification are reused.
2. If the new camera's `Location` is External, it is a candidate for an external camera. Otherwise, including when the property is absent, it is a candidate for an internal camera.
3. If a new external candidate has a configuration entry that specifies facing, it is changed to internal.
4. Internal cameras must have a configuration file and an entry. External cameras do not need them.
5. Internal cameras are numbered from 0, and external cameras from 1000.

### Order of ID selection

A candidate number is stored as a new mapping only if initialization succeeds.

> Order of ID selection  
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

The facing and the orientation (the screen rotation correction angle) are determined by the following conditions.

| Condition | Result |
| --- | --- |
| `Location` is Front (front side) or Back (rear side) | The property takes precedence. If it differs from the configuration, only a warning is logged. |
| `Location` is External | The facing from the configuration is used. If there is none, it is `EXTERNAL` (classified as connected outside the device). |
| No `Location` | The configured value is used. |
| `Rotation` present | Uses `(360 - 값) % 360`. |
| No `Rotation` | The configured value is used; 0 if there is no configuration. |

The exceptions and cautions are as follows.

- The configuration accepts only front and back as location values, and rotation must be at least 0 and less than 360. If any one of these is violated, the whole file is invalid.
- Even if the configuration file exists, it is treated like a missing file if it cannot be opened.
- An error log saying that it is "not described in the configuration" is also left for an external camera that has no configuration entry. This log alone is not enough to conclude that registration failed.
- The mapping between ID strings and integer IDs exists only in process memory, and it remains even when a camera is removed. There is no guarantee that the number stays the same after changing the port or restarting.
- If initialization of the new camera fails, the mapping and the camera count are not updated.

## Re-notification when the callback is registered

`setCallbacks` is the function that the framework calls to register callbacks with the adapter. This function stores the callbacks and then sends `PRESENT` again only for those cameras already in the list whose ID is 1000 or higher.

```
Store the passed callback
Acquire the adapter lock
Check the cameras in the list one by one
If the ID is 1000 or higher, resend PRESENT
```

The reason is written in a description in the code. The Android framework assumes that built-in cameras already exist when it loads the module (adapter). In contrast, external cameras can be discovered before callback registration, so they are explicitly announced.

For example, if you plug in an external camera first and register the callback later, you receive the notification within the registration call.

### Re-notification at registration

Callbacks are stored before the lock is taken.

> Re-notification at registration  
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

- The assignment to `callbacks_` happens **before** the adapter's lock `mutex_` is taken. If it overlaps with an addition, removal, or open on another thread, it becomes an unsynchronized access.
- If it overlaps with the add processing, `PRESENT` for the same camera may be sent twice. Therefore, you cannot assume that the notification arrives exactly once.
- Registering the callback again can repeat the notifications for external cameras.

The races (situations where multiple execution flows overlap) in the preceding two items were only inferred from the code and have not been reproduced. It has also not been checked whether the framework executes calls sequentially, one at a time.

## Temporary acquisition during registration and the actual open

`acquire` is the function that obtains the right to use a camera, and `release` is the function that returns that right. The adapter also obtains the right to use a camera when it registers it, but this is not an open.

| Item | Call site | Behavior after acquisition |
| --- | --- | --- |
| Temporary acquisition for initialization | Capability information initialization reached from `initialize` | It builds the stream (video output) configuration and static metadata, and then returns. |
| Real open | `CameraDevice::open` | Fills in the device structure and keeps usage rights until `close`. |

Static metadata is information queried before the camera is opened. Creating this information requires briefly accessing the device, so a temporary acquisition is performed.

The device structure filled in during the actual open is an object handed to the framework. The `priv` pointer inside it points to the corresponding `CameraDevice`.

```
Registration: temporarily acquire, create info, return usage right
Open: acquire the usage right again
On success, fill the device struct and keep the usage right
Close: stop video processing, then return the usage right
```

### Temporary acquisition and opening

The acquisition made during registration is released, and the camera is acquired again on open.

> Temporary acquisition and opening  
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
- `close` calls `stop` and then calls `release`. The case where the object is deleted first falls under the risk explained in the removal section.

## Return value when the open fails

If the open fails, the error value is passed from the lower layer to the upper layer. In this process, the original causes are merged or discarded.

`-ENODEV` is the error value used when there is no camera to use or the camera has been disconnected. On this path, `-EBUSY` indicates that the camera is not in a state where it can be acquired, or that the handler's acquisition failed.

| Layer | Condition | Return |
| --- | --- | --- |
| `CameraHalManager::open` | No callback or no such ID | `-ENODEV` |
| `Camera::acquire` | Disconnected | `-ENODEV` |
| `Camera::acquire` | Not in the Available (can be acquired) state | `-EBUSY` |
| `PipelineHandler::acquire` | Device lock failure or `acquireDevice` failure | `false`, `-EBUSY` at the upper level |
| Android open entry point | `-EBUSY` | `-EUSERS` |
| Android open entry point | Other errors | Passed through as is |

The open entry point is the function that first receives Android's open request. The `-EUSERS` that this function returns is not enough on its own to conclude that another process is using the camera.

The diagram below shows only the last step, in which `-EBUSY` arrives at the open entry point. `HAL` in the diagram refers to this open entry point. `Manager` in the diagram refers to the adapter's `CameraHalManager`, not libcamera's `CameraManager`.

On this path, `-EBUSY` is first created in `Camera::acquire`. The adapter's two `open` functions pass this value upward without changing it.

### Camera open returning -EBUSY

A case where Manager returns -EBUSY to HAL. HAL passes it to its caller as -EUSERS, while other errors are passed through unchanged.

> Camera open returning -EBUSY  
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

The scope of blocking use by other processes is as follows.

- When the handler is first acquired, it locks all related media devices (objects that represent media devices in the kernel).
- Locking fails if the file descriptor is invalid or the `lockf` call fails.
- Within the same process, the acquisition count `useCount_` is shared, and the lock is released at the last `release`.

The exceptions and cautions are as follows.

- Even if the log says that another process is using it, the actual cause may be a `acquireDevice` failure. This function is where the handler prepares the resources needed for acquisition.
- If the open fails, no value is written to `*device`, which would return the result, and there is no notification withdrawal or retry.
- The initialization function `hal_init` discards the initialization return value and always returns 0. Configuration errors and startup failures must be checked in the logs.
- The open entry point does not check the result of `atoi`, which converts a string to a number. Therefore, a non-numeric name can be interpreted as 0.

## <a id="d1-dev-removal-branches"></a>Branches for camera removal and notification

When a camera is disconnected, libcamera and the adapter each remove the camera from their own lists. However, removing an external camera from the adapter's list while there is no callback dereferences a null pointer. The result is not merely a missed notification but an invalid memory access.

1. `Camera::disconnect` changes the running state to `Configured` (the configured state), marks it as disconnected, and then sends the `disconnected` signal.
2. The `removeCamera` function removes it from the list of `CameraManager` and sends the `cameraRemoved` signal.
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

### Adapter removal branch

It does not check whether the camera is open or running before deletion.

> Adapter removal branch  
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
- Removal before callback registration cannot be considered safe. The actual symptom and whether it occurs on Android have not been checked.
- The deletion happens without checking whether the camera is open or running. There is a risk that the device structure handed to the framework and its `priv` pointer point to a deleted object.
- Removal can also intervene after the adapter's `open` releases the lock and before the entry point uses the returned object.
- Newly calling `acquire` on a disconnected `Camera` results in `-ENODEV`. In contrast, `release` is allowed even in the disconnected state. Therefore, you cannot generalize that every call fails after disconnection.
- The handling of pending requests (video capture jobs) is marked as a remaining task.

## Locking and reentrancy risks

The adapter's `mutex_` is a lock shared by the functions that access the list. While holding this lock, the adapter waits for work on other threads or calls framework callbacks.

The first risk is deadlock. A deadlock is a state in which two or more flows of execution cannot proceed because each waits for the other's work to finish.

1. The adapter's `open` acquires `mutex_`.
2. `Camera::acquire` sends a blocking call (a call that waits until it finishes) to the `CameraManager` thread.
3. If that thread is waiting for the same `mutex_` in `cameraAdded` or `cameraRemoved`, the two threads end up waiting for each other.

```
Calling thread: acquire the adapter lock
Manager thread: wait for the same lock while handling an add or removal
Calling thread: wait for the manager thread to finish the acquire work
Result: each waits for the other
```

### Ordering that can deadlock

This is a possibility identified by static reasoning, not a reproduced result.

> Ordering that can deadlock  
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
> This is a possibility identified by static reasoning, not a reproduced  
> result.  
> v1 · Calling thread · Acquire mutex\_  
> v1 → v2 · Events overlap  
> v1 → v3 · Open continues  
> v2 · CameraManager thread · Wait for mutex\_  
> v3 · Calling thread · Wait in blocking acquire  
> v2 → v4 · Lock not released  
> v3 → v4 · No response  
> v4 · Two threads · Mutual wait

This deadlock sequence has an exception. The temporary acquisition during registration already runs on the `CameraManager` thread, so the blocking call becomes a direct call. There is no step that waits for another thread to finish, so the temporary acquisition does not fall under the deadlock sequence above. This exception concerns the deadlock. It is not an exception to the reentrancy risk below.

The second risk is reentrancy. Reentrancy means that a function of the same object is called again before the function has finished. The callbacks for addition, removal, and re-notification are called while the lock is held. `mutex_` is not a recursive lock (a lock that the same thread can acquire repeatedly). Therefore, it is not safe for a callback to synchronously call `open` or `getCameraInfo` (a function that queries camera information) on the same thread.

The following points could not be verified.

- Both risks were only inferred from the code and were not reproduced.
- Whether the framework actually performs synchronous reentry has also not been verified.

## Test scope and remaining checks

All tests run this time in WSL (a Linux environment inside Windows) were SKIP. SKIP indicates that verification was skipped because the required conditions were not met. It is not a pass.

| Test | Scope it is meant to check | Result this time |
| --- | --- | --- |
| `hotplug-cameras` | After unbinding and binding a UVC (USB video device standard) device, it checks whether the removal signal and the addition signal of `CameraManager` are each received within 1000ms. | The result is SKIP (77) because the `uvcvideo` driver is not loaded. |
| `statemachine` | It checks camera state transitions and calls made in the wrong state. | SKIP(77) because there was no device. |

Neither test verifies the adapter's `PRESENT` notification, ID classification, the case with no callbacks, concurrency, or removal of an open device.

The integration tests to add first are as follows.

1. Adding and removing an external camera before callback registration
2. Classification by configuration and ID on reconnection
3. Return values on open failure
4. Race between open and removal
5. Removal of an open device

The first thing to check is whether `cameraRemoved` in your in-house code checks if `callbacks_` is null before calling `NOT_PRESENT`.

## Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | `CameraHalManager` handles IDs and notifications, `Camera` handles usage rights and disconnection state, and `CameraDevice` handles the actual opening, so you can trace a failure by separating the layer in which it occurred. |
| Code to open first | Open `cameraRemoved` of `CameraHalManager` first, then check `setCallbacks` and `open`. |
| Example change | If removal must also be safe when there is no callback, review both the `callbacks_` null check before the `NOT_PRESENT` call and the `callbacks_` assignment that occurs before `mutex_` is acquired. |
| Scope of impact | Even if a null check is added, the risk of deleting `CameraDevice` without checking whether it is open remains, so object lifetime must be reviewed separately. |
| Regression tests | Add a test that connects and then removes an external camera before callback registration and then registers the callback, with the expected result being no invalid memory access and no `PRESENT` for that camera. |

[Start with the relevant section](#d1-dev-removal-branches)
