# Frame alignment for auto exposure metering and manual transitions

Review copy

## Copying completed exposure values and manual transition delay

An app developer wants to switch from auto exposure to manual while preserving the current brightness. Copying the exposure value from a completed frame into the next request can cause an unexpected exposure jump when the manual value takes effect.

In the design example, when frame N+2 completes with exposure value 2, the app puts Manual and 2 in request N+3. In this example, application takes two frames, so N+3 and N+4 use auto values 3 and 4, and manual value 2 takes effect only at N+5.

```mermaid
flowchart TB
  v1["N+2 complete: auto value 2"]
  v2["N+3 request: Manual and 2"]
  v3["N+3 to N+4: auto values 3 <br/>and 4"]
  v4["N+5: manual value 2"]
  v1 -->|"Copy the completed value"| v2
  v2 -->|"Auto values change while <br/>awaiting application"| v3
  v2 -->|"Apply after two frames"| v4
  v3 -->|"Use manual value 2 after <br/>auto value 4"| v4
```

A completed result contains values used for a past frame. If the auto value changes during the delay, the copied value no longer matches the value immediately before the transition. The numbers are unitless examples that assume the auto value increases by 1 per frame; a two-frame delay is not guaranteed on every device.

## Omitting the manual value and using the last auto-calculated value

Request Manual mode for the item being switched, omit its manual value, and confirm that the mode changes to Manual in the completed result. After reading the applied value, if direct control is needed, submit a value close to it and verify its actual application in subsequent results.

Omitting the value alone is not enough. The design document notes that under a policy that generally preserves submitted control values, an old manual value submitted during Auto could reappear on transition to Manual. To prevent this, the public contract ignores and does not preserve the corresponding manual value submitted during Auto, and uses the last auto-calculated value when switching to Manual without a value.

ExposureTimeMode and AnalogueGainMode are independent. AeEnable changes both modes together, but individual modes specified in the same request take precedence. Check the individual modes in the result instead of AeEnable, which is input-only. A desired value can also accompany a Manual transition request, but brightness may change if it differs from the auto value at the transition. A best available default is used when starting in Manual without previously entering Auto.

```mermaid
flowchart TB
  v1["Auto result"]
  v2["Manual request: value <br/>omitted"]
  v3["Verify Manual result and <br/>applied value"]
  v4["Submit manual value if <br/>needed"]
  v5["Verify applied result"]
  v1 -->|"Switch the desired item"| v2
  v2 -->|"Wait for the mode to take <br/>effect"| v3
  v3 -->|"If needed, specify a value <br/>close to the verified value"| v4
  v4 -->|"Verify application and <br/>retention"| v5
```

In the design example, the N+3 request omits the value, and Manual with value 5 appears at N+5. However, the last Auto frame in the table, N+4, has value 4, while the description says the Manual value came from N+4, so the source of 5 cannot be established. The value 10 in request N+7 takes effect at N+9 and remains at N+10 even though N+8 omits the value. The example values are unitless; actual ExposureTime is in microseconds.

## Verifying transitions using individual modes and applied values

For each completed frame, check the individual modes together with the applied ExposureTime and AnalogueGain. A transition is confirmed when the item reports Manual and its applied value remains as intended. If the value jumps or does not persist, compare the sequence of requests and completed results and continuously observe the image.

If one item remains in Auto, it may continue to adjust, so overall brightness is not fixed. AeState represents the combined algorithm state: it reports Idle when both are Manual, and Searching or Converged according to convergence when either is Auto. The design document proposes AeState in place of the existing AeLocked, so do not substitute a lock-state check for checking the individual modes.

The common AGC code excerpt explains that when switching from Auto to Manual without the corresponding manual value, it records a transition flag on the frame, and the last calculated value is not known until prepare. This excerpt alone does not establish the full subsequent application path. The Raspberry Pi pipeline records the request sequence of the control list applied after the delay in metadata, which can be used to connect requests and results in that implementation.

## Auto exposure processing with and without statistics

Frames missing a histogram still undergo auto exposure processing. To understand the inputs to per-frame auto exposure processing, distinguish between frames with and without statistics.

```mermaid
flowchart TB
  v1["Frame statistics"]
  v2["Both statistics present"]
  v3["Missing statistics or <br/>pointer"]
  v4["Common processing with <br/>measurement arguments"]
  v5["Common processing without <br/>optional measurement <br/>arguments"]
  v1 -->|"Select when both AEC and <br/>histogram are present"| v2
  v1 -->|"Select when either is <br/>missing or the pointer is <br/>absent"| v3
  v2 -->|"Pass measurements and frame <br/>sensor values"| v4
  v3 -->|"Call without optional <br/>measurement arguments"| v5
```

Although missing statistics might suggest skipping processing, rkisp1 calls common processing without optional measurement arguments and records metering mode metadata. When both statistics are present, it builds inputs from measurements and frame sensor values. If any RAW stream is present, no statistics buffer is provided and false is passed for whether automatic control is allowed, but what common processing updates internally in that case is unverified.

## Common AGC and hardware-specific measurements

Common AGC provides the processing interface, and rkisp1 builds inputs from hardware measurements.

```mermaid
flowchart TB
  v1["Common AGC"]
  v2["rkisp1 measurements"]
  v3["IPU3 measurements"]
  v4["Common processing inputs"]
  v1 -->|"Provide the input interface"| v4
  v2 -->|"Build inputs including AEC <br/>mean and histogram when <br/>both statistics are present"| v4
  v3 -->|"Build inputs from AWB grid <br/>statistics"| v4
```

Common AGC provides configure, request, prepare, and process interfaces and state types, while rkisp1 configures measurement windows and weights. Treating these responsibilities as one makes it difficult to explain how IPU3 uses different statistics to build inputs for the same interface. This division works when each hardware implementation can produce inputs that fit the interface, but a shared interface does not guarantee identical measurement results.

## Default matrix when metering modes are missing

rkisp1 continues initialization with a default matrix mode even if it reads no valid metering modes from the tuning file. Previously, if no metering mode was specified, AGC initialization failed and the camera also failed to initialize.

To address this, the error was downgraded to a warning and initialization was changed to continue with a default mode. The histogram weights in the current default matrix mode are all 1.

```mermaid
flowchart TB
  v1["Tuning file"]
  v2["Registered metering modes"]
  v3["Default matrix mode"]
  v1 -->|"Read and register valid <br/>modes"| v2
  v1 -->|"Create when no valid modes <br/>exist"| v3
```

Unknown modes and modes with a weight count that differs from hardware requirements are skipped. If at least one mode is read successfully, a default matrix mode is not created, so check the tuning file to ensure the required metering modes are registered.

## Per-frame metering modes and sensor values

When both statistics are present, weights are selected using the mode recorded for that frame, even if the currently active metering mode has changed.

```mermaid
flowchart TB
  v1["Session constraints"]
  v2["Current active state"]
  v3["Frame state"]
  v4["Frame metering weights"]
  v5["Common processing"]
  v6["Gain with compression"]
  v7["Gain without compression"]
  v1 -->|"Provide sensor and <br/>frame-duration constraints <br/>and whether automatic <br/>control is allowed"| v5
  v2 -->|"Record the active metering <br/>mode during request <br/>processing"| v3
  v3 -->|"Select using the recorded <br/>mode when both statistics <br/>are present"| v4
  v4 -->|"Include in measurement <br/>inputs when both statistics <br/>are present"| v5
  v3 -->|"Provide frame sensor <br/>exposure when both <br/>statistics are present"| v5
  v3 -->|"Multiply sensor gain by <br/>frame quantization gain <br/>when compression is enabled"| v6
  v3 -->|"Use sensor gain when <br/>compression is disabled"| v7
  v6 -->|"Pass the multiplied gain <br/>when both statistics are <br/>present"| v5
  v7 -->|"Pass sensor gain when both <br/>statistics are present"| v5
  v2 -->|"Provide additional <br/>constraints when both <br/>statistics are present and <br/>WDR is not off"| v5
```

Even if the active metering mode changes after a mode is recorded for a frame, that frame's statistics use the weights of the recorded mode. If the request has no mode, the existing active mode is recorded. The session holds sensor and frame-duration constraints and whether automatic control is allowed, the active state holds current settings, and the frame state holds per-frame values. This distinction supports interpretation of measurements when the supplied sensor values match the frame, but additional WDR constraints are selected from the active WDR state at processing time.

## Android lock and Raspberry Pi transition approaches

In the Android HAL approach compared by the design document, AE remains automatic while the lock is enabled. The app copies values from a result reflecting the lock, then releases the lock and switches to manual. This description treats exposure and sensitivity together as automatic or manual, so it does not support switching them individually, and the app must wait for the lock to take effect.

The same document explains that in the existing Raspberry Pi approach, when AeEnable was false and a manual value was 0, the AEGC-calculated value was used for that item. This special-value approach prevents 0 from being used as a normal value. The document also states that it stops updating the values to set during the transition and does not restore the previous manual exposure time and gain.

This comparison describes the approaches recorded in the design document. The supplied Raspberry Pi IPA code handles AeEnable as a wrapper already converted into individual modes, but the excerpt alone cannot establish all current transition behavior or special-value handling. After verifying the transition result, also examine the sensor gain conversion boundary in the next section.

## Converting sensor gain and control codes

Determining which value to retain during a transition is separate from determining how values used for sensor control are represented. It is unverified whether this is the same implementation as the earlier transition example, but when a sensor helper is available, it converts an input gain code to gain and output gain to a code for sensor control.

```mermaid
flowchart TB
  v1["Input sensor gain code"]
  v2["Frame sensor gain"]
  v3["Output frame gain"]
  v4["Output sensor gain code"]
  v1 -->|"Convert using gain if a <br/>helper is available"| v2
  v1 -->|"Use unchanged in the common <br/>function if no helper is <br/>available"| v2
  v3 -->|"Convert using gainCode if a <br/>helper is available"| v4
  v3 -->|"Convert to uint32#95;t in the <br/>common function if no <br/>helper is available"| v4
```

rkisp1 returns -ENODEV during initialization if sensor helper creation fails. Conversion without a helper is a fallback path in the common function. Exposure is passed as an integer, and the output control list also includes vertical blanking, but input extraction does not read it. Sensor-specific conversion formulas and round-trip accuracy have not been verified. Directly check sensor control delays and the application path to determine whether values passed to the frame match those actually applied, then see the next chapter for how buffers and requests are connected in different usage environments.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`8fd673deaf9b`](https://github.com/TTolsun/libcamera-sdd/commit/8fd673deaf9beb2e9be9c81342f728c2b7b0513a) · [`Documentation/design/ae.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/Documentation/design/ae.rst) · [`src/libcamera/control_ids_core.yaml`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/control_ids_core.yaml) · [`src/ipa/libipa/agc.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/libipa/agc.cpp) · [`src/libcamera/pipeline/rpi/common/pipeline_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/pipeline/rpi/common/pipeline_base.cpp) · [`src/ipa/rpi/common/ipa_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/rpi/common/ipa_base.cpp)

Automated checks only. Human review pending.
