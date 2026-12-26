# External camera notification, classification, and open-failure handling

Review copy

English translation · human review pending. Review states below refer to the Korean source.

External camera notification and classification is the behavior in which the camera connection code for Android divides cameras into external and internal ones and tells Android that a camera exists. Based on this, you can decide whether to offer external cameras and the scope of concurrent use. It also explains how to check normal operation and how to handle an open failure.

<details open>
<summary>Terms in this document: PRESENT, HAL, Android framework, libcamera, and 5 more</summary>

- **PRESENT**: A status value with which the Android adapter tells the framework that a camera exists. It does not guarantee that opening succeeds.
- **HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- **Android framework**: The system code in Android that sits between apps and the HAL. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Resource cost**: An estimate, from 0 to 100, of how much shared hardware is used when a camera is in use. A larger value means more use. The HAL reports it for each camera. If the sum for cameras not reported as devices that cannot be used together is 100 or less, Android considers that they can be open at the same time.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

**Can an external camera fail to open after a PRESENT notification?**

[Connection Paths from Apps to Cameras · Android HAL](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-stack) · [Notification timing and open outcomes](#d1-fig-vendor-present-not-open)

## Notification and opening structure for external cameras

What the product must decide is whether to offer external cameras and the scope of concurrent use. Hotplug means connecting or disconnecting a device while the product is running. If the requirements document only says 'hotplug support', you must separately define how far counts as passing.

### Callback relationship between adapter and framework

libcamera is an open-source library that handles cameras with complex structures. The Android framework is the system code in Android that sits between apps and the camera implementation side.

The HAL is the layer that connects this framework and the camera implementation. Here, the adapter means the part that connects libcamera to Android as a HAL.

A callback is a function registered in advance with a request to call it when the state changes. The function the framework uses to register callbacks with the adapter is `setCallbacks`. The adapter reports camera state through the registered callbacks.

`PRESENT` is a notification that a camera is present. `NOT_PRESENT` is a notification that a camera is gone.

### From camera registration to exclusive acquisition

A camera identifier is the name libcamera uses to distinguish cameras. A HAL ID is the number the adapter assigns to a camera. Internal camera numbers start at 0, and external camera numbers start at 1000.

A connected camera is then used in the following order.

1. The adapter checks the camera and adds it to its own camera list. This is called registration.
2. The adapter sends the `PRESENT` notification.
3. The framework asks the adapter to use a camera. This request is the open.
4. The adapter checks the conditions at that moment again and obtains the right to use the camera alone. This right is exclusive access, and obtaining it is called acquisition.

In a normal connection of an external camera, both receipt of `PRESENT` and a successful open occur. Opening is a separate step from the notification, so it can fail even if the notification was received. Therefore, you must connect a camera on the target product and check each of the two results.

Cameras connected before the callbacks are registered are handled differently depending on whether they are external or internal. If an external camera remains in the list, the adapter reports `PRESENT` when the callbacks are registered. No notification is sent for internal cameras at this time. This is because internal cameras are considered to already exist when the Android framework loads the adapter.

## <a id="d1-vendor-requirement-levels"></a>Requirement levels for hotplug and camera use

This section explains how to distinguish, among the customer's requests, the items that are requirements from the items to be decided in the product. A Process is one running program. A configuration file is a file that records values such as the camera location, and it contains per-camera setting entries.

The table below is a starting point for comparison with customer requirements. 'Required' in the 'Category' column means that the item is in the public requirements document; it does not mean that the implementation has been verified. 'Optional' is an item for the product to decide, and 'Unconfirmed' is an item that still needs to be checked. The 'Item' column is the content of the requirement, and the 'Description' column is the related behavior or what to do first.

| Item | Item | Description |
| --- | --- | --- |
| Required | Support for connection and disconnection (hotplug) | The adapter has a path that reports additions and removals. |
| Required | Each camera is used by only one process at a time | The adapter acquires exclusive use of the camera when it opens it. |
| Optional (product decision) | Whether to offer external cameras as a product feature | The adapter can also register an external camera that has no configuration entry. |
| Optional (product decision) | Concurrent use of multiple cameras | You must first define the situations in which cameras are used together in the product. |
| Unconfirmed | Actual concurrent operation of the desired camera combination | This must be checked on the target device. |

### Shared hardware and limits of reported concurrency values

Cameras may share the same hardware path that processes images. While one Process is using such a camera, another Process may be unable to acquire it. Even then, the other Process can still query the camera list.

The adapter reports camera information that includes 'devices that cannot be used together' and 'Resource cost'. Resource cost is an estimate of the amount of shared hardware used when the camera is in use.

The public adapter leaves the list of devices that cannot be used together empty and reports the Resource cost as 0. It puts the same values in every camera, so you must not use these values to conclude that concurrent use is possible.

## PRESENT notification versus successful opening

This section explains the difference between receipt of `PRESENT` and a successful open, and how to check each. `PRESENT` is a notification that the camera has been registered in the list, and it does not guarantee that opening succeeds. Opening the camera right after receiving the notification can still fail, so an open failure after the notification must also be handled.

### Registration conditions for PRESENT delivery

Registration must succeed before a notification can be sent. During registration, the adapter briefly acquires the camera and reads its capability information. At this time, it also initializes the streams and metadata.

A stream is one output through which a camera delivers video. Metadata here is information that holds the characteristics of the camera.

If acquisition or initialization fails, the camera is not added to the list and there is no notification.

If a callback already exists at registration, it receives `PRESENT` immediately. An external camera registered before the callback receives `PRESENT` when the callback is registered, if the camera is still in the list. Therefore, the notification is not missed merely because the camera was connected first.

### Open-time checks of callback, camera list, and access

When the adapter receives an open request, it checks the following conditions again.

1. The notification callback must be registered.
2. The camera with the requested ID must still be in the list.
3. Exclusive use of the camera must be newly obtained at that time.

If any one of these conditions is not met after the notification is received, the adapter returns an error.

### <a id="d1-fig-vendor-present-not-open"></a>Notification timing and open outcomes

If acquisition or initialization fails during registration, there is no notification, and opening can still fail after a notification is received.

An open error is returned if the camera ID is no longer in the list or exclusive access cannot be acquired. If acquisition or initialization fails during registration, no notification is sent.

> Notification timing and open outcomes  
> Adapter · External camera registration  
> Acquire and init succeed  
> Callback exists  
> No callback  
> Adapter · Immediate PRESENT  
> Callback exists at cameraAdded  
> Adapter · PRESENT from  
> setCallbacks  
> Called later, camera still listed  
> After notification  
> After notification  
> Framework · Open request  
> Depends on product behavior  
> Checks pass  
> Checks fail  
> Adapter · Open succeeds  
> ID exists, acquire succeeds  
> Adapter · Return error  
> No ID or acquire fails  
> If acquisition or initialization fails during registration, there is no  
> notification, and opening can still fail after a notification is received.  
> v1 · Adapter · External camera registration  
> v1 → v2 · Callback exists  
> v1 → v3 · No callback  
> v2 · Adapter · Immediate PRESENT  
> v3 · Adapter · PRESENT from setCallbacks  
> v2 → v4 · After notification  
> v3 → v4 · After notification  
> v4 · Framework · Open request  
> v4 → v5 · Checks pass  
> v4 → v6 · Checks fail  
> v5 · Adapter · Open succeeds  
> v6 · Adapter · Return error

### Separate tests for notification and opening

Ask the development team to test connecting and opening a camera on the target product. Record receipt of `PRESENT` and a successful open separately. Both results must appear for it to be normal.

If there is no notification, check the log of the registration process. A log is a record that a program leaves while it is running. If opening fails, check the error code. An error code is a value that tells you what kind of failure the request had.

### Product behavior for open failures after notification

The product behavior must include the case where opening fails after the notification is received. The product must decide whether to retry and how to inform the user.

## Internal and external classification by location and configuration

This section explains the conditions and exceptions under which a camera is handled as external or internal. USB is a standard for connecting a computer and peripheral devices. A camera connected over USB is not always handled as external.

UVC is a standard that defines how video devices such as webcams communicate over USB. Some cameras are reported as external even though they are fixed to the device, such as a UVC camera built into a laptop. The code description states that the intent is to specify the location in the configuration file to correct such cases.

### New camera registration by location and configuration

A new camera is a camera that has not yet been successfully registered in the current process. An internal candidate is a camera being considered for registration as an internal camera. A new camera with no location information at all is also handled as an internal candidate.

A camera that has been registered successfully before is not classified again; registration is retried with the previous ID and classification.

In the table below, the 'Situation' column is the state of the device's report and of the configuration, and the 'Result' column is how the adapter handles it. Classification based on the configuration applies to new cameras. `init` in the table is the function called when the HAL module is initialized.

| Situation | Result |
| --- | --- |
| Reported as external and there is no configuration entry. | Registration is attempted as external. |
| Reported as external, but the configuration specifies front or back. | Classified as internal and registration is attempted. |
| Internal candidate, but there is no configuration file or matching entry. | Not registered, and there is no notification. |
| The configuration file content is invalid. | Internal initialization stops, so neither built-in nor external cameras are registered. |

Even if the configuration file is invalid, the module `init` returns success (0). The error code does not reveal this, so you must check for the `HAL configuration file is not valid` log.

### Registration paths by ID history, location

A previously seen camera is not reclassified, and even when registration is attempted, there is no notification if initialization fails.

> Registration paths by ID history, location  
> Adapter · Check camera identifier  
> Config file not invalid  
> Seen identifier  
> New identifier  
> Adapter · Retry with previous  
> ID and class  
> Seen camera  
> Adapter · Check location and  
> config  
> New camera  
> Keep external  
> Classify as internal  
> No entry  
> Adapter · Try  
> external  
> registration  
> External location, no  
> configured location  
> Adapter · Try  
> internal  
> registration  
> Configured location  
> entry exists  
> Adapter · Do not  
> register  
> Internal candidate,  
> no config entry  
> A previously seen camera is not reclassified, and even when registration is  
> attempted, there is no notification if initialization fails.  
> v1 · Adapter · Check camera identifier  
> v1 → v2 · Seen identifier  
> v1 → v3 · New identifier  
> v2 · Adapter · Retry with previous ID and class  
> v3 · Adapter · Check location and config  
> v3 → v4 · Keep external  
> v3 → v5 · Classify as internal  
> v3 → v6 · No entry  
> v4 · Adapter · Try external registration  
> v5 · Adapter · Try internal registration  
> v6 · Adapter · Do not register

### Location configuration and registration checks for internal cameras

If there is a camera to be treated as built-in, check the location entry in the configuration file with the development team. It is normal if the camera is registered as shown in the results in the table. If it is registered differently or there is no notification, check the configuration entry and the log.

### Precedence between reported and configured locations

If the device reports front or back and the configured value differs, the adapter uses the value reported by the device. The warning log left in this case is `Camera location does not match configuration file`. The configured value takes precedence when the device reports external.

### IDs, classification, and notifications on reconnection

If a camera reconnects with the same camera identifier within the same process, it keeps its previous ID and classification. If there is a callback and re-registration succeeds, a `PRESENT` notification is sent even for a built-in camera.

A camera classified as built-in does not increase the number of cameras reported by the adapter again, even when it reconnects. Removing a built-in camera does not send a `NOT_PRESENT` notification, and the reported number of cameras does not decrease either.

## Notification and opening failure diagnosis and release risks

This section explains the information to secure first when there is no notification or opening fails, and the risks to review before release.

### Registration logs for missing notifications

Check whether the following logs are present. Each log tells you at which stage registration stopped.

- `Failed to temporarily acquire the camera`: The camera could not be acquired temporarily during registration.
- `Failed to initialize camera`: Camera initialization failed, so adding to the list and notification were skipped.
- `HAL configuration file is not valid`: The configuration file is invalid and internal initialization was aborted. Even then, the module `init` returns success (0).

### Checks by open error code

Collect both the error code at the time of failure and the log just before it. The left column of the table below is the value the adapter returned for the open request, and the right column is what to check first.

| Result of the open request | What to check first |
| --- | --- |
| `-EUSERS` | Check whether the camera is already open, whether another process is using it, or whether acquiring device resources failed. |
| `-ENODEV` | Check callback registration, the ID, and whether the camera was disconnected. |
| Any other value | Record the value as is and pass it to the development team. |

Do not conclude from the value `-EUSERS` alone that another app is using the camera. This is because several causes are converted to the same value.

### Test records from connection through reconnection

Ask the development team to run connection, notification, open, disconnection, and reconnection once, in that order, on the target product. Ask them to record the following items for each connection.

- Camera identifiers
- HAL ID
- Notification received
- Error codes and logs

For the HAL ID to appear in the log, you must enable the HAL's Debug log. The Debug log is a record that captures details down to the internal operation of the program.

### Risks of removal before callback registration or during use

The following two risks must be reviewed before release.

- If an external camera is disconnected before the notification callback is registered, the code has a path that performs an invalid memory access.
- Safe shutdown when an open camera is disconnected is marked as remaining implementation work.

## Applicability and acceptance criteria for external camera support

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Separating required items, product decision items, and unverified items helps avoid promising that notification support alone guarantees camera usability. |
| Applicability conditions | This guide applies to products that use the Android adapter of libcamera. |
| Where to start | First, decide whether external cameras will be offered as a product feature. If any camera is to be treated as internal, check the location entry in the configuration file with the development team. |
| Success criteria | For the connection criterion, check by recording receipt of `PRESENT` and a successful camera open separately. For the disconnection criterion, check receipt of `NOT_PRESENT`, that no abnormal termination occurs when disconnecting while open, and that disconnecting before callback registration is safe (receiving a notification before registration is not required). Both criteria must be met. |
| Next checks | If no notification arrives, collect the logs from the registration process; if opening fails, collect the error code at that time and the logs immediately preceding it, and send them to the development team. |

[Start with the relevant section](#d1-vendor-requirement-levels)
