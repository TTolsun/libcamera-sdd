# Stream candidates and path assignment

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A request for preview and raw photo data together may produce no configuration candidate, depending on the device. Even after a candidate is returned or entries are added directly, validation may remove an output or change its format. Before capture, the camera checks the combination against the device's capabilities and assigns output paths.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Branches from role-list trials to configuration storage](#d1-fig-dev-candidate-flow)

## From capture roles to a candidate

A stream represents one video output from the camera. The application passes desired uses as StreamRole values to `Camera::generateConfiguration()`, such as Viewfinder for preview and Raw for sensor data. Camera checks its state and stream count, then asks the device-specific handler to create a candidate.

The candidate is a `CameraConfiguration` containing values such as format and size, and it is not yet a final configuration. The rkisp1 and imx8-isi handlers may already validate and adjust it during creation, so keep the original request separately. If no candidate is available, the call returns `nullptr`.

When no stream option is supplied, the cam example program tries Viewfinder first and then tries Raw separately if that fails. With stream options it tries only the resulting role list, and a matching number of entries does not mean their formats and sizes match the request.

### <a id="d1-fig-dev-candidate-flow"></a>Branches from role-list trials to configuration storage

> Branches from role-list trials to configuration storage  
> cam · A / Decide role lists  
> No options: Viewfinder, then Raw  
> Try one list  
> handler · B / Generate candidate  
> One list at a time  
> Return result  
> cam · C / Compare entry count  
> Accept only if equal to role count  
> Failed, next list exists  
> Back to B  
> Count matches  
> Go to D  
> No lists left  
> Go to F  
> cam · D / Apply options, validate  
> Accepted candidate only  
> `Valid` or `Adjusted` allowed  
> Go to E  
> Apply failure, `Invalid`, strict  
> `Adjusted`  
> Go to F  
> cam · E / Keep configuration  
> `Valid` or allowed `Adjusted`  
> cam · F / Stop  
> No candidate or rejected  
> v1 · cam · Decide role lists  
> v1 → v2 · Try one list  
> v2 · handler · Generate candidate  
> v2 → v3 · Return result  
> v3 · cam · Compare entry count  
> v3 → v2 · Failed, next list exists  
> v3 → v4 · Count matches  
> v3 → v6 · No lists left  
> v4 · cam · Apply options, validate  
> v4 → v5 · `Valid` or `Adjusted` allowed  
> v4 → v6 · Apply failure, `Invalid`, strict `Adjusted`  
> v5 · cam · Keep configuration  
> v6 · cam · Stop

## Adjustment and revalidation before application

The application can edit the candidate or add entries with `addConfiguration()` before calling `validate()`. Addition itself performs no check, and an `Invalid` result means the application must stop. Compare an `Adjusted` result with the original request, and make the same comparison for `Valid` because candidate creation may already have changed values.

Revalidate the accepted configuration to confirm it is `Valid`, then call `Camera::configure()` on an acquired camera. Camera checks its state, clears the existing stream associations and validates again. An `Adjusted` or `Invalid` result at this point returns `-EINVAL` before device configuration begins.

A disconnected camera returns `-ENODEV`, while a state that does not permit configuration returns `-EACCES`. After revalidation the handler applies the configuration, and a failure may leave the device partly changed, so inspect its logs and state. Camera updates the active streams only after the handler succeeds.

### Rejection paths and active stream updates in configure

> Rejection paths and active stream updates in configure  
> Application · A / Call configure  
> Acquired camera  
> State check  
> Camera · B / Check state  
> Acquired or `Configured`  
> Allowed state  
> Go to C  
> `EACCES` or `ENODEV`  
> Go to F  
> Camera · C / Revalidate  
> Only `Valid` passes  
> `Valid`  
> Go to D  
> `Adjusted` or `Invalid`  
> Go to F  
> handler · D / Configure hardware  
> Revalidation passed  
> Success  
> Go to E  
> Failure  
> Go to F  
> Camera · E / Update active streams  
> handler succeeded  
> Camera · F / Return error  
> Check or configuration failed  
> v1 · Application · Call configure  
> v1 → v2 · State check  
> v2 · Camera · Check state  
> v2 → v3 · Allowed state  
> v2 → v6 · `EACCES` or `ENODEV`  
> v3 · Camera · Revalidate  
> v3 → v4 · `Valid`  
> v3 → v6 · `Adjusted` or `Invalid`  
> v4 · handler · Configure hardware  
> v4 → v5 · Success  
> v4 → v6 · Failure  
> v5 · Camera · Update active streams  
> v6 · Camera · Return error

[Streams retained after reconfiguration failure](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html#configure-failures)

[Accepting preview and RAW outputs](https://ttolsun.github.io/libcamera-sdd/en/stream-candidates-pipeline-limits-vendors.html#vendor-basics)

## RkISP1 output path assignment

The rkisp1 handler assigns configurations to Main Path and Self Path on the image processing device. There are two paths when the device graph contains rkisp1_selfpath and one otherwise. Two streams registered with Camera do not guarantee two simultaneous outputs.

RkISP1 returns no candidate when preview and Raw are requested together as roles. For a configuration created or modified directly, `RkISP1CameraConfiguration::validate()` first removes trailing entries beyond the path count, then resolves the raw and processed mixture. With two paths, a processed, Raw, processed sequence loses its last entry first and then loses Raw, leaving one processed output. If the first entry is Raw, only that entry remains.

Each remaining entry is tested on Main Path and then Self Path. Validation first tries without adjustment and, if necessary, repeats in the same order with adjustment allowed. Without the Dewarper, a no-adjustment attempt fails if the path check changes a value. With the Dewarper, a change in the path check alone does not fail the attempt; a change in the Dewarper output check does. If the first of two entries fits both paths, the second is evaluated first. Rejection by every remaining path yields `Invalid`. Earlier assignments are not undone to search for another combination, so evaluation order affects the result.

### Path acceptance, adjustment, and rejection branches

> Path acceptance, adjustment, and rejection branches  
> validate · A / Count and Raw cleanup  
> Based on first entry format  
> Remaining entries  
> B / Decide evaluation order  
> First entry fit  
> Per-entry evaluation  
> C / Try without adjustment  
> main, then self  
> Accept as is  
> Go to E  
> Neither path possible  
> Go to D  
> D / Try with adjustment  
> No-adjustment failed  
> Adjust and accept  
> Go to E  
> Reject all  
> Go to F  
> E / Path fixed  
> Acceptable  
> Next entry exists  
> Back to C  
> F / Return `Invalid`  
> Reject all remaining paths  
> v1 · validate · Count and Raw cleanup  
> v1 → v2 · Remaining entries  
> v2 · validate · Decide evaluation order  
> v2 → v3 · Per-entry evaluation  
> v3 · validate · Try without adjustment  
> v3 → v5 · Accept as is  
> v3 → v4 · Neither path possible  
> v4 · validate · Try with adjustment  
> v4 → v5 · Adjust and accept  
> v4 → v6 · Reject all  
> v5 · validate · Path fixed  
> v5 → v3 · Next entry exists  
> v6 · validate · Return `Invalid`

[Video node trial and sensor application](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-developers.html#developer-try-versus-set-format)

## Device differences and frame verification

In imx8-isi, a raw first entry causes the other entries to use the same raw format and size, while a processed first entry converts raw entries to YUYV. Two or more entries limit input width to 2048, and the result is `Invalid` if no suitable sensor size exists. Raspberry Pi VC4 and PiSP allow one raw and one processed entry through their count checks, but later format checks must also pass.

After configuration succeeds, the application queues a Request containing capture buffers and controls. In imx8-isi, `bufferReady()` receives each completed buffer and reports the Request complete only after the last buffer finishes. When checking frames from two outputs, one arriving buffer does not mean the whole capture is complete.

Start with `RkISP1CameraConfiguration::validate()` and follow the removal and path assignment order, then inspect `PipelineHandlerRkISP1::configure()` for application to the device. To change an imx8-isi combination, inspect both `ISICameraConfiguration::validate()` and `PipelineHandlerISI::configure()`, and check the device's path support. On the target board, compare the request with the final entry count, formats and sizes, check the `configure()` return value and inspect each buffer's frame status.

[State after the second link fails](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html#dev-link-activation-callers)
