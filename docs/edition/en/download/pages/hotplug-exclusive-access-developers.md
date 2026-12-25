# CameraHalManager notification and open flows with failure causes

Review copy

English translation · human review pending. Review states below refer to the Korean source.

While designing a test that repeatedly connects and disconnects, you will encounter a sequence in which the external camera is removed before the callback is registered. According to the code, this sequence can lead not only to a missed notification but also to invalid memory access.

<details open>
<summary>Terms in this document: ID, API, PRESENT, EXTERNAL, and 6 more</summary>

- **ID**: A name or number assigned to distinguish one particular item from others.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- **EXTERNAL**: A facing value indicating that a camera is classified as attached outside the device rather than on its front or back.
- **EBUSY**: In this Android open path, EBUSY is the lower-layer error for a camera that is not in the Available state or for a failed PipelineHandler acquisition.
- **HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- **EUSERS**: EUSERS is what the Android open entry point returns in place of EBUSY, and it does not prove that another process is using the camera.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **SKIP**: A test result marking that verification was bypassed because a required condition was not met, which does not count as a pass.

Other terms can be found in the Glossary.

</details>

## Before changing the code

| What to check | In this chapter |
| --- | --- |
| Effects of dividing responsibilities | `CameraHalManager` handles IDs and notifications, `Camera` handles usage rights and disconnection state, and `CameraDevice` handles the actual opening, so you can trace a failure by separating the layer in which it occurred. |
| Code to open first | Open `cameraRemoved` of `CameraHalManager` first, then check `setCallbacks` and `open`. |
| Example change | If removal must also be safe when there is no callback, review both the `callbacks_` null check before the `NOT_PRESENT` call and the `callbacks_` assignment that occurs before `mutex_` is acquired. |
| Scope of impact | Even if a null check is added, the risk of deleting `CameraDevice` without checking whether it is open remains, so object lifetime must be reviewed separately. |
| Regression tests | Add a test that connects and then removes an external camera before callback registration and then registers the callback, with the expected result being no invalid memory access and no `PRESENT` for that camera. |

[Start with the relevant section](#d1-dev-removal-branches)

## Starting classes and functions

**Key point:** The notification signals belong to the core API, while `PRESENT`, `NOT_PRESENT`, and integer IDs belong to libcamera's Android adapter.

| Class | Functions to read first | Role |
| --- | --- | --- |
| `CameraManager::Private` | `addCamera`, `removeCamera` | Changes the list, then emits the `cameraAdded` and `cameraRemoved` signals. |
| `CameraHalManager` | `cameraAdded`, `cameraRemoved`, `setCallbacks`, `open` | Assigns IDs and reports status to Android. |
| `CameraDevice` | `initialize`, `open`, `close` | Prepares static information and handles the real open. |
| `Camera` | `acquire`, `release`, `disconnect` | Manages usage rights and the disconnected state. |
| `PipelineHandler` | `acquire`, `release`, `disconnect` | Handles device locking and disconnection notices. |

**Representative flow:** Follow the order of callback registration, external camera connection, notification, opening, and removal. The sections below explain the branches in this order one by one.

The Android adapter description in this chapter is the result of static cross-checking. No Android build or hardware execution was performed.

## Camera addition and PRESENT

**Key point:** `cameraAdded`, when initialization and list registration succeed and `callbacks_` exists, sends `PRESENT`.

1. `addCamera` checks for a duplicate ID string and adds the camera to the list.
2. It releases the lock, then emits the `cameraAdded` signal.
3. `CameraHalManager` determines the classification, creates a `CameraDevice`, and calls `initialize`.
4. On success, it is added to `cameras_`.
5. If `callbacks_` exists, `PRESENT` is sent.

**Cautions**

- The notification at this point has no ID condition. So an internal camera added after callback registration also receives `PRESENT`.
- Without a callback, the camera stays in the list and only the notification is not sent.
- If initialization fails, there is neither list registration nor notification.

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

## Re-notification at callback registration

**Key point:** `setCallbacks` re-sends `PRESENT` only for cameras already in the list whose ID is 1000 or higher.

**Reason:** According to the code comment, internal cameras are assumed to already exist when the Android framework loads the module. External cameras can be discovered before the callback, so they are notified explicitly.

**Example:** If you plug in an external camera first and register the callback later, the notification arrives within the registering call.

**Cautions**

- `callbacks_` assignment, relative to taking `mutex_`, happens **before**. Overlap with add, remove, or open on another thread makes the access unsynchronized.
- If it overlaps with add processing, `PRESENT` for the same camera may be sent twice. Do not assume "exactly once".
- Registering the callback again can repeat the external notifications.

The two items about races are static inference and were not reproduced. Whether the framework serializes the calls has not been checked.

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

## <a id="d1-dev-removal-branches"></a>Branches of removal notification

**Key point:** Removing an external camera in the list while there is no callback dereferences a null pointer. The notification is not simply dropped.

**Removal order**

1. `Camera::disconnect` changes a running state to `Configured`, marks the camera as disconnected, then emits the `disconnected` signal.
2. `removeCamera` deletes it from the manager's list and emits the `cameraRemoved` signal.
3. The adapter looks it up in its own list. If it is absent, it returns immediately.
4. If the ID is 1000 or higher, it calls `NOT_PRESENT` without a null check on the callback.
5. It deletes the `CameraDevice`.

**Cautions**

- If the ID is below 1000, it is deleted without calling the callback.
- Removal before callback registration cannot be considered safe. The actual symptom and whether it occurs on Android have not been checked.
- It deletes without checking whether the camera is open or running. There is a risk that the device structure passed to the framework, and its `priv` pointer, point to a deleted object.
- Removal can also intervene after `open` releases the lock and before the entry point uses the returned object.

On a disconnected `Camera`, a new `acquire` call gives `-ENODEV`. However, `release` is allowed even in the disconnected state. So do not generalize that "all calls fail after disconnection". Handling of pending requests is marked as remaining work.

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

## Temporary acquisition and real open

**Key point:** `acquire` is also called when a camera is registered, but this is not an open.

| Item | Call site | Behavior after acquisition |
| --- | --- | --- |
| Temporary acquisition for initialization | Capability information initialization reached from `initialize` | Builds the stream configuration and static metadata, then calls `release`. |
| Real open | `CameraDevice::open` | Fills in the device structure and keeps usage rights until `close`. |

**Reason:** Building static information requires brief access to the device, and that information is queried before opening.

**Example:** If another process has the device locked at registration time, temporary acquisition fails. In this case the camera is not registered and there is no `PRESENT`.

**Cautions**

- Even if temporary acquisition succeeded, usage rights may not be obtainable at a later open.
- `close` calls `stop` and then `release`. The case where the object is deleted first falls under the removal risk above.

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

## Precedence of ID, configuration, and facing

**Key point:** ID classification and facing determination are separate steps.

**ID classification**

1. If the same ID string has been seen, the previous integer ID and classification are reused.
2. A new camera whose `Location` is External is an external candidate; anything else (including a missing property) is an internal candidate.
3. If a new external candidate has a configuration entry that specifies facing, it is changed to internal.
4. Internal cameras require a configuration file and an entry. External cameras can do without them.
5. Internal cameras are numbered from 0, external cameras from 1000.

**Facing and orientation**

| Condition | Result |
| --- | --- |
| `Location` is Front or Back | The property takes precedence. If it differs from the configuration, only a warning is logged. |
| `Location` is External | The configured facing is used; if none, EXTERNAL. |
| No `Location` | The configured value is used. |
| `Rotation` present | Uses `(360 - 값) % 360`. |
| No `Rotation` | The configured value is used; 0 if there is no configuration. |

**Cautions**

- The configuration accepts only front and back as location, and rotation must be at least 0 and less than 360. If any one is violated, the whole file is invalid.
- A configuration file that exists but cannot be opened is treated like a missing file.
- An external camera without a configuration entry also leaves an error log saying it is "not described in the configuration". Do not judge from this log alone that registration failed.
- The ID mapping exists only in process memory and remains after removal. It is not guaranteed to be the same after a port change or restart.
- If initialization of a new camera fails, the mapping and counts are not updated.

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

## Locking and reentrancy risks

**Key point:** The adapter waits for work on another thread, or calls framework callbacks, while holding `mutex_`.

**Possible deadlock**

1. `open` takes `mutex_`.
2. `Camera::acquire` sends a blocking call to the `CameraManager` thread and waits for completion.
3. If that thread, in `cameraAdded` or `cameraRemoved`, is waiting for the same `mutex_`, they wait for each other.

Temporary acquisition during registration already runs on the `CameraManager` thread, so the blocking call becomes a direct call.

**Reentrancy risk**

The add, remove, and re-notification callbacks are called inside the lock. `mutex_` is not a recursive lock, so it is unsafe for a callback to call `open` or `getCameraInfo` synchronously on the same thread.

**Caution:** Both risks are static inference. They were not reproduced, and whether the framework actually reenters synchronously was not checked.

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

## How return values change across layers

**Key point:** Causes in lower layers are merged or discarded as they propagate upward.

| Layer | Condition | Return |
| --- | --- | --- |
| `CameraHalManager::open` | No callback or no such ID | `-ENODEV` |
| `Camera::acquire` | Disconnected | `-ENODEV` |
| `Camera::acquire` | Not in the Available state | `-EBUSY` |
| `PipelineHandler::acquire` | Device lock failure or `acquireDevice` failure | `false`, `-EBUSY` at the upper level |
| Android open entry point | `-EBUSY` | `-EUSERS` |
| Android open entry point | Other errors | Passed through as is |

**Scope of exclusivity**

- The handler's first acquisition locks all related media devices. Locking fails if a file descriptor is invalid or `lockf` fails.
- Within the same process, `useCount_` is shared, and the last `release` unlocks.
- Even if the log says "in use by another process", it may be an `acquireDevice` failure.

**Cautions**

- When opening fails, `*device` is not written, and there is no notification withdrawal or retry.
- `hal_init` discards the initialization return value and always returns 0. Configuration errors and startup failures must be checked in the logs.
- The open entry point does not check the `atoi` result, so a non-numeric name can be interpreted as 0.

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

## Test scope and remaining checks

**Key point:** All tests in this WSL environment were skipped. They did not pass.

| Test | Scope it is meant to check | Result this time |
| --- | --- | --- |
| `hotplug-cameras` | Checks that, after UVC is unbound and bound, the `CameraManager` removal and addition signals are each received within 1000ms. | SKIP(77) because `uvcvideo` was not loaded. |
| `statemachine` | Checks camera state transitions and calls in invalid states. | SKIP(77) because there was no device. |

Neither test verifies the adapter's `PRESENT` notification, ID classification, missing callbacks, concurrency, or removal of an open device.

**Integration tests to add first**

1. External camera addition and removal before callback registration
2. Classification by configuration and ID on reconnection
3. Return values on open failure
4. Race between open and removal
5. Removal of an open device

**Next action:** `cameraRemoved`: in the `NOT_PRESENT` call, first check the internal code for a `callbacks_` null check.
