# Why does brightness flicker when switching from auto exposure to manual?

Review copy

## Processing is called even without statistics

When switching from auto exposure to manual to preserve the current brightness, brightness can jump because the completed frame's value and the manual request apply to the sensor at different times. To understand this delay, examine which frames correspond to the requests and results. To understand the inputs to per-frame auto exposure processing, distinguish between frames with and without statistics. Frames without a histogram still undergo auto exposure processing.

```mermaid
flowchart TB
  v1["Frame statistics"]
  v2["Both statistics available"]
  v3["Missing statistics or <br/>pointer"]
  v4["Common processing with <br/>measurements"]
  v5["Common processing without <br/>optional measurements"]
  v1 -->|"Takes this path when both <br/>AEC and histogram are <br/>available"| v2
  v1 -->|"Takes this path when either <br/>statistic or a pointer is <br/>missing"| v3
  v2 -->|"Passes measurements and <br/>frame sensor values"| v4
  v3 -->|"Calls processing without <br/>optional measurements"| v5
```

Although missing statistics might suggest skipping processing, rkisp1 calls common processing without optional measurement arguments and records metering mode metadata. When both statistics are available, it builds the inputs from measurements and frame sensor values. If any RAW stream is present, no statistics buffer is provided and auto is passed as disallowed, but what common processing updates internally in that case has not been established.

## The roles of common processing and measurement

Common AGC provides the processing interface, and rkisp1 builds its inputs from hardware measurements.

```mermaid
flowchart TB
  v1["Common AGC"]
  v2["rkisp1 measurements"]
  v3["IPU3 measurements"]
  v4["Common processing input"]
  v1 -->|"Provides the input interface"| v4
  v2 -->|"Provides the AEC mean, <br/>histogram, and other inputs <br/>when both statistics are <br/>available"| v4
  v3 -->|"Builds inputs from AWB grid <br/>statistics"| v4
```

Common AGC provides configuration, request, prepare, and process interfaces and state types, while rkisp1 configures the measurement window and weights. Combining these responsibilities makes it difficult to explain why IPU3 uses different statistics to build inputs for the same interface. This division works when each hardware implementation can produce inputs that fit the interface, but a shared interface does not guarantee identical measurement results.

## Defaults for tuning files without metering modes

rkisp1 continues initialization with a default matrix mode even if it cannot read any valid metering modes from the tuning file. Previously, if no metering mode was specified, AGC initialization failed and the camera failed to initialize.

To address this, the error was downgraded to a warning and initialization was changed to continue with a default mode. The histogram weights in the current default matrix mode are all 1.

```mermaid
flowchart TB
  v1["Tuning file"]
  v2["Registered metering modes"]
  v3["Default matrix mode"]
  v1 -->|"Reads and registers valid <br/>modes"| v2
  v1 -->|"Creates a default if no <br/>valid modes exist"| v3
```

Unknown modes and modes with a weight count that does not meet hardware requirements are skipped. If at least one valid mode is read, a default matrix mode is not created, so check the tuning file to ensure the required metering modes are registered.

## Which frame's mode is used?

When both statistics are available, weights are selected using the mode recorded for that frame, even if the currently active metering mode has changed.

```mermaid
flowchart TB
  v1["Session constraints"]
  v2["Current active state"]
  v3["Frame state"]
  v4["Frame metering weights"]
  v5["Common processing"]
  v6["Gain with compression"]
  v7["Gain without compression"]
  v1 -->|"Provides sensor and frame <br/>time constraints and <br/>whether auto is allowed"| v5
  v2 -->|"Records the active metering <br/>mode during request <br/>processing"| v3
  v3 -->|"Selects weights using the <br/>recorded mode when both <br/>statistics are available"| v4
  v4 -->|"Includes weights in <br/>measurement input when both <br/>statistics are available"| v5
  v3 -->|"Provides frame sensor <br/>exposure when both <br/>statistics are available"| v5
  v3 -->|"Multiplies sensor gain by <br/>frame quantization gain <br/>when compression is enabled"| v6
  v3 -->|"Uses sensor gain when <br/>compression is disabled"| v7
  v6 -->|"Passes the multiplied gain <br/>when both statistics are <br/>available"| v5
  v7 -->|"Passes sensor gain when <br/>both statistics are <br/>available"| v5
  v2 -->|"Provides additional <br/>constraints when both <br/>statistics are available <br/>and WDR is not off"| v5
```

Even if the active metering mode changes after a mode is recorded for a frame, the frame's statistics use the weights of the recorded mode. If the request has no mode, the existing active mode is recorded. The session holds sensor and frame time constraints and whether auto is allowed, the active state holds current settings, and the frame state holds values for each frame. When the sensor values passed in match that frame, this separation supports measurement interpretation, but additional WDR constraints are selected from the active WDR state at processing time. If you copy a completed frame's exposure value into a manual request, will it still match the auto value immediately before the switch when the request takes effect?

## Why does copying a completed frame's value cause flicker?

An app developer wants to switch from auto exposure to manual while preserving the current brightness. But copying a completed frame's exposure value into the next request can cause an unexpected exposure jump when the manual value takes effect.

In the design example, when frame N+2 completes with exposure value 2, the app puts Manual and 2 in request N+3. In this example, application takes two frames from the request, so N+3 and N+4 use auto values 3 and 4, and manual value 2 is applied only at N+5.

```mermaid
flowchart TB
  v1["N+2 completed: auto value 2"]
  v2["N+3 request: Manual and 2"]
  v3["N+3 to N+4: auto values 3 <br/>and 4"]
  v4["N+5: manual value 2"]
  v1 -->|"Copies the completed value"| v2
  v2 -->|"The auto value changes <br/>while awaiting application"| v3
  v2 -->|"Applies the request two <br/>frames later"| v4
  v3 -->|"Uses manual value 2 after <br/>auto value 4"| v4
```

A completed result contains values used for a past frame. If the auto value changes during the delay, the copied value may no longer match the value immediately before the switch. The numbers are a unitless example that assumes the auto value increases by 1 per frame; a two-frame delay is not guaranteed on every device.

## What is preserved when switching modes without a value?

Request Manual mode for the control you want to switch, omit its manual value, and confirm in the completed results that its mode has changed to Manual. After reading the applied value, if direct control is needed, submit a value close to it and check subsequent results to confirm it was applied.

Omitting the value alone is not enough. The design document notes that under a policy of generally retaining submitted control values, an old manual value submitted during Auto could reappear on switching to Manual. To prevent this, the public contract ignores and does not retain the corresponding manual values submitted during Auto, and uses the last automatically calculated value when switching to Manual without a value.

ExposureTimeMode and AnalogueGainMode are independent. AeEnable changes both modes together, but individual mode settings in the same request take precedence. Check the individual modes in the result because AeEnable is input-only. You can also include a desired value in the request to switch to Manual, but brightness may change if it differs from the auto value at the time of the switch. A best-effort default is used when starting in Manual without having been in Auto.

```mermaid
flowchart TB
  v1["Auto result"]
  v2["Manual request: omit value"]
  v3["Check Manual result and <br/>applied value"]
  v4["Submit manual value if <br/>needed"]
  v5["Check applied result"]
  v1 -->|"Switches the desired control"| v2
  v2 -->|"Waits until the mode takes <br/>effect"| v3
  v3 -->|"Specifies a value close to <br/>the observed value if needed"| v4
  v4 -->|"Confirms application and <br/>retention"| v5
```

In the design example, the value is omitted from request N+3, and Manual with value 5 appears at N+5. However, the table gives 4 for N+4, the last Auto frame, while the explanation says the Manual value came from N+4, so the source of 5 cannot be determined. The value 10 in request N+7 is applied at N+9 and remains at N+10 even though the value is omitted at N+8. The example values are unitless; actual ExposureTime is measured in microseconds.

## Which results confirm that the switch is complete?

For each completed frame, check the individual modes alongside the applied ExposureTime and AnalogueGain. The switch for a control is confirmed when it is reported as Manual and its applied value remains as intended. If the value jumps or is not retained, compare the sequence of requests and completed results and continuously observe the display.

If one control remains in Auto, it may continue to adjust, so overall brightness is not fixed. AeState represents the combined algorithm state: it reports Idle if both are Manual, or Searching or Converged according to convergence if either is Auto. The design document proposes AeState in place of the existing AeLocked, so do not substitute a lock state check for checking the individual modes.

The common AGC code excerpt records a transition flag on the frame when switching from Auto to Manual without the corresponding manual value, and explains that the last calculated value is not known until prepare. The excerpt alone does not establish the full subsequent application path. The Raspberry Pi pipeline records in metadata the request sequence of the control list applied after a delay, which can be used to link requests and results in that implementation.

## How do Android locking and the Raspberry Pi approach differ?

In the Android HAL approach compared in the design document, the app enables lock while keeping AE in auto, copies the values from a result reflecting the lock, then unlocks and switches to manual. In this description, exposure and sensitivity are handled together as auto or manual, so independent switching is not supported and the app must wait for the lock to take effect.

The same document explains that the existing Raspberry Pi approach used the AEGC calculated value for a control when AeEnable was false and its manual value was 0. This special-value approach prevents 0 from being used as a normal value. The document also says that it stops updating the value to be set during the switch and does not restore previous manual exposure time and gain.

This comparison describes approaches recorded in the design document. The provided Raspberry Pi IPA code treats AeEnable as a wrapper already converted to individual modes, but the excerpt alone cannot establish all current transition behavior or special-value handling. After checking the transition result, also examine the sensor gain conversion boundary in the next section.

## Sensor gain conversion boundary

Determining which value is preserved during a switch is separate from determining the representation used for sensor control. It is not established whether this is the same implementation as in the preceding transition example, but when a sensor helper exists, it converts the input gain code to gain and the output gain to a code for sensor control.

```mermaid
flowchart TB
  v1["Input sensor gain code"]
  v2["Frame sensor gain"]
  v3["Output frame gain"]
  v4["Output sensor gain code"]
  v1 -->|"Converts with gain when a <br/>helper exists"| v2
  v1 -->|"Uses the value unchanged in <br/>the common function when no <br/>helper exists"| v2
  v3 -->|"Converts with gainCode when <br/>a helper exists"| v4
  v3 -->|"Converts to uint32#95;t in the <br/>common function when no <br/>helper exists"| v4
```

rkisp1 returns -ENODEV during initialization if it cannot create a sensor helper. Conversion without a helper is a fallback path in the common function. Exposure is passed as an integer, and the output control list also includes vertical blanking, but input extraction does not read it. The sensor-specific conversion formulas and round-trip accuracy have not been established. Check the sensor control delay and application path directly to determine whether values passed to the frame match those actually applied, then see the next chapter for how buffers and requests are linked in different environments.

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

**Design records** · [`8fd673deaf9b`](https://github.com/TTolsun/libcamera-sdd/commit/8fd673deaf9beb2e9be9c81342f728c2b7b0513a) · [`Documentation/design/ae.rst`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/Documentation/design/ae.rst) · [`src/libcamera/control_ids_core.yaml`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/libcamera/control_ids_core.yaml) · [`src/ipa/libipa/agc.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/ipa/libipa/agc.cpp) · [`src/libcamera/pipeline/rpi/common/pipeline_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/libcamera/pipeline/rpi/common/pipeline_base.cpp) · [`src/ipa/rpi/common/ipa_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/ipa/rpi/common/ipa_base.cpp)

Automated checks only. Human review pending.
