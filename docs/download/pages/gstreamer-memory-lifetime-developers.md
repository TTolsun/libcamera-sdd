# GStreamer 샘플이 유지하는 메모리의 수명

검토용 문서

앱이 샘플 하나를 보관한 채 libcamerasrc를 NULL 상태로 내렸는데 프레임 메모리가 남아 있을 수 있습니다. 샘플에 연결된 GstMemory가 할당자를 참조하는 동안에는 그 아래의 버퍼 할당 객체도 유지되기 때문입니다. 따라서 NULL 전환을 메모리 회수 시점으로 볼 수 없으며, 전환 뒤에도 픽셀을 계속 읽을 수 있는지는 따로 확인해야 합니다.

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [Request 사이의 GstBuffer 포인터 인계](#d1-fig-developers-cookie-buffer-handoff)

## 샘플 보유와 복사에 따른 원본 메모리 수명

먼저 보관한 샘플이 어느 메모리를 가리키는지 구분해야 합니다. 샘플은 영상 데이터를 담은 GstBuffer를 가리키고, 버퍼는 하나 이상의 GstMemory를 연결합니다. 원본 경로에서는 이 메모리가 libcamerasrc가 할당한 카메라 프레임의 플레인입니다.

별도 복사 경로에서는 `processRequest()`가 video pool의 버퍼에 프레임을 복사합니다. 그다음 원본 GstBuffer의 참조를 바로 해제하고 복사본을 downstream으로 보냅니다. 이때 앱이 복사본을 보관해도 그 복사본이 원본 프레임을 붙잡지는 않습니다.

video pool은 카메라와 GstVideoInfo의 Stride가 다르고, 포맷이 ENCODED가 아니며, downstream의 video meta 지원이 확인되지 않을 때 만듭니다. 앱이 복사 여부를 직접 고르는 속성은 확인되지 않습니다. 샘플이 버퍼를 참조하는 규칙은 GStreamer의 동작이므로 사용하는 버전에서 확인해야 합니다.

| 전달 경로 | downstream이 받는 메모리 | 원본 프레임의 참조 |
| --- | --- | --- |
| 원본 | 카메라 플레인을 감싼 GstMemory | 받은 쪽이 보유하는 동안 남습니다. |
| 별도 복사 | video pool 버퍼의 메모리 | 복사 뒤 소스가 원본 버퍼를 해제합니다. |

## cookie를 통한 GstBuffer 인계

Request가 완료되었을 때 어느 GstBuffer를 내보낼지는 cookie로 찾습니다. `queueRequest()`에서 호출한 RequestWrap의 `attachBuffer()`는 `FrameBuffer`를 Request에 추가하고, cookie에 GstBuffer 포인터를 저장합니다. 완료 뒤에는 `processRequest()`가 `detachBuffer()`로 포인터를 꺼내고 cookie를 0으로 바꿉니다.

qdata는 방향과 역할이 다릅니다. cookie는 `FrameBuffer`에서 GstBuffer를 찾고, qdata는 GstMemory에서 그 플레인을 관리하는 FrameWrap을 찾습니다. `attachBuffer()`는 첫 GstMemory의 qdata를 거쳐 `FrameBuffer`를 얻습니다.

취소된 Request나 버퍼 부족으로 제출하지 못한 요청은 `detachBuffer()`까지 가지 않습니다. 이때는 RequestWrap 소멸자가 cookie에 남은 GstBuffer의 참조를 해제합니다.

요청이 제출되고 정상 완료되는 경우입니다.

### <a id="d1-fig-developers-cookie-buffer-handoff"></a>Request 사이의 GstBuffer 포인터 인계

```mermaid
flowchart TB
  v1["획득 · 풀에서 버퍼 확보 · GstBuffer에 프레임의 모든 플레인 메모리가 붙습니다."]
  v2["제출 전 · attachBuffer 호출 · cookie가 GstBuffer 포인터를 보관합니다."]
  v1 --> v2
  v3["완료 · requestCompleted 처리 · RequestWrap이 완료 큐로 이동합니다."]
  v2 --> v3
  v4["처리 · detachBuffer 호출 · 포인터를 넘겨받고 cookie를 0으로 바꿉니다."]
  v3 --> v4
```

## 풀·할당자의 참조와 플레인 회수

`gst_libcamera_allocator_new()`는 스트림의 `FrameBuffer`마다 FrameWrap을 만듭니다. FrameWrap은 플레인별 GstMemory를 만들며, DONT_CLOSE 지정 때문에 이 메모리 객체는 fd를 닫지 않습니다. `gst_libcamera_allocator_prepare_buffer()`는 메모리를 GstBuffer에 붙일 때마다 미반환 수와 할당자 참조를 하나씩 늘립니다.

GstMemory의 마지막 참조가 해제되면 `gst_libcamera_allocator_release()`가 객체를 다시 살리고 할당자 참조를 내립니다. 두 플레인 프레임에서 하나만 반환되면 FrameWrap은 아직 사용 중입니다. 둘 다 반환되어야 할당자의 FrameWrap 큐로 돌아갑니다.

GstLibcameraPool의 큐에는 GstBuffer라는 껍데기 객체가 따로 있습니다. 버퍼가 풀에 반환될 때 reset_buffer는 메모리를 모두 떼어 냅니다. 껍데기가 돌아와도 다른 참조가 GstMemory를 붙잡고 있으면 프레임은 다시 쓸 수 없습니다. FrameWrap의 큐 복귀도 재사용 준비일 뿐 실제 메모리 해제는 아닙니다.

원본 프레임의 플레인이 두 개이고 마지막 참조가 차례로 해제되는 경우입니다.

### 두 플레인 프레임의 반환

```mermaid
flowchart TB
  v1["부착 · 두 메모리 연결 · 미반환 플레인은 두 개입니다."]
  v2["첫 반환 · 한 메모리의 참조 종료 · 하나가 남아 FrameWrap은 큐로 가지 않습니다."]
  v1 --> v2
  v3["끝 반환 · 나머지 참조 종료 · FrameWrap이 큐로 돌아가 다시 사용할 수 있습니다."]
  v2 --> v3
```

## NULL 전환 뒤의 메모리 유지와 시험 한계

스트리밍 task를 떠나는 `gst_libcamera_src_task_leave()`는 카메라를 중지하고 완료 큐를 비운 뒤, 패드의 풀과 소스 요소의 할당자 참조를 해제합니다. 샘플의 메모리가 남긴 할당자 참조는 이 정리와 별개입니다. 할당자는 `FrameBufferAllocator`와 `CameraManager` 참조를 유지하고, `FrameBufferAllocator`는 Camera 참조를 유지합니다.

할당자의 마지막 참조가 끝나면 dispose에서 큐의 FrameWrap을 삭제합니다. 이어지는 finalize에서 `FrameBufferAllocator`를 삭제하고 마지막으로 `CameraManager` 참조를 삭제합니다.

gstreamer_memory_lifetime_test는 샘플을 보유한 채 NULL로 전환한 뒤 `cleanup()`에서 해제할 때 충돌이 없는지 봅니다. 전환 뒤 map이나 픽셀 읽기를 하지 않고 회수량도 재지 않습니다. 시험 도우미의 ASan 기본 옵션은 누수 검출도 끕니다. 읽기 안전성, 픽셀 보존, 메모리 회수는 이 시험만으로 확인되지 않습니다.

원본 메모리를 가진 샘플이 마지막 할당자 사용자가 되는 경우입니다.

### 보관 샘플이 남은 종료 순서

```mermaid
flowchart TB
  v1["NULL · 소스 요소 정리 · 샘플의 메모리가 할당자를 계속 참조합니다."]
  v2["해제 · 마지막 샘플 참조 종료 · 다른 보유자가 없으면 메모리가 반환됩니다."]
  v1 --> v2
  v3["정리 · 할당자 dispose · 큐의 FrameWrap을 삭제합니다."]
  v2 --> v3
  v4["최종 · 할당자 finalize · 버퍼 할당자 다음에 관리자 참조를 삭제합니다."]
  v3 --> v4
```

[GStreamer 샘플의 보관·복사 선택과 메모리 회수 시험](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-vendors.html#vendor-sample-retention) · [버퍼 할당과 등록](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) · [Request 취소와 재사용](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html) · [GStreamer 재협상](https://ttolsun.github.io/libcamera-sdd/gstreamer-negotiation-developers.html)
