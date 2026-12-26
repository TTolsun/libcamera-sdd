# Vendor handler adoption checks and device claim lifetime

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A vendor handler is the processing code that takes charge of the vendor's camera device and configures it as a camera. It runs inside libcamera, an open source library that handles cameras. The explanation is meant to let you determine the conditions for considering the adoption successful, what to check when the device is not recognized, and when the device is returned.

<details open>
<summary>Terms in this document: libcamera, pipeline handler, Kernel, ID, and 15 others</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **Exit code**: The number a program returns when it ends. Usually, 0 means it ended without an error.
- **Environment variable**: A setting passed to a program as a name and a value when the program is run.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Secure execution environment**: A state in which Linux restricts some features for security, such as when an executable runs with higher privileges than the user who launched it. In this state, libcamera may not read some environment variables. In environments that do not check this state, such as Android, it reads them as usual.
- **Inheritance**: A C++ method of creating a new class that takes on the functionality of an existing class.
- **Macro**: A name in C++ that is replaced with predefined code before compilation.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **Hardware revision**: A value that indicates the version of the hardware. It is read from the media device, and the format of the value differs from driver to driver.
- **Regular expression**: A notation that uses symbols to describe the shape of the string you want to find.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Shared pointer**: A C++ tool that lets several places point to the same object together. The object does not disappear as long as at least one place still points to it.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.

Other terms can be found in the [Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html).

</details>

**If there is a preference list, are other handlers tried too?**

[From Camera Discovery to Capture Start · Handler matching](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-discovery) · [Factory iteration by list presence and return value](#d1-fig-preferred-list)

## From device discovery to camera setup

To judge whether this applies, you need to know the relationship between the manager, handlers, factories, and devices. The manager is the point of contact in libcamera that finds devices and manages the camera list, and its name is `CameraManager`.

A handler is in charge of processing that differs by device type. Its formal name is pipeline handler. A factory creates a new handler of a set name. If a factory is registered, the handler can be created, but this does not mean that it has found a device to manage.

The manager selects a factory, creates a new handler, and then calls `match()`. `match()` is the function that finds the devices the handler will take charge of and tries to configure cameras.

Here, a device means a media device. Media devices are provided by the Kernel, the central part of the operating system. A handler acquires the devices it will use. To acquire a device means to hold it for its own exclusive use, so that other handlers skip it.

If `match()` returns true, a new handler from the same factory tries again. If it returns false, the attempts for that factory end.

### Device Discovery Responsibilities

> Device Discovery Responsibilities  
> Responsibility  
> Responsibility  
> Media device  
> handler  
> Factory  
> Camera manager  
> Selects and requests creation  
> Creates a new object  
> Finds and acquires  
> The connections show responsibilities including creation and ownership as  
> well as calls.  
> v4 · Media device  
> v3 · handler  
> v2 · Factory  
> v1 · Camera manager  
> v1 → v2 · Selects and requests creation  
> v2 → v3 · Creates a new object  
> v3 → v4 · Finds and acquires

### Logs and camera IDs for a successful match

If everything is normal, the log keeps a record that the vendor handler was tried and a record of success, and the expected ID appears in the camera list. A log is a record of actions that a program leaves. An ID is a name that distinguishes one camera.

The check uses a command-line program called `cam`. The command below turns on logging at the `DEBUG` level, which also records internal behavior, prints the camera list, and then shows the Exit code. The Exit code is the number that a program returns when it finishes.

`LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?`

The `Found` log means that the handler was tried. It does not mean that a device was found. Confirm success with the `matched` log and the camera list under `Available cameras:`.

### Missing attempt logs and the preference list

Even if you received a delivery with the vendor handler included in the build, the log may show no record of an attempt. A build is the process of turning source code into executables and libraries.

In this case, first check the preference list of the test environment before looking for a device fault. The preference list is a setting that defines the names and order of the handlers to try. This is because handlers that are not on the list are not tried.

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

## <a id="d1-preferred-list"></a>Attempt scope set by the preference list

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

## Vendor handler registration and return conditions

Here, you determine whether the vendor handler can be a candidate for an attempt and whether `match()` returns correctly.

For a handler to be eligible to be tried, its name must be registered. A handler is built by receiving the features of a base framework called `PipelineHandler` (Inheritance). That implementation uses `REGISTER_PIPELINE_HANDLER` to register the handler and its name.

`REGISTER_PIPELINE_HANDLER` is a Macro, that is, a C++ name that is replaced with predefined code before compilation. Registering creates one factory, which is added to the factory list.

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

`RkISP1` is the name of the image processing hardware (ISP) found in some Rockchip chips, among others, and of its driver. There is a handler with the same name. This handler creates a camera for each sensor. A sensor is a component that receives light and outputs image data.

The `RkISP1` handler returns false if it cannot acquire a device that meets the conditions. It is also false if checking the Hardware revision, a version value of the hardware, fails.

It also returns false if node initialization fails. A node is an access point that a program opens to use a device.

It is false if not even one sensor camera is created, and true if one or more are created.

## Matching conditions for undetected devices

If your device is not picked up, determine whether the conditions the handler requires match the device's composition. The conditions are defined by the driver name and entities. An entity is a component that makes up a media device.

A device node is an access point that the operating system provides so that an entity can be opened and used. Below, 'node' means a device node.

A Regular expression is a notation that uses symbols to describe the pattern of the string to find. A handler requires entity names as exact names or Regular expressions.

### Driver name and entity condition table

Fill in the table below from the top. 'Common rule' is how the decision is made, and 'RkISP1 example' is an example from one handler. The example values are not common rules for all handlers. In 'Your value', write the details of your own device.

A required entity is one that must be present, and an optional entity is one that the handler decides on separately. Additional initialization is the further preparation the handler performs after the conditions are met.

| Check item | Common rule | RkISP1 example | Your value |
| --- | --- | --- | --- |
| Reservation state | Devices already reserved are not examined. | Same |  |
| Driver name | Must be exactly equal. | rkisp1 |  |
| Required entities | The name must be equal and a device node must exist. | rkisp1_isp, rkisp1_resizer_mainpath, rkisp1_mainpath, rkisp1_stats, rkisp1_params |  |
| Regex entities | Partial name matches are allowed, and the order rule is followed. | Not used |  |
| Optional entities | The handler decides separately. | rkisp1_selfpath |  |
| Additional initialization | Defined by the handler. | Hardware revision, node opening, camera creation per sensor |  |

### Regex entity results by encounter order

For each Regular expression, the device's entity list is examined in a fixed order. The left column of the table below is the order in which entities with matching names appear, and the right column is the decision result.

| Order of entities whose names match | Result |
| --- | --- |
| One with a node | Succeeds. |
| One with a node followed by another match (with or without a node) | Fails. A `Multiple entities match regex` error is logged. |
| One without a node followed by one with a node | Skips the item without a node and succeeds. |
| Only items without nodes | Fails. |

### Empty entity conditions and failures after matching

If both the required entity conditions and the regular expression conditions are empty, a match is made on the driver name alone. Include the necessary entities in the conditions so that unintended devices are not reserved.

Even if a device satisfies the condition table, no camera is created if initialization fails. Also, even if `match()` succeeds, registration in the camera list is not guaranteed. This is because a duplicate ID is rejected.

## Device return timing after camera release()

When you review application code, distinguish between ending the use of a camera and the handler returning its devices. Doing `release()` on a camera does not mean that the handler returns its devices.

Obtaining the right to use a camera chosen from the list is called acquisition (`acquire`), and `release()` is the function that gives that right back. While a camera is in use, its devices are locked so that other libcamera processes cannot use them. A Process is one running program. This lock is effective among participants that follow the same method.

### Handler lifetime through strong references

A reference is a link that points to another object. A strong reference keeps the object from disappearing, and a weak reference does not extend the object's lifetime.

A `Camera` represents one camera. The manager's camera list holds a strong reference to the `Camera`, and the `Camera` holds a strong reference to the handler that created it. In the other direction, the handler holds only a weak reference to the camera.

Therefore, if not even one live `Camera` exists, the handler is destroyed when that iteration ends.

If the application keeps holding a Shared pointer to `Camera`, the handler stays alive and it continues to hold the device. A Shared pointer is a C++ tool that points to an object jointly through a strong reference.

### Resources freed by release, stop and destruction

In the table below, the middle column is what that action releases, and the last column is what still remains afterward. The enumerator is the part that finds the system's devices and manages them as a list.

| Behavior | What is freed | What remains |
| --- | --- | --- |
| Last `Camera::release()` | Inter-process lock | Device reservation by the handler |
| `CameraManager` stop | Camera references held by the manager | Camera references held by the application |
| Handler destruction | Device reservation | Device objects, while the enumerator is alive |

### Camera reference release before manager stop

In the shutdown procedure, we recommend that you first release the camera references held by the application, and then stop the manager.

### Device return outcome by reference release order

You must stop the manager after releasing all of the application's camera references. If the last reference is released after the stop, the deletion request is not processed, so the handler may remain and keep holding the device.

> Device return outcome by reference release order  
> handler · A / Reserves the device and registers the camera.  
> match() succeeds  
> Camera use  
> Go to B  
> Exit without use  
> Go to D  
> Camera · B / Takes an inter-process lock.  
> Application's acquire() succeeds  
> Use ended  
> Camera · C / release() unlocks the lock. The device reservation  
> remains.  
> Last use released  
> Manager stop  
> Manager · D / Releases its own camera references while stopping.  
> Application calls stop()  
> References released first  
> Go to E  
> References remain  
> Go to F  
> handler · E / Returns the reserved devices on destruction.  
> Application holds no camera references  
> Application · F / The reference is released late, so the return  
> is not guaranteed.  
> Reference kept at stop  
> The manager must be stopped only after the application has released all of  
> its camera references. If the last reference is released after the stop,  
> the deletion request is not processed, so the handler and the device  
> reservation may remain.  
> v1 · handler · Reserves the device and registers the camera.  
> v1 → v2 · Camera use  
> v1 → v4 · Exit without use  
> v2 · Camera · Takes an inter-process lock.  
> v2 → v3 · Use ended  
> v3 · Camera · release() unlocks the lock. The device reservation remains.  
> v3 → v4 · Manager stop  
> v4 · Manager · Releases its own camera references while stopping.  
> v4 → v5 · References released first  
> v4 → v6 · References remain  
> v5 · handler · Returns the reserved devices on destruction.  
> v6 · Application · The reference is released late, so the return is not guaranteed.

### Lock period within the device claim

The device hold lasts for as long as the handler keeps the device, and the lock is applied only while the application is using the camera.

> Lock period within the device claim  
> UML / Activity  
> Handler · Claim the device  
> During device matching, not yet locked  
> \[Application acquires the camera\]  
> Handler · Lock the device  
> First camera acquisition  
> \[Last use is released\]  
> Handler · Unlock the device  
> The claim remains  
> \[Last strong handler reference  
> disappears\]  
> Handler · Release the device claim  
> During handler destruction  
> This is a normal single-camera case. A claim means the handler holds the  
> device, while a lock keeps other libcamera processes from using it during  
> camera use. Unlocking does not end the claim, which lasts until the handler  
> is destroyed.  
> v1 · Handler · Claim the device  
> v1 → v2 · Application acquires the camera  
> v2 · Handler · Lock the device  
> v2 → v3 · Last use is released  
> v3 · Handler · Unlock the device  
> v3 → v4 · Last strong handler reference disappears  
> v4 · Handler · Release the device claim

## Checks for the adoption decision

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Using a preference list lets you configure which handlers are attempted and in what order. |
| Applicability conditions | The vendor handler must be included in the build, and its registered name must not collide with that of another handler. |
| Where to start | In the same runtime environment as the application, check the `LIBCAMERA_PIPELINES_MATCH_LIST` environment variable and `pipelines_match_list` in the configuration file to see whether a preferred list is actually in effect. If a list is defined, check that it includes the vendor handler name. If there is no list, all registered factories are tried by default, so leave it unset instead of creating a new list just to add the name. |
| Success criteria | Check the DEBUG log for the vendor handler's attempt and the `matched` record; the expected ID must appear in the camera list. |
| Next checks | If there is no record of an attempt, check the spelling of the names in the list and whether an environment variable takes precedence. If the name is still absent from `Found registered` when run without the list, ask the vendor whether it is included in the build. |

[Start with the relevant section](#d1-preferred-list)
