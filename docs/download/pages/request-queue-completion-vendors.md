# Request 처리와 중지·복구

검토용 문서

중지 직후 다시 시작했더니 돌려받은 Request 하나가 또 취소되는 일이 생길 수 있습니다. 완료 통지는 그 Request의 처리가 끝났다는 뜻일 뿐이며, Fence 회수까지 끝났다는 뜻은 아닙니다.

<details open>
<summary>이 문서의 용어: Request, Fence, Stream, UVC 외 8개</summary>

- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **Fence**: Fence는 앞선 작업이 끝났는지 알 수 있도록 준비 신호를 File Descriptor로 감싼 Object입니다. Buffer에 기존 Fence가 남아 있으면 Request::addBuffer()가 -EEXIST를 반환할 수 있습니다. Buffer를 다시 등록할 때 남아 있는 Fence를 확인하세요.
- **Stream**: Stream은 카메라가 영상을 내보내는 출력 하나를 나타내는 Object입니다. Request는 이 출력에 사용할 Buffer와 Control 값을 담는 별도의 작업 단위입니다. 둘의 역할을 구분해 보세요.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **FrameMetadata**: FrameMetadata에는 Buffer의 완료 상태와 순번, 시각, Plane별 사용 Byte가 담깁니다. Request의 상태만 보고 Frame이 유효하다고 판단하지 말고 FrameMetadata의 상태도 확인하세요.
- **CameraManager**: 프로그램이 libcamera에서 카메라를 찾고 목록을 관리할 때 사용하는 창구이며, 전용 Thread에서 동작합니다. 초기화가 성공해도 카메라 목록은 비어 있을 수 있으므로, 빈 목록이 나왔다면 장치 매칭과 카메라 등록 과정을 확인하세요.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **Event Loop**: Event Loop는 Thread에 도착한 Event와 Message를 반복해서 꺼내 처리합니다. Event Loop가 실행되지 않으면 그 Thread에 맡긴 지연 삭제도 자동으로 처리되지 않습니다. 따라서 종료 순서를 확인하세요.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **EACCES**: Camera::queueRequest는 카메라가 Running 상태가 아니면 Request를 Queue에 넣지 않고 -EACCES를 반환합니다. 다만 연결이 끊겼는지를 상태보다 먼저 확인하므로, 연결이 끊긴 카메라에는 -ENODEV를 반환합니다.
- **ENODEV**: Camera::queueRequest에서 -ENODEV는 카메라 연결이 끊어졌을 때 반환되는 오류입니다. 연결 상태를 Running 상태보다 먼저 확인하므로, 이 오류를 받았다면 먼저 카메라 연결을 살펴보세요.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

Application은 Camera::queueRequest()로 제출하고 requestCompleted로 결과를 받으며, 반환값 0은 접수 성공이므로 Request 상태와 Frame 상태를 따로 확인해야 합니다. 완료 통지는 접수 순서를 따르고, stop() 뒤에는 접수한 Request별 통지와 Buffer에 남은 Fence를 대조한 다음 Request를 다시 준비해 주십시오. 자체 작업 Queue를 쓰는 제품은 촬영 회차를 함께 보관해 이전 회차의 늦은 재제출을 막는 방식을 권장합니다. 설정 전환에 실패했다면 선택한 설정의 configure()가 0을 반환한 뒤 새 Stream, Buffer, Request를 준비하고 start()까지 성공한 다음에 제출하는 것을 제품의 재개 기준으로 삼으십시오.

[UVC의 한 Frame Request와 완료 · Request](https://ttolsun.github.io/libcamera-sdd/index.html#fig-frame) · [다섯 번째 등록을 판단하는 조건](#d1-fig-vendors-capacity)

[Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) · [Request 취소와 재사용](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html) · [재설정 실패](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-developers.html)

## Buffer와 설정을 묶은 Request

가정한 로그에는 A 접수와 B 접수 뒤에 B Buffer 완료와 A Buffer 완료가 나타납니다. Request 완료 신호의 발신 기록은 A 다음 B입니다.

Request는 Frame에 사용할 Buffer와 촬영 설정인 Control을 묶습니다. 결과 정보인 Metadata도 Request에 연결되며 지원하지 않는 Control은 넣지 않아야 합니다.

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

## 접수 순서를 따르는 완료 Signal

접수는 Camera::queueRequest()가 처리를 예약하는 단계이며 장치 제출은 준비된 Request를 장치에 전달하는 단계입니다. Buffer가 완료된 뒤에도 Pipeline이 Request를 따로 완료해야 합니다. 먼저 접수된 Request A가 대기 중일 때 나중 Request B가 먼저 완료되어도 B의 Request 완료 신호는 보류됩니다.

### B가 먼저 끝난 경우의 발신 기록

한 카메라에서 Fence 없이 A와 B를 차례로 접수하고 장치에 제출했다고 가정합니다. B의 Buffer와 Request 상태가 먼저 완료되어도 Request 완료 신호는 A 다음 B 순서로 발신됩니다.

[B가 먼저 끝난 경우의 Request 완료 신호 발신 그림](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#fig-developers-order)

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

## 용량과 통지 순서의 시험 판정

동시 Request 수는 필요한 조건에서 장치에 실제로 등록되어 처리되는 수로 정합니다. 완료 순서는 같은 카메라에서 requestCompleted를 보내는 순서로 따로 정하고 Callback이 실행된 시각과 혼동하지 않습니다.

CameraManager Thread에서 완료 Signal을 보냅니다. 기본 연결에서 Object에 연결한 Slot은 같은 Thread에 있으면 즉시 실행되고, 다른 Thread에 있으면 수신 Object의 Event Loop에서 실행됩니다. 따라서 비동기 전달에 쓰는 Pointer와 참조의 유효 기간을 확보해야 합니다.

CameraManager Thread에서 실행되는 Callback은 오래 막지 않아야 합니다. 아래 시험은 제품에서 정한 수량과 순서를 입증한 경우에만 통과로 판정합니다. 조건을 만들거나 발신 기록을 확인할 수 없으면 판정을 보류합니다.

| 입력 | 관찰 | 판단 |
| --- | --- | --- |
| 요구된 수의 Request를 유효한 Buffer와 함께 접수합니다. | 각 Request가 장치에 등록된 시각과 Buffer가 반환된 시각, Frame 상태를 기록하여 동시에 등록된 Request 수와 처리 결과를 확인합니다. | 요구 수만큼 동시에 장치에 등록된 Request가 처리되고 제품이 정한 유효 Frame 조건을 만족하면 통과합니다. |
| A와 B를 순서대로 제출하고 B를 먼저 완료하는 조건을 만듭니다. | Buffer 완료, Request 상태 확정, 완료 Signal 발신을 각각 기록합니다. | Request 완료 신호가 A 다음 B로 발신되면 순서 조건은 통과합니다. |
| 등록 실패를 일으키는 조건을 만듭니다. | 접수 반환값과 이후 Request 상태 및 완료 Signal을 기록합니다. | 접수 성공 뒤 실패가 취소와 완료 통지로 드러나면 실패 처리 조건은 통과합니다. |
| 역순 완료나 필요한 부하 조건을 만들지 못합니다. | 해당 조건의 발신 기록이 없습니다. | 관찰하지 못한 요구는 보류합니다. |

## 즉시 재시작의 예상과 관찰 결과

한 카메라에서 Request A와 B는 장치에 들어가 있고, Request C는 Buffer를 써도 된다는 신호인 Fence를 기다린다고 가정해 보겠습니다. 사용자는 중지를 누른 직후 다시 시작을 누르고, 제품은 돌려받은 Request를 그대로 재사용합니다.

세 Request가 모두 돌아왔으니 같은 상태라고 예상하기 쉽습니다. 그러나 취소 통지는 Request 처리가 끝났다는 뜻이며, 다시 제출할 준비가 끝났다는 뜻은 아닙니다.

| 확인 대상 | 흔한 예상 | 실제 판단 기준 |
| --- | --- | --- |
| 중지 호출의 반환 | 장치 정지 성공 | 장치 오류 기록의 별도 확인 |
| 취소 통지 | 즉시 재사용 가능 | Request 초기화와 Fence 회수의 확인 |
| 다시 시작 | 이전 Request의 자동 복귀 | 제품의 명시적인 재제출 |

## 중지 직후의 회수 누락 판정

Request를 회수했는지 판단할 때는 제출에 성공한 Request마다 완료 통지인 requestCompleted가 한 번씩 왔는지 확인하는 것이 좋습니다. 누락과 중복을 구분하려면 접수 건수와 통지 건수뿐 아니라 제품이 붙인 Request 식별값도 하나씩 대조해야 합니다.

queueRequest Function이 즉시 오류를 반환하면 해당 Request는 접수되지 않습니다. 따라서 이 Request는 완료 통지를 기다리는 목록에서 빼야 합니다. 반면 queueRequest가 0을 반환한 Request는 이후 장치 등록에 실패하더라도 취소 통지를 확인할 대상으로 남깁니다.

### 세 Request의 회수 결과 차이

셋째 Request의 Buffer에 연결된 Fence에 아직 신호가 오지 않았다고 가정해 보겠습니다. Buffer의 사용 가능 여부를 알리는 이 Fence는 Request를 초기화해도 사라지지 않습니다. Buffer 연결을 유지한 채 다시 제출하면 남은 Fence를 또 기다리고, 준비 제한 시간 안에 신호가 오지 않으면 다시 취소됩니다. 따라서 통지 회수와 Fence 회수를 별도의 합격 항목으로 두어야 합니다.

```mermaid
flowchart TB
  v1["중지 전 · 서로 다른 대기 위치 · A와 B는 장치에 있고 C는 Fence를 기다립니다."]
  v2["장치 정지 · A와 B의 취소 회수 · 장치에 있던 Buffer가 취소 상태로 처리되고 두 Request의 통지가 전달됩니다."]
  v1 --> v2
  v3["대기 정리 · C의 취소 회수 · 장치에 넣지 않은 C도 취소 통지를 받지만 Buffer의 Fence는 남습니다."]
  v2 --> v3
  v4["회수 판정 · 통지와 Fence의 분리 확인 · 세 통지를 확인하고 C의 Fence를 회수한 뒤, 앞선 Buffer 사용이 끝났는지도 확인해야 재사용할 수 있습니다."]
  v3 --> v4
```

## 늦은 후속 처리가 섞이는 반복 재시작

제품이 완료 통지의 후속 작업을 자체 작업 Queue에 넘기는 구조라면, 이전 촬영의 작업이 다시 시작한 뒤에 실행될 수 있습니다. 이때 카메라는 실행 중이므로 올바르게 초기화된 이전 Request가 새 촬영에 접수될 수 있습니다.

중지 뒤 순번은 0으로 돌아가므로 순번만으로 촬영 회차를 구분하면 안 됩니다. 제품이 시작할 때마다 회차 번호를 정하고, Request를 제출할 때의 회차를 그 Request와 함께 보관하는 정책을 검토해 보세요. 후속 작업은 재제출 직전에 보관한 회차를 현재 값과 비교하고, 다르면 재제출하지 않습니다. 늦은 작업이 실행될 때 회차를 새로 기록하면 이전 Request를 가려낼 수 없습니다.

### 이전 회차 작업의 두 가지 처리

```mermaid
flowchart TB
  v1["중지 중 · 후속 작업의 보관 · 완료 통지를 받은 제품이 Request의 재제출 작업을 자체 Queue에 둡니다."]
  v2["재시작 · 새 촬영 회차의 시작 · 카메라가 다시 실행 중 상태가 됩니다."]
  v1 --> v2
  v3["회차 없음 · 이전 작업의 재제출 · 다른 접수 조건을 만족하면 이전 Request가 새 촬영에 섞일 수 있습니다."]
  v2 --> v3
  v4["회차 확인 · 이전 작업의 폐기 · 제품이 회차 불일치를 확인하고 재제출 없이 자원을 회수합니다."]
  v2 --> v4
```

## 실패 화면 뒤에 남는 판단

사용자가 미리보기 A를 멈추고 설정 B를 선택했는데 전환이 실패했다고 가정합니다. 화면을 A로 되돌리면 된다고 생각하기 쉽지만, 실패 반환은 장치가 A 설정으로 돌아갔다는 뜻이 아닙니다.

공개 계약에서 Stream의 유효 기간은 다음 configure() 또는 release() 호출까지이며, 성공한 호출로 한정하지 않습니다. 따라서 실패한 뒤에도 A의 Stream과 Request를 계속 사용할 수 있다고 약속해서는 안 됩니다. 여기서 Stream은 영상 출력 흐름을, Request는 Buffer와 설정을 묶어 촬영을 요청하는 Object를 뜻합니다.

## Request 재개를 허용하는 시점

제품의 재개 조건은 이전 Request가 거절되는지가 아니라 새 설정이 확정되었는지로 정하세요. 이전 Object가 내부 검사를 통과할 수 있더라도 크기와 Format, 장치 상태까지 맞는다는 증거는 아닙니다.

### 전환 실패 뒤의 제품 복구 분기

제품은 A로 돌아갈지 B를 다시 시도할지 먼저 정해야 합니다. Camera가 연결되어 있고 A의 중지가 끝났다면, 어느 쪽이든 새 configure()가 0을 반환한 후 그 결과에 맞춰 Stream, Buffer, Request를 다시 준비하고 시작하기를 권합니다. Request는 start()도 0을 반환한 뒤에만 제출합니다. 결과 영상은 선택한 설정의 크기와 Format에 대조합니다. 이는 Library가 모두 강제하는 동작이 아니라 제품 정책 제안입니다.

```mermaid
flowchart TB
  v1["중지 · A 촬영 종료 · stop()의 반환값과 이전 Request의 회수 결과를 확인합니다."]
  v2["전환 · B 적용 실패 · configure()의 오류를 기록하고 촬영 재개를 보류합니다."]
  v1 --> v2
  v3["성공 · 새 Object 준비 · A 또는 B 가운데 선택한 설정의 configure()가 0이면 그 결과의 Stream으로 Buffer와 Request를 준비하고, start()가 0을 반환한 뒤 제출합니다."]
  v2 --> v3
  v4["실패 · 촬영 중단 유지 · 선택한 설정의 configure()나 그 뒤의 start()가 실패하면 제출하지 않고 장애 대응 절차로 넘깁니다."]
  v2 --> v4
```

## 실장치를 보호하는 시험 진행

설정 실패를 유도하는 시험과 이전 Request를 잘못 사용하는 시험을 분리하세요. 실장치에서는 이전 Buffer나 Request를 다시 제출하지 않습니다. 이 반례는 Hardware에 도달하지 않는 시험 대역에서 확인합니다.

재검증 거절과 장치 적용 실패는 아래 그림의 순서로 시험합니다. 상태 거절은 A를 중지하기 전에 configure()를 호출하는 별도 시험이며, -EACCES를 확인한 뒤 A를 중지하고 마칩니다. 장치 분리도 별도 시험으로 두고, configure()의 -ENODEV를 확인하면 같은 Camera로 재설정을 시도하지 않고 중단으로 판정합니다. 첫 설정의 장치 적용 실패와 성공 이력이 있는 Camera의 재설정 실패도 따로 확인하며, 실패 주입 방법과 장치 보호 조건은 대상 제품에서 먼저 승인합니다.

### 보호 조건을 갖춘 시험의 진행

```mermaid
flowchart TB
  v1["준비 · 중단 조건 확정 · 장치 보호 조건과 기록 항목을 정한 뒤 시험을 시작합니다."]
  v2["기준 · A 정상 촬영 · A의 Request 완료와 영상 Format을 기준값으로 남깁니다."]
  v1 --> v2
  v3["실패 · B 전환 실패 유도 · A를 중지하고 선택한 실패 지점 하나를 적용한 뒤 반환값을 확인합니다."]
  v2 --> v3
  v4["복구 · 새 설정 적용 · configure()가 0일 때만 새 Object를 준비하고, start()가 0을 반환한 뒤 새 Request를 제출합니다."]
  v3 --> v4
  v5["확인 · 새 촬영 판정 · 새 Request의 완료 상태와 영상 크기 및 Format을 대조합니다."]
  v4 --> v5
```
