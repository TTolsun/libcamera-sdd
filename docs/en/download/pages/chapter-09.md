# Frame alignment for auto exposure metering and manual transitions

Review copy

## Copying a completed exposure value and manual transition delay

An app using auto exposure may copy the exposure value from a completed frame and request a switch to manual to maintain the current brightness. If the automatic value changes before the request takes effect, exposure may jump at the transition.

In the following design example, when N+2 completes with exposure value 2, the app requests Manual and value 2 at N+3. The automatic value changes during the two frames it takes to apply the request.

```mermaid
flowchart TB
  v1["N+2 completes: auto value 2"]
  v2["N+3 request: Manual and 2"]
  v3["N+3 to N+4: auto values 3 <br/>and 4"]
  v4["N+5: manual value 2"]
  v1 -->|"Copies the completed value"| v2
  v2 -->|"The auto value changes <br/>while waiting for the <br/>request to take effect"| v3
  v2 -->|"Applies after two frames"| v4
  v3 -->|"Uses manual value 2 after <br/>auto value 4"| v4
```

Auto values 3 and 4 are used for N+3 and N+4, and manual value 2 is applied at N+5. A completed result contains a past frame's value, so it may differ from the automatic value immediately before the transition.

These unitless example values assume the automatic value increases by 1 per frame. A two-frame delay is not guaranteed on every device.

## Android locking and Raspberry Pi transitions

In the Android HAL approach compared in the design document, the app enables the lock while leaving AE in auto, copies the values from a result reflecting the lock, then releases the lock while switching to manual. The app must wait for the lock to take effect. In this description, exposure and sensitivity are both handled together as auto or manual, so they cannot be switched independently.

According to the same document, the previous Raspberry Pi approach used the AEGC calculated value for an item when AeEnable was false and its manual value was 0. The document explains that this prevents 0 from being used as a normal value, stops updates to the value to set at the transition, and does not restore the previous manual exposure time and gain.

This comparison is limited to the approaches recorded in the design document. The provided Raspberry Pi IPA code handles AeEnable as a wrapper that has already been converted to individual modes, but this excerpt alone cannot establish all current transition behavior or special-value handling.

## Omitting manual values and using the last automatic calculation

To preserve brightness when switching an item to manual, omit its manual value from the Manual request. Confirm that the mode is Manual in a completed result and read the applied value. If direct control is needed, submit a value close to it and check subsequent results to confirm it was applied.

The design document notes that a policy that generally preserves submitted control values could reapply an old manual value submitted during Auto at the transition, even if the value is omitted. The public contract specifies that the corresponding manual value submitted during Auto is ignored and not preserved, and that a switch to Manual without a value uses the last automatically calculated value.

ExposureTimeMode and AnalogueGainMode can be switched independently. AeEnable changes both modes together, but an individual mode specified in the same request takes precedence. AeEnable is input-only, so check the individual modes in results.

A Manual transition request can include a value, but brightness may change if it differs from the automatic value at the transition. Starting in Manual without having used Auto uses a best-effort default.

```mermaid
flowchart TB
  v1["Auto result"]
  v2["Manual request: omit value"]
  v3["Check the Manual result and <br/>applied value"]
  v4["Submit manual value if <br/>needed"]
  v5["Check the application result"]
  v1 -->|"Switches the desired item"| v2
  v2 -->|"Waits for the mode to take <br/>effect"| v3
  v3 -->|"Specifies a value close to <br/>the confirmed value if <br/>needed"| v4
  v4 -->|"Confirms application and <br/>retention"| v5
```

In the design example, the N+3 request omits the value, and the N+5 result shows Manual and value 5. However, the table shows 4 for the last Auto frame, N+4, while the explanation says the Manual value came from N+4, so the source of 5 cannot be determined.

The value 10 requested at N+7 is applied at N+9 and remains in effect at N+10 even though the value is omitted at N+8. The example values have no units; actual ExposureTime values are in microseconds.

## Confirming transitions with individual modes and applied values

To confirm a transition, inspect the individual modes and applied ExposureTime and AnalogueGain in each completed frame. The transition for an item is confirmed when it reports Manual and its value remains as intended. If the value jumps or does not persist, compare the request and completed result sequences and observe the display continuously.

If one item remains in Auto, it may continue to adjust, so overall brightness is not fixed. AeState, the combined algorithm state, reports Idle when both are Manual. If either is Auto, it reports Searching or Converged depending on convergence. The design document proposes AeState in place of the existing AeLocked, but individual modes must still be checked separately.

In the common AGC code excerpt, a transition from Auto to Manual without the corresponding manual value records a transition flag on the frame. The explanation says the last calculated value is not known until prepare, but the excerpt alone does not show the entire subsequent application process.

The Raspberry Pi pipeline records in metadata the request sequence of the control list applied after the delay. In that implementation, this record can link requests to results.

## Auto exposure processing with and without statistics

rkisp1 passes frames without a histogram to common auto exposure processing as well.

```mermaid
flowchart TB
  v1["Frame statistics"]
  v2["Both statistics present"]
  v3["Missing statistics or <br/>pointer"]
  v4["Common processing with <br/>measurement arguments"]
  v5["Common processing without <br/>optional measurement <br/>arguments"]
  v1 -->|"Selects when both AEC and <br/>histogram are present"| v2
  v1 -->|"Selects when either is <br/>missing or the pointer is <br/>absent"| v3
  v2 -->|"Passes measurements and <br/>frame sensor values"| v4
  v3 -->|"Calls without optional <br/>measurement arguments"| v5
```

When both statistics are present, it constructs the input from measurements and frame sensor values. If either is missing or the pointer is absent, it calls common processing without the optional measurement arguments and records metering mode metadata.

If any RAW stream is present, no statistics buffer is provided and auto is passed as disallowed. What common processing updates in this case has not been verified.

## Common AGC and hardware-specific measurements

Even with common AGC, the statistics used to construct measurement inputs vary by hardware.

```mermaid
flowchart TB
  v1["Common AGC"]
  v2["rkisp1 measurements"]
  v3["IPU3 measurements"]
  v4["Common processing input"]
  v1 -->|"Provides the input interface"| v4
  v2 -->|"Constructs AEC averages, <br/>histogram and other inputs <br/>when both statistics are <br/>present"| v4
  v3 -->|"Constructs input from AWB <br/>grid statistics"| v4
```

Common AGC provides configuration, request, prepare and process interfaces and state types, while rkisp1 configures measurement windows and weights. When both statistics are present, rkisp1 constructs input from AEC averages, a histogram and other data; IPU3 uses AWB grid statistics. A common interface therefore does not guarantee identical measurement results.

## Default matrix when metering modes are missing

rkisp1 continues initialization with a default matrix mode even if it reads no valid metering modes from the tuning file. Previously, if no metering mode was specified, AGC initialization failed and the camera did not initialize.

After the change, it downgrades the error to a warning and creates a default mode to continue. The current default matrix mode uses histogram weights of 1 throughout.

```mermaid
flowchart TB
  v1["Tuning file"]
  v2["Registered metering modes"]
  v3["Default matrix mode"]
  v1 -->|"Reads and registers valid <br/>modes"| v2
  v1 -->|"Creates a default if no <br/>valid modes exist"| v3
```

It skips unknown modes and modes whose weight count does not meet hardware requirements. If it reads at least one valid mode, it does not create a new default matrix mode, so check the tuning file to ensure the required modes are registered.

## Per-frame metering modes and sensor values

For a frame with both statistics, weights are selected using the mode recorded for that frame, even if the active metering mode has changed by processing time.

```mermaid
flowchart TB
  v1["Session constraints"]
  v2["Current active state"]
  v3["Frame state"]
  v4["Frame metering weights"]
  v5["Common processing"]
  v6["Gain with compression"]
  v7["Gain without compression"]
  v1 -->|"Provides sensor and <br/>frame-duration constraints <br/>and whether auto is allowed"| v5
  v2 -->|"Records the active metering <br/>mode when processing the <br/>request"| v3
  v3 -->|"Selects weights using the <br/>recorded mode when both <br/>statistics are present"| v4
  v4 -->|"Includes weights in <br/>measurement input when both <br/>statistics are present"| v5
  v3 -->|"Provides frame sensor <br/>exposure when both <br/>statistics are present"| v5
  v3 -->|"Multiplies sensor gain by <br/>frame quantization gain <br/>when compression is enabled"| v6
  v3 -->|"Uses sensor gain when <br/>compression is disabled"| v7
  v6 -->|"Passes the multiplied gain <br/>when both statistics are <br/>present"| v5
  v7 -->|"Passes sensor gain when <br/>both statistics are present"| v5
  v2 -->|"Provides additional <br/>constraints when both <br/>statistics are present and <br/>WDR is not off"| v5
```

If the request has no metering mode, the existing active mode is recorded for the frame. The session provides sensor and frame-duration constraints and whether auto is allowed; the active state holds current settings, and the frame state holds values for each frame.

When both statistics are present, it also passes the frame's sensor exposure and gain. If compression is enabled, it multiplies sensor gain by frame quantization gain; otherwise, it uses sensor gain. This distinction supports measurement interpretation only if the passed sensor values match the frame. When both statistics are present and WDR is not off, additional constraints are selected from the active WDR state at processing time.

## Converting sensor gain and control codes

Distinguish the gain to preserve during a transition from the code used for sensor control. It has not been established whether this conversion is part of the same implementation as the Raspberry Pi transition example discussed earlier.

```mermaid
flowchart TB
  v1["Input sensor gain code"]
  v2["Frame sensor gain"]
  v3["Output frame gain"]
  v4["Output sensor gain code"]
  v1 -->|"Converts using gain if a <br/>helper exists"| v2
  v1 -->|"Uses the input unchanged in <br/>the common function if no <br/>helper exists"| v2
  v3 -->|"Converts using gainCode if <br/>a helper exists"| v4
  v3 -->|"Converts to uint32#95;t in the <br/>common function if no <br/>helper exists"| v4
```

If a helper exists, it converts the input gain code to gain using gain and converts the output gain to a sensor control code using gainCode. In the common function, if no helper exists, the input code is used unchanged and the output gain is converted to uint32_t. However, rkisp1 returns -ENODEV during initialization if helper creation fails.

Exposure is passed as an integer, and the output control list also includes vertical blanking, but input extraction does not read it. Sensor-specific conversion formulas and round-trip accuracy have not been verified. Check sensor control delays and the application path directly to determine whether values passed to a frame match the values actually applied. The next chapter examines how buffers and requests are linked in different environments.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`8fd673deaf9b`](https://github.com/TTolsun/libcamera-sdd/commit/8fd673deaf9beb2e9be9c81342f728c2b7b0513a) · [`Documentation/design/ae.rst`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/Documentation/design/ae.rst) · [`src/libcamera/control_ids_core.yaml`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/control_ids_core.yaml) · [`src/ipa/libipa/agc.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/libipa/agc.cpp) · [`src/libcamera/pipeline/rpi/common/pipeline_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/libcamera/pipeline/rpi/common/pipeline_base.cpp) · [`src/ipa/rpi/common/ipa_base.cpp`](https://github.com/TTolsun/libcamera-sdd/blob/8b48f906ecdd66c3e00b24394856163a17320510/src/ipa/rpi/common/ipa_base.cpp)

Automated checks only. Human review pending.
