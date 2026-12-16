# Request buffer attachment and fences in Android and GStreamer

Review copy

## Direct buffer attachment and returning remaining fences

In Android Direct, a fence that remains during processing is returned with the completion result, even after its buffer is attached to a request.

```mermaid
flowchart TB
  v1["Android Direct buffer"]
  v2["Common request"]
  v3["Valid acquire fence"]
  v4["Frame buffer"]
  v5["Fence returned in result"]
  v1 -->|"Creates a frame buffer"| v4
  v2 -->|"References on successful add"| v4
  v3 -->|"Moves on successful add"| v4
  v4 -->|"Returns any remaining fence"| v5
```

The common request references the frame buffer without owning it, so the caller must keep the buffer valid until the completion callback. Even if a valid acquire fence is moved when the buffer is successfully added, it is returned in the result if it remains at completion.

## Direct buffer lifetime and fence attachment conditions

Android Direct creates a frame buffer from the buffer handle's dmabuf and adds it to the common request with the stream.

```mermaid
flowchart TB
  v1["Android buffer handle"]
  v2["Descriptor#39;s frame buffer"]
  v3["Common request"]
  v4["Valid acquire fence"]
  v5["Add rejected"]
  v1 -->|"Creates from dmabuf"| v2
  v3 -->|"References on successful add"| v2
  v4 -->|"Moves on successful add"| v2
  v3 -->|"Rejects cases such as <br/>invalid or duplicate streams"| v5
```

The request references one buffer per stream, and the descriptor manages buffer lifetimes. Even if the add succeeds, an invalid acquire fence is not set on the buffer.

The add is rejected for a null stream, a buffer with an existing fence, or a duplicate stream. This Android call site does not check the add return value.

## Remaining fence checks and request state preservation

Previously, when adding a buffer with a remaining fence failed, the buffer could still remain added to the request.

```mermaid
flowchart TB
  v1["Buffer with remaining fence"]
  v2["Previous check order"]
  v3["May be added despite error"]
  v4["Current check order"]
  v5["Error before map insertion"]
  v1 -->|"Previously used"| v2
  v2 -->|"Could return error after <br/>state change"| v3
  v1 -->|"Now uses"| v4
  v4 -->|"Checks first"| v5
```

The current code checks for a remaining fence before changing the stream-to-buffer map, so when it returns -EEXIST because a fence remains, the buffer is not added to the map.

The request only references the buffer, so the caller must keep it valid until the completion callback. If waiting for a fence to signal times out, the application must retrieve the remaining fence with FrameBuffer::releaseFence() before reusing the buffer.

## Returning fences in Direct completion results

A fence remaining on a frame buffer is passed as the release fence in the Direct request completion result.

```mermaid
flowchart TB
  v1["Frame buffer"]
  v2["Descriptor"]
  v3["Result buffer"]
  v4["No remaining fence"]
  v1 -->|"Retrieves and restores any <br/>remaining fence"| v2
  v2 -->|"Transfers ownership of the <br/>remaining fence"| v3
  v1 -->|"Does not restore a missing <br/>fence"| v4
```

If there are valid fences, the request is queued to the device after all buffer fences signal. If a fence does not signal and the wait times out, the request fails.

The completion path retrieves any remaining fence, restores it from the descriptor, and transfers ownership to the result buffer. It sets the result buffer's acquire fence to -1 and does not restore a fence if none remains. Fence handling for Internal and Mapped cannot be determined from this Direct example alone.

## Request descriptors and wrappers by environment

The objects that own the common request and manage its surrounding state differ between Android and GStreamer.

```mermaid
flowchart TB
  v1["Open Android device"]
  v2["Request descriptor"]
  v3["Common request"]
  v4["GStreamer pad"]
  v5["Request wrapper"]
  v1 -->|"Manages request state for <br/>the successfully opened <br/>device"| v2
  v2 -->|"Owns the request"| v3
  v4 -->|"Provides streams and buffers"| v5
  v5 -->|"Owns the request"| v3
```

The Android HAL initializes the manager during initialization but does not open a camera. A separate successful device open returns the camera3 device's common field, and the request descriptor stores the frame number, per-stream buffers, and result state.

GStreamer has an always-present src pad and requestable src\_%u pads, and returns an error if request creation fails. How Android request fields are populated and the full startup path of the GStreamer element are not established here.

## GStreamer buffer detachment and reference release

GStreamer uses the cookie of the frame buffer associated with a stream to find and detach the GstBuffer.

```mermaid
flowchart TB
  v1["GStreamer"]
  v2["Stream"]
  v3["Common request map"]
  v4["Frame buffer"]
  v5["cookie"]
  v6["GstBuffer"]
  v7["Detach"]
  v8["nullptr"]
  v9["Wrapper"]
  v10["Pad pool"]
  v11["Request"]
  v12["Add"]
  v1 -->|"Finds and detaches GstBuffer"| v7
  v7 -->|"Looks up buffer by stream"| v3
  v2 -->|"Provides the buffer lookup <br/>key"| v3
  v3 -->|"Finds the buffer associated <br/>with the stream"| v4
  v4 -->|"Holds cookie"| v5
  v5 -->|"Uses cookie to find <br/>GstBuffer"| v6
  v7 -->|"Detaches the GstBuffer found"| v6
  v7 -->|"Returns nullptr if the <br/>stream has no buffer"| v8
  v7 -->|"Clears the detached <br/>buffer#39;s cookie after a <br/>successful add"| v5
  v12 -->|"Stores the buffer on success"| v3
  v12 -->|"Sets cookie without <br/>checking the return value; <br/>cleanup after add failure <br/>is unconfirmed"| v5
  v9 -->|"Releases GstBuffer <br/>references linked to <br/>cookies of frame buffers <br/>remaining in the map on <br/>destruction"| v6
  v10 -->|"Returns an error without <br/>queuing the request if <br/>buffer acquisition fails"| v11
  v6 -->|"Requires verification of <br/>initial reference <br/>acquisition and <br/>post-detachment handoff and <br/>lifetime"| v7
```

Detachment returns nullptr if the request map has no buffer for the stream. If the buffer was successfully added, detachment clears the frame buffer's cookie and returns the GstBuffer. If an undetached frame buffer remains in the map, the wrapper releases the reference to the GstBuffer associated with its cookie when the wrapper is destroyed.

If a buffer cannot be obtained from the pad pool, an error is returned without queuing the request. The cookie is set without checking the add return value, so cleanup after an add failure has not been verified. The timing of the initial buffer reference acquisition, and the buffer's handoff and lifetime after detachment, also need verification.

## Request and buffer completion paths by environment

After checking the attached buffers' lifetimes and fences, examine the completed request and result handling paths in each environment.

The complete Android request and internal buffer return paths, and the handoff path for buffers detached in GStreamer, need further investigation.

## Source revision

`8b48f906ecdd66c3e00b24394856163a17320510`

**Design records** · [`32cc6717d268`](https://github.com/TTolsun/libcamera-sdd/commit/32cc6717d26820f55d2e8315ac2300d3a630417c)

Automated checks only. Human review pending.
