# 외부 Buffer와 Fence

검토용 문서

화면 장치가 아직 읽고 있는 Buffer를 카메라에 다시 넘기려면 먼저 끝났다는 신호를 기다려야 합니다. 두 Buffer 가운데 한쪽 신호만 도착한 채 시간이 만료되면 Request는 취소되지만 Buffer마다 남는 Fence는 다릅니다.

<details open>
<summary>이 문서의 용어: Fence, Request, FrameBufferAllocator, fd 외 15개</summary>

- **Fence**: Fence는 앞선 작업이 끝났는지 알 수 있도록 준비 신호를 File Descriptor로 감싼 Object입니다. Buffer에 기존 Fence가 남아 있으면 Request::addBuffer()가 -EEXIST를 반환할 수 있습니다. Buffer를 다시 등록할 때 남아 있는 Fence를 확인하세요.
- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **FrameBufferAllocator**: Application이 다른 곳에서 Buffer를 구하기 어려울 때 카메라를 통해 Buffer를 만들 수 있는 선택적 할당기입니다.
- **fd**: fd는 프로그램이 열어 둔 파일이나 장치를 가리키는 번호입니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **bufferCount**: Stream 하나에 사용할 Buffer의 수를 나타내는 설정 값입니다.
- **Stride**: Memory에서 영상 한 줄의 시작부터 다음 줄의 시작까지의 Byte 수입니다.
- **FrameBuffer**: FrameBuffer는 Frame을 담는 각 Plane의 Memory 배치와 촬영이 끝난 뒤의 Metadata를 함께 가진 Object입니다. 저장 영역의 배치와 촬영 결과는 서로 다른 정보이므로 각각 확인하세요.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.
- **inode**: 파일 Object를 식별하는 번호이며, 서로 다른 fd가 같은 Object를 가리키는지 비교할 때 사용합니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- **SKIP**: 시험 결과가 건너뜀(SKIP)으로 표시되면 성공도 실패도 아닙니다. 건너뛴 시험은 어느 동작의 검증 근거로도 사용하지 않습니다.
- **File Descriptor**: File Descriptor는 프로그램이 연 파일이나 장치를 가리키는 번호입니다. 예를 들어 DMA-BUF를 공유하거나 이미 열린 장치를 전달할 때 이 번호가 무엇을 가리키는지 확인하세요.
- **std::move**: Object를 이동할 수 있는 대상으로 바꾸는 형변환이며, 그 자체로는 이동을 수행하지 않습니다.
- **EINVAL**: Function에 전달한 값이나 요청 내용이 올바르지 않을 때 이를 알리는 오류 이름이며, 반환값에는 음수 부호를 붙여 나타내기도 합니다.
- **EEXIST**: 이미 존재하는 항목 때문에 작업을 거절할 때 쓰는 오류 코드입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

Application은 외부에서 할당한 Buffer를 제공하거나 FrameBufferAllocator를 사용할 수 있으며, Plane별 fd, Offset, length가 장치 Format에 맞는지 공급사와 확인해야 합니다. Request::addBuffer()가 0을 반환하고 Fence가 유효할 때만 Fence 책임이 Buffer로 옮겨지므로, 이름 있는 Variable로 전달하고 반환값과 Variable 상태를 확인해 주십시오. 300ms 상한은 Fence 신호 대기에만 적용되며 촬영이나 완료 통지까지의 시간을 제한하지 않습니다. 만료된 경우에는 Request 완료 뒤 모든 Buffer에 releaseFence()를 확인하고, 남은 Fence를 처리한 뒤 앞선 사용이 끝났는지 확인해 다시 사용해야 합니다.

[카메라 발견부터 촬영 시작까지 · 촬영 시작](https://ttolsun.github.io/libcamera-sdd/index.html#fig-discovery) · [Queue 등록에 필요한 Buffer 확보와 Stream 시작](#d1-fig-vendor-first-frame)

[Buffer 할당과 등록](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) · [Fence 대기와 회수](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html)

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

Request는 영상 Capture에 사용할 Buffer와 Control 값을 담은 작업 단위입니다. Application은 `Camera::queueRequest`로 Request를 넣습니다. 이 Function이 0을 반환해도 장치의 Queue 등록이 성공했다는 뜻은 아닙니다. 이 Function은 요청을 Handler 쪽에 처리하도록 넘기고 바로 반환하기 때문입니다.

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

아래 표는 밝기 성분 Plane(0)과 색 차이 성분 Plane(1)을 가진 640×480 영상의 단순화한 예시입니다. `offset`은 시작 위치, `length`는 길이이며, 끝 위치는 둘을 더한 값입니다. 단위는 Byte입니다.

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

## 실패 뒤의 잔존 상태와 Buffer 회수 책임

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

## Fence의 의미와 결과별 책임

Fence를 정리할 책임은 등록 결과와 신호 결과에 따라 정해집니다.

### Buffer, Fence, fd의 책임 관계

Buffer는 영상 데이터를 담는 Memory이고, Fence는 앞선 사용이 끝났음을 알리는 신호입니다. Fence가 감싼 File Descriptor는 운영체제 자원을 가리키는 번호이며, 빠뜨리거나 중복해 닫지 않도록 정리 책임자를 한쪽으로 정해야 합니다.

### Request와 Buffer 등록의 관계

Request는 촬영에 사용할 Buffer와 Control 값을 담아 카메라에 넣는 작업 단위입니다. 카메라를 다루는 Library인 libcamera가 이 Request를 처리합니다.

등록은 Application이 Buffer를 Request에 연결하는 호출입니다. 이때 Fence를 함께 넘길 수 있으며, 등록 Function을 부르는 쪽을 호출자라고 합니다.

등록 Function은 결과를 반환값으로 알려 줍니다. `0`은 성공이고 음수는 실패입니다.

### 등록 성공과 신호 도착 시의 Fence 처리

정상이라면 등록이 `0`을 반환하고, Library는 Fence의 신호를 기다립니다. 신호가 도착하면 Library가 Fence를 닫습니다.

대기에는 시간 제한이 있으며, 제한 시간이 지나 만료되는 상황을 Timeout이라고 합니다. Request의 처리가 끝나면 Library는 Application이 미리 등록해 둔 Function을 호출하는데, 이를 Request 완료 Callback이라고 합니다.

회수는 Buffer에 남은 Fence를 꺼내어 그 책임을 호출자가 가져오는 일입니다. `releaseFence()`가 이 일을 하며, Buffer에 Fence가 없으면 아무것도 가리키지 않는 값인 null을 반환합니다.

### 등록 및 신호 결과별 Fence 책임

아래 표의 각 행은 하나의 결과입니다. 둘째 열은 그때 Fence를 가진 쪽이고, 셋째 열은 Application이 할 일입니다.

| 결과 | Fence를 가진 쪽 | Application의 책임 |
| --- | --- | --- |
| 등록 성공: 반환값 `0`, 유효한 Fence | Buffer | 넘긴 Fence를 따로 닫지 않고, Request가 완료될 때까지 Buffer를 유지합니다. |
| 등록 실패: 음수 반환값 | 이름 있는 Variable로 보관했다면 호출자 | Fence를 다시 사용하거나 닫습니다. |
| 신호 도착 | Library가 Buffer에서 꺼내 닫음 | 그 Fence를 회수하거나 닫지 않습니다. |
| Timeout | 신호가 오지 않은 Fence는 Buffer에 남음 | Request 완료 뒤에 회수하고 처리 방법을 정합니다. |

모든 신호가 도착하는 상황을 시험하면, Request가 완료되고 `releaseFence()`가 null을 반환하는 결과를 기대합니다.

다만 Buffer 하나에서 null이 반환되었다는 것만으로 모든 신호가 도착했다고 판단해서는 안 됩니다. 일부 신호만 도착해 Request가 취소된 경우에도 신호를 받은 Buffer에서는 null이 반환됩니다.

### 등록 실패나 무효 Fence의 호출자 잔류

std::move()는 C++에서 이동을 허용하는 표현이지만 그 자체로 이동하지는 않습니다. 이름 있는 Fence Variable을 넘겼다면 등록 실패 뒤에도 호출자가 그 Fence를 갖고 있습니다. 등록에 성공해도 Fence가 유효하지 않으면 이동하지 않으므로 반환값과 Fence의 유효성을 함께 확인합니다.

반환값이 `0`이어도 Fence가 null이거나 유효하지 않으면 Buffer로 옮겨지지 않습니다.

## 등록 반환값에 따른 소유권 계약

등록 호출에서 Fence의 소유권, 곧 Fence를 정리할 책임이 옮겨지는 조건을 설명합니다.

Request::addBuffer()가 성공하고 Fence도 유효할 때만 Buffer가 Fence를 맡습니다. 실패하면 호출자는 보관한 Fence를 다시 사용하거나 정리할 수 있습니다.

### Fence 전달과 Buffer Pointer의 계약 조건

Application을 연동할 때 지킬 규칙에는 다음 조건을 적는 것을 권장합니다. 아래의 Stream은 카메라가 영상을 내보내는 출력 하나를 뜻하고, Pointer는 Object를 가리키는 값을 뜻합니다.

- 호출자는 Fence를 이름 있는 Variable에 보관한 뒤 넘깁니다.
- 호출자는 반환값을 확인하고, Variable이 비었는지도 확인합니다.
- Buffer Pointer는 null이 아니어야 합니다. 구현은 Buffer가 null인지 검사하지 않습니다.

### -EINVAL과 -EEXIST의 거절 조건

`-EINVAL`은 Stream Pointer가 null인 경우입니다. 구현은 Stream이 null인지만 검사합니다.

`-EEXIST`는 이미 있는 것 때문에 등록을 거절했다는 값입니다. Buffer에 이전 Fence가 남았거나, 같은 Stream에 Buffer가 이미 있는 경우에 반환됩니다.

### 이동되지 않은 임시 Fence의 파괴

임시 Fence는 이름 있는 Variable에 담지 않고 호출 자리에서 바로 만든 Fence입니다. 임시 Fence가 이동하지 않으면 그 호출 문장이 끝날 때 파괴되고, Fence가 가진 fd가 유효했다면 함께 닫힙니다.

호출자는 그 Fence를 다시 얻을 수 없습니다.

### 등록 결과와 전달 형태별 Fence 책임

Fence의 책임자는 반환값과 전달 형태에 따라 갈립니다.

```mermaid
flowchart TB
  v1["Application · Fence 등록 요청"]
  v2["Buffer · Fence 소유"]
  v3["Application · Fence 유지"]
  v4["임시 Object · 파괴와 fd 닫힘"]
  v1 -->|"등록 성공"| v2
  v1 -->|"실패, 이름 보관"| v3
  v1 -->|"실패, 임시 전달"| v4
```

### fd 번호에 한정된 Fence 유효성 검사

여기서 "유효하다"는 fd 번호가 0 이상이라는 뜻일 뿐입니다. 이 검사는 fd의 실제 열림 상태와 Fence로 쓸 수 있는 종류를 확인하지 않습니다.

따라서 Fence를 생성하는 쪽은 열려 있고 Fence로 쓸 수 있는 fd를 넘기도록 보장해야 합니다.

## 신호 대기와 Timeout의 적용 범위

`300ms` 시간 제한이 적용되는 구간과 적용되지 않는 구간을 설명합니다.

Request를 카메라에 넣으면 Library는 장치에 제출하기 전에 Buffer의 Fence 신호를 기다립니다. 장치에 제출한다는 것은 Request를 카메라 장치에 넘겨 촬영에 쓰게 하는 일입니다.

Pipeline Handler는 장치 종류마다 다른 처리를 맡는 Library의 담당자입니다. Pipeline Handler는 이 대기에 `300ms`를 적용합니다.

정상이라면 제한 시간 안에 모든 신호가 도착하고, Request는 장치에 제출할 대상이 됩니다.

아래 표는 왼쪽 열의 항목별로 타이머가 동작하는 방식을 보여 줍니다. Queue는 Request가 처리 차례를 기다리는 목록입니다.

| 항목 | 동작 |
| --- | --- |
| 시작 시점 | Request가 Queue에 들어와 대기 준비를 시작할 때입니다. |
| 적용 단위 | Fence마다가 아니라 Request 하나에 타이머 하나입니다. |
| 일부 신호 도착 | 타이머를 다시 시작하지 않습니다. |
| Fence가 없는 Request | 타이머 없이 바로 준비를 마칩니다. |

### 신호 도착 여부에 따른 장치 제출과 Request 취소

Request 하나의 타이머가 모든 Fence의 대기를 제한합니다.

```mermaid
flowchart TB
  v1["Library · Fence 대기 시작"]
  v2["Library · 장치 제출 대상"]
  v3["Library · Request 취소 처리"]
  v1 -->|"모든 신호 도착"| v2
  v1 -->|"일부 신호 없음"| v3
```

### 300ms Fence 대기 상한의 적용 한계

`300ms`는 Fence 대기의 상한입니다. 장치의 촬영 시간이나 Request 완료 Callback까지의 시간을 제한하지 않습니다.

완료 Callback은 Request를 넣은 순서를 따릅니다. 따라서 만료 시점보다 늦게 올 수 있습니다.

Library는 Fence의 fd를 읽을 수 있다는 알림이 생겼는지를 보고 신호를 판단합니다. Fence의 오류 상태를 따로 조회하는 처리는 없습니다.

신호를 만드는 쪽은 제한 시간 안에 신호가 도착하도록 책임져야 합니다.

## 일부 신호와 만료의 관측 결과

일부 신호만 도착했을 때 Request와 Buffer가 어떤 상태로 완료되는지 설명합니다.

Stream 두 개의 Buffer A와 B에 각각 Fence를 붙인 Request를 예로 듭니다. A의 신호는 `300ms` 안에 도착하고 B의 신호는 도착하지 않는 경우입니다.

이 경우 Request 전체는 취소 상태를 뜻하는 `RequestCancelled`로 완료됩니다. A는 신호를 받았어도 장치에 제출되기 전이므로 함께 취소됩니다. Fence가 없는 Buffer가 Request에 더 있어도 마찬가지입니다.

아래 표의 왼쪽 열은 관측할 항목이고, 나머지 두 열은 Buffer별 결과입니다.

| 관측 항목 | Buffer A | Buffer B |
| --- | --- | --- |
| Fence | 신호 시점에 닫힘 | Buffer에 남음 |
| Buffer 결과 | 취소 | 취소 |
| 완료 뒤 `releaseFence()` | null | 남은 Fence |

### 두 Buffer의 서로 다른 Fence 상태

두 Buffer는 함께 취소되지만 남은 Fence는 다릅니다.

A와 B가 같은 Request에 속하고 각각 유효한 Fence를 가진 경우를 봅니다. A의 신호를 알림으로 처리해 Fence가 해제된 뒤에도 B가 기다리고 있다면, 준비 타이머 300ms가 만료될 때 두 Buffer가 함께 취소됩니다. Request 완료 뒤 A의 회수 결과는 null이고 B의 Fence는 회수할 수 있습니다. 아래 그림도 이 조건을 전제로 합니다.

```mermaid
flowchart TB
  v1["Library · A Fence 닫기"]
  v2["Library · 두 Buffer 취소"]
  v3["Application · A 회수 결과 null"]
  v4["Application · B Fence 회수"]
  v1 -->|"300ms 만료"| v2
  v2 -->|"Buffer A 확인"| v3
  v2 -->|"Buffer B 확인"| v4
```

### Fence 신호와 Buffer·Request 완료의 구분

Fence 신호는 Buffer 완료가 아닙니다. 신호는 장치에 제출할 준비 조건 하나를 채운 것입니다.

Library는 Buffer 하나의 처리가 끝나면 Buffer 완료 알림을 보냅니다. 이 알림이 먼저 올 때에는 Request가 아직 처리 중 상태인 `RequestPending`일 수 있습니다.

따라서 Request 완료 Callback이 호출된 뒤 Fence를 회수하기로 정합니다.

### 카메라 정지 취소 시의 미신호 Fence 잔류

카메라를 정지해 대기 Request가 취소될 때에도 신호가 오지 않은 Fence는 Buffer에 남습니다. 따라서 회수 절차는 Timeout에만 두지 말고 취소 처리에도 두어야 합니다.

## 남은 Fence의 회수와 재등록 조건

취소된 Request의 Buffer를 다음 촬영에 다시 쓰기 위한 조건을 설명합니다.

Library는 신호가 오지 않은 Fence를 닫지 않고 Buffer에 남깁니다. 남은 Fence를 어떻게 처리할지는 Application이 결정합니다.

### 회수와 재등록의 순서

1. Request 완료 Callback에서 취소 상태를 확인합니다.
2. Buffer Pointer를 따로 보관합니다.
3. 각 Buffer에 `releaseFence()`를 호출합니다. null이 아니면 그 Fence의 책임이 호출자에게 넘어옵니다.
4. 앞선 작업이 끝났는지 확인하거나, 같은 Fence를 다음 등록에 다시 넘길지 정합니다.
5. 해당 Stream이 비어 있는 Request에 Buffer를 추가하고 반환값을 확인합니다. 정상이라면 `0`이 반환됩니다.

### 남은 Fence의 책임 이동

회수는 책임 이동이며 Memory 사용의 안전 확인은 별도 단계입니다.

```mermaid
flowchart TB
  v1["Application · 취소 완료 확인"]
  v2["Application · releaseFence 회수"]
  v3["Application · 처리 방법 결정"]
  v4["Application · 빈 Request에 재등록"]
  v1 -->|"완료 뒤"| v2
  v2 -->|"소유권 확보"| v3
  v3 -->|"대기 방법 확정"| v4
```

### 회수, 닫기, 안전 확인의 차이

세 동작은 서로 다릅니다. 아래 표는 각 동작이 뜻하는 범위를 보여 줍니다.

| 동작 | 의미 |
| --- | --- |
| 회수 | 책임이 Buffer에서 호출자로 옮겨집니다. fd는 열린 채입니다. |
| 닫기 | 호출자의 fd를 정리합니다. 신호를 보내는 동작이 아닙니다. |
| 안전 확인 | 앞선 작업이 Buffer 사용을 끝냈는지 판단합니다. |

회수했거나 닫았다고 해서 Memory를 써도 안전한 것은 아닙니다. 신호가 오지 않았다면 앞선 작업이 아직 Buffer를 사용하고 있을 수 있습니다.

### -EEXIST로 거절되는 재등록 조건

재등록이 -EEXIST로 거절되면 Buffer에 이전 Fence가 남아 있는지 확인합니다. 회수한 뒤에도 같은 Stream에 Buffer가 이미 등록된 Request라면 같은 오류가 반환됩니다.

### Fence 사용 Request의 재사용 조건

`reuse()`는 Request를 새로 만들지 않고 다시 쓸 수 있게 초기화합니다. Fence를 쓰는 Request는 Buffer를 비우는 기본 `reuse()`를 사용하거나 Request를 새로 만듭니다.

`ReuseBuffers`는 앞서 넣은 Buffer를 유지한 채 Request를 다시 쓰는 선택값입니다. 이 방식은 Fence 검사를 거치지 않으므로 사용하지 않기로 약속합니다.
