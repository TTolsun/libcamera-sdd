# Media links and format propagation

Review copy

English translation · human review pending. Review states below refer to the Korean source.

When preview configuration fails, it is easy to expect that nothing has changed. In practice, some connections or image formats may already have been applied, so their state needs checking before another attempt.

[Public API and Device Responsibilities](https://ttolsun.github.io/libcamera-sdd/en/index.html#fig-architecture) · [Image Data Path](#d1-map-parts-and-connections)

## Image connections in imx8-isi

A preview frame starts at the sensor, which turns light into image data. In this example it passes through a formatter, which adjusts the pixel format, and reaches the crossbar, which connects sensor inputs to processing paths. Some configurations have no formatter.

Behind the crossbar, the ISI processes the size and format of the incoming image. A pad is a point where data enters or leaves a device, and a media link connects one device's output pad to the next device's input pad.

The ISI cannot convert raw Bayer data, which represents the sensor's arrangement of red, green, and blue pixels, into a processed image. When a processed image is requested, configuration therefore fails if the sensor cannot output a compatible YUV or RGB format. YUV and RGB are ways of representing color. Check this condition in `ISICameraData::getYuvMediaBusFormat` and `ISICameraConfiguration::validateYuv`.

### <a id="d1-map-parts-and-connections"></a>Image Data Path

> Image Data Path  
> Output image data  
> The sensor receives light and outputs image data.  
> 1  
> Sensor  
> Adjust format in the formatter  
> When present the formatter adjusts the pixel data  
> format along the path.  
> 2  
> Middle  
> Connect paths in the crossbar  
> The crossbar connects the sensor input to an ISI  
> processing path.  
> 3  
> Switch  
> Process size and format in ISI  
> ISI receives the image input and processes its size  
> and format.  
> 4  
> Process  
> The formatter may be absent depending on the product configuration. The  
> rows show the order of connected devices.  
> v1 · Sensor · Output image data · The sensor receives light and outputs image data.  
> v2 v1 → v2 · Middle · Adjust format in the formatter · When present the formatter adjusts the pixel data format along the path. · v1\>v2  
> v3 v2 → v3 · Switch · Connect paths in the crossbar · The crossbar connects the sensor input to an ISI processing path. · v2\>v3  
> v4 v3 → v4 · Process · Process size and format in ISI · ISI receives the image input and processes its size and format. · v3\>v4

[Selecting and applying sensor configuration](https://ttolsun.github.io/libcamera-sdd/en/sensor-configuration-validation-developers.html#developer-sensor-mode-model)

## Discovery candidates and route application

Start with PipelineHandlerISI and its match function. `MediaPipeline::init()` searches outward from each sensor and records a path as far as the crossbar. The search neither enables media links nor checks whether they are enabled, so disabled links remain candidates.

A route connects input and output pads inside a device. Beyond the sensor, routedSourcePads narrows the candidates using active routes, but retains all output pads when none are active or routing cannot be queried. If a wrong active route leads away from the target, discarded candidates are not reconsidered.

If no path is found, `MediaPipeline::init()` returns `-ENOLINK` and match skips that sensor. Otherwise, the handler collects crossbar routes and acquireDevice applies them when `useCount()` is 0. If application fails, acquisition fails and configuration does not proceed.

### imx8-isi discovery, acquisition, and configuration order

> imx8-isi discovery, acquisition, and configuration order  
> UML / Activity  
> PipelineHandlerISI · Discover and record  
> path in match  
> Sensor processed  
> \[Camera acquisition request\]  
> PipelineHandlerISI · Apply crossbar route  
> in acquireDevice  
> No acquired cameras  
> \[Acquisition succeeds\]  
> MediaPipeline · Enable links with initLinks  
> configure called after successful acquisition  
> \[Success\]  
> `CameraSensor` · Set sensor format  
> Link enabling succeeds  
> \[Success\]  
> MediaPipeline · Propagate format from first  
> link  
> Sensor setup succeeds  
> v1 · PipelineHandlerISI · Discover and record path in match  
> v1 → v2 · Camera acquisition request  
> v2 · PipelineHandlerISI · Apply crossbar route in acquireDevice  
> v2 → v3 · Acquisition succeeds  
> v3 · MediaPipeline · Enable links with initLinks  
> v3 → v4 · Success  
> v4 · `CameraSensor` · Set sensor format  
> v4 → v5 · Success  
> v5 · MediaPipeline · Propagate format from first link

## State after the second link fails

After acquisition succeeds, `PipelineHandlerISI::configure` calls `initLinks()`. Starting at the sensor, it skips links recorded as enabled and calls setEnabled on disabled ones. The stored state changes only after the kernel request succeeds.

If the second link fails, the first can remain enabled and sensor format setup does not begin. Before retrying, use media-ctl -p to read the kernel's current connections and check both the selected and competing paths. If stored and actual states differ, safely re-enumerate the devices and do not resume capture while the discrepancy remains.

### First link left enabled after second-link failure

> First link left enabled after second-link failure  
> UML / Activity  
> MediaPipeline · First link enabled  
> successfully  
> First link was disabled  
> \[Next link\]  
> MediaPipeline · Second link enabling fails  
> Kernel request returns error  
> \[Stop immediately\]  
> PipelineHandlerISI · Return error, first  
> link left enabled  
> initLinks fails  
> v1 · MediaPipeline · First link enabled successfully  
> v1 → v2 · Next link  
> v2 · MediaPipeline · Second link enabling fails  
> v2 → v3 · Stop immediately  
> v3 · PipelineHandlerISI · Return error, first link left enabled

[Streams retained after reconfiguration failure](https://ttolsun.github.io/libcamera-sdd/en/request-cancel-reuse-developers.html#configure-failures)

## Format propagation and color space checks

Once the links are ready, sensor-\>`setFormat` sets the sensor's image size and data representation, and `MediaPipeline::configure()` propagates the result. After applying the actual format to each input pad, it compares the size and the media bus code, which describes the data representation between devices. If either differs, it returns `-EINVAL` and leaves the adjusted format in place.

The comparison does not reject a difference in color space, the information that describes how colors and their value ranges are interpreted. The color space returned by the last link remains in the format used to request the first ISI input pad's format. Subsequent ISI input pads use the same format variable in turn without comparing their adjusted results.

After a failure, read the enabled links and the sensor and earlier pad formats from the devices, keeping them distinct from values held by callers. When considering a color space check, also examine the shared `MediaPipeline::configure()` path used by rkisp1 and the separate comparison in simple's setupFormats.

### Continuation or -EINVAL return after format comparison

> Continuation or `-EINVAL` return after format  
> comparison  
> MediaPipeline · Set format on sink pad  
> `setFormat` call succeeds  
> Match  
> Mismatch  
> MediaPipeline · Allow color  
> space difference and continue  
> Code and size both match  
> MediaPipeline · Leave  
> adjusted format, return  
> `-EINVAL`  
> Code or size differs  
> v1 · MediaPipeline · Set format on sink pad  
> v1 → v2 · Match  
> v1 → v3 · Mismatch  
> v2 · MediaPipeline · Allow color space difference and continue  
> v3 · MediaPipeline · Leave adjusted format, return `-EINVAL`
