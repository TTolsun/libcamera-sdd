# External camera alert and classification rules, open-failure handling

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The customer requirements document says only "hotplug support," so you need to decide what qualifies as passing. You also need to decide whether external cameras will be offered and the scope of concurrent use.

<details open>
<summary>Terms in this document: libcamera, ID, USB, UVC, and 2 more</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **UVC**: A standard that defines how video devices such as webcams communicate with a computer over a Universal Serial Bus connection.
- **Buffer**: Memory that holds the data of one captured image. The app and the camera take turns using it.
- **HAL**: A hardware abstraction layer that connects the Android framework to the camera implementation.

Other terms can be found in the Glossary.

</details>

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Separating required items, product decision items, and unverified items helps avoid promising that notification support alone guarantees camera usability. |
| Applicability conditions | This guide applies to products that use the libcamera Android adapter, and its explanations are based on code cross-checking, not on execution on a device. |
| Where to start | First, decide whether external cameras will be offered as a product feature. If any camera is to be treated as internal, check the location entry in the configuration file with the development team. |
| Success criteria | For the connection criterion, record receipt of `PRESENT` and successful camera opening separately. For the disconnection criterion, check receipt of `NOT_PRESENT`, that there is no abnormal termination when disconnecting while the camera is open, and that disconnecting before callback registration is safe (receiving a notification issued before registration is not required). Both criteria must be met. The risk of disconnection before registration is inferred from code inspection, not measured, so ask the development team to confirm it. |
| Next checks | If no notification arrives, collect the logs from the registration process; if opening fails, collect the error code at that time and the logs immediately preceding it, and send them to the development team. |

[Start with the relevant section](#d1-vendor-requirement-levels)

## The difference between notification and opening

**Scene (a hypothetical for explanation):** An external camera was connected and the product received a `PRESENT` notification. However, opening the camera immediately afterwards failed.

**Immediate judgment:** `PRESENT` is a notification that "the camera has been registered in the list", not a guarantee that opening will succeed. Open failures must still be handled after the notification.

**Conditions for the notification**

- During registration, the camera must be acquired temporarily and its capability information read successfully. If acquisition or stream/metadata initialization fails, the camera is not added to the list and there is no notification. No automatic retry after this failure has been identified.
- If a callback already exists at registration, `PRESENT` is received immediately.
- An external camera (ID 1000 or higher) registered before the callback receives `PRESENT` when the callback is registered, provided it is still in the list. So connecting it first does not by itself cause the notification to be missed.

**Why opening can fail separately:** An open request is checked again at that moment.

1. The notification callback must be registered.
2. The camera with the requested ID must still be in the list.
3. Exclusive use of the camera must be newly obtained at that time.

**Caution:** Even if opening fails, no behavior that cancels the earlier notification or retries automatically has been identified. The product must decide whether to retry and how to inform the user.

This description results from reading and cross-checking the code of the public Android adapter. It was not confirmed by running it on an Android device.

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

## <a id="d1-vendor-requirement-levels"></a>Required, optional, and unconfirmed

The table below is a starting point for comparison with customer requirements. "Required" means an item in the public requirements documentation; it does not mean that the implementation has been verified.

| Item | Item | What has been checked so far |
| --- | --- | --- |
| Required | Support for connection and disconnection (hotplug) | The add and remove notification paths were confirmed in the code. |
| Required | Each camera is used by only one process at a time | The path that obtains exclusive use on open was confirmed in the code. |
| Optional (product decision) | Whether to offer external cameras as a product feature | The adapter can also register an external camera that has no configuration entry. |
| Optional (product decision) | Concurrent use of multiple cameras | The product scenario must be defined first. |
| Unconfirmed | Whether the desired camera combination actually works concurrently | There is no verification using devices. |

**Cautions for concurrent use**

- Cameras that share the same hardware processing path may be unavailable to another process while one process is using them. The other process can still list them.
- The public adapter leaves "conflicting devices" empty in the camera information and reports a resource cost of 0. Do not conclude from these values that concurrent use is possible.

## Exceptions to internal/external classification

**Key point:** A camera connected over USB is not always treated as "external". Also, when it reconnects with the same camera identifier within the same process, it keeps its previous ID and classification.

**Reason:** Some cameras, such as a UVC camera built into a laptop, are reported as external even though they are fixed to the device. A code comment states the intent that the location can be specified in a configuration file to correct this.

In the table below, classification based on configuration applies to a new camera, that is, a camera that has never been registered successfully in this process.

| Situation | Result |
| --- | --- |
| Reported as external and there is no configuration entry. | Registration is attempted as external. |
| Reported as external, but the configuration specifies front or back. | Classified as internal and registration is attempted. |
| Internal candidate, but there is no configuration file or matching entry. | Not registered, and there is no notification. |
| The configuration file content is invalid. | Internal initialization is aborted and neither internal nor external cameras are registered. The module `init` returns success (0), so this does not show up as an error code. Check for the `HAL configuration file is not valid` log. |

**When the device-reported location differs from the configuration:** If the device reports front or back and the configuration value differs, the value reported by the device is used, not the configuration. In this case, check for the `Camera location does not match configuration file` warning log. The configuration value takes precedence when the device reports external.

**Notifications on reconnection**

- A camera classified as internal does not increase the reported camera count again.
- If there is a callback and re-registration succeeds, an internal camera also sends a `PRESENT` notification.
- It has not been confirmed whether the camera identifier stays the same when connected to a different port.

**Cautions**

- A new camera with no location information at all is treated as an internal candidate.
- Removing an internal camera does not send a `NOT_PRESENT` notification, and the reported camera count does not decrease.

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

## First checks and next action

**First check when no notification arrives:** Check for the following logs.

- `Failed to temporarily acquire the camera`: The camera could not be acquired temporarily during registration.
- `Failed to initialize camera`: Camera initialization failed, so adding to the list and notification were skipped.
- `HAL configuration file is not valid`: The configuration file is invalid and internal initialization was aborted. Even then, the module `init` returns success (0).

**First check when opening fails:** Collect both the error code at the time of failure and the logs immediately before it.

| Result at the Android entry point | What to check first |
| --- | --- |
| `-EUSERS` | Check whether the camera is already open, whether another process is using it, or whether acquiring device resources failed. |
| `-ENODEV` | Check callback registration, the ID, and whether the camera was disconnected. |
| Any other value | Record the value as is and pass it to the development team. |

Do not conclude "another app is using it" from the value `-EUSERS` alone. Several causes are converted to the same value.

**Risks that must be reviewed before release**

- If an external camera is disconnected before the notification callback is registered, the code has a path that performs an invalid memory access.
- Safe shutdown when an open camera is disconnected is marked as remaining implementation work.

Both risks were judged by reading the code and were not reproduced by execution. Buffer ownership issues are covered in Chapter 12.

**Next action:** Ask the development team to run "connect, notify, open, disconnect, reconnect" once in that order on the target product. Ask them to record the camera identifier, HAL ID, and received notifications on each connection, and to keep error codes and logs as well. For the HAL ID to appear in the log, the HAL's Debug log must be enabled.
