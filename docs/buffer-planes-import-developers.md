# 버퍼 할당과 등록

UVC 카메라에서 영상 한 장을 받는 동안 같은 메모리를 여러 단계에서 씁니다. 먼저 다른 장치와 공유할 수 있는 메모리(DMA-BUF)를 내보내 앱에 전달합니다. 할당에 쓴 장치 슬롯은 비웁니다. 촬영할 때는 외부 메모리를 받을 슬롯을 다시 준비하고(가져오기), 실제 버퍼를 장치 큐에 넣습니다.

카메라 설정을 마치고 촬영이 멈춘 상태에서 할당합니다. `allocate()`가 이 상태를 직접 검사하지 않으므로 호출자가 순서를 지켜야 합니다. `FrameBufferAllocator::allocate()`는 영상 한 장을 담을 `FrameBuffer`를 준비합니다. UVC에서는 장치가 만든 메모리를 함께 쓸 수 있도록 DMA-BUF로 내보냅니다.

촬영을 시작하면 PipelineHandlerUVC가 `importBuffers()`로 가져오기를 준비합니다. 이어서 `queueRequestDevice()`가 `queueBuffer()`를 호출해 버퍼를 장치 큐에 등록합니다.

영상 장치 객체의 캐시는 장치의 버퍼 번호인 인덱스별로 연결되어 사용 중인 DMA-BUF를 기록합니다. 플레인 배치가 맞지 않아 나중에 `queueBuffer()`가 실패해도 이미 0을 반환한 `Camera::queueRequest()`에는 그 오류가 나타나지 않습니다. 버퍼의 취소 상태와 `requestCompleted`에서 `RequestCancelled`를 확인합니다. 앞선 요청 때문에 통지가 늦어질 수 있습니다.

완료된 버퍼를 `dequeueBuffer()`로 꺼내고 `imageBufferReady()`를 거쳐 Request를 완료합니다. 정지할 때는 `streamOff()` 다음에 `releaseBuffers()`를 호출합니다.

[UVC의 한 프레임 Request와 완료 · 파이프라인 핸들러](index.md#fig-frame) · [정지 결과와 UVC 해제에 따른 상태 전이](#fig-dev-streamoff-state)
{: .chapter-route}

[외부 버퍼와 Fence](buffer-planes-import-vendors.md)

## UVC 한 프레임의 버퍼 이동 {#dev-uvc-one-frame}

UVC는 웹캠 같은 영상 장치가 USB로 컴퓨터와 통신하는 방법을 정한 표준입니다. libcamera는 Linux 등에서 카메라를 다루는 오픈 소스 라이브러리입니다. 프로그램은 libcamera를 통해 영상 한 장, 곧 한 프레임을 받습니다.

`FrameBuffer`는 영상 한 장의 메모리 배치와 촬영 결과를 담으며 `FrameBufferAllocator`는 선택적으로 버퍼를 만듭니다. 스트림은 영상 출력 하나이고 Request는 그 출력에 쓸 버퍼와 제어 값을 담는 작업 단위입니다.

파이프라인 핸들러는 장치 종류마다 다른 처리를 맡는 객체이며, UVC 카메라는 `PipelineHandlerUVC`가 맡습니다. 이 객체는 영상 장치 객체를 통해 버퍼를 주고받습니다. 영상 장치 객체는 V4L2 영상 장치 하나를 다룹니다. V4L2는 Linux에서 프로그램이 영상 장치를 제어하는 커널 인터페이스입니다.

버퍼 처리에는 두 가지 준비 작업이 있습니다. 내보내기는 장치가 만든 버퍼를 다른 곳에서도 쓸 수 있는 DMA-BUF로 꺼내는 일입니다. DMA-BUF는 장치와 프로세스가 같은 메모리를 함께 쓰게 해 주는 Linux의 버퍼 객체입니다. 가져오기는 이미 있는 DMA-BUF를 장치가 받아 쓰도록 준비하는 일입니다.

영상 장치 객체는 두 값을 기억합니다. `memoryType_`은 버퍼의 메모리 방식입니다. `MMAP`은 드라이버가 할당한 버퍼를 쓰고, `DMABUF`는 DMA-BUF를 받아 씁니다. 버퍼 캐시 `cache_`는 장치의 버퍼 인덱스마다 연결된 DMA-BUF와 사용 여부를 기록합니다.

### 버퍼 내보내기부터 정지 후 해제까지 {#dev-uvc-one-frame-part-1}

할당기를 쓰는 UVC 예시에서 한 프레임은 다음 순서로 처리됩니다.

1. 할당기의 `allocate` 함수가 버퍼를 내보냅니다. 호출은 `exportFrameBuffers`를 거쳐 `exportBuffers`에 이릅니다. 내보낸 뒤에는 장치의 버퍼 관리를 비웁니다.
2. UVC 핸들러의 `start` 함수가 `importBuffers`로 버퍼를 가져옵니다. 성공하면 메모리 방식은 `DMABUF`가 되고 빈 캐시가 만들어집니다.
3. 시작 제어 값이 있으면 적용합니다. 그다음 `streamOn`으로 영상 전송(스트리밍)을 켭니다.
4. 핸들러의 `queueRequestDevice` 함수가 Request에서 버퍼를 찾고 제어 값을 적용합니다. 이어서 `queueBuffer`로 버퍼를 장치의 Queue(Queue)에 등록합니다.
5. 장치가 처리를 마치면 `dequeueBuffer`가 완료 버퍼를 꺼냅니다. 버퍼가 준비되었다는 알림인 `bufferReady`가 발생합니다. 이 알림을 받은 `imageBufferReady`가 Request를 완료합니다.
6. 정지할 때는 `stopDevice`가 `streamOff`로 스트리밍을 끕니다. 이어서 `releaseBuffers`로 장치의 버퍼 관리를 해제합니다.

### 할당기, 핸들러, 영상 장치의 직렬 호출 {#fig-dev-uvc-one-frame}

한 프레임의 정상 경로만 직렬로 나타낸 것입니다.

~~~mermaid
flowchart TB
  v1["할당기 · 버퍼 내보내기"]
  v2["UVC 핸들러 · 버퍼 가져오기"]
  v3["영상 장치 · 스트림 켜기"]
  v4["영상 장치 · 버퍼 큐 등록"]
  v5["UVC 핸들러 · 버퍼와 Request 완료"]
  v6["UVC 핸들러 · 정지와 해제"]
  v1 -->|"버퍼 확보"| v2
  v2 -->|"성공"| v3
  v3 -->|"성공"| v4
  v4 -->|"장치 완료"| v5
  v5 -->|"이후 정지"| v6
~~~

### 큐 등록 실패에 따른 Request 취소 {#dev-uvc-one-frame-part-2}

`Camera::queueRequest()`가 음수를 반환하면 제출 자체가 거절된 것입니다. 이 요청의 완료 통지는 기다리지 않습니다. 0을 반환하면 요청을 접수한 것이고, 프로그램은 장치 처리가 끝나기 전에 호출에서 돌아올 수 있습니다. 이때 4단계의 실패는 앞서 받은 0이 아니라 이후의 취소 상태와 완료 통지로 확인합니다.

4단계에서 Request에 맞는 버퍼가 없으면 `-ENOENT`가 반환됩니다. `ENOENT`는 필요한 항목이 없다는 오류 코드입니다.

`queueRequestDevice`가 오류를 반환하면 공통 처리 함수인 `PipelineHandler::doQueueRequest`가 `cancelRequest`를 호출합니다. 그 결과는 다음과 같습니다.

- 아직 끝나지 않은 버퍼는 취소 상태가 되고, 버퍼마다 완료 알림 `bufferCompleted`가 발생합니다.
- Request 상태는 대기 중인 `RequestPending`에서 취소된 `RequestCancelled`로 바뀝니다.
- Request 완료 알림 `requestCompleted`는 Request를 넣은 순서대로 전달됩니다. 앞 Request가 아직 대기 중이면 `completeRequest`가 전달을 미룹니다.

이 취소 경로는 6단계의 `streamOff`가 장치 큐의 버퍼를 직접 취소하는 경로와 별개입니다.

## 스트림 설정과 버퍼 할당의 분리 {#dev-allocation}

스트림 설정 구조체는 포맷, 크기, 버퍼 수처럼 원하는 값을 담습니다. 버퍼는 별도로 자신이 사용하는 메모리의 범위를 가집니다. 할당기는 스트림마다 버퍼 목록을 보관합니다.

`allocate`는 새 목록을 만들고 `free`는 목록을 지웁니다. 같은 스트림의 목록이 이미 있으면 `allocate`는 `-EBUSY`를 반환하고 기존 목록을 유지합니다. 따라서 포맷이나 크기를 바꾸어 다시 설정한 뒤 같은 할당기를 쓰려면 이전 목록을 먼저 `free`해야 합니다.

내보내기 함수 `exportBuffers`는 드라이버에 `MMAP` 방식의 버퍼를 요청해 `FrameBuffer`를 만듭니다. 그 뒤 버퍼를 0개로 다시 요청해 장치의 버퍼 관리를 비우지만 내보낸 버퍼는 남습니다. 성공 여부와 관계없이 캐시를 만들지 않으며 `memoryType_`도 바꾸지 않습니다.

### 버퍼 내보내기 후 장치 버퍼 관리 해제 {#fig-dev-allocation}

내보낸 버퍼는 남지만 장치의 큐 사용 준비는 남지 않습니다.

~~~mermaid
flowchart TB
  v1["영상 장치 · MMAP 버퍼 요청"]
  v2["영상 장치 · FrameBuffer 생성"]
  v3["영상 장치 · 장치 버퍼 관리 비우기"]
  v1 -->|"확보 성공"| v2
  v2 -->|"생성 성공"| v3
~~~

### 할당과 해제의 검사 범위 및 생성 실패 {#dev-allocation-part-1}

- 내보내기가 음수를 반환하면 할당기는 새로 만든 목록 항목을 지웁니다.
- `free`는 할당기가 모르는 스트림이면 잘못된 요청을 뜻하는 `-EINVAL`을 반환합니다.
- `free`는 버퍼가 사용 중인지 검사하지 않습니다.

문서는 카메라를 설정한 뒤 정지한 상태에서 할당하도록 요구합니다. 그러나 `allocate`의 본문에는 상태를 직접 검사하는 코드가 없습니다. `free`의 주석에는 허용되지 않는 상태를 뜻하는 `-EACCES`가 적혀 있지만 해당 검사가 없습니다.

장치 객체 안에서 버퍼를 만드는 `createBuffers`는 캐시가 이미 있으면 `-EINVAL`을 반환합니다. 주석에 적힌 `-EBUSY`와 다르므로 구현을 기준으로 처리해야 합니다. 그 뒤의 실패는 시점에 따라 반환값이 다릅니다.

- 드라이버에 버퍼 개수를 요청하는 `REQBUFS` 호출이 실패하면 그 오류를 반환합니다.
- 확보한 수가 부족하면 `-ENOMEM`을 반환합니다. `ENOMEM`은 메모리나 버퍼를 확보하지 못했다는 오류 코드입니다.
- 확보에 성공한 뒤 버퍼를 만들다가 실패하면 0개를 요청하고 출력 목록 전체를 비운 뒤 `-EINVAL`을 반환합니다.

내보내기에 성공한 뒤에 보내는 0개 요청의 반환값은 확인하지 않습니다.

## 플레인의 오프셋과 연속성 판정 {#dev-offset-contiguity}

플레인은 영상 한 장의 데이터를 나누어 담는 메모리 영역 하나입니다. 각 플레인은 세 값으로 표현됩니다.

- `fd`는 DMA-BUF를 가리키는 번호인 파일 디스크립터입니다.
- `offset`은 그 메모리의 시작에서 플레인까지의 바이트 위치입니다.
- `length`는 플레인의 바이트 길이입니다.

`FrameBuffer` 생성자는 플레인을 차례로 검사합니다. 다음 두 조건이 모두 맞아야 연속 배치로 판정합니다.

1. 각 `offset`이 0부터 시작하여 앞선 `length`의 누적합과 같아야 합니다.
2. 모든 `fd`가 첫 플레인의 `fd`와 같거나, 같은 inode를 가리켜야 합니다.

inode는 파일 객체를 식별하는 번호입니다. 번호가 다른 `fd`도 같은 DMA-BUF를 가리킬 수 있으므로 inode로 비교합니다.

판정 결과는 `isContiguous_`에 저장합니다. 플레인이 하나여도 첫 offset이 0이 아니면 비연속입니다. 이 값은 메모리 배치를 나타내며 장치 큐 등록의 성공 여부는 따로 확인해야 합니다.

`offset`의 기본값은 초기화되지 않았음을 뜻하는 `kInvalidOffset`입니다. 생성자는 살펴보는 플레인마다 `ASSERT`로 이 값이 아닌지 검사합니다. `ASSERT`는 조건이 참인지 확인하는 단언입니다. `length`에는 기본 초기값이 없으므로 반드시 채워야 합니다.

### 오프셋과 메모리 동일성에 따른 연속성 판정 {#fig-dev-offset-contiguity}

첫 불일치 이후의 플레인은 이 순회에서 검사하지 않습니다.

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

### 플레인 검사의 중단 지점과 검증 공백 {#dev-offset-contiguity-part-1}

- 검사는 첫 비연속 플레인에서 멈춥니다. 그 뒤 플레인의 무효 `offset`은 여기에서 검사하지 않습니다.
- 문서는 플레인이 겹치지 않아야 한다고 규정하지만, 생성자에는 겹침이나 범위 초과를 검사하는 코드가 없습니다.
- inode를 읽는 함수는 `fd`가 무효이면 0을 반환합니다.
- inode를 읽는 `fstat` 호출이 실패하면 가장 심각한 수준인 Fatal 로그를 남깁니다.

## 장치를 여는 두 방식과 초기 상태 {#dev-device-open}

영상 장치 객체는 버퍼를 다루기 전에 장치를 열어야 합니다. 객체를 만든 직후의 버퍼 유형 `bufferType_`은 `CAPTURE_MPLANE` 계열, 곧 여러 플레인을 쓰는 영상 입력입니다. 이때 `memoryType_`은 `MMAP`이고, 동작 상태 `state_`는 정지를 뜻하는 `Stopped`입니다.

장치를 열면 장치 기능이나 호출할 때 넘긴 인자에 맞춰 `bufferType_`을 다시 정합니다. 장치를 여는 함수 `open`은 두 가지 방식으로 호출할 수 있습니다. 하나는 인자 없이 장치를 열고, 다른 하나는 이미 열린 파일 디스크립터를 받습니다.

| 구분 | 인자 없는 `open` | Descriptor를 받는 `open` |
|---|---|---|
| 파일 디스크립터 | 장치 노드를 비차단으로 엽니다. | 받은 것을 복제합니다. |
| 커널 API 버전 | 5.0.0 미만이면 거절합니다. | 이 검사가 없습니다. |
| 스트리밍 지원 | 없으면 거절합니다. | 없으면 거절합니다. |
| 버퍼 유형 | 기능에 따라 영상이나 메타데이터의 입력 또는 출력을 정합니다. | 지정한 영상 캡처나 영상 출력만 받습니다. |

장치 노드는 장치를 열 수 있게 운영체제가 제공하는 접근 지점입니다. 비차단은 바로 처리할 것이 없을 때 기다리지 않는 방식입니다. 메타데이터는 영상에 딸린 정보입니다.

두 방식 모두 버퍼 완료를 알려 주는 알림 객체를 만들어 비활성 상태로 둡니다. 그다음 `initFormats`로 장치의 포맷 목록을 초기화합니다. 알림은 큐에 첫 버퍼를 등록할 때 켭니다.

### 파일 디스크립터 준비부터 포맷 초기화까지 {#fig-dev-device-open}

두 열기 방식의 차이는 본문의 표에 정리했습니다.

~~~mermaid
flowchart TB
  v1["영상 장치 · 파일 디스크립터 준비"]
  v2["영상 장치 · 장치 기능 확인"]
  v3["영상 장치 · 비활성 알림 생성"]
  v4["영상 장치 · 포맷 목록 초기화"]
  v1 -->|"성공"| v2
  v2 -->|"통과"| v3
  v3 -->|"이어서"| v4
~~~

### 열기 실패 후 파일 디스크립터 정리 {#dev-device-open-part-1}

여는 도중에 실패하면 오류를 반환합니다. 두 `open` 함수 안에는 열린 파일 디스크립터를 닫는 코드가 없습니다. 객체를 없앨 때 실행되는 소멸자는 `close`를 호출합니다. 실패 직후에 남는 자원을 점검하려면 `close`의 구현까지 보아야 합니다.

## RkISP1의 버퍼 수와 경로 시작 {#dev-path-start}

RkISP1은 Rockchip의 일부 칩에 들어 있는 ISP와 그 드라이버의 이름입니다. ISP는 센서의 원시 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다. RkISP1의 파이프라인 핸들러는 UVC와 다른 방식으로 여러 구성 요소를 시작합니다.

RkISP1의 출력 경로 후보는 Main Path와 Self Path입니다. Main Path는 `isEnabled`이 참일 때, Self Path는 `hasSelfPath_`와 `isEnabled`가 모두 참일 때 시작합니다.

### 최소 버퍼 수와 ISP 내부 버퍼 {#dev-path-start-part-1}

`bufferCount`는 스트림 하나에 쓸 버퍼 수이며 설정 검증의 kRkISP1MinBufferCount는 4입니다. 4보다 작은 설정은 유효하다고 인정하지 않고 조정할 때 4로 올립니다. RAW가 아닌 영상에는 설정값을 전달하는 매개변수 버퍼와 통계를 받는 버퍼를 각각 4개 할당합니다.

Dewarper는 ISP가 출력한 영상을 대상으로 렌즈 왜곡 보정 등을 수행하는 장치입니다. 이 장치를 쓰면 ISP의 내부 버퍼 4개를 Main Path에서 내보냅니다. 그러나 Main Path를 시작할 때 넘기는 개수는 main 스트림의 `bufferCount`입니다.

### RkISP1Path::start의 버퍼 가져오기와 스트리밍 {#dev-path-start-part-2}

각 경로는 `RkISP1Path::start`로 시작합니다. 이 함수는 버퍼를 가져오고 스트리밍을 켭니다. 둘 다 성공하면 시작 여부를 기록하는 `running_`을 참으로 둡니다.

```text
running_이 참이면 거절
importBuffers로 Buffer 가져오기
streamOn으로 Streaming 켜기
켜기에 실패하면 releaseBuffers 호출
성공하면 running_을 참으로 설정
```

### 중복 시작 거절과 시작 실패 정리 {#dev-path-start-part-3}

- 이미 `running_`이 참이면 `-EBUSY`를 반환하여 중복 시작을 막습니다.
- `importBuffers`가 실패하면 별도의 해제 없이 반환합니다.
- `streamOn`이 실패하면 `releaseBuffers`를 호출합니다.

Self Path의 시작이 실패하면, 앞서 등록해 둔 되돌리기 동작이 Main Path를 정지합니다.

### Self Path 시작 실패 후 Main Path 정지 {#fig-dev-path-start}

두 경로가 모두 활성인 상태에서 두 번째 시작이 실패한 경우입니다.

~~~mermaid
flowchart TB
  v1["RkISP1 핸들러 · Main Path 시작"]
  v2["RkISP1 핸들러 · Self Path 시작 시도"]
  v3["RkISP1 핸들러 · Main Path 되돌리기"]
  v1 -->|"성공"| v2
  v2 -->|"실패"| v3
~~~

가져오기와 시작이 실패했을 때의 처리 방식은 UVC와 비슷합니다. 다만 RkISP1에는 `running_` 검사와 여러 구성 요소를 역순으로 정리하는 동작이 더 있습니다.

## 가져오기 실패와 memoryType_ {#dev-import-failure}

`importBuffers`는 장치가 DMA-BUF를 받을 수 있도록 드라이버에 버퍼 개수를 요청하고 빈 캐시를 만듭니다. 메모리는 할당하지 않습니다.

```text
Cache가 있으면 오류 반환
memoryType_을 DMABUF로 변경
Driver에 Buffer 개수 요청
실패하거나 부족하면 오류 반환
요청한 개수 크기의 빈 Cache 생성
```

캐시가 있는지 먼저 확인한 뒤에 `memoryType_`을 바꿉니다. 이 순서 때문에 실패한 뒤의 상태가 갈립니다.

| 조건 | 반환값 | `memoryType_` | `cache_` |
|---|---|---|---|
| 캐시가 이미 있음 | `-EINVAL` | 변화 없음 | 기존 캐시 |
| `REQBUFS` 호출 실패 | 해당 오류 | `DMABUF` | 없음 |
| 확보 수 부족 | `-ENOMEM` | `DMABUF` | 없음 |

### 실패 원인별 메모리 방식과 캐시 상태 {#fig-dev-import-failure}

가져오기에 실패해도 실패 원인에 따라 남는 `memoryType_`과 캐시 상태가 다릅니다.

~~~mermaid
flowchart TB
  v1["영상 장치 · 캐시 존재 확인"]
  v2["영상 장치 · 기존 방식과 캐시 유지"]
  v3["영상 장치 · DMABUF 방식만 잔존"]
  v1 -->|"충돌"| v2
  v1 -->|"요청 실패"| v3
~~~

UVC의 `start`는 가져오기에 실패하면 `releaseBuffers` 없이 바로 반환합니다. 가져오기에 성공한 뒤 제어 값 적용이나 `streamOn`이 실패하면 `releaseBuffers`를 호출한 뒤 원래 오류를 반환합니다.

`releaseBuffers`는 캐시를 지우고 드라이버에 버퍼 0개를 요청합니다. `memoryType_`은 `MMAP`으로 되돌리지 않습니다. UVC는 이 해제 요청의 오류를 버립니다.

### 확보 개수와 기존 캐시의 경계 조건 {#dev-import-failure-part-1}

- 확보 수가 요청보다 적으면 0개를 다시 요청한 뒤 `-ENOMEM`을 반환합니다.
- 요청보다 많이 확보되면 성공합니다. 이때 캐시의 크기는 확보 수가 아니라 호출자가 요청한 개수입니다.
- 캐시가 이미 있는 경우에 남아 있는 방식은 `MMAP`일 수도 있고 `DMABUF`일 수도 있습니다.
- 문서 주석에는 `-EBUSY`라고 적혀 있지만 구현은 `-EINVAL`을 반환합니다.

## 큐 검사 순서와 인덱스 반환 {#dev-queue-index}

`queueBuffer`는 버퍼 하나를 장치 큐에 등록하는 함수입니다. 등록하려면 캐시에서 빈 인덱스를 하나 얻어야 합니다. 함수는 다음 순서로 검사합니다.

1. 장치가 정지 중이면 `-ESHUTDOWN`을 반환합니다. 정지 중인 대상에 작업을 요청했다는 오류입니다.
2. 캐시가 없으면 Fatal 로그를 남기며, 코드상 반환값은 `-ENOENT`입니다.
3. 빈 인덱스가 없으면 `-ENOENT`를 반환합니다.
4. 버퍼의 플레인이 장치 포맷이 요구하는 수보다 적으면 `-EINVAL`을 반환합니다.
5. 플레인 수가 장치 포맷과 다른데 비연속이면 `-EINVAL`을 반환합니다.

검사를 통과하면 커널에 버퍼를 맡기는 `QBUF`를 호출합니다. 성공하면 큐 기록 `queuedBuffers_`에 버퍼를 적습니다. 큐가 비어 있었다면 완료 알림도 켭니다.

### 범위 종료 가드의 실패 시 인덱스 반환 {#dev-queue-index-part-1}

범위 종료 가드는 함수를 벗어날 때 정해 둔 동작을 자동으로 실행하는 객체입니다. 인덱스를 얻은 뒤에 실패하면 이 가드가 `put`을 호출하여 인덱스를 돌려줍니다. 그래서 호출자는 인덱스를 직접 반환하지 않습니다. 성공하면 가드를 해제합니다.

가드가 처리하는 실패는 다음과 같습니다.

- 플레인 검사 실패
- 출력 장치에 보낼 플레인들을 하나로 합칠 때 데이터 사이에 빈틈이 있는 경우
- `QBUF` 실패

### 캐시 인덱스의 반환과 장치 큐 등록 {#fig-dev-queue-index}

인덱스를 얻은 뒤에 실패하면 가드가 사용 중 표시를 해제합니다. 이미 바뀐 플레인 연결과 사용 순서는 이전 상태로 돌아가지 않습니다.

~~~mermaid
flowchart TB
  v1["캐시 인덱스 · 점유"]
  v2["캐시 인덱스 · 빈 상태로 복귀"]
  v3["캐시 인덱스 · 장치 큐에 등록됨"]
  v1 -->|"실패"| v2
  v1 -->|"성공"| v3
~~~

### 캐시 복구와 플레인 검사의 한계 {#dev-queue-index-part-2}

- 인덱스를 얻는 일 자체가 실패하면 가드가 생기기 전이므로 반환할 인덱스도 없습니다.
- `put`은 사용 중 표시만 되돌립니다. 갱신된 플레인 연결과 사용 순서는 복구하지 않습니다.
- 캐시는 버퍼를 비교할 때 `fd`와 `length`만 확인하고 `offset`은 확인하지 않습니다.
- 플레인 수가 장치 포맷과 같으면 연속성을 검사하지 않습니다. 비연속이거나 `offset`이 0이 아니어도 위 검사를 통과합니다.

`DMABUF` 방식의 등록은 `fd`만 넘기고 `offset`은 넘기지 않습니다. 따라서 **검사를 통과해도 `offset` 배치가 장치에 반영된다고 볼 수 없습니다.**

## 완료 처리와 메타데이터의 유효 범위 {#dev-completion}

`dequeueBuffer`는 `DQBUF`라는 커널 호출로 처리가 끝난 버퍼를 꺼냅니다. 꺼낸 인덱스가 큐 기록에 있으면 캐시에 돌려주고 큐 기록을 지웁니다.

그다음 버퍼 메타데이터에 완료 상태 `status`, 순번 `sequence`, 시각 `timestamp`, 플레인별 사용 바이트 `bytesused`를 기록합니다. V4L2의 오류 표시가 있으면 상태는 `FrameError`, 없으면 `FrameSuccess`입니다.

상태에 따라 읽을 수 있는 값이 다릅니다.

| `status` | 읽을 수 있는 범위 |
|---|---|
| `FrameSuccess` | 모든 필드 |
| `FrameError` | `status`, `sequence`, `timestamp` |
| `FrameCancelled` | `status` |
| `FrameStartup` | 모든 필드이며, 영상 사용은 권장하지 않음 |

### 완료 버퍼 정리부터 Request 완료까지 {#fig-dev-completion}

UVC에서 영상을 쓸 수 있는지는 해당 버퍼의 `status`로 판단합니다. Request가 완료돼도 버퍼에 오류가 있을 수 있습니다. · [버퍼 완료와 Request 발신 순서](request-queue-completion-developers.md#order)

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

### 버퍼 꺼내기 실패와 UVC의 상태 미확인 {#dev-completion-part-1}

`DQBUF`가 실패하거나 큐 기록에 없는 인덱스를 반환하면 `dequeueBuffer`는 `nullptr`을 반환하며 `bufferReady`는 발생하지 않습니다. 두 경우 모두 `put`과 큐 기록 삭제 전에 반환하므로 `dequeueBuffer`는 캐시 점유, `queuedBuffers_`, `memoryType_`을 바꾸지 않습니다.

UVC의 `imageBufferReady`는 status를 확인하지 않고 timestamp를 Request의 `SensorTimestamp`에 넣은 뒤 Request를 완료합니다.

`V4L2VideoDevice::streamOff`가 성공하면 큐에 남은 버퍼를 각각 취소하고 `bufferReady` 신호를 보냅니다. UVC의 `imageBufferReady`가 이 신호를 받으면 유효하지 않은 타임스탬프(`timestamp`)를 읽습니다. 따라서 앱은 Request 완료와 별도로 버퍼의 상태(`status`)를 확인해야 합니다.

## streamOff 결과에 따른 버퍼와 큐 상태 {#dev-streamoff-state}

`streamOff`는 스트리밍을 끄고 장치 큐에 남은 버퍼를 정리하는 함수입니다. 스트리밍 상태가 아니고 큐도 비어 있으면 바로 0을 반환합니다. 그 밖의 경우에는 감시 타이머를 멈춘 뒤 커널에 정지를 요청합니다. 감시 타이머는 버퍼 완료가 정해진 시간 안에 오는지 확인하는 타이머입니다.

정지에 성공하면 다음 순서로 처리합니다.

1. 상태를 `Stopping`으로 바꿉니다.
2. 남은 버퍼의 캐시 점유를 반환하고, 버퍼를 취소하여 `bufferReady`를 발생시킵니다.
3. 큐 기록을 비우고 완료 알림을 끕니다.
4. 상태를 `Stopped`로 바꿉니다.

취소 버퍼를 처리하는 순서는 정해져 있지 않습니다.

정지에 실패하면 오류를 반환합니다. 상태, 큐 기록, 캐시 점유, 완료 알림은 호출 전 그대로 남습니다. 취소 신호도 발생하지 않습니다.

### 정지 결과와 UVC 해제에 따른 상태 전이 {#fig-dev-streamoff-state}

실패 갈래에서는 정상 정지 상태에 도달했다고 볼 수 없습니다.

`STREAMOFF` 실패 당시 큐에 기록된 버퍼가 남아 있고 캐시가 있는 경우, 정지 실패 상태에서 releaseBuffers가 호출되면 캐시는 없어지지만 해당 큐 기록은 정리되지 않습니다. 이 경우 정상 정지 상태에 도달했다고 볼 수 없습니다. 아래 그림의 큐 기록 잔존은 이 조건에 해당합니다.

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

### UVC와 RkISP1의 정지 후속 처리 {#dev-streamoff-state-part-1}

UVC의 `stopDevice`는 `streamOff`의 결과를 확인하지 않고 `releaseBuffers`를 호출합니다. 정지에 실패했고 큐에 버퍼가 남아 있었다면, 캐시는 없어지고 큐 기록과 이전 상태만 남을 수 있습니다.

`RkISP1Path::stop`은 실패 경고를 남긴 뒤에도 버퍼를 해제하고 `running_`을 거짓으로 둡니다. `running_`이 이미 거짓이면 아무것도 하지 않습니다.

### 캐시 해제 후 남은 인덱스의 접근 위험 {#dev-streamoff-state-part-2}

캐시가 없는 상태에서 남은 인덱스가 완료되면, `dequeueBuffer`는 캐시가 있는지 검사하지 않고 `cache_->put`을 호출하게 됩니다. 이후의 `streamOff`가 성공하여 남은 큐를 정리할 때에도 같은 위험이 있습니다.

## cam의 처리 순서와 시험 범위 {#dev-cam-and-tests}

`cam`은 libcamera로 영상을 촬영하는 프로그램입니다. 출력 처리기는 `cam`에서 완료된 Request를 받아 처리하는 객체입니다.

`cam`은 다음 순서로 촬영을 시작합니다.

1. 스트림마다 `allocate`를 호출합니다.
2. 스트림별 할당 수 가운데 최솟값만큼 Request를 만듭니다.
3. 출력 처리기가 있으면 시작합니다.
4. 카메라를 시작합니다.
5. Request를 큐에 넣습니다.

### 버퍼 할당부터 Request 큐 전달까지 {#fig-dev-cam-and-tests}

출력 처리기가 있는 정상 경로를 나타냅니다.

~~~mermaid
flowchart TB
  v1["cam · 버퍼 할당"]
  v2["cam · Request 구성"]
  v3["cam · 출력 처리기 시작"]
  v4["cam · 카메라 시작"]
  v5["cam · Request 큐 전달"]
  v1 -->|"성공"| v2
  v2 -->|"이어서"| v3
  v3 -->|"성공"| v4
  v4 -->|"성공"| v5
~~~

정상 정지에서는 카메라를 정지하고, 출력 처리기를 해제한 뒤, Request와 할당기를 차례로 삭제합니다.

### cam의 오류 변환과 버퍼 상태 검사 누락 {#dev-cam-and-tests-part-1}

- `allocate`가 어떤 오류를 내든 `cam`은 `-ENOMEM`으로 바꾸어 반환합니다. 따라서 이 값만으로는 원래 원인을 알 수 없습니다.
- Request를 큐에 등록하는 호출이 실패하면 카메라와 출력 처리기를 정지합니다.
- 완료 처리에서 `timestamp`와 `bytesused`를 읽어 출력하는 부분은 버퍼의 `status`를 검사하지 않습니다.

### 버퍼 관련 시험의 확인 대상과 제외 범위 {#dev-cam-and-tests-part-2}

| 시험 | 확인하려는 범위 |
|---|---|
| `request_buffers` | 버퍼 8개를 할당할 때의 반환 개수 |
| `buffer_sharing` | 4개 내보내기와 가져오기, 30 프레임 순환, 정지 |
| `capture`, `buffer_import` | 기본 설정에서 성공한 버퍼 수와 완료된 Request 수 |
| `buffer_cache` | 캐시 선택과 반환 |
| `mapped-buffer` | 버퍼를 프로그램의 메모리 주소에 연결하는 방식과 그 객체의 이동 |

가져오기 실패, `QBUF` 실패 뒤의 재등록, 정지 실패, 0이 아닌 `offset`의 처리, 상태별 메타데이터 처리는 이 시험들의 확인 대상이 아닙니다.

## 대상 장치의 버퍼 실패 경계 시험 {#dev-open-boundaries}

실패 처리를 바꿀 때에는 아래 시험으로 주요 분기를 확인합니다. 특히 정지 실패 뒤의 커널 상태, 드라이버의 버퍼 개수 한계와 `offset` 해석, 장치를 여는 도중에 실패한 뒤의 자원 정리는 대상 장치에서 따로 점검해야 합니다.

1. 기존 캐시 충돌, 개수 요청 실패, 확보 수 부족을 각각 만들고 반환값과 `memoryType_`을 기록합니다.
2. 앞 Request가 남아 있는 상태에서 인덱스를 얻은 뒤 큐 등록이 실패하도록 합니다. `bufferCompleted`, Request 상태, `requestCompleted`의 순서를 확인합니다. Request 완료 알림을 받은 뒤에 같은 버퍼를 다시 등록합니다.
3. `offset`이 0이 아닌 버퍼를 대상 장치에 등록하고 영상의 내용을 확인합니다.
4. 정지 요청을 실패시키고 캐시, 큐 기록, 늦게 도착하는 완료를 추적합니다.

## 버퍼 실패 처리 변경의 점검 범위 {#reader-guide}

| 확인할 것 | 이 장에서 볼 내용 |
|---|---|
| 책임을 나눈 효과 | 가져오기, 시작, 큐 등록, 정지의 처리가 나뉘어 있어, 실패한 단계에 따라 점검할 캐시와 큐 기록을 좁힐 수 있습니다. |
| 처음 열 코드 | 먼저 `PipelineHandlerUVC::start`가 호출하는 `importBuffers`를 열어 보세요. 캐시를 확인하고 `memoryType_`을 바꾸고 확보한 수를 검사하는 순서를 확인할 수 있습니다. |
| 변경 예시 | 정지 실패 처리를 고친다면 `stopDevice`가 `streamOff` 결과를 확인한 뒤 `releaseBuffers`를 호출할 조건을 정하세요. 남아 있는 `queuedBuffers_`와 없어진 `cache_`에 접근하는 부분도 점검하세요. |
| 영향 범위 | 정지 실패 뒤에 캐시를 남기도록 바꾸면 다음 `importBuffers`가 기존 캐시 때문에 `-EINVAL`을 반환하므로 재시작 절차도 함께 정해야 합니다. |
| 회귀 시험 | 확보 수가 요청보다 적으면 `-ENOMEM`과 캐시 없음이 나오는지, 인덱스를 얻은 뒤 `QBUF`를 실패시키면 `requestCompleted` 이후 같은 버퍼를 다시 등록할 수 있는지 시험해 보시기 바랍니다. |

[가져오기 실패와 memoryType_](#dev-import-failure)

[IPA 선택과 격리](ipa-loading-isolation-developers.md)

[cam 호출과 파일 저장](native-app-cam-output-developers.md)

[GStreamer 샘플 수명](gstreamer-memory-lifetime-developers.md)

[Android 요청과 결과](android-hal-request-lifetime-developers.md)
