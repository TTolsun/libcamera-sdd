# Existing board support and handler and IPA implementation

Review copy

English translation · human review pending. Review states below refer to the Korean source.

On a new board, even a request for a single photo can start with an empty camera list. A device-specific handler must match the hardware, and the image-processing algorithm module must provide the calculations the camera needs.

[Connection Paths from Apps to Cameras](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-stack) · [cam -l startup and list results](#d1-fig-empty-list-verdict)

## Checking existing support and the first frame

First check whether an existing pipeline handler can manage the board's device. The official documentation lists dedicated handlers for platforms including Intel IPU3 and Raspberry Pi 3, 4, and Zero, and generic handlers including uvcvideo for USB video class cameras and simple for devices including i.MX7. An unlisted device needs further investigation, and a listing does not guarantee operation on a particular device.

If cam -l shows a numbered camera, use cam -c 1 to attempt acquisition and create a default configuration. Using camera … as cam0 indicates success in both steps, while Failed to get default stream configuration means acquisition succeeded but configuration creation failed. Then check for a completion line from cam -c 1 `--capture=1`, without counting the capture start message or a cancelled request as completion.

An empty list or exit code 0 alone does not establish that a device is unsupported. Check the device and kernel driver, whether the handler was built and allowed to run, and device permissions before testing again. The first completion line proves only that one uncancelled request completed, so check image content, display, and continuous capture separately.

### <a id="d1-fig-empty-list-verdict"></a>cam -l startup and list results

> cam -l startup and list results  
> CamApp (calling thread) · Call to `start()`  
> Always  
> Startup failed  
> Startup OK, -l specified  
> CamApp (calling thread) ·  
> Startup error and failure  
> Negative return value  
> CamApp (calling thread) ·  
> Heading and list lookup  
> Startup OK, -l specified  
> No entries  
> Entries present  
> CamApp (calling thread) ·  
> Empty list with no entries  
> Zero entries printed  
> CamApp (calling thread) ·  
> Number and name per entry  
> One or more entries  
> v1 · CamApp (calling thread) · Call to `start()`  
> v1 → v2 · Startup failed  
> v1 → v3 · Startup OK, -l specified  
> v2 · CamApp (calling thread) · Startup error and failure  
> v3 · CamApp (calling thread) · Heading and list lookup  
> v3 → v4 · No entries  
> v3 → v5 · Entries present  
> v4 · CamApp (calling thread) · Empty list with no entries  
> v5 · CamApp (calling thread) · Number and name per entry

## Handler registration and return values

When an existing handler cannot manage a device on a new board, derive from `PipelineHandler`, implement `match()`, and register a name with `REGISTER_PIPELINE_HANDLER`. The code does not check for duplicate registration names, so the vendor must check them.

Return `true` from `match()` when it has acquired the required media devices and created and registered a camera. Return `false` when there is no further device to handle or a camera cannot be configured, so iteration stops.

After a `true` return, the manager creates a new handler from the same factory and tries again. Returning `true` without acquiring a device or registering a camera, or having every registered camera rejected because of duplicate IDs, can cause the same conditions to recur.

### Factory iteration by list presence and return value

> Factory iteration by list presence and return value  
> Manager · A / Check the preference list value.  
> Manager start  
> List exists  
> Go to B  
> No list  
> Go to C  
> B / Find the next name in the list.  
> List value set  
> Skip unknown name  
> Back to B  
> Known name  
> Go to D  
> No names left  
> Go to E  
> C / Pick the next registered factory.  
> No list value  
> Factory present  
> Go to D  
> No factories left  
> Go to E  
> D / Create a new handler with the selected factory, then call  
> `match()`.  
> Factory selection  
> Repeat if `true`  
> Back to D  
> `false`, list exists  
> Back to B  
> `false`, no list  
> Back to C  
> E / End the search.  
> No targets left  
> v1 · Manager · Check the preference list value.  
> v1 → v2 · List exists  
> v1 → v3 · No list  
> v2 · Manager · Find the next name in the list.  
> v2 → v2 · Skip unknown name  
> v2 → v4 · Known name  
> v2 → v5 · No names left  
> v3 · Manager · Pick the next registered factory.  
> v3 → v4 · Factory present  
> v3 → v5 · No factories left  
> v4 · Manager · Create a new handler with the selected factory, then call `match()`.  
> v4 → v4 · Repeat if `true`  
> v4 → v2 · `false`, list exists  
> v4 → v3 · `false`, no list  
> v5 · Manager · End the search.

[Factory selection and device ownership](https://ttolsun.github.io/libcamera-sdd/en/first-camera-check-developers.html#match-loop)

## IPA implementation and installation

An IPA calculates values such as exposure and colour from image statistics. An existing module can be used if its name and version match the handler and it meets product requirements. If only the sensor has changed, first check gain conversion in `CameraSensorHelper` and the tuning file, and implement or modify the IPA if the required calculations are missing.

The shared object must export ipaModuleInfo and ipaCreate with C linkage. Register a new handler in pipeline_ipa_mojom_mapping, and connect a new IPA to supported_ipas and the ipas choices so it can be selected for the build. Configure shared_module installation and ipa_names, then call createIPA from the handler with the proxy class and minimum and maximum versions.

Check ipa.module_paths and the module name and version to confirm that the installed copy is selected. When signature verification is available and succeeds, the IPA runs in a separate thread in the same process. It is nevertheless isolated if ipa.force_isolation is `true`; it is also isolated in a separate process when the build does not support signature verification or when the signature is missing or invalid. The installation-time re-signing shown below applies to modules included in signing and built together with libcamera. Recheck the signature if the installed binary changes. Separately built modules are not signed automatically, so also prepare an executable worker and the user and network namespace environment needed for isolation.

### Timing of signature checks on the installed copy

> Timing of signature checks on the installed copy  
> RPATH cleanup  
> The binary changes during installation, which  
> invalidates the signature made at build time.  
> 1  
> Install  
> Re-sign installed module  
> The .sign file is generated again for the installed  
> module.  
> 2  
> After  
> Compare outputs  
> If the binary was changed afterward, check that the  
> signature still matches.  
> 3  
> Package  
> Signature verification  
> The verification result decides the execution mode.  
> 4  
> Run  
> Applies to modules built as part of a Meson build in which  
> ipa_sign_module is `true`.  
> v1 · Install · RPATH cleanup · The binary changes during installation, which invalidates the signature made at build time.  
> v2 v1 → v2 · After · Re-sign installed module · The .sign file is generated again for the installed module. · v1\>v2  
> v3 v2 → v3 · Package · Compare outputs · If the binary was changed afterward, check that the signature still matches. · v2\>v3  
> v4 v3 → v4 · Run · Signature verification · The verification result decides the execution mode. · v3\>v4

[Signature verification and execution mode](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html#proxy-decision)

## Result delivery and actual device state

On normal paths, the RkISP1 IPA must return results with the requested frame number. For non-RAW frames, computeParams returns paramsComputed with bytesused, and processStats returns metadataReady with metadata. For RAW frames, check that processStats handles bufferId 0 without a statistics buffer and returns metadataReady.

A missing result signal can leave a request incomplete, so compare each frame's returned signals and completion during repeated capture. When a statistics buffer is cancelled, there is no IPA call or metadataReady signal, so request completion alone does not prove successful IPA processing. Signal delivery and completion also do not prove that image and statistics belong to the same frame or that metadata is accurate.

For the ISI path, read the crossbar route from the device after successful acquisition, then read media links and each pad's format after configure succeeds. Common format propagation compares only code and size, so also compare any required colour space. A disabled link before configuration is not by itself evidence of a defect.

If configuration fails partway through, previously applied links and formats can remain. Check actual links with media-ctl -p, compare them with `flags()`, which returns cached state, and then decide how to retry. The rkisp1 disableLinks approach turns off changeable links before setting them again, but it affects the whole media device, so first check whether another camera is using it.

### Route and Format Application

> Route and Format Application  
> Record paths and build the table  
> Links and routes are not changed and the route table  
> is not written to the device at this point.  
> 1  
> Discover  
> First · Apply the table on  
> first acquisition  
> If applying the route table  
> fails camera acquisition also  
> fails.  
> Later · Camera already  
> acquired  
> If a camera is already  
> acquired the route table is  
> not applied again.  
> 2  
> Set links and formats  
> Links are enabled first and the sensor format is  
> passed to downstream devices.  
> 3  
> Configure  
> Determine state after success  
> Routes are checked after successful acquisition and  
> links and formats after successful configuration.  
> 4  
> Check  
> The first and subsequent acquisition cases are alternatives rather than  
> sequential steps.  
> v1 · Discover · Record paths and build the table · Links and routes are not changed and the route table is not written to the device at this point.  
> v2 v1 → v2 · First · Apply the table on first acquisition · If applying the route table fails camera acquisition also fails. · v1\>v2  
> v3 v1 → v3 · Later · Camera already acquired · If a camera is already acquired the route table is not applied again. · v1\>v3  
> v4 · v2 → v4 · v3 → v4 · Configure · Set links and formats · Links are enabled first and the sensor format is passed to downstream devices. · v2\>v4 · v3\>v4  
> v5 v4 → v5 · Check · Determine state after success · Routes are checked after successful acquisition and links and formats after successful configuration. · v4\>v5

[Accepting preview and RAW outputs](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#vendor-basics)
