# 버퍼 할당과 장치 등록

웹캠의 미리보기에서 한 장면이 곧바로 화면에 나타날 것 같지만, 장치가 만든 메모리를 받았다고 해서 곧 촬영할 준비가 끝난 것은 아닙니다. 같은 메모리를 장치에 다시 맡기고 결과를 돌려받는 과정에서 각 담당자가 다른 일을 합니다.

[UVC의 한 프레임 Request와 완료](index.md#fig-frame) · [버퍼 내보내기 후 장치 버퍼 관리 해제](#fig-dev-allocation)
{: .chapter-route}

## UVC 프레임의 메모리와 슬롯 {#dev-allocation}

웹캠에서 쓰는 USB 영상 장치 표준인 UVC에서는 `FrameBuffer`가 영상 한 장의 메모리 배치와 결과를 담습니다. 스트림은 영상 출력 하나이고 Request는 그 출력에 쓸 버퍼와 제어 값을 담는 작업 단위입니다. `FrameBufferAllocator::allocate()`는 선택적으로 버퍼를 준비하며, 설정을 마친 카메라가 정지한 상태에서 호출해야 하지만 이 상태를 직접 검사하지는 않습니다.

영상 장치는 자신이 할당한 메모리를 다른 장치와 공유할 수 있는 Linux 버퍼인 DMA-BUF로 내보냅니다. `exportBuffers()`는 장치 버퍼 슬롯을 비운 뒤에도 내보낸 `FrameBuffer`를 남기므로, 촬영에 쓸 슬롯은 다시 준비해야 합니다.

같은 스트림에 할당기 목록이 이미 있으면 `allocate()`는 `-EBUSY`를 반환하고 목록을 유지합니다. 설정을 바꾸고 같은 할당기를 다시 쓰려면 이전 목록을 `free()`로 지워야 하며, `free()`는 버퍼가 사용 중인지 검사하지 않습니다.

### 버퍼 내보내기 후 장치 버퍼 관리 해제 {#fig-dev-allocation}

~~~mermaid
flowchart TB
  v1["영상 장치 · MMAP 버퍼 요청"]
  v2["영상 장치 · FrameBuffer 생성"]
  v3["영상 장치 · 장치 버퍼 관리 비우기"]
  v1 -->|"확보 성공"| v2
  v2 -->|"생성 성공"| v3
~~~

## 플레인 위치와 메모리 연속성 {#dev-offset-contiguity}

영상 데이터를 나누어 담는 각 영역을 플레인이라고 합니다. 각 플레인의 fd는 DMA-BUF를 가리키는 번호이고 오프셋과 length는 그 메모리 안에서 시작 위치와 길이를 바이트로 나타냅니다.

`FrameBuffer` 생성자는 첫 플레인의 오프셋이 0이고 이후 위치가 앞선 길이의 합과 같은지 살핍니다. 모든 fd가 같거나 같은 파일 객체를 식별하는 inode를 가리켜야 연속으로 판정하므로, 플레인이 하나여도 첫 오프셋이 0이 아니면 비연속입니다.

생성자는 확인하는 오프셋이 초기화되지 않은 값인지 단언하지만 첫 불일치에서 순회를 멈추며, 겹침이나 범위 초과는 검사하지 않습니다. 연속이라는 판정만으로 장치 큐 등록의 성공을 보장하지도 않습니다.

### 오프셋과 메모리 동일성에 따른 연속성 판정 {#fig-dev-offset-contiguity}

~~~mermaid
flowchart TB
  v1["FrameBuffer · 무효 오프셋 여부 단언"]
  v2["FrameBuffer · 오프셋과 누적 위치 비교 #40;시작값 0#41;"]
  v3["FrameBuffer · 첫 플레인의 fd와 비교"]
  v4["FrameBuffer · 첫 fd와 inode 대조"]
  v5["FrameBuffer · 비연속 판정과 순회 중단"]
  v6["FrameBuffer · 길이 누적 후 다음 플레인"]
  v1 -->|"유효한 오프셋"| v2
  v2 -->|"누적 위치와 일치"| v3
  v2 -->|"누적 위치와 불일치"| v5
  v3 -->|"fd가 다름"| v4
  v3 -->|"fd가 같음"| v6
  v4 -->|"inode가 다름"| v5
  v4 -->|"inode가 같음"| v6
~~~

[외부 버퍼의 플레인 배치](stream-candidates-pipeline-limits-vendors.md#vendor-plane-layout)

## 가져오기와 큐 등록 {#dev-queue-index}

촬영을 시작할 때 `PipelineHandlerUVC::start`는 `importBuffers()`로 기존 DMA-BUF를 받을 장치 슬롯을 준비합니다. 이 함수는 메모리를 새로 할당하지 않으며, 성공하면 메모리 방식이 DMABUF가 되고 슬롯별 연결을 기록할 빈 캐시가 생깁니다. 이어 시작 제어 값이 있으면 적용하고 `streamOn()`으로 스트리밍을 켭니다. 가져오기 성공 뒤 제어 값 적용이나 스트리밍 시작이 실패하면 버퍼 관리를 해제합니다.

기존 캐시가 있으면 `-EINVAL`을 반환하고, 확보한 슬롯이 부족하면 0개를 다시 요청한 뒤 `-ENOMEM`을 반환합니다. 개수 요청이 실패하거나 부족한 경우에는 캐시가 없어도 `memoryType_`은 DMABUF로 남으며, UVC의 start는 가져오기 실패 뒤 바로 반환합니다.

이어 `queueRequestDevice()`가 Request의 버퍼를 찾아 `queueBuffer()`로 장치에 등록합니다. 가져오기와 등록이 나뉘어 있어 실패한 단계에 따라 점검할 캐시와 큐 기록을 좁힐 수 있습니다. 인덱스를 얻은 뒤 플레인 검사나 `QBUF`가 실패하면 사용 표시를 돌려주지만 연결과 사용 순서는 복구하지 않으며, DMABUF 등록은 오프셋을 전달하지 않습니다.

`Camera::queueRequest()`가 0을 반환해도 이후 장치 등록은 실패할 수 있습니다. 이때 끝나지 않은 버퍼와 Request가 취소되므로 `RequestCancelled`와 `requestCompleted`를 확인해야 하며, 앞선 Request가 대기 중이면 완료 알림은 늦어질 수 있습니다.

### 캐시 인덱스의 반환과 장치 큐 등록 {#fig-dev-queue-index}

~~~mermaid
flowchart TB
  v1["캐시 인덱스 · 점유"]
  v2["캐시 인덱스 · 빈 상태로 복귀"]
  v3["캐시 인덱스 · 장치 큐에 등록됨"]
  v1 -->|"실패"| v2
  v1 -->|"성공"| v3
~~~

[버퍼 등록과 조건부 소유권 이동](fence-ownership-developers.md#dev-add-buffer)

## 완료와 메타데이터의 유효 범위 {#dev-completion}

장치 처리가 끝나면 `dequeueBuffer()`가 버퍼를 꺼내 캐시 인덱스와 큐 기록을 정리하고, 결과 상태와 촬영 순번, 시각, 플레인별 사용 바이트를 기록합니다. UVC의 `imageBufferReady()`는 완료 신호를 받아 Request를 완료합니다. 앱은 `requestCompleted` 알림으로 Request의 완료를 확인합니다. `Camera::createRequest()`가 만든 Request의 소유권은 호출자에게 있으므로, 앱은 완료 처리에서 이를 삭제하거나 `Request::reuse()`로 상태를 초기화해 다시 사용할 수 있습니다.

Request가 완료됐더라도 버퍼 status를 따로 확인해야 합니다. FrameSuccess에서는 모든 필드가 유효하지만 FrameError에서는 status와 sequence, timestamp만, `FrameCancelled`에서는 status만 유효하며 FrameStartup은 모든 필드가 유효해도 영상 사용을 권장하지 않습니다.

`imageBufferReady()`는 상태를 확인하지 않고 timestamp를 `SensorTimestamp`에 넣기 때문에 정지로 취소된 버퍼에서는 유효하지 않은 값을 읽습니다. `DQBUF`가 실패하거나 기록에 없는 인덱스가 돌아오면 `dequeueBuffer()`는 `nullptr`을 반환하고 완료 신호를 보내지 않습니다.

### 완료 버퍼 정리부터 Request 완료까지 {#fig-dev-completion}

~~~mermaid
flowchart TB
  v1["영상 장치 · 완료 버퍼 꺼내기"]
  v2["영상 장치 · 인덱스와 큐 기록 정리"]
  v3["영상 장치 · 상태와 시각 기록"]
  v4["UVC 핸들러 · Request 완료"]
  v1 -->|"정상"| v2
  v2 -->|"이어서"| v3
  v3 -->|"완료 신호"| v4
~~~

[UVC 요청의 접수와 제출](request-queue-completion-developers.md#request)

## 정지 실패와 남은 큐 {#dev-streamoff-state}

정지가 성공하면 `streamOff()`는 남은 버퍼를 취소하고 캐시 점유와 큐 기록을 정리합니다. 반대로 정지 요청이 실패하면 오류를 반환하고 기존 상태와 큐 기록, 캐시 점유와 완료 알림을 그대로 두며 취소 신호도 보내지 않습니다.

UVC의 `stopDevice()`는 이 결과를 확인하지 않고 `releaseBuffers()`를 호출합니다. 정지 실패 때 큐에 버퍼가 남아 있었다면 캐시는 사라져도 큐 기록과 이전 상태는 남을 수 있어 정상 정지로 판단할 수 없습니다.

그 상태에서 늦은 완료를 꺼내거나 다음 `streamOff()`가 남은 큐를 정리하면, 캐시 존재를 확인하지 않은 cache_->put 호출에 이를 위험이 있습니다. 처음에는 `PipelineHandlerUVC::start`의 `importBuffers()` 호출을 열고, 다음으로 `stopDevice()`와 `dequeueBuffer()`에서 캐시와 큐 기록이 갈리는 지점을 확인합니다.

### 정지 결과와 UVC 해제에 따른 상태 전이 {#fig-dev-streamoff-state}

~~~mermaid
flowchart TB
  v1["영상 장치 · 버퍼가 등록된 스트리밍"]
  v2["영상 장치 · 정상 정지"]
  v3["영상 장치 · 정지 실패 상태 유지"]
  v4["영상 장치 · 캐시 없는 큐 기록 잔존"]
  v1 -->|"성공"| v2
  v1 -->|"실패"| v3
  v3 -->|"UVC의 해제"| v4
~~~
