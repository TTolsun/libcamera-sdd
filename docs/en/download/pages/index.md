# How capture requests are processed across cameras

### ForVendor

[Camera Discovery →](https://ttolsun.github.io/libcamera-sdd/en/chapter-02.html)

### ForDeveloper

[Buffer Management →](https://ttolsun.github.io/libcamera-sdd/en/chapter-05.html)

[Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html) · [Code index](https://ttolsun.github.io/libcamera-sdd/en/component-index.html)

Review copy

If a session has started capture and the last buffer is filled but request completion is not reported immediately, how was the camera selected, and how do frame settings lead to results?

## Contents

1. [Why is there no request completion notification after the last buffer is filled?](https://ttolsun.github.io/libcamera-sdd/en/chapter-01.html)
2. [Why can the preference list prevent a handler from being found when a camera is connected?](https://ttolsun.github.io/libcamera-sdd/en/chapter-02.html)
3. [Why try Raw when you expected a preview?](https://ttolsun.github.io/libcamera-sdd/en/chapter-03.html)
4. [Why is a RAW request validated at a different size?](https://ttolsun.github.io/libcamera-sdd/en/chapter-04.html)
5. [Why does the device still need preparation when capture buffers already exist?](https://ttolsun.github.io/libcamera-sdd/en/chapter-05.html)
6. [Why hasn’t the capture completion notification arrived after the last buffer finished?](https://ttolsun.github.io/libcamera-sdd/en/chapter-06.html)
7. [Why isn't a completed capture request immediately requeued?](https://ttolsun.github.io/libcamera-sdd/en/chapter-07.html)
8. [Why look up sensor control history after the image buffer is ready?](https://ttolsun.github.io/libcamera-sdd/en/chapter-08.html)
9. [Do frames without histograms still undergo auto exposure processing?](https://ttolsun.github.io/libcamera-sdd/en/chapter-09.html)
10. [Why a fence can return after a buffer is added to a request](https://ttolsun.github.io/libcamera-sdd/en/chapter-10.html)
11. [Why hasn't the completion notification arrived after the last buffer was filled?](https://ttolsun.github.io/libcamera-sdd/en/chapter-11.html)

## Architecture overview

Common camera and request interfaces support capture across different camera hardware and environments. Pipelines handle hardware-specific configuration and request processing, while IPA algorithms process statistics to produce controls and metadata.

The arrows show verified relationships. Use the numbers to find their conditions in the table. The diagram alone does not establish execution order.

```mermaid
flowchart TB
  v1["Camera management"]
  v2["Pipeline"]
  v3["Capture session"]
  v4["Common request"]
  v5["Devices and paths"]
  v6["IPA and algorithms"]
  v7["Platform integration"]
  v1 -->|"Creates handlers and <br/>delegates matching, <br/>relation 1"| v2
  v3 -->|"Applies camera <br/>configuration, relation 2"| v2
  v2 -->|"Completes requests, <br/>relation 3"| v4
  v3 -->|"Reuses requests, relation 4"| v4
  v2 -->|"Configures paths, relation 5"| v5
  v2 -->|"Exchanges controls and <br/>statistics, relation 6"| v6
  v7 -->|"Connects buffers to <br/>requests, relation 7"| v4
```

| Number | Relationship | Condition | Behavior |
| --- | --- | --- | --- |
| 1 | Camera management to pipeline | When a preferred pipeline list is specified, names that are found are tried in list order; names that are not found are skipped. | The manager creates handlers using registered factories and delegates matching of enumerated devices to the handlers. |
| 2 | Capture session to pipeline | Buffers can be exported only for active streams, after configuration and before starting or after stopping. | The session generates and applies a configuration from stream roles. The pipeline implements camera-specific configuration and provides buffers for active streams. |
| 3 | Pipeline to common request | The handler must explicitly complete the request even after the last buffer completes. The request must not be accessed after the completion function returns. | The handler reports buffer completion and request completion separately, and request completion notifications are delivered in submission order. |
| 4 | Capture session to common request | If a sink holds a request, it is requeued after release. Once the capture count limit is reached, normal completion handling does not requeue it. | The session reads buffer metadata from completed requests and retains buffers when reusing requests. |
| 5 | Pipeline to devices and paths | This applies when the path is enabled and started. | The rkisp1 pipeline passes the stream's buffer count to the active path, which uses it to prepare V4L2 buffer import. |
| 6 | Pipeline to IPA and algorithms | Non-RAW requests trigger parameter calculation. When a non-cancelled RAW buffer is ready, delayed controls looked up by buffer sequence are passed for statistics processing. | The rkisp1 pipeline passes the frame number and request controls to the IPA, puts the returned sensor controls into delayed controls, and merges metadata into the corresponding request. |
| 7 | Platform integration to common request | This applies when adding the buffer succeeds. Invalid streams and streams that already have a buffer attached, among others, are rejected. | An Android Direct stream attaches a frame buffer managed by the request descriptor to the common request along with the stream, and passes a valid fence to the buffer. |

## Component responsibilities

| Component | Responsibility |
| --- | --- |
| Camera management | Enumerates devices and creates pipeline handlers using registered factories to attempt matching. Retries matching when devices are added. |
| Pipeline | Implements hardware-specific stream configuration and request processing, distinguishing buffer completion from request completion. rkisp1 passes per-frame controls and statistics to the IPA and receives sensor controls and metadata. |
| Capture session | Selects stream roles, applies configuration, and handles completed requests in the cam application. If a sink holds a request, requeuing is deferred until it is released. |
| Devices and paths | Represent media topology and sensor capabilities, and validate formats and sizes against rkisp1 sensor and path constraints. Try or set V4L2 formats and prepare buffer import. |
| IPA and algorithms | The IPA manager locates modules and creates execution proxies based on signature validity. The rkisp1 IPA processes per-frame statistics and state and passes measurements to common automatic exposure processing. |
| Platform integration | Connects Android and GStreamer requests and buffers to common requests and manages platform-specific completion handling. An Android Direct stream passes fences to buffers and returns remaining fences with the result. |
| Common request | Groups capture controls and per-stream frame buffers and provides completion metadata. |

## Questions for further investigation

| Question | Why it needs investigation |
| --- | --- |
| How are rkisp1 non-RAW statistics and delayed sensor controls linked per frame, and when are they applied to the physical sensor? | Calls passing the statistics buffer identifier and delayed controls looked up by buffer sequence to the IPA are visible, but the surrounding branches and implementation that applies controls to the sensor are not sufficiently visible. A TODO also notes that sensor delay must be considered in the frame number used to emit controls. |
| How do Android and GStreamer manage ownership of requests and buffers through completion and return them? | Android Direct buffer and fence association and result return are confirmed, but overall request ownership and internal buffer return remain unclear. For GStreamer, the chain from acquiring the initial buffer reference to passing the completed buffer to the pad also needs verification. |
| How are sensor sizes and formats validated by rkisp1 applied to the final stream configuration and device? | Adding RAW size candidates and selecting the sensor format are confirmed, but calculation of the accumulated sensor size, storage of the validated path configuration, and its subsequent application are omitted. |

## Source revision

`cc00c9690257ca82f311a62af3a7c5d7056cfe3b`

Automated checks only. Human review pending.
