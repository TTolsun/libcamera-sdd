# Handlers and IPA for new boards

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You may add a supplied Handler to the build and see no sign in the log that it was tried. Attempts are recorded as debug messages, so check the log level first. If there is still no trace with debug logging enabled, check whether the preference list is excluding that Handler before you modify the matching code.

<details open>
<summary>Terms in this document: IPA, libcamera, Inheritance, match, and 24 more</summary>

- **IPA**: An image processing algorithm module that uses statistics from the camera to calculate image quality settings such as exposure and color.
- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Inheritance**: A C++ method of creating a new class that takes on the functionality of an existing class.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **Hardware Revision**: A value that indicates the version of the hardware. It is read from the media device, and the format of the value differs from driver to driver.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **API**: A defined interface through which a program requests and uses the functions of other software.
- **Buffer**: A Buffer is a region of Memory used to hold data. Do not assume that one Buffer always contains a whole image; check what it stores and transfers for the chosen use and Format.
- **Meson**: A build tool that configures the process of turning source code into executables and libraries. libcamera uses this tool to build and to run tests.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Thread**: A flow inside a process that runs work in order. One process can have several of them.
- **ENOENT**: ENOENT is an error code indicating that something required could not be found or obtained. It is returned when a request has no matching buffer, when there is no buffer cache or free buffer index, and when `RkISP1CameraData::loadIPA` receives no IPA proxy.
- **Environment Variable**: A setting passed to a program as a name and a value when the program is run.
- **Exit Code**: The number a program returns when it ends. Usually, 0 means it ended without an error.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Secure Execution Environment**: A state in which Linux restricts some features for security, such as when an executable runs with higher privileges than the user who launched it. In this state, libcamera may not read some environment variables. In environments that do not check this state, such as Android, it reads them as usual.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **Active Route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- **Formatter**: A device that adjusts the format of the pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- **Color Space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

If an existing Handler can take on the target device, set the names and order to try with `LIBCAMERA_PIPELINES_MATCH_LIST` or `pipelines_match_list` in the configuration file. When a list is present, Handlers not on it are not tried.

If no handler can take the device on, implement `match()` in a class derived from libcamera's `PipelineHandler` and register it with `REGISTER_PIPELINE_HANDLER`.

`match()` must find and acquire the required Media Device and return `true` if camera setup succeeds, or `false` if there is nothing more to take on or setup fails. After a `true` result, matching is tried again with a new Handler object.

For the first check, enable debug logging for the Camera category with `LIBCAMERA_LOG_LEVELS`=Camera:DEBUG. Then do not look only at the Found log; confirm that both the matched log and the expected camera ID appear.

[From Camera Discovery to Capture Start · Handler matching](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [Factory iteration by list presence and return value](#d1-fig-preferred-list)

[Handler selection](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-developers.html) · [Media Links and Formats](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html)

## Vendor handler registration and return conditions

Here, you determine whether the vendor handler can be a candidate for an attempt and whether `match()` returns correctly.

A vendor handler must inherit from `PipelineHandler` and be registered with a name using `REGISTER_PIPELINE_HANDLER` to be considered for matching. Registration adds a factory that creates the handler to the list.

### Build inclusion, registration name and camera ID checks

Check the table below in order from the top. The middle column is what to check. The last column is the symptom you see, or the related behavior, when that item has a problem.

| Check order | What to check | Related views and behavior |
| --- | --- | --- |
| 1 | Check that the handler is included in the build. | The name does not appear in the `Found registered` logs even when run without a list. |
| 2 | Check that the registered name does not collide with another handler. | Name lookup picks only the first matching factory. |
| 3 | If you use a preference list, check that the same name is in it. | It is passed over with no attempt log. |
| 4 | Check the `matched` log and the camera ID. | It may have been tried, but no device met the conditions or initialization failed. |

The code does not check whether names collide, so the vendor must manage this.

### The true and false return contract of match()

The vendor's `match()` must do work that matches its return value. This is because the manager keeps creating a new handler and repeating the call until `false` is returned.

To succeed and return `true`, the handler must acquire the devices it needs, then create and register a camera. Then a new handler from the same factory tries again.

If the handler could not create a camera, it must return `false`. The loop then ends, and the handler returns the devices it acquired as it is destroyed.

### True returns that can prolong retries indefinitely

- If it returns `true` without reserving a device, the next handler may return `true` again under the same conditions.
- If it returns `true` without creating a camera, the handler releases the device as it is destroyed, so the next handler can reserve the same device again.
- The same symptom can also occur if all registered cameras are rejected because of a duplicate ID.

### Failure and success returns in the RkISP1 handler

`PipelineHandlerRkISP1::match` first acquires a matching device, checks its hardware revision, and initializes the device nodes and output paths. It returns `false` if any of these steps fails. After initialization, it attempts to create a camera for each connected sensor and returns `true` if it creates at least one.

## Vendor IPA implementation and deployment

An IPA is a module that uses camera statistics to calculate settings such as exposure and color. Use the provided IPA if its name and version match the target handler and it supports the product's hardware, sensor, and image quality requirements; if only the sensor changes, first check whether a sensor helper and tuning file are enough. If no IPA matches the handler, or the existing one lacks a required calculation, the vendor needs to implement one against that handler's IPA interface or modify the existing implementation.

### Identification and entry point a vendor IPA module provides

A vendor must export `ipaModuleInfo` and `ipaCreate` with C linkage from the IPA shared object. `ipaModuleInfo` holds the module API version, handler version and name. In the RkISP1 example, the API version is IPA_MODULE_API_VERSION, which is 1, the handler version is 1 and the name is `rkisp1`.

`ipaCreate` must create and return an object that implements `ipa::rkisp1::IPARkISP1Interface`. This interface is generated from `rkisp1.mojom`, and IPARkISP1 is the implementation class to use as a reference.

Implement setup and execution in init, configure, start and stop, buffer mapping and unmapping in mapBuffers and unmapBuffers, and frame processing in `queueRequest`, computeParams and processStats. Results go back to the handler through the paramsComputed, setSensorControls and metadataReady signals.

| Connection point | Work for existing or new interfaces |
| --- | --- |
| Interface and generated targets | For an existing interface, implement the one in its mojom. Define a new one in a mojom. For a new handler, in either case, register the handler name and mojom file in pipeline_ipa_mojom_mapping in the IPA header meson.build. |
| IPA build selection | Map the handler to the IPA name in supported_ipas in the top IPA source meson.build. Also add a new IPA name to the ipas choices in meson_options.txt and make sure the build selects it. |
| Module install and signing targets | In the new module meson.build, install a shared_module to ipa_install_dir and add its name to ipa_names. When ipa_sign_module is `true`, add a signing custom_target too. ipa_names feeds the post-install re-signing list. |
| IPA request in the handler | Specify the proxy class as the template argument of createIPA, and pass the minimum version, then the maximum version. The module name must equal the value of `name()` for the proxy class. The overload that takes an IPA name as its first argument is deprecated and must not be used in new handlers. The example `RkISP1CameraData::loadIPA` uses `ipa::rkisp1::IPAProxyRkISP1` as the template argument and passes a minimum version of 1 and a maximum version of 1. |
| Signal connection order | First check for a missing proxy, then connect the event interface signals and call init. RkISP1 connects setSensorControls, paramsComputed and metadataReady. |

### Module installation and selection path

The RkISP1 Meson build installs `ipa_rkisp1.so` in `libdir/libcamera/ipa`, where libdir is the installation library directory. Selection is based on the name and version in `ipaModuleInfo`, not on the file name.

If your product sets `ipa.module_paths`, those paths come before the install location. An old module with the same name and version left there is selected instead of the new installation, so check the paths on the target device.

### Signing and worker setup

If signature verification succeeds, the IPA runs in the same process using a separate thread. If the signature is missing or verification fails, it is isolated in a separate process. It is also isolated when `ipa.force_isolation` is `true`, and a build without signature verification support always isolates it regardless of this setting.

The libcamera library embeds the public key that corresponds to the private key of its build, so a module passes verification only when signed with that same private key. Place the signature file next to the installed module, as in `ipa_rkisp1.so.sign`. Automatic re-signing after installation applies only to modules built as part of that libcamera build. A module built separately outside the tree is not signed automatically, and it is isolated if it has no matching signature.

If you use isolation, you must also deploy the `rkisp1_ipa_proxy` worker with execute permission. An installed run searches `ipa.proxy_paths` first and then IPA_PROXY_DIR. The code does not check licenses, so verify license conditions through a separate procedure.

Applies to modules built as part of a Meson build in which ipa_sign_module is `true`.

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

### Selection results and failure signs to check on the target device

On the target device, check the selected module and execution mode, then confirm IPA initialization and camera ID registration separately.

| Situation to judge | Acceptance evidence and next check |
| --- | --- |
| Missing entry point | Being in the module list does not confirm ipaCreate. Check that it is exported with C linkage, then look for an ipaCreate load error or the worker standard error, depending on the execution mode. |
| No matching module | createIPA returns `nullptr` without a dedicated log, and RkISP1 turns this into `-ENOENT`. Compare the ipaModuleInfo name and version and the module search paths. |
| Signature found versus verified | is signed only means the signature file was opened. If you expect threaded execution, confirm signature is valid in the Debug log. If it says not valid, recheck the installed signature. |
| Isolated worker requirements | Deploy an executable worker and confirm that the target allows new user and network namespaces. A LIBCAMERA_LOG_FILE other than syslog is unset for the worker, so capture its standard error. |
| Initialization versus registration | Do not accept on proxy creation or the worker successfully initialized log alone. Confirm that IPA init succeeded, and separately that the expected camera ID is registered. |

[Threaded or isolated proxy decision from signature verification](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html#proxy-decision) · [Load and isolation log signals](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html#ipa-diagnostics)

## Attempt scope set by the preference list

What you need to determine here is whether the vendor handler is tried under the current configuration. The preference list is not a setting that only determines priority. If the list exists, **the scope of attempts itself narrows to the list.**

The list is specified with the Environment variable `LIBCAMERA_PIPELINES_MATCH_LIST` or the `pipelines_match_list` item in the configuration file. If the Environment variable has a value, it takes priority over the list in the configuration file.

In the normal case, either no list is used, or the list contains the registered name of the vendor handler.

### <a id="d1-fig-preferred-list"></a>Factory iteration by list presence and return value

If there is a list, only the names in the list are tried. On either path, `match()` must return `false` to move on to the next target.

If a list exists, only its names are tried and unknown names are skipped. The search moves to the next target only when `match()` returns `false`.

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

### Environment variable and configuration file lookup

Do not change any Environment variable, and check in the order below, in the same execution environment as the application.

1. Run `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` to see which method was used for the attempts. `Found listed` means that the attempts used the list, and `Found registered` means that all registered factories were tried. If neither appears, check whether none of the names in the list are registered.
2. Run `printenv LIBCAMERA_PIPELINES_MATCH_LIST; echo $?` to see the state of the environment variable. If it is not set, the exit code is 1. If it is an empty string, an empty line is printed and the exit code is 0.
3. Check the user configuration file `$XDG_CONFIG_HOME/libcamera/configuration.yaml`. `XDG_CONFIG_HOME` is an environment variable that sets the location of the user configuration file. If this variable is not set, check `~/.config/libcamera/configuration.yaml`.
4. If there is no user configuration file, check the system configuration file. The user configuration file is also not read if `XDG_CONFIG_HOME` is an empty string.

The system configuration file location depends on the build's install location settings (`prefix`, `sysconfdir`, `datadir`). For example, a build using the `etc` and `share` directories under the install location searches first for `libcamera/configuration.yaml` under `etc`, then, if the file is absent, for `libcamera/configuration.yaml` under `share`.

If the first file exists, the search does not move on to the second file, even if opening or parsing fails or `version` is not 1.

To find the actual location, use the command below to query the generated configuration of the build that produced the libcamera used by the application. If the build directory is not `build`, you must change the path written in the command.

```
grep -E "LIBCAMERA_(SYSCONF|DATA)_DIR" build/config.h
```

First look for `configuration.yaml` under the printed `LIBCAMERA_SYSCONF_DIR`; if the file is absent, look for `configuration.yaml` under `LIBCAMERA_DATA_DIR`.

Write the configuration file in the format below.

```
version: 1
configuration:
  pipelines_match_list:
    - vimc
    - uvcvideo
```

### Factory attempts for each list state

In the table below, find and read the row that matches the current state. 'Action' is what the manager does, and 'Caution' is what is easy to miss when judging.

| Configuration state | Behavior | Caution |
| --- | --- | --- |
| No list value | All registered factories are tried. | Do not assume the registration order is part of the specification. |
| List value present | Tried in list order. | Factories outside the list are not tried. |
| Unknown name | Skipped. | There is no warning log. |
| Same name repeated | Tried again as many times as it is listed. | Duplicates are not removed. |
| Environment variable is an empty string | Does not override. | If the configuration file has a list, that list remains in effect. |

If the vendor handler is not within the range of attempts, check the spelling of the names in the list and the value of the Environment variable.

### Exceptions for typos, empty lists and secure execution

Even if every name has a typo, it does not fall back to trying all of them.

On the other hand, if the list in the configuration file is `[]`, with not even one name, and the Environment variable has no value, all registered factories are tried. Even in this case, if the Environment variable has a value, that value is followed.

If a user configuration file exists, the search does not move on to the system configuration file, even if parsing fails or `version` is not 1. In that case, check the `Configuration` error logs.

In a secure execution environment, environment variables may not be read. A secure execution environment is a state in which Linux restricts some features, for example when a program runs with higher privileges than the user who started it.

## Pass criteria with exit code 0 and camera IDs

When setting the pass criteria for the adoption check, do not judge it as normal based only on Exit code 0. Usually, 0 means that the program finished without an error. However, runs that tried different handlers and found no camera at all can each finish with 0 as well.

We recommend including **camera ID list** in the acceptance criteria, along with the exit code.

### Test commands for preference list values

The preference list can be specified with the Environment variable `LIBCAMERA_PIPELINES_MATCH_LIST`. An Environment variable is a setting passed as a name and a value when a program is run.

In the command below, `uvcvideo` is the handler for USB video class cameras, and `vimc` is the handler for a virtual media driver used to test without a real camera. `invalid` is a value for testing an unregistered name.

The left column of the table is the command to run, and the right column is the expected range of attempts. Run them in order from the top. The two handlers must be included in the build to be tried.

| Command | Expected range of attempts |
| --- | --- |
| `unset LIBCAMERA_PIPELINES_MATCH_LIST; LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | All registered handlers if the configuration file has no list |
| `LIBCAMERA_PIPELINES_MATCH_LIST=invalid LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | No attempt |
| `LIBCAMERA_PIPELINES_MATCH_LIST=invalid,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | `uvcvideo` |
| `LIBCAMERA_PIPELINES_MATCH_LIST=vimc,uvcvideo,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | Order: `vimc`, `uvcvideo`, `uvcvideo` |
| `LIBCAMERA_PIPELINES_MATCH_LIST= LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | The list in the configuration file if there is one; otherwise, all registered handlers |

### Failure verdict for missing matched logs

For each run, write down the `Found` log, the `matched` log, the list under `Available cameras:`, and the Exit code.

If the `matched` log never appears, interpret this as meaning that no `match()` succeeded. In this case, do not judge it as a pass even if the Exit code is 0.

### Configuration file state in test records

The range of attempts also varies with the list in the configuration file. So you must record the state of the configuration file together with the run results to compare them.

## Active path verification

To judge the result as correct, the required links must be enabled. The format read back from each pad must also match the requirements. These values are determined at different times, so you must read each at the appropriate time.

If path setup fails once and you try again, a required link may still be disabled. So check the actual state of the device before increasing the number of retries.

[Connection elements and processing order from sensor to ISI](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html#parts-and-connections)

## Candidate paths checked against actual device state

What you need to decide here is whether the result that a path was found also matches the actual device state.

### Candidate paths versus link activation

A successful path search alone does not show that the routes are set correctly. If the sink pad reached by the search has no active route, every source pad becomes a candidate, even when another sink pad has an active route.

[Sensor path search and active routes](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html#dev-route-candidates-and-call-order)

### Board link and format test

For example, on a board with a formatter in the path, acquire and configure the camera, then query the routes, links, and each pad format from the device again and compare them with the intended values. Common format propagation compares only code and size, so the color space can differ from the requirement even when configuration succeeds. Fail the test if an unintended path is enabled or a format does not meet the requirement.

### Timing of ISI route, link and format setup

If applying the routing table fails, camera acquisition also fails. If there is already an acquired camera, the routing table is not applied again.

Therefore, read and judge the routes of `crossbar` after acquisition succeeds, and the links and formats after `configure` succeeds. A disabled link before `configure` is not by itself evidence of a defect.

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

### Route, link, and actual format criteria

The Kernel is the central part of the operating system and operates the hardware through drivers. A method that queries the Kernel again, such as `media-ctl -p`, can reveal the actual link state.

The `MEDIA_LNK_FL_ENABLED` flag indicates that the link is enabled; the `MEDIA_LNK_FL_IMMUTABLE` flag indicates that a program cannot change its enabled state.

A format contains a code, which is a value that indicates how the data is represented. A color space is information that defines things such as the color reference and the value range.

The first column of the table below is the value to check, and the second column is what to look for in that value.

| Values to check | What to look at |
| --- | --- |
| Route state | Sink pad and source pad that are actively connected inside a device |
| Link state | Two flags of a link between devices |
| Actual Format | Code, size, and color space read back from each pad |

The required path must be connected and the formats must match the requirements. If the result differs, do not judge it as correct, even if the path search succeeded.

### Color space omitted from format propagation checks

If there is a required color space, you must read and compare the format on each pad. What you read here is the format currently applied on the device, which the code refers to as `ActiveFormat`.

### Color space verification

If the color space is empty, or a warning shows that libcamera assumed RGB encoding for an unknown code, do not treat the required color space as confirmed; check the driver's support and the actual output.

[Code, size, and color space handling during format propagation](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html#dev-format-propagation-and-color-space)

## Retry conditions and test coverage after setup failure

What you need to decide here is whether it is acceptable to retry the same settings as they are.

### Partially applied settings and cached link state

Links and formats applied before a failure may remain, so query the device state again before retrying.

[Settings left after configuration failure](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html#dev-state-after-configure-failure)

libcamera keeps its own stored copy of the link state. This stored value is called the cache here. `flags()` returns the cached link state without querying the device again.

The cache is updated when libcamera succeeds in enabling or disabling a link. So checking only `flags()` cannot reveal a device state that another party has changed.

### Failure stage identification and device state requery

Check in the following order.

1. Identify the failed step from the log and the return value. For example, the handler in charge of the ISI leaves the log `Failed to set up pipe links` if it cannot enable a link.
2. Check the actual link state by a method that queries the kernel again, such as `media-ctl -p`. Query routes and active formats again from the device as well.
3. Compare the queried link state with the `flags()` values.
4. Check how the handler you use treats links on retry.

### Kernel query, cache check, recovery review

A recommended inspection order, not a recovery procedure that the code performs automatically.

Check the failed step and return value, then query the links, routes and formats from the kernel again. Compare the link state with the `flags()` cache, then check how the handler resets links.

> Kernel query, cache check, recovery review  
> UML / Activity  
> Developer · Check failed step and return  
> value  
> Configure call fails  
> \[Re-query device\]  
> Developer · Re-query links, routes and  
> formats from kernel  
> Failed step identified  
> \[Compare cache\]  
> Developer · Compare queried link state with  
> `flags()` cache  
> Actual device state known  
> \[Review recovery method\]  
> Developer · Check how handler resets links  
> Cache/device agreement known  
> v1 · Developer · Check failed step and return value  
> v1 → v2 · Re-query device  
> v2 · Developer · Re-query links, routes and formats from kernel  
> v2 → v3 · Compare cache  
> v3 · Developer · Compare queried link state with `flags()` cache  
> v3 → v4 · Review recovery method  
> v4 · Developer · Check how handler resets links

### Recovery from mismatched cached and device link states

`initLinks` skips links that are recorded as enabled in the cache. So if the cache says enabled but the device is disabled, retrying only `initLinks` may not enable that link again.

In this case, review the approach of the `rkisp1` handler. This handler is responsible for Rockchip's image processing device.

This method uses `disableLinks` to disable all changeable links, which brings the device state and the cache into agreement, and then enables the required links again.

However, `disableLinks` applies to the entire media device. A media device is a device through which the Kernel groups and manages related devices and their connections. Therefore, you must first check whether another camera is using the same media device.

### Test-specific coverage and unexecuted checks

Each test checks a different scope, so trust a test result only within that scope. For example, the `color-space` test checks only the conversion between color space values and strings. This test does not check the process of matching formats between pads.

If the required conditions are not met, a test may be unable to perform its check. Such a result must not be treated as a pass. For example, if `media_device_link_test`, which checks link flag changes, cannot perform its check, that behavior is unverified. The same applies to `test_formats`, which checks size adjustment.

On your own company's board, you should make each of the following three a separate test item.

- Activation failure
- Inactive route
- Format that differs only in color space

### Handler-specific residual state and limits of object state

If `configure` fails, the state of the camera object is not updated. Even if the previous state was `Configured`, which means configuration was complete, this does not mean the hardware has returned to the previous configuration.
