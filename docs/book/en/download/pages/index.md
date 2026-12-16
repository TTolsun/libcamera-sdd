# How capture requests are processed across different cameras

### ForVendor

[Camera Discovery →](https://ttolsun.github.io/libcamera-sdd/en/chapter-02.html)

### ForDeveloper

[Device Buffer Preparation →](https://ttolsun.github.io/libcamera-sdd/en/chapter-05.html)

[Glossary](https://ttolsun.github.io/libcamera-sdd/en/glossary.html) · [Code index](https://ttolsun.github.io/libcamera-sdd/en/component-index.html)

Review copy

When the last buffer is filled in the session that started capture but request completion is not immediately reported, how is the camera selected, and how do frame settings and results flow through the system?

## Contents

1. [The Common Camera Interface and Explicit Request Completion](https://ttolsun.github.io/libcamera-sdd/en/chapter-01.html)
2. [Camera Discovery and Pipeline Handler Matching](https://ttolsun.github.io/libcamera-sdd/en/chapter-02.html)
3. [Capture session stream configuration and multi-camera routing](https://ttolsun.github.io/libcamera-sdd/en/chapter-03.html)
4. [Validating RAW formats and sizes for sensors and paths](https://ttolsun.github.io/libcamera-sdd/en/chapter-04.html)
5. [Frame Buffers and Capture Device Import Preparation](https://ttolsun.github.io/libcamera-sdd/en/chapter-05.html)
6. [Common request submission and ordered completion](https://ttolsun.github.io/libcamera-sdd/en/chapter-06.html)
7. [Capture session completion and request reuse](https://ttolsun.github.io/libcamera-sdd/en/chapter-07.html)
8. [IPA Frame Processing and Delayed Sensor Controls](https://ttolsun.github.io/libcamera-sdd/en/chapter-08.html)
9. [Frame alignment for auto exposure metering and manual transitions](https://ttolsun.github.io/libcamera-sdd/en/chapter-09.html)
10. [Request buffer attachment and fences in Android and GStreamer](https://ttolsun.github.io/libcamera-sdd/en/chapter-10.html)
11. [Request completion across environments and Android shutdown and JPEG error handling](https://ttolsun.github.io/libcamera-sdd/en/chapter-11.html)

## Architecture overview

Common camera and request interfaces support capture across different camera hardware and environments. Pipelines handle hardware-specific configuration and requests, while IPA algorithms process statistics to produce controls and metadata.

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
  v1 -->|"Relationship 1"| v2
  v3 -->|"Relationship 2"| v2
  v2 -->|"Relationship 3"| v4
  v3 -->|"Relationship 4"| v4
  v2 -->|"Relationship 5"| v5
  v2 -->|"Relationship 6"| v6
  v7 -->|"Relationship 7"| v4
```

| Number | Relationship | Conditions | Behavior |
| --- | --- | --- | --- |
| 1 | Camera management to pipeline | When a preferred pipeline list is specified, found names are tried in list order and names not found are skipped. | The manager creates handlers using registered factories and delegates matching against enumerated devices to them. |
| 2 | Capture session to pipeline | Buffers can be exported only for active streams, after configuration and before starting or after stopping. | The session generates and applies configurations from stream roles, while the pipeline implements camera-specific configuration and buffer provision for active streams. |
| 3 | Pipeline to common request | The handler must explicitly complete the request even after the last buffer completes, and the request must not be accessed after the completion function returns. | The handler reports buffer and request completion separately and delivers request completion notifications in submission order. |
| 4 | Capture session to common request | If a sink holds a request, the session requeues it after release. When the capture count limit is reached, normal completion handling does not requeue it. | The session reads buffer metadata from completed requests and retains buffers when reusing requests. |
| 5 | Pipeline to devices and paths | Applies when the enabled path is being started. | The rkisp1 pipeline passes the stream buffer count to the active path, which uses it to prepare V4L2 buffer import. |
| 6 | Pipeline to IPA and algorithms | Non-RAW requests trigger parameter calculation. When a non-cancelled RAW buffer is ready, delayed control values looked up by buffer sequence are passed for statistics processing. | The rkisp1 pipeline passes frame numbers and request controls to the IPA, puts sensor controls returned by the IPA into delayed controls, and merges metadata into the corresponding request. |
| 7 | Platform integration to common request | Applies when adding a buffer succeeds; invalid streams and streams that already have a buffer attached, among others, are rejected. | An Android Direct stream attaches the frame buffer managed by the request descriptor to the common request along with the stream, and passes a valid fence to the buffer. |

## Component responsibilities

| Component | Responsibility |
| --- | --- |
| Camera management | Enumerates devices, creates pipeline handlers using registered factories, and attempts matching. Retries matching when a device is added. |
| Pipeline | Implements hardware-specific stream configuration and request handling, and distinguishes buffer completion from request completion. rkisp1 passes per-frame controls and statistics to the IPA and receives sensor controls and metadata. |
| Capture session | Selects stream roles, applies configuration, and handles completed requests in the cam application. If a sink holds a request, it defers requeueing until the request is released. |
| Devices and paths | Represent media topology and sensor capabilities, and validate formats and sizes against rkisp1 sensor and path constraints. Try or set V4L2 formats and prepare buffer import. |
| IPA and algorithms | The IPA manager finds modules and creates execution proxies based on signature validity. The rkisp1 IPA processes per-frame statistics and state and passes measurements to common auto-exposure processing. |
| Platform integration | Connects Android and GStreamer requests and buffers to common requests and manages platform-specific completion handling. Android Direct streams pass fences to buffers and return remaining fences with results. |
| Common request | Groups capture controls and per-stream frame buffers and provides completion metadata. |

## Questions for further investigation

| Question | Why further investigation is needed |
| --- | --- |
| How are rkisp1 non-RAW statistics and delayed sensor controls linked per frame, and when are the controls applied to the physical sensor? | Calls passing a statistics buffer identifier and delayed controls looked up by buffer sequence to the IPA are visible, but the surrounding branches and the implementation that applies the controls to the sensor are not sufficiently clear. A TODO also remains to account for sensor delay in the frame number used to emit controls. |
| How do Android and GStreamer manage ownership of requests and buffers through completion, and how do they return them? | The association of Android Direct buffers and fences and the return of results are confirmed, but overall request ownership and internal buffer return remain unclear. For GStreamer, the path from acquiring the initial buffer reference to passing the completed buffer to a pad also needs verification. |
| How are sensor sizes and formats validated by rkisp1 applied to the final stream configuration and device? | Adding RAW size candidates and selecting a sensor format are confirmed, but calculation of the accumulated sensor size, storage of the validated path configuration, and its subsequent application are omitted. |

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

Automated checks only. Human review pending.
