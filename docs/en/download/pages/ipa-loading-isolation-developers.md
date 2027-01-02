# IPA Module Loading and the Isolation Boundary

Review copy

English translation · human review pending. Review states below refer to the Korean source.

Device control and image quality calculations based on image statistics are handled by separate modules. IPA stands for `Image Processing Algorithm`, a module that calculates image quality settings from image statistics. A proxy is an object that connects calls between the handler and the IPA. The proxy handles differences between execution modes, so the handler does not need to implement a separate calling method for each mode.

An RkISP1 log may seem to show that an isolated proxy was created, yet IPA initialization can still fail. Check module selection, proxy creation, and successful initialization separately.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Proxy selection branches for RkISP1](#d1-fig-developers-proxy-decision)

## Objects and call boundary from the handler to the IPA

`RkISP1CameraData::loadIPA` requests an IPA and receives a proxy. The handler makes its calls through the proxy, so the proxy handles the difference between in-process and isolated execution. The in-process Threaded proxy requires both module loading and interface creation to succeed. For the separate-process Isolated proxy, validity does not prove that the worker loaded the module. Check initialization separately in both cases.

Open the code at `IPAManager::createIPA` first. Then check `IPAManager::module` and `IPAModule::match`, `IPAManager::isSignatureValid` and the isValid check on the proxy. This list is a reading order, not a guide to extension points.

| Component | Responsibility |
| --- | --- |
| RkISP1 handler | Requests the IPA and handles the initialization result |
| IPAManager | Selects the module and decides the proxy type |
| Proxy | Connects thread calls or interprocess calls |
| IPARkISP1 | Performs initialization and algorithm processing for the hardware and sensor |

## Module search order and name and version matching

Module discovery checks the ELF format, bit width, byte order, `ipaModuleInfo` and its size, the API version and the characters in the name. It does not check `ipaCreate` at this stage, so verify the entry point separately even if the module appears in the list.

Module discovery runs when IPAManager is constructed. The list is built in this order: the order written in `ipa.module_paths`, the build path for an uninstalled run, then IPA_MODULE_DIR. The paths found by each search call are sorted.

RkISP1 looks up the module with the proxy's `T::name()` and the version range 1 to 1. The manager picks the first module that meets the conditions. It does not compare versions with later candidates, and it does not try the next candidate if the proxy for the picked module fails. RkISP1CameraData owns the proxy through a unique_ptr. When an isolated proxy is destroyed, it requests Exit asynchronously if IPC exists. The proxy owns the IPC pipe, and the pipe owns the Process. The Exit request does not confirm process termination.

## Threaded or isolated proxy decision from signature verification

Isolation is decided in one place, so the handler does not need to implement a separate calling method for each signature condition. A build without verification support, forced isolation, a file read failure and a verification failure all take the Isolated path.

The Threaded constructor reaches a valid state only if both load and createInterface succeed. init runs on the calling thread and then moves the object to the IPA thread, and the thread is started in start.

Applies when a module with a matching name and version has been found.

### <a id="d1-fig-developers-proxy-decision"></a>Proxy selection branches for RkISP1

> Proxy selection branches for RkISP1  
> Check execution conditions  
> The signature is checked depending on forced isolation  
> and verification support.  
> 1  
> Decide  
> Success · Create Threaded  
> If the signature is valid, the  
> module is loaded in the same  
> process.  
> Else · Create Isolated  
> Under isolation conditions, a  
> separate worker is used.  
> 2  
> Applies when a module with a matching name and version has been found.  
> v1 · Decide · Check execution conditions · The signature is checked depending on forced isolation and verification support.  
> v2 v1 → v2 · Success · Create Threaded · If the signature is valid, the module is loaded in the same process. · v1\>v2  
> v3 v1 → v3 · Else · Create Isolated · Under isolation conditions, a separate worker is used. · v1\>v3

## Return paths for a missing module and failed proxy creation

For RkISP1, first check whether proxy creation succeeded. With no matching module, `createIPA` returns `nullptr` without a separate log. Selecting a module but failing to create its proxy has the same outcome. In either case `loadIPA()` returns `-ENOENT` and the camera for that sensor is not registered. RkISP1 returns `false` from `match` if no createCamera() call returns 0. A call can return 0 even if registration is rejected for a duplicate ID after registerCamera is called, so this result may differ from the actual camera list.

After proxy creation, a negative return from `ipa_->init()` logs `IPA initialization failure`. `loadIPA()` propagates that error and registration for the sensor stops before the camera is added. Even after the initialization check, loading the tuning file can fail. Confirm that `loadIPA()` returns zero, then check actual camera registration.

The isValid result of Isolated does not guarantee that the worker loaded the module successfully. The parent checks only that clone3 succeeded. The worker's initialization failure value is positive while main checks only for negative values, so the successfully initialized log is not sufficient evidence of success either. This was established by static inspection of the template.

There are no shared buffers yet at the IPA creation stage, so a failure here does not lead into a buffer release procedure.

Applies when the worker was created but no response arrives afterward.

### Failure that surfaces after isolated creation

> Failure that surfaces after isolated creation  
> Fork worker process  
> The parent does not yet receive the result of the  
> child's execution or module load.  
> 1  
> Create  
> init request  
> After sending the message, it waits for a synchronous  
> response.  
> 2  
> Call  
> Response timeout  
> When the response wait time elapses, an error is  
> returned.  
> 3  
> 2 s  
> Handle initialization failure  
> RkISP1 records IPA initialization failure.  
> 4  
> Return  
> Applies when the worker was created but no response arrives afterward.  
> v1 · Create · Fork worker process · The parent does not yet receive the result of the child's execution or module load.  
> v2 v1 → v2 · Call · init request · After sending the message, it waits for a synchronous response. · v1\>v2  
> v3 v2 → v3 · 2 s · Response timeout · When the response wait time elapses, an error is returned. · v2\>v3  
> v4 v3 → v4 · Return · Handle initialization failure · RkISP1 records IPA initialization failure. · v3\>v4

### Load and isolation log signals

Use Debug logs to identify the selected file and execution mode. `is signed` records that the signature file was opened. Verify signature validation, IPA initialization and camera registration separately. · [Vendor IPA deployment requirements](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html#vendor-ipa)

The isolated worker starts in new user and network namespaces, so also check that the target environment allows this. This alone does not guarantee a complete sandbox. The worker unsets LIBCAMERA_LOG_FILE unless its value is syslog, so collect standard error in addition to the parent's log file.

| Sign to check | Meaning | Next checks |
| --- | --- | --- |
| loading IPA from | The selected file and execution mode are recorded. | Confirm that it is the expected installation. |
| signature is not valid | Signature verification failed, so the module is to be isolated. | Check the installed signature and the worker. |
| `Failed to get proxy worker path` | The worker to run was not found. | Check the install location and execute permission. |
| IPA initialization failure | IPA initialization failed. | For isolated execution, first look at the `Call timeout!` and `Failed to call init` logs and the worker's standard error, and check that the worker runs and loads `ipaCreate`. Then check the hardware revision, sensor support and tuning file. |

[Object lifetime and deferred deletion](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-developers.html#object-lifetime) · [Import failures and memoryType\_](https://ttolsun.github.io/libcamera-sdd/en/buffer-planes-import-developers.html#dev-import-failure) · [Vendor IPA implementation and deployment](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html#vendor-ipa)

[Control delays](https://ttolsun.github.io/libcamera-sdd/en/frame-control-history-developers.html)

[ISP completion conditions](https://ttolsun.github.io/libcamera-sdd/en/isp-completion-conditions-developers.html)

[Auto Exposure Value Decisions](https://ttolsun.github.io/libcamera-sdd/en/auto-exposure-isp-features-developers.html)

[Settings and latency measurement](https://ttolsun.github.io/libcamera-sdd/en/runtime-diagnostics-developers.html)
