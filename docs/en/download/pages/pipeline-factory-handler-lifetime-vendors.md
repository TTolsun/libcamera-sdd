# New Boards and Pipeline Handlers

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You may add a supplied Handler to the build and see no sign in the log that it was tried. Attempts are recorded as debug messages, so check the log level first. If there is still no trace with debug logging enabled, check whether the preference list is excluding that Handler before you modify the matching code.

<details open>
<summary>Terms in this document: libcamera, Inheritance, match, DEBUG, and 20 more</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **Inheritance**: A C++ method of creating a new class that takes on the functionality of an existing class.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **Environment Variable**: A setting passed to a program as a name and a value when the program is run.
- **Exit Code**: The number a program returns when it ends. Usually, 0 means it ended without an error.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Secure Execution Environment**: A state in which Linux restricts some features for security, such as when an executable runs with higher privileges than the user who launched it. In this state, libcamera may not read some environment variables. In environments that do not check this state, such as Android, it reads them as usual.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **Sensor**: A component that receives light, converts it into pixel values, and sends out image data.
- **Pad**: A connection point where data enters or leaves a device. The entering side is a sink pad and the leaving side is a source pad.
- **Media Link**: A connection from a source pad of one device to a sink pad of another, with its enabled state expressed as a flag.
- **Active Route**: A route inside one subdev, currently set to connect a sink-side stream to a source-side stream.
- **Pipeline Handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Formatter**: A device that adjusts the format of the pixel data partway along the path from the sensor to the video input device. It may be absent, depending on the product configuration.
- **ISI**: The Image Sensing Interface of the i.MX8 family, which receives video input and handles size and format.
- **Color Space**: Information that defines the color primaries, transfer function, YCbCr encoding and value range.
- **V4L2**: The Linux kernel interface that programs use to control video devices such as cameras and exchange video data with them.
- **RGB**: A way of representing the color of each pixel by combining red, green, and blue components.
- **Crossbar**: A switching device that connects multiple sensor inputs to ISI pipes.
- **Competing Link**: Another link that is connected to a device on the path to be used but is not used by that path. Some devices cannot enable several links at once, so such a link must be disabled first.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

If an existing Handler can take on the target device, set the names and order to try with LIBCAMERA_PIPELINES_MATCH_LIST or pipelines_match_list in the configuration file. When a list is present, Handlers not on it are not tried. If no Handler can take the device on, implement match() in a class derived from libcamera's PipelineHandler and register it with REGISTER_PIPELINE_HANDLER. match() must find and acquire the required Media Device and return true if camera setup succeeds, or false if there is nothing more to take on or setup fails. After a true result, matching is tried again with a new Handler Object. For the first check, enable debug logging for the Camera category with LIBCAMERA_LOG_LEVELS=Camera:DEBUG. Then do not look only at the Found log; confirm that both the matched log and the expected camera ID appear.

[From Camera Discovery to Capture Start · Handler matching](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [Factory iteration by list presence and return value](#d1-fig-preferred-list)

[Handler selection](https://ttolsun.github.io/libcamera-sdd/en/pipeline-factory-handler-lifetime-developers.html) · [Media Links and Formats](https://ttolsun.github.io/libcamera-sdd/en/media-links-format-negotiation-developers.html)

## Vendor handler registration and return conditions

Here, you determine whether the vendor handler can be a candidate for an attempt and whether `match()` returns correctly.

A vendor handler must inherit from PipelineHandler and be registered with a name using REGISTER_PIPELINE_HANDLER to be considered for matching. Registration adds a factory that creates the handler to the list.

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

The vendor's `match()` must do work that matches its return value. This is because the manager keeps creating a new handler and repeating the call until false is returned.

To succeed and return true, the handler must acquire the devices it needs, then create and register a camera. Then a new handler from the same factory tries again.

If it could not create a camera, it must return false. Then the loop ends, and that handler returns the devices it acquired as it is destroyed. Destruction means that the handler ceases to exist.

### True returns that can prolong retries indefinitely

- If it returns true without reserving a device, the next handler may return true again under the same conditions.
- If it returns true without creating a camera, the handler releases the device as it is destroyed, so the next handler can reserve the same device again.
- The same symptom can also occur if all registered cameras are rejected because of a duplicate ID.

### Failure and success returns in the RkISP1 handler

The RkISP1 handler returns false if it cannot acquire a matching device, verify its hardware revision, or initialize its device nodes. It attempts to create a camera for each sensor, which receives light and produces image data, and returns true if it creates at least one.

## Attempt scope set by the preference list

What you need to determine here is whether the vendor handler is tried under the current configuration. The preference list is not a setting that only determines priority. If the list exists, **the scope of attempts itself narrows to the list.**

The list is specified with the Environment variable `LIBCAMERA_PIPELINES_MATCH_LIST` or the `pipelines_match_list` item in the configuration file. If the Environment variable has a value, it takes priority over the list in the configuration file.

In the normal case, either no list is used, or the list contains the registered name of the vendor handler.

### <a id="d1-fig-preferred-list"></a>Factory iteration by list presence and return value

If there is a list, only the names in the list are tried. On either path, match() must return false to move on to the next target.

If a list exists, only its names are tried and unknown names are skipped. The search moves to the next target only when match() returns false.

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
> match().  
> Factory selection  
> Repeat if true  
> Back to D  
> false, list exists  
> Back to B  
> false, no list  
> Back to C  
> E / End the search.  
> No targets left  
> If a list exists, only the names in the list are tried. On either path,  
> match() must return false before moving to the next target.  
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
> v4 · Manager · Create a new handler with the selected factory, then call match().  
> v4 → v4 · Repeat if true  
> v4 → v2 · false, list exists  
> v4 → v3 · false, no list  
> v5 · Manager · End the search.

### Environment variable and configuration file lookup

Do not change any Environment variable, and check in the order below, in the same execution environment as the application.

1. Run `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` to see which method was used for the attempts. `Found listed` means that the attempts used the list, and `Found registered` means that all registered factories were tried. If neither appears, check whether none of the names in the list are registered.
2. Run `printenv LIBCAMERA_PIPELINES_MATCH_LIST; echo $?` to see the state of the environment variable. If it is not set, the exit code is 1. If it is an empty string, an empty line is printed and the exit code is 0.
3. Check the user configuration file `$XDG_CONFIG_HOME/libcamera/configuration.yaml`. `XDG_CONFIG_HOME` is an environment variable that sets the location of the user configuration file. If this variable is not set, check `~/.config/libcamera/configuration.yaml`.
4. If there is no user configuration file, check the system configuration file. The user configuration file is also not read if `XDG_CONFIG_HOME` is an empty string.

The location of the system configuration file depends on the build's install location settings (`prefix`, `sysconfdir`, `datadir`). For example, a build that uses the `etc` and `share` directories under the install location searches in the following order. First, it checks `libcamera/configuration.yaml` under `etc`. If this file does not exist, it checks `libcamera/configuration.yaml` under `share`.

If the first file exists, the search does not move on to the second file, even if opening or parsing fails or `version` is not 1.

To find the actual location, use the command below to query the generated configuration of the build that produced the libcamera used by the application. If the build directory is not `build`, you must change the path written in the command.

```
grep -E "LIBCAMERA_(SYSCONF|DATA)_DIR" build/config.h
```

First check `configuration.yaml` under the printed `LIBCAMERA_SYSCONF_DIR`. If that file does not exist, check `configuration.yaml` under `LIBCAMERA_DATA_DIR`.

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

In the command below, `uvcvideo` is the handler for USB video class cameras. `vimc` is the handler for a virtual media driver used for testing without a real camera. A driver is software that the Kernel uses to operate hardware. `invalid` is a value for testing a name that is not registered.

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

## Camera path components and conditions for a normal state

The image data output by the sensor passes through several devices in turn and arrives at the video input device. A connection point on a device where data enters or leaves is called a pad. The side where data enters is a sink pad, and the side where it leaves is a source pad.

A link is a connection between a source pad of one device and a sink pad of another device. A link has an enabled or disabled state.

A route is a setting that connects a sink pad and a source pad within one device. A route that is currently set to be connected is called an active route.

A Format is the size and data representation that devices must match when they exchange video. Video can be sent only when the Formats of the two connected pads match.

libcamera is an open source library for handling cameras on Linux and other systems. The part of libcamera that handles the processing for each device type is called a pipeline handler, or handler for short.

To judge the result as correct, the required links must be enabled. The format read back from each pad must also match the requirements. These values are determined at different times, so you must read each at the appropriate time.

If path setup fails once and you try again, a required link may still be disabled. So check the actual state of the device before increasing the number of retries.

## Candidate paths checked against actual device state

What you need to decide here is whether the result that a path was found also matches the actual device state.

### Candidate paths versus link activation

The following is an example configuration for explanation, not a real board. In this example, the sensor is connected to a formatter. A formatter is a device in the middle of the path that matches the format of the pixel data.

A `crossbar` is a switching device that connects several sensor inputs to video processing paths. The formatter in the example has two source pads. The two pads are connected to the `crossbar` by link A and link B, respectively.

A candidate path found by MediaPipeline is different from a path that is actually enabled. If only the route toward A is active at the sink pad reached by the search, only A becomes a candidate. If no active route can be obtained, all source pads become candidates. Even if you enable the link to A, you must separately check whether the device accepts the requested format unchanged.

### Link candidate selection from active formatter routes

Illustrative configuration. Candidate selection is independent of whether links are enabled.

> Link candidate selection from active formatter routes  
> MediaPipeline · Query formatter active routes  
> Formatter reached via a sink pad  
> Only A active  
> No active route obtained for this sink  
> MediaPipeline · Only link A  
> selected as candidate  
> Only A-side active route obtained  
> for reached sink pad  
> MediaPipeline · Expand both  
> links A and B as candidates  
> No active route obtained for  
> reached sink pad  
> Illustrative configuration. Candidate selection is independent of whether  
> links are enabled.  
> v1 · MediaPipeline · Query formatter active routes  
> v1 → v2 · Only A active  
> v1 → v3 · No active route obtained for this sink  
> v2 · MediaPipeline · Only link A selected as candidate  
> v3 · MediaPipeline · Expand both links A and B as candidates

### Timing of ISI route, link and format setup

ISI is a device in the i.MX8 family that receives video input and processes its size and format. In the handler responsible for ISI, the device state is determined at three separate points in time.

1. In the `match` stage, which finds the devices, the path is recorded and a routing table is created. The routing table is the list of routes to apply to the `crossbar`. The `MediaPipeline` processing that records the path does not change links or routes. At this stage, the routing table is not written to the `crossbar` device.
2. Obtaining the right to use a camera is called acquisition. The routing table is applied to the device at the first acquisition.
3. In the `configure` stage, which configures the camera, the links are enabled first. Then the sensor format is set and passed on to the following devices in turn.

If applying the routing table fails, camera acquisition also fails. If there is already an acquired camera, the routing table is not applied again.

Therefore, read and judge the routes of the `crossbar` after acquisition succeeds. Read and judge the links and formats after `configure` succeeds. The mere fact that a link is disabled before `configure` is not enough to judge it a defect.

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

An indicator of the state of a link is called a flag. The `MEDIA_LNK_FL_ENABLED` flag indicates that the link is enabled. The `MEDIA_LNK_FL_IMMUTABLE` flag indicates that a program cannot change the enabled state.

A format contains a code, which is a value that indicates how the data is represented. A color space is information that defines things such as the color reference and the value range.

The first column of the table below is the value to check, and the second column is what to look for in that value.

| Values to check | What to look at |
| --- | --- |
| Route state | Sink pad and source pad that are actively connected inside a device |
| Link state | Two flags of a link between devices |
| Actual Format | Code, size, and color space read back from each pad |

The expected result is that the required path is connected and the formats match the requirements. If the result differs, do not judge it as correct, even if the path search succeeded.

### Color space omitted from format propagation checks

The common handling that passes on the Format in order compares only the code and size. Therefore, it passes even if the color space differs.

If there is a required color space, you must read and compare the format on each pad. What you read here is the format currently applied on the device, which the code refers to as `ActiveFormat`.

### Special cases in route fallback and color space conversion

In the following cases, the search treats all source pads as candidates. The result is the same even if other sink pads have active routes.

- When the device does not support routing
- When the sink pad that was reached has no active route
- When opening or querying the device fails
- When the source pad number of a route is wrong

Therefore, you must not judge that the routes are correct solely from the fact that the path search succeeded.

V4L2 is the kernel interface that programs on Linux use to control video devices. If the driver returns `V4L2_COLORSPACE_DEFAULT` as the color space, libcamera's color space value is left empty (`std::nullopt`).

RGB is a way of representing color with red, green, and blue. If a code unknown to libcamera has a non-default color space attached, libcamera logs a warning. It then converts it by assuming RGB encoding.

## Retry conditions and test coverage after setup failure

What you need to decide here is whether it is acceptable to retry the same settings as they are.

### Partially applied settings and cached link state

In the example, if enabling the link on the crossbar side fails after the link on the sensor side has been enabled, the earlier link remains enabled. A failure during format propagation also leaves settings that have already been applied in place, so failure does not mean the original state has been restored.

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

Check the failed step and return value, then query the links, routes and formats from the kernel again. Compare the link state with the flags() cache, then check how the handler resets links.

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
> flags() cache  
> Actual device state known  
> \[Review recovery method\]  
> Developer · Check how handler resets links  
> Cache/device agreement known  
> A recommended inspection order, not a recovery procedure that the code  
> performs automatically.  
> v1 · Developer · Check failed step and return value  
> v1 → v2 · Re-query device  
> v2 · Developer · Re-query links, routes and formats from kernel  
> v2 → v3 · Compare cache  
> v3 · Developer · Compare queried link state with flags() cache  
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

The state left after a failure differs from handler to handler. For example, the `simple` handler disables competing links while it sets up the path. A competing link is a link that is connected to a device on the path to be used, but is not used by that path.

If `configure` fails, the state of the camera object is not updated. Even if the previous state was Configured, which means configuration was complete, this does not mean the hardware has returned to the previous configuration.
