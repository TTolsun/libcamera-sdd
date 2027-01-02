# Configuration Precedence and Reproducible Latency Measurement

Review copy

English translation · human review pending. Review states below refer to the Korean source.

If latency remains unchanged after a configuration change, first check which configuration the running libcamera selected and which processing path it actually used. The existence of a configuration file and a change in measured values alone do not prove that the configuration was applied or that the measurement intervals match.

The LTTng tracing tool records timestamps at specific points. The call interval for IPA, an image processing algorithm module, differs from overall app latency. Debayer produces color images from Bayer raw data. It can use a CPU path or an EGL path that uses the GPU. Check the actual path and the measurement start and end points before comparing results.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Configuration file selection path](#d1-fig-developers-configuration-lookup)

## Configuration file lookup and effective values

GlobalConfiguration reads global configuration associated with `CameraManager`. It looks for the user file first, then checks the system configuration and data directories if the file is absent. Files are not merged; only the first file found is used.

HOME/.config is used only when `XDG_CONFIG_HOME` is undefined. If `XDG_CONFIG_HOME` is an empty string, the user path is skipped. An open error other than ENOENT, a parsing error, or a version other than 1 stops the search and leaves no file configuration applied. Environment variable processing continues afterward.

The data path constant already includes the libcamera directory. This differs from the additional libcamera path shown in the documentation, so check the path specified for the build.

Choose one of the three outcomes for each candidate.

| Order | Configuration file candidate |
| --- | --- |
| User | XDG_CONFIG_HOME/libcamera/configuration.yaml |
| System | LIBCAMERA_SYSCONF_DIR/configuration.yaml |
| Data | LIBCAMERA_DATA_DIR/configuration.yaml |

### <a id="d1-fig-developers-configuration-lookup"></a>Configuration file selection path

> Configuration file selection path  
> Check in order  
> Check user, system, then data.  
> 1  
> Choose  
> Missing ·  
> ENOENT  
> Try the next  
> candidate, or stop  
> without a file if  
> none remain.  
> `Valid` · Use file  
> Use the selected  
> file and stop  
> searching.  
> Error · Stop  
> On another open  
> error, parsing  
> error, or version  
> error, stop  
> without a file.  
> 2  
> Choose one of the three outcomes for each candidate.  
> v1 · Choose · Check in order · Check user, system, then data.  
> v2 v1 → v2 · Missing · ENOENT · Try the next candidate, or stop without a file if none remain. · v1\>v2  
> v3 v1 → v3 · `Valid` · Use file · Use the selected file and stop searching. · v1\>v3  
> v4 v1 → v4 · Error · Stop · On another open error, parsing error, or version error, stop without a file. · v1\>v4

## Scope of environment variable overrides

GlobalConfiguration replaces the corresponding settings when any of the six environment variables below is nonempty. Lists replace existing lists rather than being appended to them. LIBCAMERA_IPA_FORCE_ISOLATION becomes `true` for every nonempty value, including 0.

Environment variables are read through `utils::secure_getenv`. Blocking during secure execution depends on build support for secure_getenv or issetugid; if neither is available, getenv is used. Check at each consumer whether a configuration node value is actually used.

IPAManager reads force_isolation inside the HAVE_IPA_PUBKEY condition. `IPAProxy::resolvePath` treats each proxy_paths entry as a directory and appends the worker file name. After the configured paths, it checks only the build path for an uninstalled run, or IPA_PROXY_DIR for an installed build. The implementation takes precedence over the wording in the function comment and documentation.

For example, LIBCAMERA_RPI_TUNING_FILE is an IPA-specific exception. If its value is nonempty, the ipaConfigurationFile helper called by `IPAProxy::configurationFile` returns it before checking config_paths and without checking whether the file exists. Check separately whether the returned path was actually opened.

| Environment variable | Target and consumer |
| --- | --- |
| LIBCAMERA_IPA_CONFIG_PATH | ipa.config_paths, IPAProxy configuration file lookup |
| LIBCAMERA_IPA_FORCE_ISOLATION | ipa.force_isolation, IPAManager |
| LIBCAMERA_IPA_MODULE_PATH | ipa.module_paths, IPAManager |
| LIBCAMERA_IPA_PROXY_PATH | ipa.proxy_paths, `IPAProxy::resolvePath` |
| `LIBCAMERA_PIPELINES_MATCH_LIST` | `pipelines_match_list`, pipeline preference list |
| LIBCAMERA_SOFTISP_MODE | software_isp.mode, SoftwareIsp processing path selection |

## Logs and LTTng trace points

Default logs are written to standard error. LIBCAMERA_LOG_FILE specifies the output destination, and syslog can also be selected. Use `LIBCAMERA_LOG_LEVELS` to specify categories and levels, such as Configuration:DEBUG,Benchmark:INFO, and use LIBCAMERA_LOG_COLOR to adjust colors. Refer to the existing documents for the basic log inspection procedure and IPA lookup and isolation.

LTTng records timestamps at specific points. Check that the Meson tracing setting and lttng-ust dependency are reflected in the installed build, then run the app in a session with userspace libcamera events enabled. Without tracing support, the general macro passes its arguments to an empty function, and the IPA begin and end macros generate no code.

The actual IPA event names are ipa_call_begin and ipa_call_end. They differ from the start and finish names in the documentation, and the IPA trace analyzer also pairs begin and end. Check the actual call sites and collected matching pairs on the target pipeline. This script analyzes IPA call intervals, which do not represent total app latency.

A build with tracing support and an LTTng userspace tracing environment are required.

### Trace collection procedure

> Trace collection procedure  
> Support check  
> Check tracing support in the libcamera build to be  
> run.  
> 1  
> Prepare  
> Session and event activation  
> Select libcamera userspace events.  
> 2  
> Setup  
> Session start and app execution  
> Collect events with the specified input.  
> 3  
> Run  
> Session stop and inspection  
> Check the actual event names and pairs.  
> 4  
> Analyze  
> A build with tracing support and an LTTng userspace tracing environment  
> are required.  
> v1 · Prepare · Support check · Check tracing support in the libcamera build to be run.  
> v2 v1 → v2 · Setup · Session and event activation · Select libcamera userspace events. · v1\>v2  
> v3 v2 → v3 · Run · Session start and app execution · Collect events with the specified input. · v2\>v3  
> v4 v3 → v4 · Analyze · Session stop and inspection · Check the actual event names and pairs. · v3\>v4

## Latency intervals and benchmark boundaries

The interval between request_queue in `PipelineHandler::queueRequest` and request_device_queue in `PipelineHandler::doQueueRequest` may include waits for Fence readiness and the device queue limit. Do not call the difference between these events pure device processing time.

The trace in `Request::Private::completeBuffer` occurs before the buffer is removed from the pending buffer set. `PipelineHandler::completeBuffer` emits `bufferCompleted` before that. `Request::Private::complete` records request_complete after changing the status, and `PipelineHandler::completeRequest` calls `Camera::requestComplete` in submission order. The request_complete timestamp can therefore differ from the time the app observes `requestCompleted`.

`Request::reuse` records a reuse trace before resetting the status and controls. `ReuseBuffers` reconnects existing buffers but does not reuse the Fence. Do not use the `ReuseBuffers` flag if fences are used. At call sites, request_queue and request_device_queue take Request pointers, while request_complete and request_complete_buffer take `Request::Private` pointers. Do not assume their addresses are identical. Assign a distinct app cookie to each concurrent request, and pair it with the submission number and reuse boundary from the app log. Addresses and cookies can recur, and decoded fields may differ between builds. Compare available evidence, match only uniquely associated events, and exclude ambiguous intervals. Refer to the request completion and reuse document for the detailed completion procedure.

Benchmark skips 30 frames and measures the next 30 frames by default. Change these values with software_isp.measure.skip and software_isp.measure.number. If number is 0, no measurement is performed. The finishFrame call that reaches the configured frame count logs aggregate total time and average time per frame, not individual frame values.

`DebayerCpu::process` measures from startFrame before DMA synchronization to finishFrame after synchronization ends. It includes lookup table updates, mapping, and processing thread waits, and excludes capture, waiting before processing, and output signal emission. On a mapping failure, it returns without calling finishFrame, but the frame still counts toward the measured frame count. Its time is omitted from the total while it remains in the average's denominator, which can distort the average. If mapping fails on the final measured frame, no result is logged.

`DebayerEGL::process` measures from startFrame through GPU processing, CPU statistics when needed, and output synchronization to finishFrame. It calls finishFrame even on a processing failure path, so failure time is included in the aggregate. Discard the built-in aggregate from a run with failures instead of using it as a successful result, and repeat without failures or use separate instrumentation to collect individual frame results. The separate `SwStatsCpu::processFrame` measurement covers only frames for which statistics are calculated; do not add it to Debayer results or compare them as the same interval.

The completion event and the app observation time are different points.

### Request completion and app observation

> Request completion and app observation  
> request_queue  
> A readiness wait may begin.  
> 1  
> Submit  
> request_device_queue  
> This point is before the cancellation check. An  
> already cancelled request completes without a device  
> queue call.  
> 2  
> Device  
> request_complete  
> Recorded after the request status changes.  
> 3  
> Complete  
> `requestCompleted` emission  
> The app may be notified after waiting for submission  
> order.  
> 4  
> Notify  
> request_reuse  
> The request can be reset and submitted again.  
> 5  
> Reuse  
> The completion event and the app observation time are different points.  
> v1 · Submit · request_queue · A readiness wait may begin.  
> v2 v1 → v2 · Device · request_device_queue · This point is before the cancellation check. An already cancelled request completes without a device queue call. · v1\>v2  
> v3 v2 → v3 · Complete · request_complete · Recorded after the request status changes. · v2\>v3  
> v4 v3 → v4 · Notify · `requestCompleted` emission · The app may be notified after waiting for submission order. · v3\>v4  
> v5 v4 → v5 · Reuse · request_reuse · The request can be reset and submitted again. · v4\>v5

## Before-and-after comparison with identical input

For example, use DebayerCpu for both runs: set version: 1 at the YAML top level and, under its sibling configuration, nest mode: cpu and either threads: 2 or threads: 4 under software_isp. Remove interference from LIBCAMERA_SOFTISP_MODE, hold the camera, resolution, pixel format, frame rate, exposure conditions, buffer count, and app constant, and change only threads between runs. For each run, record the selected file and environment variables, build, measurement start and end, skip and number, CPU load, and power and frequency conditions. The values are examples and do not guarantee a performance improvement.

First check the GlobalConfiguration selection result and the values Benchmark will read, then verify the actual SoftwareIsp processing path and repeatedly compare aggregates collected without failures from the same interval. Use separate instrumentation if individual frame comparisons are needed. A gpu setting is not evidence of actual GPU use. The SoftwareIsp implementation selects the CPU if it cannot find a display in a build with EGL support, and builds without EGL support also use the CPU path. If logs alone do not establish the path, observe the relevant object creation point.

Record configuration errors, cancellations, buffer errors, CPU mapping failures, and EGL processing failures. Discard the built-in aggregate from a run with failures and repeat without failures, or use separate instrumentation to collect individual frame results. Events or logs that were not collected are not evidence of successful application. Continue with Fixed settings and latency acceptance tests in the first-frame document for product acceptance testing.

Keep test conditions fixed except for the one item being changed.

### Identical input comparison procedure

> Identical input comparison procedure  
> Baseline condition record  
> Record configuration candidates, input, and  
> measurement interval.  
> 1  
> Baseline  
> Actual path check  
> Verify the selected configuration and CPU or EGL  
> use.  
> 2  
> Check  
> Single value change  
> Run again with the same input and measurement  
> conditions.  
> 3  
> Change  
> Successful sample comparison  
> Separate failures and cancellations and compare  
> repeated results.  
> 4  
> Review  
> Keep test conditions fixed except for the one item being changed.  
> v1 · Baseline · Baseline condition record · Record configuration candidates, input, and measurement interval.  
> v2 v1 → v2 · Check · Actual path check · Verify the selected configuration and CPU or EGL use. · v1\>v2  
> v3 v2 → v3 · Change · Single value change · Run again with the same input and measurement conditions. · v2\>v3  
> v4 v3 → v4 · Review · Successful sample comparison · Separate failures and cancellations and compare repeated results. · v3\>v4

[Fixed settings and latency acceptance tests](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-vendors.html#vendor-latency-test) · [Camera discovery](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html) · [Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) · [Request cancellation and reuse](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html) · [IPA module selection and isolation](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html) · [New boards, handlers, and IPA](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html)

[Build, contribution, and code index](https://ttolsun.github.io/libcamera-sdd/en/build-contribution-code-index-developers.html)
