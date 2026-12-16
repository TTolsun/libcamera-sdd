# Request buffer attachment and fences in Android and GStreamer

Review copy

## Direct buffer attachment and return of remaining fences

In Android Direct, a fence may remain and be returned with the result after a buffer is attached to a request.

```mermaid
flowchart TB
  v1["Android Direct buffer"]
  v2["Common request"]
  v3["Valid acquire fence"]
  v4["Frame buffer"]
  v5["Returned fence in result"]
  v1 -->|"Creates a frame buffer"| v4
  v2 -->|"References it if addition <br/>succeeds"| v4
  v3 -->|"Is moved to the buffer if <br/>addition succeeds"| v4
  v4 -->|"Returns any remaining fence"| v5
```

It is easy to assume that adding a buffer makes the request own and handle all related resources. However, the common request references the buffer, so the caller must keep it valid until the completion callback. Even after a valid fence is successfully added, any remaining fence is returned in the result.

## Direct buffer lifetime and fence attachment conditions

Android Direct adds a frame buffer, whose lifetime is managed by the descriptor, to the request with its stream. If the addition succeeds, it moves any valid acquire fence to the buffer.

```mermaid
flowchart TB
  v1["Android buffer handle"]
  v2["Descriptor#39;s frame buffer"]
  v3["Common request"]
  v4["Valid acquire fence"]
  v5["Rejected addition"]
  v1 -->|"Creates a dmabuf-backed <br/>frame buffer from the handle"| v2
  v3 -->|"References it if addition <br/>succeeds"| v2
  v4 -->|"Is moved to the buffer if <br/>addition succeeds"| v2
  v3 -->|"Rejects invalid or <br/>duplicate streams and other <br/>invalid cases"| v5
```

The common request attaches one buffer per stream but does not own it. Treating request attachment and descriptor lifetime management as a single responsibility obscures who keeps the buffer alive until completion. If the fence is invalid, it is not set on the buffer even if the addition succeeds. A null stream, a buffer with an existing fence, or a duplicate stream is rejected, and this Android call site does not check the return value.

## Checking for remaining fences and preserving request state

Previously, adding a buffer with a remaining fence could return an error while leaving the buffer effectively added to the request. The checks were reordered to look for a fence before changing request state. The diagram below shows how the error and request state differ.

```mermaid
flowchart TB
  v1["Buffer with remaining fence"]
  v2["Previous check order"]
  v3["May be added despite error"]
  v4["Current check order"]
  v5["Error before map insertion"]
  v1 -->|"Previously uses"| v2
  v2 -->|"May return an error after <br/>changing state"| v3
  v1 -->|"Now uses"| v4
  v4 -->|"Checks first"| v5
```

Currently, if a buffer has a remaining fence, the request returns -EEXIST before adding it to the stream-to-buffer map. The request holds only a reference to the buffer, so the caller must keep it valid until the completion callback. If waiting for the fence signal times out, the application must retrieve the remaining fence with FrameBuffer::releaseFence() before reusing the buffer.

## Returning fences in Direct completion results

When a Direct request completes, any fence remaining on the frame buffer passes through the descriptor to the result as a release fence.

```mermaid
flowchart TB
  v1["Frame buffer"]
  v2["Descriptor"]
  v3["Result buffer"]
  v4["No remaining fence"]
  v1 -->|"Retrieves and restores any <br/>remaining fence"| v2
  v2 -->|"Transfers ownership of the <br/>remaining fence"| v3
  v1 -->|"Does not restore a fence if <br/>none remains"| v4
```

When valid fences are present, the request is queued to the device after the fences on all buffers have signaled. An unsignaled fence causes the request to fail on timeout. The completion path retrieves any remaining fence and sets the result buffer's acquire fence to -1. If no fence remains, there is nothing to restore. Fence handling for Internal and Mapped cannot be determined from this Direct case alone.

## Request descriptors and wrappers by environment

Android uses a request descriptor, while GStreamer uses pads and a request wrapper, to connect to the common request.

```mermaid
flowchart TB
  v1["Android device open"]
  v2["Request descriptor"]
  v3["Common request"]
  v4["GStreamer pad"]
  v5["Request wrapper"]
  v1 -->|"Manages request state for <br/>the opened device"| v2
  v2 -->|"Owns the request"| v3
  v4 -->|"Provides streams and buffers"| v5
  v5 -->|"Owns the request"| v3
```

Android HAL initialization initializes the manager without opening a camera. A separate successful device open returns the camera3 device's common member. The descriptor stores the frame number, per-stream buffers, and result state. GStreamer has an always-present src pad and a requestable src\_%u pad, and returns an error if request creation fails. How Android request fields are populated and the full startup path of the GStreamer element are not established here.

## GStreamer buffer detachment and reference release

GStreamer uses the frame buffer's cookie to find and detach the GstBuffer, and the wrapper cleans up references remaining in the request map.

```mermaid
flowchart TB
  v1["Pad#39;s GstBuffer"]
  v2["Frame buffer cookie"]
  v3["Common request map"]
  v4["Detached GstBuffer"]
  v5["Wrapper cleanup of <br/>remaining references"]
  v1 -->|"Links it by pointer"| v2
  v3 -->|"Stores the buffer if <br/>addition succeeds"| v2
  v2 -->|"Finds it by stream, clears <br/>the cookie, and returns it"| v4
  v3 -->|"Cleans up remaining cookies <br/>when the wrapper is <br/>destroyed"| v5
```

If a buffer cannot be obtained from the pad pool, the code returns an error without queuing the request. If the stream has no buffer, detachment returns nullptr. When addition succeeds, detachment clears the buffer's cookie, and remaining buffers are unreferenced when the wrapper is destroyed. However, the cookie is set without checking the addition return value, so cleanup after a failed addition is not established. The initial acquisition of the buffer reference, and its delivery and lifetime after detachment, also need verification.

## Request and buffer completion paths by environment

After examining the attached buffers' lifetimes and fences, see how each environment handles completed requests and results.

In particular, examining Android's full request and internal buffer return paths and GStreamer's buffer delivery path after detachment can show how the connections described in this chapter lead into completion handling.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`32cc6717d268`](https://github.com/TTolsun/libcamera-sdd/commit/32cc6717d26820f55d2e8315ac2300d3a630417c)

Automated checks only. Human review pending.
