# IPA selection and isolated execution boundaries

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When the brightness of a preview changes, it is easy to assume that the code controlling the camera also calculates the image settings. In RkISP1, however, device control and calculations based on image statistics are separate, and failure to prepare the calculation module can stop that camera from being registered before capture begins.

[Public API and Device Responsibilities](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-architecture) · [Proxy selection branches for RkISP1](#d1-fig-developers-proxy-decision)

## Boundary between device control and image calculations

For a frame, the pipeline handler controls the device, while the IPA calculates settings such as exposure from image statistics. IPA stands for Image Processing Algorithm and is a separate module responsible for image calculations.

A proxy connects calls between the handler and the IPA. It handles the difference between calls on a thread in the same process and calls across processes, so the handler does not need a separate calling implementation for each mode.

Start with `IPAManager::createIPA` and `RkISP1CameraData::loadIPA` to follow proxy creation and initialization handling. For frame processing, inspect IPARkISP1's `queueRequest`, computeParams, and processStats, along with the paramsComputed, setSensorControls, and metadataReady signals that return results to the handler. A vendor implementing this IPA implements IPARkISP1Interface and returns its object from ipaCreate.

[IPA implementation and installation](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-vendors.html#vendor-ipa)

## Module search order and selection conditions

Before an IPA is requested, the manager builds a list of candidate modules. It searches the paths in ipa.module_paths in order, followed by the build path for an uninstalled execution and IPA_MODULE_DIR, sorting the paths found by each search call.

Discovery checks the executable format, bit width, byte order, ipaModuleInfo and its size, the API version, and the characters in the name. It does not check ipaCreate, the entry point that creates the object, so inclusion in the list does not guarantee a successful load.

RkISP1 uses the proxy's `T::name()` and a version range from 1 to 1, and the manager selects the first matching module. It does not compare later candidates or try the next one if the selected proxy fails, so inspect `IPAManager::module` and `IPAModule::match` to verify the selection.

## Signature verification and execution mode

Once a matching module is found, the manager chooses a proxy mode based on signature verification and execution conditions. A valid signature selects Threaded execution in the same process, while forced isolation, lack of verification support, a file read failure, or failed verification selects Isolated execution in a separate process.

A Threaded proxy is valid only if both module loading and interface creation succeed. It runs init on the calling thread, then moves the object to the IPA thread, which starts at start.

Inspect `IPAManager::isSignatureValid` and the proxy's isValid check. The log message is signed means the signature file was opened, so verify the validation result and execution mode separately.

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

## Initialization failure after isolated proxy creation

A valid isolated proxy does not guarantee that the worker loaded the module. The parent confirms only that clone3 succeeded during worker creation, so a later init request can return an error after waiting two seconds for a response.

If there is no proxy, `RkISP1CameraData::loadIPA` returns `-ENOENT`. If ipa\_-\>`init()` returns a negative value, it logs IPA initialization failure and returns that error unchanged. Both cases stop before registration of the camera for that sensor, so check proxy creation, initialization, and camera ID registration separately.

For an isolated execution failure, check the Call timeout! and Failed to call init logs together with the worker's standard error, then inspect worker execution and ipaCreate loading. Next check the hardware revision, sensor support, and tuning file, and do not treat the successfully initialized log alone as proof of success.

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

[The current request and the next automatic value](https://ttolsun.github.io/libcamera-sdd/en/frame-control-history-developers.html#request-value-path)
