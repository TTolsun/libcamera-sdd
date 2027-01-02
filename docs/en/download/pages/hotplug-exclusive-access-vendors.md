# Android camera opening and result delivery

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You connect an external camera to take a picture, but opening it can fail even after the connection notification arrives. The adapter between Android and libcamera releases the access it briefly acquired for registration and must acquire it again when the camera is opened. After capture, the picture may still have to wait for conversion and delivery of earlier results.

[Connection Paths from Apps to Cameras](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-stack) · [Notification timing and open outcomes](#d1-fig-vendor-present-not-open)

## External classification and connection notification

The adapter classifies a camera as new if registration has never succeeded for it in the current process. Even a camera reported as external is classified as internal when its HAL configuration location is front or back, while a missing or internal location makes it an internal candidate. Internal registration requires a valid configuration file and a matching camera entry.

When the same libcamera ID reconnects after successful registration, the adapter reuses its previous classification and Android number. If the framework has registered a callback, a function invoked for status changes, the adapter sends PRESENT immediately after successful registration. An external camera registered earlier is reported by setCallbacks if it remains in the list, but the notification can be duplicated if registration overlaps or the callback is registered again.

If no notification arrives, check registration and configuration logs. `Invalid` configuration content produces HAL configuration file is not valid and causes camera manager initialization to fail, even though module init returns 0.

### <a id="d1-fig-vendor-present-not-open"></a>Notification timing and open outcomes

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

## Access for registration and opening

`CameraDevice::initialize()` briefly acquires access to prepare camera characteristics and video output configurations, then releases it. If acquisition or initialization fails, the camera is not added to the list and no PRESENT notification is sent. For an internal camera, the configuration needs facing when the location property is absent and rotation when the rotation property is absent.

On opening, `CameraHalManager::open()` checks the callback and camera list, and `CameraDevice::open()` reacquires access and holds it until close. Opening fails if the device is removed after notification or access cannot be acquired, and the adapter neither retries automatically nor withdraws the notification.

For `-ENODEV`, check callback registration, the ID, and whether the camera was removed. Do not assign a single cause to `-EUSERS`, which can indicate an already open camera, use by another process, or failure to acquire device resources. The vendor should record the error and logs and define product behavior for retries and user guidance.

### Registration and open paths by acquire result

> Registration and open paths by acquire result  
> `CameraDevice` · Temporary acquire  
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
> `CameraDevice` · acquire in open  
> Open request after registration  
> Success  
> Failure  
> `CameraDevice` · Keep  
> acquisition  
> Acquisition succeeded  
> `CameraDevice` · Return error  
> Acquisition failed  
> v1 · `CameraDevice` · Temporary acquire  
> v1 → v2 · Success  
> v1 → v3 · Failure  
> v2 · Initialize capabilities · release after info creation  
> v3 · CameraHalManager · Abort registration  
> v2 → v4 · Later open  
> v4 · `CameraDevice` · acquire in open  
> v4 → v5 · Success  
> v4 → v6 · Failure  
> v5 · `CameraDevice` · Keep acquisition  
> v6 · `CameraDevice` · Return error

[Application acquisition and release](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html#ownership-release-duty)

## Removal and locking risks

`CameraHalManager::cameraRemoved()` returns if the camera is absent from its list and deletes an internal camera without notification regardless of whether a callback exists. In the figure, the callback-present and callback-absent branches apply only to external cameras. For an external camera it sends NOT_PRESENT before deletion, but does not check whether the callback exists, so removal before callback registration can cause invalid memory access. It also does not check whether the camera is open or capturing, leaving a risk that the framework points to a deleted `CameraDevice`.

The adapter invokes callbacks while holding mutex\_, the lock protecting its list. Reentry occurs when a callback calls the same object before the original call finishes, and a synchronous call to open or getCameraInfo there is unsafe. A deadlock can also occur if opening holds the lock while waiting for an acquisition on the manager thread and that thread is waiting for the same lock.

Temporary acquisition during registration runs directly on the manager thread, so it does not follow that deadlock sequence, but the reentry risk remains. The vendor should test removal without a callback, removal of an open device, and overlapping open and removal, then examine both callback checks and object lifetime.

### Removal by registration, class and callback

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
> v1 · CameraHalManager · Search list  
> v1 → v2 · Not registered  
> v2 · CameraHalManager · Return immediately  
> v1 → v3 · Internal  
> v3 · CameraHalManager · Delete without notification  
> v1 → v4 · Callback exists  
> v4 · CameraHalManager · NOT_PRESENT, then delete  
> v1 → v5 · No callback  
> v5 · CameraHalManager · Null dereference

## Capture completion and JPEG output

When a Request representing one capture completes successfully, the adapter reports the shutter, creates result metadata, and starts any required post-processing. Camera3RequestDescriptor records each output buffer and its status and waits until all output work is finished. PostProcessorWorker handles JPEG conversion, so picture data may still be unavailable when the shutter notification arrives.

A Direct output captures into the Android buffer, while Internal and Mapped outputs read a source and write to a destination buffer. For the latter outputs, a Fence signals when the destination can be used. The adapter waits up to 300 ms before processing and returns a remaining Fence as release_fence if the wait fails.

If the source is missing or fence waiting, destination preparation, or encoding fails, the adapter marks that buffer as erroneous and reports CAMERA3_MSG_ERROR_BUFFER. Other output buffers retain their individual statuses, but the request descriptor is also marked as erroneous and partial_result is not set to 1. On the libjpeg path, insufficient space may not be reported as an error, so the vendor should check JPEG size and actual decoding as well as buffer status. The ChromeOS JEA encoder uses a separate path and needs its own check.

### Post-processing flow for JPEG output

> Post-processing flow for JPEG output  
> Shutter notification  
> The capture time is reported before the  
> post-processing result.  
> 1  
> Complete  
> Source and destination check  
> The destination fence is awaited and the buffer is  
> prepared.  
> 2  
> Prepare  
> JPEG conversion by the worker  
> The worker thread reads the source and produces the  
> JPEG.  
> 3  
> Encode  
> Buffer status update  
> A detected failure becomes a buffer error, and the  
> descriptor completes when no work remains.  
> 4  
> Notify  
> Assumes a request whose libcamera Request completed normally.  
> v1 · Complete · Shutter notification · The capture time is reported before the post-processing result.  
> v2 v1 → v2 · Prepare · Source and destination check · The destination fence is awaited and the buffer is prepared. · v1\>v2  
> v3 v2 → v3 · Encode · JPEG conversion by the worker · The worker thread reads the source and produces the JPEG. · v2\>v3  
> v4 v3 → v4 · Notify · Buffer status update · A detected failure becomes a buffer error, and the descriptor completes when no work remains. · v3\>v4

[Buffer completion and request notification order](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html#order)

## Result ordering and lifetime during stop

If A needs JPEG and B needs only preview, B's result waits for A's post-processing even when B finishes first. `CameraDevice::sendCaptureResults()` returns the ready result metadata and output buffers to the Android camera framework in submission order through the process_capture_result callback. B's shutter notification is sent when B's capture completes and can arrive before A's result. If the whole Request fails, the adapter reports a request error and returns all output buffers as erroneous without shutter notification or post-processing. However, the adapter does not check the return value of `Camera::queueRequest` after placing the descriptor in the queue. If the request is rejected immediately, its descriptor and later results may remain waiting.

`flush()` stops the camera but does not call `CameraStream::flush`, so its return alone does not establish that all post-processing results were delivered. `CameraDevice::stop` clears the descriptors and then releases the streams, with internal buffers also released before the worker is joined. Access by active post-processing to a freed descriptor or buffer is a risk identified by code inspection, not a defect reproduced at runtime.

The vendor should repeatedly test flush, close, and reconfiguration during post-processing, checking each request result, buffer return, and remaining fence. When changing the shutdown path, check the sequence for blocking new work, finishing active work and result handling, and then releasing descriptors and buffers.

### Waiting order of an earlier-finished request

> Waiting order of an earlier-finished request  
> A then B  
> The two descriptors are queued in acceptance order.  
> 1  
> Accept  
> Shutter and post-processing of A  
> A waits for the JPEG conversion to finish.  
> 2  
> A done  
> Shutter of B  
> B is complete, but its result stays behind A.  
> 3  
> B done  
> Delivery of A and B  
> The result of A is sent, followed by the result of B.  
> 4  
> A end  
> The case where A and B were accepted in that order and both captures  
> succeeded.  
> v1 · Accept · A then B · The two descriptors are queued in acceptance order.  
> v2 v1 → v2 · A done · Shutter and post-processing of A · A waits for the JPEG conversion to finish. · v1\>v2  
> v3 v2 → v3 · B done · Shutter of B · B is complete, but its result stays behind A. · v2\>v3  
> v4 v3 → v4 · A end · Delivery of A and B · The result of A is sent, followed by the result of B. · v3\>v4

[Restart after stopping or changing configuration](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#stop)
