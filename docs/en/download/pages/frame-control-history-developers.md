# Sensor Control Delays and Frame History

Review copy

English translation · human review pending. Review states below refer to the Korean source.

You change the exposure to brighten the picture, yet the video from around the time you sent the value may look the same. The number of frames before a new value takes effect can vary by control and sensor. RkISP1 queues controls sent by the Image Processing Algorithm module, or IPA, in `DelayedControls`. These include exposure and VBLANK, the number of vertical blanking lines. At each frame start, it selects the values due to be written according to each control's delay and writes them to the sensor.

On the RAW (original sensor image) path, RkISP1 uses the image buffer's device sequence to look up the frame's history if the buffer was not cancelled. On the non-RAW path, it uses the statistics buffer's device sequence if that buffer was not cancelled. It passes the retrieved values to the IPA's `processStats`; if the relevant buffer was cancelled, it skips the lookup and call. Here we follow a single exposure value of 2000.

[Configuration and Request Lifetimes](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-objects) · [Write and effect order of exposure 2000 and gain 200](#d1-fig-developers-frame-start-write)

## Pipeline control number, device sequence and history index

All three numbers start near 0 and look alike, but they count different things. The RkISP1 pipeline increments the control number frame_ when it accepts a request, and uses it to tie IPA calls to the frame processing information. It is a separate value from `Request::sequence`, which records the order in which requests are queued to the camera. The device sequence, sequence, arrives with frame-start events and buffers. The history index is the position of a value inside DelayedControls. For example, if an image for control number 5 has device sequence 8, look up the applied control history using 8. Do not form a history index by adding the delay to 5.

frame\_ is not a pure running count of requests. On the non-RAW path, if the sequence of the statistics is greater than or equal to frame\_, frame\_ jumps to one more than sequence. The RAW path has no such correction. The history index also covers the initial-value slot and empty entries, so do not read it as a control number or a device sequence.

The first code to open is `PipelineHandlerRkISP1::createCamera`. It registers gain, exposure and VBLANK with the delay values of the sensor model and connects frameStart of isp\_ to `DelayedControls::applyControls`. HBLANK is not registered, and a control that the device does not expose is left out after an Error log.

| Number | Question it answers |
| --- | --- |
| frame\_ | Which request is this processing for |
| sequence | Which frame of the device is this |
| History index | Which slot of the history holds the value |

## The order in which IPA values enter the history

The IPA emits the setSensorControls signal inside `IPARkISP1::processStats`, which processes the statistics. `RkISP1CameraData::setSensorControls` receives it, does not use the frame argument, and passes only the list to `DelayedControls::push`. The values therefore carry no mark of which request they belong to.

push copies the previous entry, marks each newly received value as updated, meaning it still has to be written, and then increments queueCount\_. If there is an unknown or unregistered control, it returns `false` and does not increment queueCount\_, but the caller does not check this result.

reset creates the starting state. It places the values read from the device at index 0 and sets queueCount\_ to 1 and writeCount\_ to 0. These initial values are not written to the sensor again.

## Frame-start events and sensor write timing

applyControls writes controls with longer delays first and those with shorter delays afterwards. For each control it picks the index obtained by subtracting from writeCount\_ the difference between maxDelay\_ and the delay of that control, and uses 0 if the result is negative. It writes the entry only if it is marked updated.

Take the imx219 exposure delay of 2 and gain delay of 1 as an example. The values are assumed V4L2 codes, and VBLANK is not changed. The initial exposure and gain are 1000 and 100. After the start of sequence 0, push A, which is 2000 and 200. After the start of sequence 1, push B, which is 3000 and 300.

Exposure 2000 is written at sequence 1 and gain 200 at sequence 2. Apply the assumed delays of two frames for exposure and one for gain. Exposure gives `1 + 2 = 3` and gain gives `2 + 1 = 3`. Both are expected to take effect at sequence 3 only if these delays match the sensor.

After writing, writeCount\_ is set to one more than sequence, and if queueCount\_ falls short it is filled with empty pushes. VBLANK can affect the exposure range, so it is written separately before the other values. Conversely, if pushes accumulate faster than frames arrive, values take effect even later.

A calculation from the code assuming imx219 delay values and consecutive sequences, not an observation on a device.

### <a id="d1-fig-developers-frame-start-write"></a>Write and effect order of exposure 2000 and gain 200

> Write and effect order of exposure 2000 and gain 200  
> A queued  
> After start processing, 2000 and 200 wait at index 1.  
> 1  
> Seq 0  
> Exposure write  
> 2000 is written while gain 200 still waits.  
> 2  
> Seq 1  
> Gain write  
> 200 is written, along with exposure 3000 of B.  
> 3  
> Seq 2  
> A due to apply  
> Exposure 2000 and gain 200 line up on the same frame.  
> 4  
> Seq 3  
> A calculation from the code assuming imx219 delay values and consecutive  
> sequences, not an observation on a device.  
> v1 · Seq 0 · A queued · After start processing, 2000 and 200 wait at index 1.  
> v2 v1 → v2 · Seq 1 · Exposure write · 2000 is written while gain 200 still waits. · v1\>v2  
> v3 v2 → v3 · Seq 2 · Gain write · 200 is written, along with exposure 3000 of B. · v2\>v3  
> v4 v3 → v4 · Seq 3 · A due to apply · Exposure 2000 and gain 200 line up on the same frame. · v3\>v4

## Reading past values by device sequence

`get()` looks up stored values without reading the sensor again. The index is the device `sequence` minus `maxDelay_`, with negative results clamped to zero. Here `get(2)` returns the initial 1000 and 100, `get(3)` returns A’s 2000 and 200, and `get(4)` returns B’s 3000 and 300.

On the non-RAW path, statBufferReady passes to processStats the values obtained by get with the sequence of the statistics buffer, together with the control number held in the frame member of info. On the RAW path, `imageBufferReady` uses the sequence of the image buffer and puts 0 in bufferId. If that buffer is cancelled, it skips get and processStats and only sets metadataProcessed.

The next place to check is processStats. The values returned by get are in V4L2 units, so exposure is a number of lines and gain is a sensor gain code. `agc::extractControls` of libipa keeps the exposure line count as it is, converts the gain code to a multiplier through `CameraSensorHelper`, and stores both in frameContext.sensor. These are inputs to the AGC calculation, and for a frameContext with compress enabled the gain is multiplied by quantizationGain before being passed in. The exposure and gain carried in the metadata of the Request, however, come from frameContext.agc, not from frameContext.sensor. `AgcAlgorithm::fillMetadata` records as ExposureTime the exposure line count of frameContext.agc multiplied by the line duration, in microseconds, and records as AnalogueGain the gain multiplier of frameContext.agc without applying quantizationGain. This metadata is merged into the Request through metadataReady. These are not measurements from that image. They may match the applied values when controls are stable, but RkISP1 exposure and gain metadata alone cannot establish which frame first reflected a change. The values of request N enter the history, and become due for a sensor write, only after processStats for N sends them through setSensorControls. A mismatch between image brightness and metadata while values are changing can therefore be normal behavior.

## Skipped sequences and the limits of what the history guarantees

The values returned by get are not the result of reading the sensor again. Suppose A and B are pushed back to back after sequence 0 and the next event is sequence 3. Then only exposure 2000 is written, and at the following sequence 4 there is no new value to write. Yet get(5) returns 3000 and 300 of B. The values last requested from the sensor are exposure 2000 and the initial gain 100, so they disagree with the history.

This is the result of tracing the code and was not reproduced on a device. A skip does not lose every value. The problem arises when it passes over a waiting entry marked updated. Pushing the same control again makes it due for writing again.

Restart also needs care. The current RkISP1 calls reset only when the object is created and does not call it again in start or configure. If the device sequence starts over, it may disagree with the remaining indices. This is a risk inferred from the source.

Traced through the code for the case where the event after sequence 0 is 3.

| Condition | What is not guaranteed |
| --- | --- |
| A sequence that is too old or not yet filled | A valid value from the 16-entry circular history |
| setControls failure | Agreement between the history and the sensor values |
| Skipped sequence | The sensor write of waiting values |
| Restart after stop | Correspondence between new sequences and history indices |

### History and sensor requests diverging after skipped sequences

> History and sensor requests diverging after skipped  
> sequences  
> A and B queued  
> After start processing, the two values wait back to  
> back.  
> 1  
> Seq 0  
> A exposure write  
> Only exposure 2000 is written, and B is copied into an  
> empty entry.  
> 2  
> Seq 3  
> Nothing to write  
> The values of B and the gain of A are not requested  
> from the sensor.  
> 3  
> Seq 4  
> History read  
> get returns 3000 and 300 of B.  
> 4  
> Seq 5  
> Traced through the code for the case where the event after sequence 0 is  
> 3.  
> v1 · Seq 0 · A and B queued · After start processing, the two values wait back to back.  
> v2 v1 → v2 · Seq 3 · A exposure write · Only exposure 2000 is written, and B is copied into an empty entry. · v1\>v2  
> v3 v2 → v3 · Seq 4 · Nothing to write · The values of B and the gain of A are not requested from the sensor. · v2\>v3  
> v4 v3 → v4 · Seq 5 · History read · get returns 3000 and 300 of B. · v3\>v4

## Differences from the RPi pipeline

RPi puts ExposureTime, AnalogueGain, FrameDurationLimits, AeEnable, ExposureTimeMode and AnalogueGainMode into the IPA arguments right away, and holds the rest together with the request sequence. Putting them in right away does not mean they take effect on the sensor immediately. Held entries are merged in order once their number is at or below delayContext, and for the same control the later value overwrites the earlier one.

DelayedControls of RPi is a separate implementation from the one RkISP1 uses. push updates the current entry and start calls reset, so the accumulation and restart behavior described above must not be applied to RPi as is. On RPi only, `rpi::ControlListSequence` in the Request metadata gives the request number of the control list that the pipeline treats as just applied. The number follows `Request::sequence`. It is a value the pipeline records from its delay history, not the result of reading the sensor again.

[Verifying sensor control delays in product tests](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-vendors.html#vendor-control-delay) · [Sensor modes](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-developers.html) · [Request submission and completion](https://ttolsun.github.io/libcamera-sdd/en/request-queue-completion-developers.html) · [IPA module selection and isolation](https://ttolsun.github.io/libcamera-sdd/en/ipa-loading-isolation-developers.html)

[ISP completion conditions](https://ttolsun.github.io/libcamera-sdd/en/isp-completion-conditions-developers.html)

[Auto Exposure Value Decisions](https://ttolsun.github.io/libcamera-sdd/en/auto-exposure-isp-features-developers.html)
