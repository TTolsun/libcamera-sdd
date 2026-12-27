# 첫 Frame 미수신에 대비한 Buffer 책임과 인수 확인 조건

검토용 문서

UVC 웹캠의 설정은 성공했는데 첫 영상이 오지 않는 상황을 생각해 보겠습니다. 영상 한 장을 담을 Buffer를 누가 공급하고 언제 회수할지에 따라 시험과 장애 대응이 달라집니다.

<details open>
<summary>이 문서의 용어: Buffer, UVC, Format, bufferCount 외 7개</summary>

- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **bufferCount**: Stream 하나에 사용할 Buffer의 수를 나타내는 설정 값입니다.
- **Stride**: Memory에서 영상 한 줄의 시작부터 다음 줄의 시작까지의 Byte 수입니다.
- **FrameBuffer**: FrameBuffer는 Frame을 담는 각 Plane의 Memory 배치와 촬영이 끝난 뒤의 Metadata를 함께 가진 Object입니다. 저장 영역의 배치와 촬영 결과는 서로 다른 정보이므로 각각 확인하세요.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.
- **inode**: 파일 Object를 식별하는 번호이며, 서로 다른 fd가 같은 Object를 가리키는지 비교할 때 사용합니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- **SKIP**: 시험 결과가 건너뜀(SKIP)으로 표시되면 성공도 실패도 아닙니다. 건너뛴 시험은 어느 동작의 검증 근거로도 사용하지 않습니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

Plane이 두 개인 같은 Buffer라도 장치 Format이 Plane 하나를 요구하면 두 Plane 사이에 틈이 있을 때 Queue 등록이 거절됩니다. 장치 Format이 두 Plane을 요구하면 연속성 검사를 통과할 수 있습니다. 다만 Plane의 시작 위치는 전달되지 않으므로 실제 영상과 장치의 지원 여부를 함께 확인해야 합니다.

**UVC 카메라 설정이 성공한 뒤 첫 Frame을 기다리려면 무엇이 필요한가요?**

[카메라 발견부터 촬영 시작까지 · 촬영 시작](https://ttolsun.github.io/libcamera-sdd/index.html#fig-discovery) · [Queue 등록에 필요한 Buffer 확보와 Stream 시작](#d1-fig-vendor-first-frame)

[Plane 수에 따른 Queue 검사와 Index 반환](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html#dev-queue-index)

## 첫 Frame 대기의 성립 조건과 Buffer 책임

이 절은 설정에 성공한 뒤 첫 Frame을 기다릴 수 있는 조건과 Buffer를 맡을 책임자를 설명합니다. Frame은 촬영한 영상 한 장입니다.

### Stream 설정값과 Buffer Memory의 구분

Application은 카메라를 사용하는 프로그램입니다. Stream은 카메라가 영상을 내보내는 출력 하나입니다. Application은 먼저 Stream의 Resolution과 Pixel Format(Pixel을 데이터로 표현하는 방식)을 설정합니다.

설정의 성공은 Format과 크기, Buffer 개수가 정해졌다는 뜻입니다. 영상을 담을 Memory가 장치에 전달되었다는 뜻은 아닙니다. 그래서 설정에 성공해도 첫 Frame이 도착하지 않을 수 있습니다.

StreamConfiguration은 Buffer 개수인 bufferCount, 한 줄의 Byte 간격인 Stride, Frame 크기인 frameSize를 담습니다. 실제 Memory는 별도의 FrameBuffer가 가리키며, 영상 데이터를 나눈 각 Plane에는 Memory 번호 fd, 시작 위치 Offset, 구간 길이 length가 있습니다.

### UVC의 Slot 준비, Stream 시작, Queue 등록

UVC 카메라는 `UVC Handler`가 맡습니다. Handler는 장치 종류에 맞는 처리를 담당하는 libcamera의 구성 요소이며, libcamera는 카메라를 다루는 Library입니다.

첫 Frame을 기다리려면 다음 세 단계가 차례로 성공해야 합니다.

1. 가져오기 Slot을 준비합니다. 가져오기는 이미 있는 Buffer를 장치가 받아 쓰게 하는 작업이고, Slot은 그 Buffer가 들어갈 자리입니다.
2. Stream을 시작합니다. 영상 데이터를 주고받는 video 장치가 동작을 시작하는 단계입니다.
3. Queue 등록을 합니다. 확보해 둔 Buffer의 `fd`를 장치에 전달하고, 해당 Buffer에 영상이 채워질 차례를 기다리는 단계입니다.

`FrameBufferAllocator`는 Application이 Buffer를 만들 때 쓸 수 있는 선택적 할당기입니다. 이 할당기로 만든 Buffer를 사용해도 UVC는 시작할 때 `DMABUF`용 Slot을 개수만큼 준비할 뿐입니다. `DMABUF`는 `fd`로 공유하는 Memory를 장치가 받아 쓰는 방식입니다. 각 Buffer의 `fd`는 Queue 등록 때 전달됩니다. 따라서 할당과 시작이 성공해도 Buffer 자체의 문제는 Queue 등록에서 드러날 수 있습니다.

### <a id="d1-fig-vendor-first-frame"></a>Queue 등록에 필요한 Buffer 확보와 Stream 시작

Buffer 확보와 Stream 시작이 모두 갖춰진 뒤 Queue 등록까지 성공해야 첫 Frame을 기다릴 수 있습니다.

Buffer를 확보하고 가져오기 Slot을 준비한 뒤 Stream 시작에 성공해야 합니다. 그 뒤 fd 전달과 Queue 등록까지 성공해야 첫 Frame을 기다릴 수 있습니다.

```mermaid
flowchart TB
  v1["Application · 설정 적용"]
  v2["Buffer 공급자 · Buffer 확보"]
  v3["UVC Handler · 가져오기 Slot 준비"]
  v4["video 장치 · Stream 시작"]
  v5["UVC Handler · fd 전달과 Queue 등록"]
  v1 -->|"Format 확정"| v2
  v1 -->|"설정 성공"| v3
  v3 -->|"성공"| v4
  v4 -->|"성공"| v5
  v2 -->|"Buffer 필요"| v5
```

### 단계별 반환값과 오류 로그

Request는 영상 Capture에 사용할 Buffer와 Control 값을 담은 작업 단위입니다. Application은 `Camera::queueRequest`로 Request를 넣습니다. 이 Function이 0을 반환해도 장치의 Queue 등록이 성공했다는 뜻은 아닙니다. 이 Function은 Request를 Handler 쪽에 처리하도록 넘기고 바로 반환하기 때문입니다.

공급사에는 할당, 가져오기, 시작, Queue 등록의 반환값과 오류 로그를 요청합니다. 각 단계가 성공해야 첫 Frame을 기다릴 수 있습니다. 실패한 기록이 있으면 어느 단계에서 실패했는지를 구분합니다.

### Buffer의 공급, 삭제, 회수 주체

공급사와는 다음 세 가지를 먼저 정합니다.

1. Buffer 공급자를 정합니다. Application은 외부 장치나 외부 할당기의 Buffer를 제공할 수 있습니다. Buffer를 구할 방법이 없을 때는 `FrameBufferAllocator`를 선택할 수 있습니다.
2. 삭제 주체를 정합니다. 할당기가 만든 Buffer는 Application이 소유합니다. Queue에 등록되어 아직 완료되지 않은 Buffer는 삭제하지 않아야 합니다. 할당기의 해제 Function `free`는 Buffer가 사용 중인지 검사하지 않으므로 Application이 직접 확인해야 합니다.
3. 외부 Buffer의 회수 주체를 정합니다. 이 내용은 공급 측 계약에 명시해야 합니다.

## 장치가 수용할 수 있는 Plane 배치

이 절은 Buffer의 Plane 배치를 장치가 받을 수 있는지 판단하는 방법을 설명합니다.

### 첫 Offset, 누적 길이, 공유 Memory의 연속성 조건

여러 Plane은 같은 `fd`를 쓰면서 `offset`으로 위치를 나눌 수 있습니다. `FrameBuffer`의 Plane은 Pixel Format의 색 성분에 대응합니다. 장치 Format이 요구하는 V4L2 Plane 수는 이와 다를 수 있습니다. V4L2는 Linux에서 프로그램이 영상 장치를 다루는 Interface입니다.

아래 표는 밝기 성분 plane(0)과 색 차이 성분 plane(1)을 가진 640×480 영상의 단순화한 예시입니다. `offset`은 시작 위치, `length`는 길이이며, 끝 위치는 둘을 더한 값입니다. 단위는 Byte입니다.

| 배치 | Plane | `fd` | `offset` | `length` | 끝 위치 |
| --- | --- | --- | --- | --- | --- |
| 붙은 배치 | 0 | 10 | 0 | 307200 | 307200 |
| 붙은 배치 | 1 | 10 | 307200 | 153600 | 460800 |
| 틈이 있는 배치 | 0 | 10 | 0 | 307200 | 307200 |
| 틈이 있는 배치 | 1 | 10 | 311296 | 153600 | 464896 |

연속으로 판정되려면 첫 Offset이 0이고 이후 Offset은 앞선 length의 누적합과 같아야 합니다. 모든 fd는 같거나 같은 Memory Object를 식별하는 inode가 같아야 합니다. 붙은 배치는 이 조건을 만족하지만 틈이 있는 배치는 4096 Byte가 비어 있어 비연속입니다. 판정은 Buffer에 저장되며 비연속이라는 이유만으로 생성이 실패하지는 않습니다.

### 같은 fd 안의 Plane과 틈의 Memory 위치

연결선은 처리 순서나 시간 순서가 아니라 같은 fd 10 안에서의 Memory 위치 순서를 나타냅니다. Plane 1은 464896에서 끝납니다. 이 값들은 설명용 예시이며 실제 장치에서 측정한 값은 아닙니다.

```mermaid
flowchart TB
  v1["Plane 0 · Offset 0"]
  v2["틈 · Offset 307200"]
  v3["Plane 1 · Offset 311296"]
  v1 -->|"Memory에서 인접"| v2
  v2 -->|"Memory에서 인접"| v3
```

### V4L2 Plane 수에 따른 검사와 Offset 전달 한계

그다음 결과는 장치 Format의 V4L2 Plane 수에 따라 달라집니다.

- 장치 Format의 Plane이 하나이면, 틈이 있는 두 Plane Buffer는 Queue 검사에서 `-EINVAL`(잘못된 값이나 요청을 알리는 오류)로 거절됩니다.
- 장치 Format의 Plane이 둘이면, 개수가 같으므로 연속성 검사를 거치지 않습니다. 그러나 Queue 등록 코드는 장치에 `fd`만 넣고 `offset`은 전달하지 않습니다.

따라서 검사를 통과했다는 사실만으로 Driver(장치를 움직이는 Software)가 두 번째 Plane의 위치를 올바르게 해석한다고 판단해서는 안 됩니다.

### 공급사의 Plane 값과 Offset 지원 확인

공급사에는 다음 세 가지를 확인해 달라고 요청합니다.

1. Plane별 `fd`, `offset`, `length`의 실제 값
2. 장치 Format의 Plane 수
3. 0이 아닌 `offset`의 지원 여부

장치 Format의 Plane이 하나인데 Buffer에 틈이 있으면 Queue 등록이 거절됩니다. Plane이 둘이면 0이 아닌 `offset`의 지원 여부까지 확인한 뒤에 판단합니다.

## Handler별 Buffer 요청 개수의 처리

이 절은 요청한 Buffer 개수가 그대로 쓰이는지를 판단하는 기준을 설명합니다. 결과는 카메라를 맡는 Handler에 따라 다릅니다.

### RkISP1의 최소 4개 조건

숫자 4는 모든 카메라에 적용되는 최소값이 아닙니다. 이 값은 RkISP1의 `kRkISP1MinBufferCount`입니다. RkISP1은 Rockchip의 일부 칩에 들어가는 영상 처리 장치와 그 Driver의 이름입니다.

RkISP1 경로는 처리 설정값을 담는 Parameter Buffer와 영상 통계를 담는 통계 Buffer를 내부에서 씁니다. 이 두 Buffer의 쌍이 4개 있어야 Frame 누락 없이 원활하게 동작한다는 설명이 코드에 붙어 있습니다.

RkISP1에 3개를 요청하면 설정 검증은 그대로는 유효하다고 인정하지 않고, 조정할 때 4로 올립니다. 4개나 5개는 이 조건으로 조정하지 않습니다. 기본 설정을 생성할 때에도 4를 넣습니다.

### UVC의 요청 개수와 Driver 확보 수

UVC 경로는 Stream 설정의 `bufferCount`를 그대로 사용합니다. 장치에 Buffer 자리를 요청했을 때의 결과는 다음과 같습니다.

- Driver가 요청보다 적게 확보하면 `-ENOMEM`(Buffer나 Memory를 확보하지 못했다는 오류)으로 실패합니다.
- Driver가 요청보다 많이 확보하면 통과합니다.

가져오기에 성공하면 Buffer 번호와 Memory의 연결을 기록할 자리는 요청한 개수만큼 만들어집니다.

### 공급사의 개수 지원 범위 대조

공급사에는 지원하는 최소 개수와 최대 개수, 실제 확보 수를 확인해 달라고 요청합니다. 확보 수가 요청보다 적으면 `-ENOMEM` 실패가 발생하므로 요청 개수를 공급사의 지원 범위와 대조합니다.

## 완료 Buffer의 영상과 Metadata 사용 조건

이 절은 완료된 Buffer의 영상과 부가 정보를 사용해도 되는지를 판단하는 기준을 설명합니다. 완료 알림을 받았다고 해서 둘 다 사용할 수 있는 것은 아닙니다.

### status별 유효 필드와 영상 처리

Buffer에는 영상과 함께 완료 정보인 Metadata가 있습니다. `status`는 완료 상태, `sequence`는 Frame 순번, `timestamp`는 촬영 시각입니다. `bytesused`는 Plane에서 데이터가 차지한 Byte 수입니다.

`status`를 가장 먼저 확인합니다. 아래 표에서 첫 열의 상태에 따라 둘째 열의 값만 믿을 수 있고, 셋째 열은 영상의 처리 방법입니다.

| `status` | 사용할 수 있는 값 | 영상 처리 |
| --- | --- | --- |
| `FrameSuccess` | 모든 필드 | 사용할 수 있습니다. |
| `FrameError` | `status`, `sequence`, `timestamp` | 정상 영상으로 취급하지 않습니다. |
| `FrameCancelled` | `status` | 사용하지 않습니다. |
| `FrameStartup` | 모든 필드 | 소비하지 않도록 권고합니다. |

### Request 완료와 Buffer 성공의 구분

정상 영상의 Buffer는 `status`가 `FrameSuccess`입니다. 다른 상태이면 표의 처리 방법을 따릅니다.

Request가 완료되었다는 통지만으로 Buffer가 성공적으로 처리되었다고 판단하지 않도록 공급사와 Application 담당자에게 확인합니다.

### 촬영 시각의 유효성, 수명, bytesused 범위

`SensorTimestamp`는 Request의 Metadata에 담기는 촬영 시각입니다. UVC는 `status`를 확인하지 않고 Buffer의 `timestamp`를 이 항목에 채웁니다. 따라서 값이 있어도 유효하다고 판단하지 말고, Buffer의 `status`를 먼저 확인한 뒤에 사용합니다.

Buffer Metadata는 Buffer 완료 시점부터 유효합니다. Buffer를 새 Request에 다시 사용하거나 삭제하면 더는 유효하지 않습니다.

`bytesused`에는 영상의 각 줄에 덧붙는 여백 Byte(줄 패딩)가 포함됩니다. 압축 Format에서는 이 값이 Frame마다 달라질 수 있습니다.

## <a id="d1-vendor-failure-recovery"></a>실패 뒤의 잔존 상태와 Buffer 회수 책임

이 절은 실패 지점별로 무엇이 남는지와 누가 언제 Buffer를 회수해야 하는지를 설명합니다. 지점마다 남는 상태가 다르므로 책임도 지점별로 정합니다.

### Cache, Queue 기록, 통지의 실패 지점별 책임

Cache는 장치의 Buffer 번호(Index)와 Memory의 연결, 그리고 사용 여부를 기록한 것입니다. `memoryType_`은 장치 Object가 기억하는 Memory 방식 값입니다. Queue 기록은 장치 Queue에 들어간 Buffer의 목록입니다.

`VIDIOC_QBUF`는 Driver에 Buffer를 Queue에 넣어 달라고 요청하는 호출입니다. `queueBuffer`는 이 호출로 Buffer 하나를 등록하는 Function입니다. `streamOff`는 장치의 Stream을 정지하는 Function입니다. `requestCompleted`는 Request 완료 통지이고, `FrameCancelled`는 취소된 Buffer의 상태입니다.

아래 표는 실패 지점, 그때 UVC에 남는 상태, 확인할 책임을 차례로 보여 줍니다.

| 실패 지점 | UVC에서 남는 상태 | 확인할 책임 |
| --- | --- | --- |
| 가져오기: 기존 Cache 있음 | 기존 Cache와 `memoryType_`이 그대로 남습니다. | 기존 Cache를 만든 쪽이 해제해야 합니다. |
| 가져오기: 개수 요청 실패 | Cache는 없고 `memoryType_`은 `DMABUF`입니다. | 재시도 조건을 정해야 합니다. |
| Stream 시작 실패 | Cache를 해제하며 `memoryType_`은 되돌리지 않습니다. | 해제 요청의 실패 여부를 확인해야 합니다. |
| Queue 등록 실패 (Plane 검사의 `-EINVAL`, `VIDIOC_QBUF` 오류 등) | `queueBuffer`가 음수를 반환합니다. Cache에서 잡은 Index는 반환되고 Cache는 유지됩니다. 공통 처리 코드가 Request를 취소합니다. | Application은 `requestCompleted`를 받은 뒤에 Buffer를 회수해야 합니다. |
| Stream 정지 실패 | Cache는 해제되지만 Queue에 남은 Buffer가 있으면 Queue 기록이 남습니다. 남은 Buffer의 `FrameCancelled` 완료 통지는 `streamOff`에서 발생하지 않습니다. | 완료 통지에 의존하지 않는 Buffer 회수 조건과 장치를 다시 열지 등의 복구 절차를 정해야 합니다. 장치를 다시 열면 복구된다고 전제해서는 안 됩니다. |

### 가져오기, 시작, Queue 등록, 정지의 실패별 잔존 상태

네 갈래는 서로 다른 실패이며 순서대로 일어나는 단계가 아닙니다.

```mermaid
flowchart TB
  v1["UVC Buffer 수명주기 · 실패 지점 판별"]
  v2["UVC Buffer 수명주기 · 해제 호출 없이 반환, 기존 Cache나 DMABUF 잔존"]
  v3["UVC Buffer 수명주기 · Cache 해제와 방식 유지"]
  v4["UVC Buffer 수명주기 · Index 반환과 Cache 유지"]
  v5["UVC Buffer 수명주기 · Cache 해제, Queue 기록 잔존, 취소 통지 없음"]
  v1 -->|"가져오기"| v2
  v1 -->|"시작"| v3
  v1 -->|"Queue 등록"| v4
  v1 -->|"정지"| v5
```

### Queue 등록 실패의 Buffer 및 Request 완료 통지

Queue 등록 실패는 `Camera::queueRequest`의 반환값으로 알 수 없습니다. Handler가 Request를 장치에 넣다가 오류를 반환하면, 모든 Handler가 함께 쓰는 공통 처리 코드가 Request를 취소하고 다음 순서로 통지합니다.

1. 아직 완료되지 않은 Buffer를 취소 상태로 바꾸고, Buffer마다 Buffer 완료 통지인 `bufferCompleted`를 보냅니다.
2. Request의 상태를 `RequestCancelled`로 정합니다.
3. 앞서 넣은 Request가 모두 끝난 뒤에 `requestCompleted`를 보냅니다. Request 완료는 넣은 순서대로 전달되기 때문입니다.

따라서 Buffer 완료 통지를 먼저 받았더라도, 해당 Request의 `requestCompleted`를 받을 때까지는 Request와 Buffer를 유지합니다. 앞 Request가 남아 있으면 그만큼 통지가 늦어집니다.

### streamOff의 취소 범위와 정지 실패의 복구 한계

Queue 등록 실패의 취소는 `streamOff`의 취소와 다릅니다. Queue 등록이 실패하면 Stream을 정지하지 않아도 공통 처리 코드가 해당 Request를 취소합니다. `streamOff`는 정지할 때 장치 Queue에 이미 등록된 Buffer를 직접 취소합니다.

UVC는 `streamOff`의 결과를 확인하거나 기록하지 않습니다. 따라서 카메라를 정지하는 `Camera::stop`이 0을 반환해도 장치가 정상적으로 정지했다고 판단하기에는 부족합니다.

또한 `Camera::stop`은 반환하기 전에 남은 Request가 없어야 한다는 검사를 합니다. Request가 남으면 정상적으로 반환하지 못할 수 있습니다.

장치를 다시 여는 것은 효과가 보장된 복구 수단이 아닙니다. 따라서 인수 절차에서는 다시 열기만으로 복구된다고 간주하지 않습니다.

## 인수 판단에 필요한 실제 장치 기록

이 절은 인수를 판단하기 위해 공급사에서 받을 기록을 설명합니다. 코드의 동작을 아는 것과 실제 장치에서 결과를 확인하는 것은 구분해야 합니다.

다음 값을 실제 장치의 기록으로 요청합니다.

1. Plane별 `fd`, `offset`, `length`와 장치 Format의 Plane 수
2. 설정에 요청한 `bufferCount`, 조정된 개수, Driver의 확보 수
3. 할당, 가져오기, 시작, Queue 등록, 정지의 반환값과 오류 로그
4. 완료 Buffer의 `status`, `sequence`, `timestamp`, `bytesused`

실패 기록이 있으면 실패 지점을 구분하고 앞서 정한 회수 책임을 적용합니다. Queue 등록이 실패한 경우 Buffer는 Request 완료 통지인 requestCompleted를 받은 뒤에 회수합니다.

시험 결과가 건너뜀(SKIP)으로 표시되면 성공도 실패도 아닙니다. 건너뛴 시험은 어느 동작의 검증 근거로도 사용하지 않습니다.

## 적용 결정에 필요한 합의와 성공 기준

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 해결할 문제 | 실패 지점마다 남는 상태를 나누어 확인하면 Cache 해제와 Buffer 회수를 누가 언제 해야 하는지 정할 수 있습니다. |
| 적용 조건 | UVC 경로를 대상으로 하며, Buffer 공급자와 삭제 주체, 외부 Buffer의 회수 주체를 먼저 합의하셔야 합니다. |
| 시작할 곳 | 공급 측에 `FrameBuffer`의 Plane별 `fd`, `offset`, `length`를 확인해 달라고 요청하세요. 장치 Format의 Plane 수와 0이 아닌 `offset`의 지원 여부도 먼저 확인해 달라고 요청하세요. |
| 성공 기준 | 정상 경로에서는 완료 Buffer의 `status`가 `FrameSuccess`이고, Queue 등록 실패에서는 `requestCompleted`를 받은 뒤에 Buffer를 회수하는 것이 관찰되면 됩니다. |
| 다음 확인 | 실패하면 공급사에 반환값과 오류 로그를 보고 할당, 가져오기, 시작, Queue 등록, 정지 중 어느 단계에서 실패했는지 구분해 달라고 요청하세요. |

[해당 절부터 읽기](#d1-vendor-failure-recovery)
