# Capture Completion and File Output in cam

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You may capture one frame with cam, see the completion line, and still find the intended save folder empty. The completion line only reports that the request was processed, not that the file was saved successfully, so the error output and the actual files must be checked separately.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Preparation and normal shutdown order of a cam session](#d1-fig-developers-app-call-order)

## Application call order

The first code to open is CameraSession. Its constructor selects the camera and then performs acquire, generateConfiguration and validate, and `CameraSession::start` continues from applying the configuration through queuing the requests. If `Camera::start` fails, the sink is stopped, and if the initial `queueRequest` fails, both the camera and the sink are stopped.

During normal capture, processRequest on the event loop handles each completed Request. requestComplete ignores a cancelled Request. When the capture limit is reached, the Request is not queued again and captureDone is sent. In normal shutdown, after `Camera::stop` and resource cleanup, the session destructor calls `Camera::release` to release the camera as run returns, and `CameraManager::stop` is called after that. However, if a later session among several cameras fails to start, the function returns immediately, so the shutdown order below does not apply to every failure path.

This is the case where a single camera starts and stops normally.

### <a id="d1-fig-developers-app-call-order"></a>Preparation and normal shutdown order of a cam session

> Preparation and normal shutdown order of a cam session  
> Camera selection and configuration validation  
> The session is created after `CameraManager::start` and  
> acquires the camera.  
> 1  
> Setup  
> Configuration and resource creation  
> After configure, the sink is set up, and buffers are  
> allocated and attached to each Request.  
> 2  
> Prepare  
> Sink and camera start  
> The calls are made in the order sink start,  
> `Camera::start` and `queueRequest`.  
> 3  
> Start  
> Capture stop and resource cleanup  
> After `Camera::stop`, the sink, the Requests and the  
> allocator are cleaned up in that order.  
> 4  
> Teardown  
> Camera manager stop  
> The session destructor calls `Camera::release`, and then  
> `CameraManager::stop` is called last.  
> 5  
> Final  
> This is the case where a single camera starts and stops normally.  
> v1 · Setup · Camera selection and configuration validation · The session is created after `CameraManager::start` and acquires the camera.  
> v2 v1 → v2 · Prepare · Configuration and resource creation · After configure, the sink is set up, and buffers are allocated and attached to each Request. · v1\>v2  
> v3 v2 → v3 · Start · Sink and camera start · The calls are made in the order sink start, `Camera::start` and `queueRequest`. · v2\>v3  
> v4 v3 → v4 · Teardown · Capture stop and resource cleanup · After `Camera::stop`, the sink, the Requests and the allocator are cleaned up in that order. · v3\>v4  
> v5 v4 → v5 · Final · Camera manager stop · The session destructor calls `Camera::release`, and then `CameraManager::stop` is called last. · v4\>v5

## Buffer retention and return in sinks

A sink is an object that consumes a completed frame by sending it to a display or a file. If processRequest returns `true` and the limit has not been reached, cam immediately revives the Request with the `ReuseBuffers` option of reuse and queues it again. If it returns `false`, the sink retains the Request and its buffers until it sends requestProcessed, and sinkRelease, on receiving the signal, queues it again.

FileSink always returns `true` after it finishes writing. KMSSink returns the previously displayed Request when the next display update completes, and if a display update is already pending, it returns `true` without retaining the new Request. `KMSSink::stop` cleans up the retained objects but does not send requestProcessed.

This is the case where KMSSink has accepted a Request for display.

### Request retention and return in the display sink

> Request retention and return in the display sink  
> Display request  
> processRequest returns `false` and the sink retains the  
> Request.  
> 1  
> Accept  
> Display update completion  
> That Request remains as the buffer of the current  
> screen.  
> 2  
> Display  
> Completion of the next display update  
> The sink sends requestProcessed for the previous  
> Request.  
> 3  
> Replace  
> Request requeue  
> If the limit has not been reached, it is queued to the  
> camera again through sinkRelease.  
> 4  
> Return  
> This is the case where KMSSink has accepted a Request for display.  
> v1 · Accept · Display request · processRequest returns `false` and the sink retains the Request.  
> v2 v1 → v2 · Display · Display update completion · That Request remains as the buffer of the current screen. · v1\>v2  
> v3 v2 → v3 · Replace · Completion of the next display update · The sink sends requestProcessed for the previous Request. · v2\>v3  
> v4 v3 → v4 · Return · Request requeue · If the limit has not been reached, it is queued to the camera again through sinkRelease. · v3\>v4

## File output setup failures

setFilePattern returns an error when DNG output is specified for a cam built without TIFF support. In that case `CameraSession::start` is aborted and cam exits with a failure.

This step does not check that the folder exists or that it is writable. Capture therefore starts even if a missing folder is specified, and the failure occurs only when the file is opened. mapBuffer, used to read the buffer, has no return value, and the mapping result is checked with assert.

## Write failures after request completion

writeBuffer of FileSink is a function with no return value. If opening or writing fails, it leaves a message on standard error, but processRequest still returns `true`. The completion line, capture count, requeue and exit code do not reflect this failure, so the file may be missing even when the exit code is 0.

If a write error or partial write occurs in binary output, the remaining planes are not written, and the partial file already created is not deleted. The result of close is not checked. If bytesused is larger than the mapped size, a warning is printed and only the mapped size is written.

| Observed symptom | First check |
| --- | --- |
| Missing file | Whether `--file` was specified, the working location and the failed to open file message |
| Undersized file | The write error or payload size message |
| Missing DNG or PPM | Messages that begin with failed to write |

## The # naming rule and file opening

If no name is given to `--file`, frame-#.bin is used, and if the name ends with /, this default name is appended. The first single # is replaced with the camera and stream names and a sequence number of at least 6 digits. For example, sequence number 0 on the first stream of the first camera gives frame-cam0-stream0-000000.bin.

The help text describes the # in the file name, but the code looks for the first # in the entire path. If a folder name contains #, that one is replaced, and the intended folder may fail to open.

| Binary output name | File open behavior |
| --- | --- |
| With # | Existing content under the same name is cleared and rewritten |
| Without # | Data is appended to the end of the existing file |

[Integration language, version, and save test](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-vendors.html#vendor-save-test) · [Camera discovery](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html) · [Stream candidates and paths](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-developers.html) · [Buffer allocation and registration](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html) · [Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) · [Request cancellation and reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html)
