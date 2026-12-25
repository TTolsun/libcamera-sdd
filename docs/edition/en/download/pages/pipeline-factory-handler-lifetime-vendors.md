# Vendor Handler Adoption Criteria and Fixes for Undetected Devices

Review copy

English translation · human review pending. Review states below refer to the Korean source.

The acceptance log may show no trace of an attempt even though the delivered build includes the vendor handler. In this case, check the test environment's preference list before investigating device defects.

<details open>
<summary>Terms in this document: DEBUG, ID, vimc, WSL, and 4 others</summary>

- **DEBUG**: A logging level that records detailed internal program activity to help find the cause of a problem.
- **ID**: A name or number assigned to distinguish one particular item from others.
- **vimc**: A virtual media driver used for testing without a physical camera.
- **WSL**: A Microsoft feature that lets users run a Linux environment and its programs within Windows.
- **RkISP1**: The name of the ISP included in some Rockchip chips and others, and of the Kernel driver that operates it. libcamera has a pipeline handler of the same name that is responsible for this ISP.
- **Format**: The size and data representation that devices must match when they exchange images. The formats of two connected pads must match before images can be streamed through them.
- **match**: The stage in which a handler looks for the devices it is responsible for and tries to build a camera from them.
- **Hardware revision**: A value that indicates the version of the hardware. It is read from the media device, and the format of the value differs from driver to driver.

Other terms can be found in the Glossary.

</details>

## Before deciding to apply

| What to check | In this chapter |
| --- | --- |
| Problem to solve | Using a preference list lets you configure which handlers are attempted and in what order. |
| Applicability conditions | The vendor handler must be included in the build, and its registered name must not collide with that of another handler. |
| Where to start | In the same execution environment as the application, check whether the vendor handler name appears in the `LIBCAMERA_PIPELINES_MATCH_LIST` environment variable and in `pipelines_match_list` in the configuration file. |
| Success criteria | Check the DEBUG log for the vendor handler's attempt and the `matched` record; the expected ID must appear in the camera list. |
| Next checks | If there is no record of an attempt, check the spelling of the names in the list and whether an environment variable takes precedence. If the name is still absent from `Found registered` when run without the list, ask the vendor whether it is included in the build. |

[Start with the relevant section](#d1-preferred-list)

## Five experiments with the same success code

There were five runs, and all five exited with code 0. However, the handlers tried differed. Let us also consider whether it is safe to judge a run "normal" from the exit code alone.

**How to reproduce**

1. Use a `cam` executable that you built yourself.
2. Run the commands below in order from the top. Each command sets the environment variables anew.
3. For each run, record the `Found` logs, the `matched` logs, the list under `Available cameras:`, and the exit code.

| Order | Command | Observed attempts | Cameras | Exit code |
| --- | --- | --- | --- | --- |
| 1 | `unset LIBCAMERA_PIPELINES_MATCH_LIST; LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | Registered uvcvideo, vimc | None | 0 |
| 2 | `LIBCAMERA_PIPELINES_MATCH_LIST=invalid LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | No attempt logs | None | 0 |
| 3 | `LIBCAMERA_PIPELINES_MATCH_LIST=invalid,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | uvcvideo | None | 0 |
| 4 | `LIBCAMERA_PIPELINES_MATCH_LIST=vimc,uvcvideo,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | vimc, uvcvideo, uvcvideo | None | 0 |
| 5 | `LIBCAMERA_PIPELINES_MATCH_LIST= LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | Registered uvcvideo, vimc | None | 0 |

**What the measurements support**

- In the unfiltered log output, the camera list was empty in all five runs.
- No `matched` log appeared at all. We therefore interpret this as no `match()` having succeeded in these runs.
- A `Found` log means "tried", not "found a device".

**Limits of the judgment**

| Item | Details |
| --- | --- |
| Execution environment | WSL Ubuntu with no physical camera. |
| What cannot be compared | It was not confirmed whether the number of cameras changes with the list. |
| What was not recorded | The state of the configuration files was not recorded separately. |
| Not tested | RkISP1 and actual vendor devices were not run. |

For adoption testing, we recommend including the **camera ID list** in the pass criteria along with the exit code.

## <a id="d1-preferred-list"></a>Scope of attempts with a preference list

The preference list is not a setting that only sets priority. When a list exists, **the scope of attempts itself narrows to the list.**

**How to check the current configuration**

The experiment commands in the previous section set the environment variables anew. To check the current state, do not change the environment variables, and follow the steps below in the same execution environment as the application.

1. Run `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?`. If you see `Found listed`, attempts were made from the list. If you see `Found registered`, all were tried. If you see neither, check whether every name in the list is unregistered.
2. Run `printenv LIBCAMERA_PIPELINES_MATCH_LIST; echo $?`. If the variable is not set, the exit code is 1. If it is an empty string, an empty line is printed and the exit code is 0.
3. Check `$XDG_CONFIG_HOME/libcamera/configuration.yaml`. If `XDG_CONFIG_HOME` is not set, check `~/.config/libcamera/configuration.yaml`.
4. If there is no user configuration file, check the system configuration file. If `XDG_CONFIG_HOME` is an empty string, the user configuration file is not read either. The build that was examined searches for the system configuration file in the following order.

   1. `/usr/local/etc/libcamera/configuration.yaml`
   2. `/usr/local/share/libcamera/configuration.yaml` (checked when the first file does not exist)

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

If a user configuration file exists, the search does not move on to the system configuration file, even if parsing fails or `version` is not 1. In that case, check the `Configuration` error logs.

**Behavior by configuration state**

| Configuration state | Behavior | Caution |
| --- | --- | --- |
| No list value | All registered factories are tried. | Do not assume the registration order is part of the specification. |
| List value present | Tried in list order. | Factories outside the list are not tried. |
| Unknown name | Skipped. | There is no warning log. |
| Same name repeated | Tried again as many times as it is listed. | Duplicates are not removed. |
| Environment variable is an empty string | Does not override. | If the configuration file has a list, that list remains in effect. |

A non-empty environment variable takes precedence over the list in the configuration file. Even if every name is misspelled, it does not fall back to trying all factories. In a secure execution environment, the environment variable may not be read.

**Measured results with temporary configuration files**

| List in configuration file | Environment variable | Handlers tried |
| --- | --- | --- |
| `[vimc]` | Unset or empty string | vimc |
| `[vimc]` | `uvcvideo` | uvcvideo |
| `[]` | Unset or empty string | Registered uvcvideo, vimc |
| `[]` | `uvcvideo` | uvcvideo |

In this experiment, an empty list `[]` in the configuration file led to all factories being tried. This experiment is separate from the five runs in the previous section and does not tell us the state of the configuration files at that time.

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

## Vendor handler registration

A vendor handler is written as a class that inherits `PipelineHandler`, and its implementation registers the class and name with the `REGISTER_PIPELINE_HANDLER` macro. This creates one `PipelineHandlerFactory` object, which is added to the factory list.

| Check order | What to check | Symptom on failure |
| --- | --- | --- |
| 1 | Check that the handler is included in the build. | The name does not appear in the `Found registered` logs even when run without a list. |
| 2 | Check that the registered name does not collide with another handler. | Name lookup picks only the first matching factory. |
| 3 | If you use a preference list, check that the same name is in it. | It is passed over with no attempt log. |
| 4 | Check the `matched` log and the camera ID. | It may have been tried, but no device met the conditions or initialization failed. |

The code does not check name uniqueness, so the vendor must manage it. In this experimental build, the only names seen in the registration logs were uvcvideo and vimc. How to add a handler to the build configuration is outside the verified scope of this chapter.

**The return contract that `match()` must honor**

The manager creates a new handler from the selected factory, calls `match()`, and repeats this until false is returned.

| Return value | What the handler must do | What happens next |
| --- | --- | --- |
| true | Reserve the required devices, then create and register the cameras. | A new handler from the same factory tries again. |
| false | Report that it could not create a camera. | The repetition ends, and the handler releases its reserved devices as it is destroyed. |

**Cases where the repetition may not end**

- If it returns true without reserving a device, the next handler may return true again under the same conditions.
- If it returns true without creating a camera, the handler releases the device as it is destroyed, so the next handler can reserve the same device again.
- The same may happen if every registered camera is rejected as a duplicate ID. This is an interpretation of the source and was not confirmed by execution.

**Why the handler stays alive**

The camera list of the manager holds a strong reference to `Camera`, and `Camera` holds a strong reference to the handler that created it. The handler, in contrast, holds only weak references to cameras. So if no `Camera` is alive, the handler is destroyed at the end of that iteration.

**The RkISP1 case**

| Situation | Return value of `match()` |
| --- | --- |
| It could not reserve a device meeting the conditions. | false |
| Hardware revision check or node initialization failed. | false |
| It could not create any sensor camera. | false |
| It created at least one sensor camera. | true |

This table results from reading the source. The success path of RkISP1 was not measured.

## Device matching condition table

If your device is not picked up, fill in the table below from the top. The RkISP1 values in the right-hand columns are examples, not rules common to all handlers.

| Check item | Common rule | RkISP1 example | Your value |
| --- | --- | --- | --- |
| Reservation state | Devices already reserved are not examined. | Same |  |
| Driver name | Must be exactly equal. | rkisp1 |  |
| Required entities | The name must be equal and a device node must exist. | rkisp1_isp, rkisp1_resizer_mainpath, rkisp1_mainpath, rkisp1_stats, rkisp1_params |  |
| Regex entities | A partial match of the name is allowed, following the order rules below. | Not used |  |
| Optional entities | The handler decides separately. | rkisp1_selfpath |  |
| Additional initialization | Defined by the handler. | Hardware revision, node opening, camera creation per sensor |  |

**Order rules for regular expressions**

For each regular expression, the entity list of the device is examined in a fixed order (the order of `device->entities()`).

| Order of entities whose names match | Result |
| --- | --- |
| One with a node | Succeeds. |
| One with a node followed by another match (with or without a node) | Fails. A `Multiple entities match regex` error is logged. |
| One without a node followed by one with a node | Skips the item without a node and succeeds. |
| Only items without nodes | Fails. |

If both the required entity conditions and the regular expression conditions are empty, a match is made on the driver name alone. Include the necessary entities in the conditions so that unintended devices are not reserved.

Even if a device satisfies the condition table, no camera appears if initialization fails. Also, success of `match()` does not guarantee registration in the camera list, because duplicate IDs are rejected.

## When devices are released

Calling `release()` on a camera does not mean the handler releases the device. In application code review, distinguish the following.

| Behavior | What is freed | What remains |
| --- | --- | --- |
| Last `Camera::release()` | Inter-process lock | Device reservation by the handler |
| `CameraManager` stop | Camera references held by the manager | Camera references held by the application |
| Handler destruction | Device reservation | Device objects, while the enumerator is alive |

If the application keeps holding a shared pointer to `Camera`, the handler stays alive and the device reservation is retained. In the shutdown procedure, we recommend dropping the camera references held by the application first and then stopping the manager. This comes from reading the source and was not tested by execution.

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
