# External camera alert and classification rules, open-failure handling

Review copy

English translation · human review pending. Review states below refer to the Korean source.

External camera notification and classification is the behavior in which the camera connection code for Android divides cameras into external and internal ones and tells Android whether a camera is present. This explains the distinction, the checking method, and the response to open failures that you need when deciding whether to offer external cameras and the scope of concurrent use.

<details open>
<summary>Terms in this document: libcamera, HAL, Android framework, ID, and 4 more</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.
- **Android framework**: The system code in Android that sits between apps and the HAL. It asks the HAL to list and open cameras, and receives state changes through callbacks.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Resource cost**: An estimate, from 0 to 100, of how much shared hardware is used when a camera is in use. A larger value means more use. The HAL reports it for each camera. If the sum for cameras not reported as devices that cannot be used together is 100 or less, Android considers that they can be open at the same time.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.

Other terms can be found in the Glossary.

</details>

## Structure and flow needed for the decision

Hotplug means connecting or disconnecting a device while the product is running. If the requirements document only says 'hotplug support', you must separately decide how far it has to go to pass. Whether to offer external cameras and the scope of concurrent use must also be decided together.

### Related components

libcamera is an open source library that handles cameras with complex structures. The HAL is the layer that connects the Android framework and the camera implementation. The Android framework is the system code between apps and the HAL. In this chapter, the adapter means the part that connects libcamera to the Android HAL.

A callback is a function registered in advance with a request to call it when the state changes. The framework registers callbacks with the adapter through a function called `setCallbacks`. The adapter reports camera state through these callbacks. `PRESENT` is a notification that a camera is present, and `NOT_PRESENT` is a notification that a camera is gone.

### From connection to opening

A camera identifier is the name libcamera uses to distinguish cameras. A HAL ID is the number the adapter assigns to a camera. Internal camera numbers start at 0, and external camera numbers start at 1000.

Registration is when the adapter checks a camera and adds it to its own camera list. Acquisition is obtaining the exclusive right to use the camera alone. Opening is when the framework asks the adapter for the camera in order to use it.

In a normal external camera connection, the adapter registers the camera and then reports `PRESENT`. External cameras that were registered before the callback and remain in the list are reported when the callback is registered. In contrast, for internal cameras registered before the callback, `PRESENT` is not sent when the callback is registered. This is because the Android framework considers internal cameras already present at the time it loads the adapter.

Opening is a separate step from notification, and when the framework requests an open, the adapter checks the conditions at that time again. Therefore, opening can fail even after the notification has been received, and you must verify receipt of the notification and a successful open separately.

## <a id="d1-vendor-requirement-levels"></a>Required, optional, and unconfirmed

This section separates which of the customer's requests are requirements and which are matters to be decided in the product.

The table below is a starting point for comparison with the customer's requirements. 'Required' in the 'Category' column means the item is in the public requirements document; it does not mean the implementation has been verified. 'Optional' is an item to be decided in the product, and 'Unverified' is an item that has not yet been verified. A process is one running program. The configuration file is a file that records values such as camera location, and it contains per-camera configuration entries.

| Item | Item | What has been checked so far |
| --- | --- | --- |
| Required | Support for connection and disconnection (hotplug) | The add and remove notification paths were confirmed in the code. |
| Required | Each camera is used by only one process at a time | The path that obtains exclusive use on open was confirmed in the code. |
| Optional (product decision) | Whether to offer external cameras as a product feature | The adapter can also register an external camera that has no configuration entry. |
| Optional (product decision) | Concurrent use of multiple cameras | The product scenario must be defined first. |
| Unconfirmed | Whether the desired camera combination actually operates concurrently | There is no verification using devices. |

This chapter does not cover how to check on a device that the desired combination operates concurrently.

### Cautions for concurrent use

Cameras that share the same hardware processing path may not be acquirable by another process while one process is using them. Even then, the other process can still query the camera list.

The adapter reports 'conflicting devices' and 'resource cost' in the camera information. The resource cost is an estimate of how much shared hardware is used when the camera is used. The public adapter leaves conflicting devices empty and reports a resource cost of 0. Therefore, do not use these values as grounds for concluding that concurrent use is possible.

## The difference between notification and opening

This section covers whether receiving a `PRESENT` notification can be regarded as a successful open. `PRESENT` is a notification that the camera has been registered in the list, and it does not guarantee that opening will succeed. For example, opening the camera immediately after receiving the notification can still fail, so open failures after the notification must also be handled.

### Conditions for the notification

During registration, the adapter must succeed in briefly acquiring the camera and reading its capability information. At this time, it also initializes streams and metadata. A stream is one output through which the camera sends video, and metadata here is information that holds the camera's characteristics.

If acquisition or stream or metadata initialization fails, the camera is not added to the list and there is no notification either. No automatic retry after this failure has been confirmed.

If a callback already exists at registration, it receives `PRESENT` immediately. An external camera (ID 1000 or higher) registered before the callback receives `PRESENT` when the callback is registered, if it is still in the list. So a notification is not missed merely because the camera was connected first.

### Why opening can fail separately

An open request checks the following conditions again at that time.

1. The notification callback must be registered.
2. The camera with the requested ID must still be in the list.
3. Exclusive use of the camera must be newly obtained at that time.

### Open results after notification

If acquisition or initialization fails during registration, there is no notification, and opening can still fail after a notification is received.

> Open results after notification  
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

### How to check and what to do

Ask the development team to test connecting and opening the camera on the target product. Record receipt of `PRESENT` and a successful open separately; it is normal only when both results appear. If there is no notification or the open fails, check the logs and error codes in the 'First check and next action' section.

### Cautions and scope of verification

Even if opening fails, no behavior that cancels the previously sent notification or automatically retries has been verified. Whether to retry and how to inform the user must be decided in the product.

The explanations in this section are the result of reading and cross-checking the code of the public Android adapter. They were not confirmed by running it on an Android device.

## Exceptions to internal/external classification

This section covers which cameras are treated as external or internal. USB is a standard specification for connecting computers and peripheral devices, but a camera connected over USB is not always treated as external.

UVC is a standard that defines how video devices such as webcams communicate over USB. Some cameras are reported as external even though they are fixed to the device, like a UVC camera built into a laptop. The code description states the intent that a location can be specified in the configuration file to correct this.

### Classification of a new camera

A new camera is a camera that has not yet been successfully registered in the current process. An internal candidate is a camera being considered for registration as an internal camera. A new camera with no location information at all is also handled as an internal candidate.

In the table below, the 'Situation' column is the state of the device's report and the configuration, and the 'Result' column is how the adapter handles it. Classification based on the configuration applies to new cameras. `init` in the table is the function called when the HAL module is initialized. A log is a record that a program leaves while it is running.

| Situation | Result |
| --- | --- |
| Reported as external and there is no configuration entry. | Registration is attempted as external. |
| Reported as external, but the configuration specifies front or back. | Classified as internal and registration is attempted. |
| Internal candidate, but there is no configuration file or matching entry. | Not registered, and there is no notification. |
| The configuration file content is invalid. | Internal initialization is aborted and neither internal nor external cameras are registered. The module `init` returns success (0), so this does not show up as an error code. Check for the `HAL configuration file is not valid` log. |

### Classification at camera registration

A previously seen camera is not reclassified, and even when registration is attempted, there is no notification if initialization fails.

> Classification at camera registration  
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

### How to check and what to do

If there is a camera to be treated as internal, check the location entry in the configuration file with the development team. If it is registered differently from the results in the table, or there is no notification, check the exceptions and logs below.

### When the device report and the configuration differ

If the device reports front or back and the value in the configuration differs, the value reported by the device is used, not the configuration. In this case, check for the `Camera location does not match configuration file` warning log. The configuration value takes precedence when the device reports external.

### When reconnecting

If a camera reconnects with the same camera identifier within the same process, it keeps its previous ID and classification. A camera classified as internal does not increase the camera count reported by the adapter again, even when it reconnects. If there is a callback and re-registration succeeds, an internal camera also sends the `PRESENT` notification.

An internal camera does not send the `NOT_PRESENT` notification even when it is removed, and the reported camera count does not decrease. It has not been verified whether the camera identifier stays the same when the camera is connected to a different port.

## First checks and next action

This section explains the information to secure first when there is no notification or opening fails, and the risks to review before release.

### When the notification does not arrive

Check whether the following logs are present. Each log tells you at which stage registration stopped.

- `Failed to temporarily acquire the camera`: The camera could not be acquired temporarily during registration.
- `Failed to initialize camera`: Camera initialization failed, so adding to the list and notification were skipped.
- `HAL configuration file is not valid`: The configuration file is invalid and internal initialization was aborted. Even then, the module `init` returns success (0).

### When opening fails

Collect both the error code at the time of failure and the logs just before it. An error code is a value that tells you the kind of failure of a request. The left column of the table below is the value returned by the adapter's open request, and the right column is what to check first.

| Result at the Android entry point | What to check first |
| --- | --- |
| `-EUSERS` | Check whether the camera is already open, whether another process is using it, or whether acquiring device resources failed. |
| `-ENODEV` | Check callback registration, the ID, and whether the camera was disconnected. |
| Any other value | Record the value as is and pass it to the development team. |

Do not conclude from the value `-EUSERS` alone that another app is using the camera. This is because several causes are converted to the same value.

### Next action

Ask the development team to run connection, notification, open, disconnection, and reconnection once, in that order, on the target product. Ask them to record the camera identifier, HAL ID, and received notifications at each connection. Also ask them to keep the error codes and logs. For the HAL ID to appear in the log, the HAL's Debug log must be turned on. The Debug log is a detailed record that includes the program's internal operations. This chapter does not cover how to turn on the log.

### Risks to review before release

The following two risks must be reviewed before release.

- If an external camera is disconnected before the notification callback is registered, the code has a path that performs an invalid memory access.
- Safe shutdown when an open camera is disconnected is marked as remaining implementation work.

Both risks were judged by reading the code and have not been reproduced by running it.

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Separating required items, product decision items, and unverified items helps avoid promising that notification support alone guarantees camera usability. |
| Applicability conditions | This guide applies to products that use the libcamera Android adapter, and its explanations are based on code cross-checking, not on execution on a device. |
| Where to start | First, decide whether external cameras will be offered as a product feature. If any camera is to be treated as internal, check the location entry in the configuration file with the development team. |
| Success criteria | For the connection criterion, record receipt of `PRESENT` and successful camera opening separately. For the disconnection criterion, check receipt of `NOT_PRESENT`, that there is no abnormal termination when disconnecting while the camera is open, and that disconnecting before callback registration is safe (receiving a notification issued before registration is not required). Both criteria must be met. The risk of disconnection before registration is inferred from code inspection, not measured, so ask the development team to confirm it. |
| Next checks | If no notification arrives, collect the logs from the registration process; if opening fails, collect the error code at that time and the logs immediately preceding it, and send them to the development team. |

[Start with the relevant section](#d1-vendor-requirement-levels)
