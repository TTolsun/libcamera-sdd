# Vendor Handler Adoption Criteria and Fixes for Undetected Devices

Review copy

English translation · human review pending. Review states below refer to the Korean source.

A vendor handler is processing code that takes charge of the vendor's camera device and configures it as a camera. It runs inside libcamera, an open source library that handles cameras. This part explains the conditions for judging the adoption successful, what to check when the device is not recognized, and when the device is released.

<details open>
<summary>Terms in this document: libcamera, pipeline handler, Kernel, ID, and 17 others</summary>

- **libcamera**: An open source library for handling cameras with complex structures on Linux, Android, and ChromeOS.
- **pipeline handler**: The component that provides the processing specific to each kind of device. For example, the \`uvcvideo\` handler is responsible for USB Video Class cameras.
- **Kernel**: The central part of the operating system. It receives requests from programs and operates the hardware through drivers.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **Exit code**: The number a program returns when it ends. Usually, 0 means it ended without an error.
- **Environment variable**: A setting passed to a program as a name and a value when the program is run.
- **USB**: A standard for connecting computers and peripheral devices so they can exchange data and supply power.
- **vimc**: A virtual media driver used for testing without a physical camera.
- **ISP**: A processor that turns raw data from an image sensor into usable images through steps such as color correction and noise reduction.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **Secure execution environment**: A state in which Linux restricts some features for security, such as when an executable runs with higher privileges than the user who launched it. In this state, libcamera may not read some environment variables. In environments that do not check this state, such as Android, it reads them as usual.
- **Inheritance**: A C++ method of creating a new class that takes on the functionality of an existing class.
- **Macro**: A name in C++ that is replaced with predefined code before compilation.
- **Hardware revision**: A value that indicates the version of the hardware. It is read from the media device, and the format of the value differs from driver to driver.
- **Regular expression**: A notation that uses symbols to describe the shape of the string you want to find.
- **Process**: A single running program. If you run the same program twice, there are two processes.
- **Shared pointer**: A C++ tool that lets several places point to the same object together. The object does not disappear as long as at least one place still points to it.
- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.

Other terms can be found in the Glossary.

</details>

## The flow from a device to a camera

To judge whether this applies, you need to know how the manager, factory, handler, and device are related. The manager is the point of contact in libcamera that finds devices and manages the camera list, and its name is `CameraManager`.

A handler is in charge of processing that differs by device type. Its formal name is pipeline handler. A factory creates a new handler of a set name. If a factory is registered, the handler can be created, but this does not mean that it has found a device to manage.

The manager picks a factory and creates a new handler. It then calls the handler's `match()`. `match()` is a function that finds the device for the handler to manage and tries to configure a camera.

Here, a device means a media device provided by the Kernel, the central part of the operating system. A handler acquires the device it will use. Acquiring means reserving the device for its own exclusive use so that other handlers skip it.

If `match()` returns true, a new handler from the same factory tries again. If it returns false, the attempts for that factory end.

### What normal looks like

If everything is normal, the log keeps a record that the vendor handler was tried and a record of success, and the expected ID appears in the camera list. A log is a record of actions that a program leaves. An ID is a name that distinguishes one camera.

The check uses a command-line program called `cam`. The command below turns on logging at the `DEBUG` level, which also records internal behavior, prints the camera list, and then shows the Exit code. The Exit code is the number that a program returns when it finishes.

`LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?`

The `Found` log means that the handler was tried. It does not mean that a device was found. Confirm success with the `matched` log and the camera list under `Available cameras:`.

### When there is no record of an attempt

Even if you received a delivery with the vendor handler included in the build, the acceptance inspection log may show no trace of an attempt. A build is the process of turning source code into executables and libraries. In this case, check the preference list of the test environment first, before suspecting a device defect. The preference list is a setting that defines the names and order of the handlers to try.

## A pass verdict for which the Exit code alone is not enough

This is an experiment to check whether Exit code 0 alone is enough to judge a run as normal. Usually, 0 means that the program finished without errors. However, all five runs ended with 0, yet the handlers they tried differed from one another.

The experiment used the environment variable `LIBCAMERA_PIPELINES_MATCH_LIST`. An environment variable is a setting passed to a program as a name and a value when it runs, and this variable specifies the preference list.

### How to run

1. Use a `cam` executable that you built yourself. This chapter does not cover how to build it.
2. Run the commands in the table below in order from the top. Each command sets the environment variable anew.
3. For each run, record the `Found` logs, the `matched` logs, the list under `Available cameras:`, and the exit code.

Each row of the table is one run. 'Observed attempts' are the handlers confirmed in the log, and 'Cameras' is the list of cameras that was printed. `uvcvideo` is the handler in charge of USB video class cameras. `vimc` is the name of a virtual media driver used for testing without a real camera; in the table, it refers to the handler with the same name.

| Order | Command | Observed attempts | Cameras | Exit code |
| --- | --- | --- | --- | --- |
| 1 | `unset LIBCAMERA_PIPELINES_MATCH_LIST; LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | Registered uvcvideo, vimc | None | 0 |
| 2 | `LIBCAMERA_PIPELINES_MATCH_LIST=invalid LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | No attempt logs | None | 0 |
| 3 | `LIBCAMERA_PIPELINES_MATCH_LIST=invalid,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | uvcvideo | None | 0 |
| 4 | `LIBCAMERA_PIPELINES_MATCH_LIST=vimc,uvcvideo,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | vimc, uvcvideo, uvcvideo | None | 0 |
| 5 | `LIBCAMERA_PIPELINES_MATCH_LIST= LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | Registered uvcvideo, vimc | None | 0 |

### Meaning of the result and what to do

In the unfiltered log output, the camera list was empty in all five runs. The `matched` log also never appeared. Therefore, we interpret that no `match()` succeeded in these runs.

For adoption testing, we recommend including the **camera ID list** in the pass criteria along with the exit code.

### Limitations of this experiment

'Category' is the kind of limitation, and 'Description' explains it. `WSL` is a feature that runs Linux inside Windows. `RkISP1` is the name of the image processing hardware (ISP) found in some Rockchip chips and others, and of its driver. A handler with the same name exists.

| Item | Details |
| --- | --- |
| Execution environment | WSL Ubuntu with no physical camera. |
| What cannot be compared | It was not confirmed whether the number of cameras changes with the list. |
| What was not recorded | The state of the configuration files was not recorded separately. |
| Not tested | RkISP1 and actual vendor devices were not run. |

## <a id="d1-preferred-list"></a>Scope of attempts set by the preference list

What you need to determine here is whether the vendor handler is tried under the current configuration. The preference list is not a setting that only determines priority. If the list exists, **the scope of attempts itself narrows to the list.**

The list is specified with the environment variable `LIBCAMERA_PIPELINES_MATCH_LIST` or the `pipelines_match_list` entry in the configuration file. If the environment variable has a value, it takes precedence over the list in the configuration file. In the normal case, either no list is used or the list contains the registered name of the vendor handler.

### Factory attempt order

If a list exists, only the names in the list are tried. On either path, match() must return false before moving to the next target. The repetition on true is a result of reading the source and was not observed by execution.

> Factory attempt order  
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
> match() must return false before moving to the next target. The repetition  
> on true is a result of reading the source and was not observed by  
> execution.  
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

### How to check the current settings

Do not change any Environment variable, and check in the order below, in the same execution environment as the application.

1. Run `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` to see which method was used for the attempts. If `Found listed` appears, the attempts followed the list. If `Found registered` appears, all registered factories were tried. If neither appears, check whether none of the names in the list is registered.
2. Run `printenv LIBCAMERA_PIPELINES_MATCH_LIST; echo $?` to see the state of the environment variable. If it is not set, the exit code is 1. If it is an empty string, an empty line is printed and the exit code is 0.
3. Check the user configuration file `$XDG_CONFIG_HOME/libcamera/configuration.yaml`. `XDG_CONFIG_HOME` is an environment variable that sets the location of the user configuration file. If this variable is not set, check `~/.config/libcamera/configuration.yaml`.
4. If there is no user configuration file, check the system configuration file. The user configuration file is also not read if `XDG_CONFIG_HOME` is an empty string.

In the build we checked, system configuration files are looked for in the order below. The second file is checked when the first file does not exist.

1. `/usr/local/etc/libcamera/configuration.yaml`
2. `/usr/local/share/libcamera/configuration.yaml`

If the first file exists, the search does not move on to the second file, even if opening or parsing fails or `version` is not 1.

These paths depend on the install location settings of the build (`prefix`, `sysconfdir`, `datadir`). Therefore, use the command below to query the generated configuration of the build that produced the libcamera your application uses. If the build directory is not `build`, you must change the path in the command.

```
grep -E "LIBCAMERA_(SYSCONF|DATA)_DIR" build/config.h
```

First check `configuration.yaml` under the printed `LIBCAMERA_SYSCONF_DIR`; if that file is missing, check `configuration.yaml` under `LIBCAMERA_DATA_DIR`.

Write the configuration file in the format below.

```
version: 1
configuration:
  pipelines_match_list:
    - vimc
    - uvcvideo
```

### Meaning of the setting states

In the table below, find and read the row that matches the current state. 'Action' is what the manager does, and 'Caution' is what is easy to miss when judging.

| Configuration state | Behavior | Caution |
| --- | --- | --- |
| No list value | All registered factories are tried. | Do not assume the registration order is part of the specification. |
| List value present | Tried in list order. | Factories outside the list are not tried. |
| Unknown name | Skipped. | There is no warning log. |
| Same name repeated | Tried again as many times as it is listed. | Duplicates are not removed. |
| Environment variable is an empty string | Does not override. | If the configuration file has a list, that list remains in effect. |

### Exceptions and measured results

Even if every name has a typo, it does not fall back to trying all of them.

If a user configuration file exists, the search does not move on to the system configuration file, even if parsing fails or `version` is not 1. In that case, check the `Configuration` error logs.

In a secure execution environment, environment variables may not be read. A secure execution environment is a state in which Linux restricts some features, for example when a program runs with higher privileges than the user who started it.

The table below shows results measured with temporary configuration files. The first two columns are the specified values, and the last column is the handlers actually tried. `[]` is an empty list with no names at all.

| List in configuration file | Environment variable | Handlers tried |
| --- | --- | --- |
| `[vimc]` | Unset or empty string | vimc |
| `[vimc]` | `uvcvideo` | uvcvideo |
| `[]` | Unset or empty string | Registered uvcvideo, vimc |
| `[]` | `uvcvideo` | uvcvideo |

In this experiment, an empty list in the configuration file led to all being tried. This experiment is separate from the five runs that compared Exit codes, and it does not tell us the state of the configuration file at that time.

## Registration and return conditions of a vendor handler

For a vendor handler to be eligible for an attempt, its name must be registered. The handler is built by taking over the features of a base framework called `PipelineHandler` (inheritance). Its implementation uses `REGISTER_PIPELINE_HANDLER` to register the handler and its name.

Here, `REGISTER_PIPELINE_HANDLER` is a macro, that is, a C++ name that is replaced with predefined code before compilation. Registering creates one `PipelineHandlerFactory` factory, and it is added to the factory list.

### Check order

Check the table below in order from the top. The last column is what you see, or the related behavior, when there is a problem with that item.

| Check order | What to check | Symptom on failure |
| --- | --- | --- |
| 1 | Check that the handler is included in the build. | The name does not appear in the `Found registered` logs even when run without a list. |
| 2 | Check that the registered name does not collide with another handler. | Name lookup picks only the first matching factory. |
| 3 | If you use a preference list, check that the same name is in it. | It is passed over with no attempt log. |
| 4 | Check the `matched` log and the camera ID. | It may have been tried, but no device met the conditions or initialization failed. |

The code does not check whether names collide, so the vendor must manage this. This chapter does not cover how to add a handler to the build configuration.

### The return contract that `match()` must honor

The vendor's `match()` must do work that matches its return value. This is because the manager keeps creating a new handler and repeating the call until false is returned.

In the table below, the middle column is the handler's responsibility, and the last column is what happens after the return. Destruction means that the handler ceases to exist.

| Return value | What the handler must do | What happens next |
| --- | --- | --- |
| true | Reserve the required devices, then create and register the cameras. | A new handler from the same factory tries again. |
| false | Report that it could not create a camera. | The repetition ends, and the handler releases its reserved devices as it is destroyed. |

### Cases where the repetition may not end

- If it returns true without reserving a device, the next handler may return true again under the same conditions.
- If it returns true without creating a camera, the handler releases the device as it is destroyed, so the next handler can reserve the same device again.
- The same may happen if every registered camera is rejected as a duplicate ID. This is an interpretation of the source and was not confirmed by execution.

### Examples and verification scope

In this experimental build, the only names seen in the registration log were `uvcvideo` and `vimc`.

The table below shows the values that the `RkISP1` handler returns in each situation. A 'node' is an access point that a program opens to use a device, and the 'Hardware revision' is the version value of the hardware. The sensor in 'sensor camera' is a component that receives light and outputs image data.

| Situation | Return value of `match()` |
| --- | --- |
| It could not reserve a device meeting the conditions. | false |
| Hardware revision check or node initialization failed. | false |
| It could not create any sensor camera. | false |
| It created at least one sensor camera. | true |

This table is the result of reading the source. The success path of `RkISP1` was not measured.

## Checking conditions when a device is not picked up

If your company's device is not picked up, determine whether the conditions the handler requires match the device's composition. The conditions are defined by the driver name and entities. A driver is software the Kernel uses to operate hardware, and an entity is a component that makes up a media device.

A device node is an access point that the operating system provides so that an entity can be opened and used. A regular expression is a notation that uses symbols to describe the shape of the string to find.

### Filling in the condition table

Fill in the table below from the top. 'Common rule' is how the decision is made, and 'RkISP1 example' is an example from one handler. The example values are not common rules for all handlers. In 'Our value', write the details of your company's device. This chapter does not cover how to find those values.

| Check item | Common rule | RkISP1 example | Your value |
| --- | --- | --- | --- |
| Reservation state | Devices already reserved are not examined. | Same |  |
| Driver name | Must be exactly equal. | rkisp1 |  |
| Required entities | The name must be equal and a device node must exist. | rkisp1_isp, rkisp1_resizer_mainpath, rkisp1_mainpath, rkisp1_stats, rkisp1_params |  |
| Regex entities | Partial name matches are allowed, and the order rule is followed. | Not used |  |
| Optional entities | The handler decides separately. | rkisp1_selfpath |  |
| Additional initialization | Defined by the handler. | Hardware revision, node opening, camera creation per sensor |  |

### Order rules for regular expressions

For each regular expression, the list of entities that the device has is checked in the given order. In the table below, the left column is the order in which entities with matching names appear, and the right column is the decision result. 'Node' means a device node.

| Order of entities whose names match | Result |
| --- | --- |
| One with a node | Succeeds. |
| One with a node followed by another match (with or without a node) | Fails. A `Multiple entities match regex` error is logged. |
| One without a node followed by one with a node | Skips the item without a node and succeeds. |
| Only items without nodes | Fails. |

### Cautions even when the conditions are met

If both the required entity conditions and the regular expression conditions are empty, a match is made on the driver name alone. Include the necessary entities in the conditions so that unintended devices are not reserved.

Even if a device satisfies the condition table, no camera is created if initialization fails. Also, even if `match()` succeeds, registration in the camera list is not guaranteed. This is because a duplicate ID is rejected.

## When the device is returned after the camera is released

In application code review, distinguish between finishing use of a camera and a handler returning a device. Calling `release()` on a camera does not mean that the handler returns the device.

Obtaining the right to use a camera chosen from the list is called acquiring it (`acquire`), and `release()` is the function that gives that right back. While a camera is in use, a lock is placed on the device so that other libcamera processes cannot use it. A process is one running program.

### Why the handler stays alive

A reference is a link that points to another object. A strong reference keeps the object from disappearing, and a weak reference does not extend the object's lifetime.

A `Camera` represents one camera. The manager's camera list holds a strong reference to the `Camera`, and the `Camera` holds a strong reference to the handler that created it. In the other direction, the handler holds only a weak reference to the camera.

Therefore, if not a single `Camera` is alive, the handler is destroyed when that iteration ends. If the application keeps holding a shared pointer to the `Camera`, the handler stays alive and the device also remains occupied. A shared pointer is a C++ tool that points to a target jointly with others through strong references.

### What each operation releases

In the table below, the middle column is what that action releases, and the last column is what still remains afterward. The enumerator is the part that finds the system's devices and manages them as a list.

| Behavior | What is freed | What remains |
| --- | --- | --- |
| Last `Camera::release()` | Inter-process lock | Device reservation by the handler |
| `CameraManager` stop | Camera references held by the manager | Camera references held by the application |
| Handler destruction | Device reservation | Device objects, while the enumerator is alive |

### What to do in code review

In the shutdown procedure, we recommend that the application first release the camera references it holds, and only then stop the manager. This result comes from reading the source and has not been tested by running it.

### Lifetime of reservation and return

The manager must be stopped only after the application has released all of its camera references. If the last reference is released after the stop, the deletion request is not processed, so the handler and the device reservation may remain. This section was checked only in the source and was not tested by execution.

> Lifetime of reservation and return  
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
> reservation may remain. This section was checked only in the source and was  
> not tested by execution.  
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

### Device claim and lock periods

> Device claim and lock periods  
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
> This is a normal single-camera case, not a measurement. A claim means the  
> handler holds the device, while a lock keeps other libcamera processes from  
> using it during camera use. Unlocking does not end the claim, which lasts  
> until the handler is destroyed.  
> v1 · Handler · Claim the device  
> v1 → v2 · Application acquires the camera  
> v2 · Handler · Lock the device  
> v2 → v3 · Last use is released  
> v3 · Handler · Unlock the device  
> v3 → v4 · Last strong handler reference disappears  
> v4 · Handler · Release the device claim

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Using a preference list lets you configure which handlers are attempted and in what order. |
| Applicability conditions | The vendor handler must be included in the build, and its registered name must not collide with that of another handler. |
| Where to start | In the same execution environment as the application, check whether the vendor handler name appears in the `LIBCAMERA_PIPELINES_MATCH_LIST` environment variable and in `pipelines_match_list` in the configuration file. |
| Success criteria | Check the DEBUG log for the vendor handler's attempt and the `matched` record; the expected ID must appear in the camera list. |
| Next checks | If there is no record of an attempt, check the spelling of the names in the list and whether an environment variable takes precedence. If the name is still absent from `Found registered` when run without the list, ask the vendor whether it is included in the build. |

[Start with the relevant section](#d1-preferred-list)
