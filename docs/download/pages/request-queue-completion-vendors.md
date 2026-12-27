# 동시 Request 용량과 완료 통지 시험

검토용 문서

촬영 시험에서 Request 여러 개가 접수됐는데도 필요한 수만큼 동시에 처리되지 않을 수 있습니다. 접수 결과와 실제 장치 등록을 나누어 살펴보겠습니다.

<details open>
<summary>이 문서의 용어: Buffer, UVC, Request, FrameMetadata 외 4개</summary>

- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **FrameMetadata**: FrameMetadata에는 Buffer의 완료 상태와 순번, 시각, Plane별 사용 Byte가 담깁니다. Request의 상태만 보고 Frame이 유효하다고 판단하지 말고 FrameMetadata의 상태도 확인하세요.
- **CameraManager**: 프로그램이 libcamera에서 카메라를 찾고 목록을 관리할 때 사용하는 창구이며, 전용 Thread에서 동작합니다. 초기화가 성공해도 카메라 목록은 비어 있을 수 있으므로, 빈 목록이 나왔다면 장치 매칭과 카메라 등록 과정을 확인하세요.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **Event Loop**: Event Loop는 Thread에 도착한 Event와 Message를 반복해서 꺼내 처리합니다. Event Loop가 실행되지 않으면 그 Thread에 맡긴 지연 삭제도 자동으로 처리되지 않습니다. 따라서 종료 순서를 확인하세요.
- **DMA-BUF**: 장치와 Process가 File Descriptor를 통해 같은 Memory를 공유할 수 있게 하는 Linux Buffer Object입니다. 장치가 만든 Buffer를 내보내는 경우와 이미 있는 DMA-BUF를 가져오는 경우를 구분해 확인하세요.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

장치에 사용할 Buffer 자리가 네 개라고 가정해 보겠습니다. 네 자리가 모두 찬 동안 다섯 번째 등록을 시도하면 빈 자리가 없어 실패합니다. UVC에서는 이 실패로 Request가 취소됩니다. 같은 Request를 다시 쓰려면 완료 후 재사용 절차가 필요합니다. Buffer가 반환되어 자리가 비면 새 등록을 시도할 수 있습니다. 접수 건수와 함께 등록 및 반환 기록을 확인해 실제로 관측된 동시 등록 수를 판단하세요. 그 기록만으로 최대 용량을 확정하지는 마세요.

**네 Buffer 자리가 모두 사용 중일 때 다섯 번째 Buffer를 등록하면 어떻게 될까요? 공통 Pipeline의 장치 Request 한도 32는 무엇을 보장할까요?**

[UVC의 한 Frame Request와 완료 · Request](https://ttolsun.github.io/libcamera-sdd/index.html#fig-frame) · [다섯 번째 등록을 판단하는 조건](#d1-fig-vendors-capacity)

[UVC Buffer 등록 실패가 취소와 완료 통지로 이어지는 경로](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#uvc)

## Buffer와 설정을 묶은 Request

가정한 로그에는 A와 B를 접수한 뒤 B의 Buffer가 먼저 완료되고 A의 Buffer가 나중에 완료된 기록이 나타납니다. Request 완료 Signal은 A 다음 B 순서로 발신된 것으로 기록되어 있습니다.

Request는 Frame에 사용할 Buffer와 촬영 설정인 Control을 묶습니다. 결과 정보인 Metadata도 Request에 연결되며 지원하지 않는 Control은 넣지 않아야 합니다.

## 접수 순서를 따르는 완료 Signal

접수는 Camera::queueRequest()가 처리를 예약하는 단계이며 장치 제출은 준비된 Request를 장치에 전달하는 단계입니다. Buffer가 완료된 뒤에도 Pipeline이 Request를 따로 완료해야 합니다. 먼저 접수된 Request A가 대기 중일 때 나중 Request B가 먼저 완료되어도 B의 Request 완료 Signal은 보류됩니다.

### B가 먼저 끝난 경우의 발신 기록

한 카메라에서 Fence 없이 A와 B를 차례로 접수하고 장치에 제출했다고 가정합니다. B의 Buffer와 Request 상태가 먼저 완료되어도 Request 완료 Signal은 A 다음 B 순서로 보냅니다.

[B가 먼저 끝난 경우의 Request 완료 Signal 발신 그림](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#fig-developers-order)

## Buffer 수와 Request 한도의 차이

Queue 깊이는 동시에 보관하거나 처리할 수 있는 Request 수이며 어느 Queue를 말하는지 함께 정해야 합니다. 카메라별 Queue에서는 준비되지 않은 선두 Request나 장치 제출 한도 때문에 뒤 Request도 기다릴 수 있습니다.

UVC 기본 구성의 Buffer 수 4와 공통 Pipeline의 장치 Request 한도 32는 서로 다른 자원입니다. Buffer 수가 곧 Request 한도가 되지는 않으며 실제 장치와 Driver가 32개 등록을 받아들인다는 뜻도 아닙니다.

예를 들어 Buffer 하나씩을 쓰는 네 Request가 등록된 채 네 Slot이 모두 사용 중이면 다섯 번째 Buffer는 빈 Slot을 얻지 못해 등록에 실패할 수 있습니다. Slot은 장치 Buffer를 추적하는 자리이며 실제 결과는 구성과 Driver 및 그때까지의 완료 여부에 따라 달라집니다.

### <a id="d1-fig-vendors-capacity"></a>다섯 번째 등록을 판단하는 조건

네 자리가 다섯 번째 등록 시도까지 모두 사용 중이면 빈 자리가 없어 등록이 실패할 수 있습니다. 공통 Pipeline의 장치 Request 한도 32는 실제 장치와 Driver가 Request 32개를 등록받는다는 뜻이 아닙니다. 실제 결과는 구성과 Driver, 그때까지의 완료 여부에 따라 달라집니다.

```mermaid
flowchart TB
  v1["시작 · Buffer 자리 준비 · 구성된 Buffer 수만큼 장치에 사용할 자리를 준비합니다."]
  v2["등록 · 네 Buffer 등록 · 네 Request의 Buffer가 모두 등록되어 자리를 차지합니다."]
  v1 --> v2
  v3["시도 · 다섯 번째 등록 · 빈 자리가 없으면 다섯 번째 Buffer 등록이 실패합니다."]
  v2 --> v3
  v4["결과 · 실패 Request 완료 · 공통 Pipeline이 Request를 취소하고 완료 통지를 처리합니다."]
  v3 --> v4
```

## 접수 성공 뒤 확인할 촬영 결과

Camera::queueRequest()의 반환값 0은 상위 검사와 접수가 성공했다는 뜻입니다. 장치 등록과 촬영의 성공은 별도로 확인해야 하며 상위 검사에서 거부된 Request는 Queue에 들어가지 않습니다.

UVC에서 Control을 처리하거나 빈 Buffer 자리를 확보하거나 장치에 등록하는 데 실패하면 공통 Pipeline이 Request를 취소하고 완료를 처리합니다. 앞선 Request가 아직 대기 중이면 완료 Signal을 보내는 시점도 늦어질 수 있습니다.

RequestComplete는 Request가 취소되지 않고 완료되었다는 상태이며 이미지가 유효하다는 보증은 아닙니다. FrameMetadata의 FrameSuccess는 유효한 Frame이고 FrameError는 데이터가 손상되었거나 유효하지 않은 상태입니다.

FrameStartup은 촬영에 성공했지만 화질 준비 단계여서 사용하지 않도록 권장되는 상태입니다. FrameCancelled에서는 상태를 제외한 FrameMetadata 필드가 유효하지 않고 Request는 RequestCancelled가 됩니다.

### 접수 이후 갈리는 두 결과

```mermaid
flowchart TB
  v1["접수 · Request 접수 · 상위 검사를 통과하면 Camera::queueRequest()가 0을 반환합니다."]
  v2["등록 · 장치 등록 성공 · 장치가 Buffer를 받아들이면 이후 Buffer 완료를 기다립니다."]
  v1 --> v2
  v3["등록 · 장치 등록 실패 · 등록 오류가 나면 공통 Pipeline이 Request를 취소합니다."]
  v1 --> v3
  v4["완료 · 결과 확인 · 완료 통지에서 Request 상태와 Frame 상태를 각각 확인합니다."]
  v2 --> v4
  v3 --> v4
```

## 용량과 통지 순서의 시험 판정

동시 Request 수는 필요한 조건에서 장치에 실제로 등록되어 처리되는 수로 정합니다. 완료 순서는 같은 카메라에서 requestCompleted를 보내는 순서로 따로 정하고 Callback이 실행된 시각과 혼동하지 않습니다.

CameraManager Thread에서 완료 Signal을 보냅니다. 기본 연결에서 Object에 연결한 Slot은 같은 Thread에 있으면 즉시 실행되고, 다른 Thread에 있으면 수신 Object의 Event Loop에서 실행됩니다. 따라서 비동기 전달에 쓰는 Pointer와 참조의 유효 기간을 확보해야 합니다.

CameraManager Thread에서 실행되는 Callback은 오래 막지 않아야 합니다. 아래 시험은 제품에서 정한 수량과 순서를 입증한 경우에만 통과로 판정합니다. 조건을 만들거나 발신 기록을 확인할 수 없으면 판정을 보류합니다.

| 입력 | 관찰 | 판단 |
| --- | --- | --- |
| 요구된 수의 Request를 유효한 Buffer와 함께 접수합니다. | 각 Request가 장치에 등록된 시각과 Buffer가 반환된 시각, Frame 상태를 기록하여 동시에 등록된 Request 수와 처리 결과를 확인합니다. | 요구 수만큼 동시에 장치에 등록된 Request가 처리되고 제품이 정한 유효 Frame 조건을 만족하면 통과합니다. |
| A와 B를 순서대로 제출하고 B를 먼저 완료하는 조건을 만듭니다. | Buffer 완료, Request 상태 확정, 완료 Signal 발신을 각각 기록합니다. | Request 완료 Signal을 A 다음 B 순서로 보내면 순서 조건은 통과합니다. |
| 등록 실패를 일으키는 조건을 만듭니다. | 접수 반환값과 이후 Request 상태 및 완료 Signal을 기록합니다. | 접수 성공 뒤 실패가 취소와 완료 통지로 드러나면 실패 처리 조건은 통과합니다. |
| 역순 완료나 필요한 부하 조건을 만들지 못합니다. | 해당 조건의 발신 기록이 없습니다. | 관찰하지 못한 요구는 보류합니다. |

## 실장치 시험과 Buffer 준비의 다음 단계

이 장의 역순 완료는 공통 완료 처리의 가정이며 UVC 장치에서 실측되거나 보장된 결과가 아닙니다. 실제 제품에서는 장치와 Driver를 포함한 구성으로 동시 Request 수와 통지 순서를 각각 시험해야 합니다.

Request와 Buffer를 준비하는 맥락은 7장에서 확인합니다. Fence의 소유권과 준비 조건은 8장에서 이어서 확인합니다.

[DMA-BUF 공급과 회수](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-vendors.html) · [Fence 책임 분담](https://ttolsun.github.io/libcamera-sdd/fence-ownership-vendors.html)
