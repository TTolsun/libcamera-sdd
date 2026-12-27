# Request 제출과 완료

검토용 문서

Application이 A와 B를 차례로 제출했는데 B의 영상이 먼저 준비될 수 있습니다. 그래도 Request 완료 Signal은 A를 건너뛰어 B부터 발신되지 않습니다.

<details open>
<summary>이 문서의 용어: Request, Stream, Callback, UVC 외 7개</summary>

- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **Stream**: Stream은 카메라가 영상을 내보내는 출력 하나를 나타내는 Object입니다. Request는 이 출력에 사용할 Buffer와 Control 값을 담는 별도의 작업 단위입니다. 둘의 역할을 구분해 보세요.
- **Callback**: 상태가 바뀌었을 때 호출하도록 미리 등록하는 Function입니다.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **CameraManager**: 프로그램이 libcamera에서 카메라를 찾고 목록을 관리할 때 사용하는 창구이며, 전용 Thread에서 동작합니다. 초기화가 성공해도 카메라 목록은 비어 있을 수 있으므로, 빈 목록이 나왔다면 장치 매칭과 카메라 등록 과정을 확인하세요.
- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.
- **FrameMetadata**: FrameMetadata에는 Buffer의 완료 상태와 순번, 시각, Plane별 사용 Byte가 담깁니다. Request의 상태만 보고 Frame이 유효하다고 판단하지 말고 FrameMetadata의 상태도 확인하세요.
- **Event Loop**: Event Loop는 Thread에 도착한 Event와 Message를 반복해서 꺼내 처리합니다. Event Loop가 실행되지 않으면 그 Thread에 맡긴 지연 삭제도 자동으로 처리되지 않습니다. 따라서 종료 순서를 확인하세요.
- **Fence**: Fence는 앞선 작업이 끝났는지 알 수 있도록 준비 신호를 File Descriptor로 감싼 Object입니다. Buffer에 기존 Fence가 남아 있으면 Request::addBuffer()가 -EEXIST를 반환할 수 있습니다. Buffer를 다시 등록할 때 남아 있는 Fence를 확인하세요.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

Request는 Stream별 Buffer와 촬영 설정을 묶은 작업 단위이며, Camera::queueRequest()의 0 반환은 접수를 뜻할 뿐 촬영 성공을 뜻하지 않습니다. 접수된 Request는 PipelineHandler::queueRequest()의 Queue에 들어가고 준비가 끝나면 장치별 queueRequestDevice()로 전달됩니다. completeBuffer()는 끝난 Buffer를 바로 알리지만, completeRequest()는 Queue 앞에서부터 상태가 확정된 Request만 순서대로 알립니다. 장치 처리와 순서 관리를 나누었으므로 Handler마다 완료 시점이 달라도 Application은 일정한 Signal 발신 순서를 따를 수 있지만, 서로 다른 Thread의 Callback 실행 순서까지 보장되지는 않습니다.

[UVC의 한 Frame Request와 완료 · Request](https://ttolsun.github.io/libcamera-sdd/index.html#fig-frame) · [B가 먼저 끝난 경우의 신호 발신](#d1-fig-developers-order)

[Request 처리와 복구](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html)

## Request에 담긴 Buffer와 접수 조건

Application이 같은 카메라에 A와 B를 차례로 접수한 뒤 B의 Buffer 완료를 먼저 관찰했다고 생각해 보겠습니다. A는 먼저 접수된 Request이고 B는 나중에 접수된 Request이며 각 Request에는 Buffer가 하나씩 있습니다.

Request는 Stream별 Buffer와 촬영 설정인 Control을 묶고 결과 정보인 Metadata를 보유합니다. 설정 목록인 ControlList에는 카메라가 지원하는 Control만 넣어야 하며 지원하지 않는 항목을 추가하면 동작이 정의되지 않습니다.

Camera::queueRequest를 처음 열어 보세요. 카메라가 Running 상태가 아니거나 연결이 끊긴 경우, Request가 다른 카메라에 속하거나 Pending이 아닌 경우, Control 목록이 유효하지 않거나, Buffer가 없거나, 비활성 Stream을 사용하는 경우에는 접수가 거절됩니다.

## Buffer 완료와 순서대로 발신되는 Request 완료

접수 성공은 Camera::queueRequest가 0을 반환했다는 뜻이며 장치 등록이나 촬영 성공을 보장하지 않습니다. 아래 그림의 submit은 이 접수가 아니라 장치 제출을 뜻합니다.

PipelineHandler::completeBuffer는 bufferCompleted를 보낸 뒤 Buffer를 미완료 집합에서 제거합니다. 따라서 같은 Thread에서 즉시 실행되는 Callback은 Signal을 보낸 시점에 해당 Buffer가 아직 미완료 집합에 있고 Request도 Pending인 상태를 볼 수 있습니다.

마지막 Buffer가 끝나도 Request는 자동으로 완료되지 않습니다. PipelineHandler::completeRequest가 B의 상태를 먼저 확정해도 앞의 A가 Pending이면 B의 requestCompleted를 보내지 않고 기다립니다.

A의 상태도 확정되면 completeRequest는 Queue 선두부터 A와 B의 신호를 보내고 기다리는 Request의 제출을 다시 시도합니다. 이는 신호를 보내는 순서이며, 서로 다른 Thread에서 실행되는 Callback의 순서나 화면 로그의 표시 순서를 보장하지 않습니다.

### <a id="d1-fig-developers-order"></a>B가 먼저 끝난 경우의 신호 발신

A와 B가 각각 Buffer 하나를 가지고 Fence 없이 순서대로 접수되고 장치에 제출되었다고 가정합니다. B의 Buffer가 먼저 끝나고 completeRequest도 B부터 호출되더라도 Request 완료 신호는 A 다음 B 순서로 발신됩니다.

```mermaid
flowchart TB
  v1["A · 장치 제출 (submit) · A를 먼저 장치에 전달합니다."]
  v2["B · 장치 제출 (submit) · B를 다음으로 장치에 전달합니다."]
  v1 --> v2
  v3["B · 처리 완료 · Buffer를 알리고 상태를 확정하나 통지는 보류합니다."]
  v2 --> v3
  v4["A · 처리 완료 · Buffer를 알리고 Request 상태를 확정합니다."]
  v3 --> v4
  v5["A · 완료 Signal 발신 · A의 Request 완료 신호를 발신합니다."]
  v4 --> v5
  v6["B · 완료 Signal 발신 · B의 Request 완료 신호를 발신합니다."]
  v5 --> v6
```

## 선두 Request의 준비와 제출 Queue

접수된 Request Pointer는 CameraManager Thread의 PipelineHandler::queueRequest로 전달됩니다. Application은 완료 통지를 처리할 때까지 Request와 관련 Buffer가 유효하도록 수명을 관리해야 합니다.

waitingRequests\_는 준비가 덜 되었거나 장치 Request 한도 때문에 기다리는 Request를 추적합니다. prepared Signal은 PipelineHandler::doQueueRequests에 연결되며 Fence가 없는 A와 B는 준비가 즉시 끝납니다.

앞 Request의 준비가 끝나지 않았거나 장치 Request 한도에 도달하면 제출이 멈춥니다. 뒤 Request가 준비되어도 같은 카메라의 Queue 선두를 추월하지 못합니다.

장치 제출을 시도하기 직전에 Request를 Camera::Private의 queuedRequests\_에 추가합니다. Request 상태가 확정되어도 앞 Request가 Pending이면 완료 Signal을 보낼 때까지 이 목록에 남으며, 장치 Request 한도에도 포함됩니다. 준비나 등록에 실패한 Request도 완료 처리를 위해 이 목록에 들어갈 수 있습니다.

### 접수된 Request가 제출에 이르는 길

```mermaid
flowchart TB
  v1["접수 · 접수 예약 · Camera::queueRequest가 검사 후 처리 호출을 예약합니다."]
  v2["준비 · Queue 진입 · PipelineHandler::queueRequest가 A를 Queue에 넣고 준비합니다."]
  v1 --> v2
  v3["Signal · 준비 완료 · prepared Signal이 제출 처리를 깨웁니다."]
  v2 --> v3
  v4["제출 · 장치 전달 · doQueueRequests가 선두 A를 꺼내 장치 등록을 시도합니다."]
  v3 --> v4
```

## UVC Buffer 등록과 오류 전파

공통 Pipeline의 기본 장치 Request 한도는 32이고 UVC도 이 값을 사용합니다. UVC의 기본 Buffer 수 4는 별도 자원입니다. 시작할 때 설정된 Buffer 수를 기준으로 V4L2 Buffer를 가져올 준비를 하므로, 이 한도가 실제 장치에 Request 32개를 등록할 수 있다는 뜻은 아닙니다.

PipelineHandlerUVC::queueRequestDevice는 Stream Buffer를 찾고 Control을 처리한 뒤 V4L2VideoDevice::queueBuffer를 호출합니다. 빈 V4L2 Cache Slot이 없거나 Control 처리 또는 VIDIOC_QBUF가 실패하면 오류가 UVC를 거쳐 공통 Pipeline으로 반환됩니다.

이미 상위 접수가 성공한 뒤 등록에 실패하면 공통 코드가 cancelRequest를 호출해 남은 Buffer를 취소하고 완료를 처리합니다. 처음부터 Camera::queueRequest가 거절한 Request와 다르며 앞 Request가 Pending이면 Request 완료 신호 발신은 기다립니다.

UVC는 video\_의 bufferReady Signal을 UVCCameraData::imageBufferReady에 연결합니다. Buffer가 정상적으로 준비되면 V4L2VideoDevice::bufferAvailable이 Buffer를 꺼내 이 Signal을 보냅니다. imageBufferReady는 Buffer의 timestamp를 SensorTimestamp에 기록하고 completeBuffer와 completeRequest를 순서대로 호출합니다.

### UVC 장치 등록의 두 결과

```mermaid
flowchart TB
  v1["시도 · Buffer 등록 시도 · UVC가 Buffer와 Control을 확인하고 queueBuffer로 등록을 시도합니다."]
  v2["성공 · 장치 등록 성공 · VIDIOC_QBUF가 성공하면 장치가 Buffer를 보유하고 완료를 기다립니다."]
  v1 --> v2
  v3["실패 · 오류 전파와 취소 · Slot 확보나 VIDIOC_QBUF가 실패하면 오류가 공통 Pipeline에 반환됩니다. 남은 Buffer를 취소하고 Request를 완료 처리합니다. 앞선 Request가 Pending이면 완료 Signal 발신은 기다립니다."]
  v1 --> v3
```

## Request 상태와 Frame 유효성의 구분

RequestComplete는 Request 처리가 끝났다는 상태이며 이미지 데이터가 유효하다는 보장은 아닙니다. 취소된 Buffer가 있으면 Request는 RequestCancelled가 되므로 Request 상태와 FrameMetadata의 상태를 각각 확인해야 합니다.

FrameMetadata::FrameSuccess는 유효한 Frame을 뜻합니다. FrameError에서는 데이터가 손상되거나 유효하지 않을 수 있고 sequence와 timestamp만 유효하며, FrameCancelled에서는 status를 제외한 필드가 유효하지 않습니다.

FrameStartup은 Capture에 성공했지만 영상 품질이 사용에 적합하지 않은 상태입니다. UVC의 imageBufferReady는 상태를 분기하지 않고 timestamp를 복사하므로 FrameCancelled의 timestamp를 유효한 SensorTimestamp로 취급하면 안 됩니다.

등록에 실패하면 공통 취소 경로에서 남은 Buffer를 취소하고 bufferCompleted를 직접 보낸 뒤 Request를 완료합니다. 이와 달리 UVC의 stopDevice가 호출한 streamOff에서 VIDIOC_STREAMOFF가 성공하면, 아직 장치에 등록된 Buffer를 취소하고 bufferReady를 보내 imageBufferReady로 전달합니다. 이때 completeBuffer는 취소된 Buffer를 Request에 반영합니다.

## 발신 지점 로그와 회귀 시험 기준

Request::sequence는 공통 코드가 장치 제출을 시도하기 직전에 부여하는 Request 추적 번호입니다. cookie는 Application이 정하는 식별 값이고 FrameMetadata::sequence는 Stream의 Frame 번호이므로 서로 같은 번호로 가정하지 마세요.

완료 Signal은 CameraManager Thread에서 보냅니다. Object Slot의 기본 연결은 같은 Thread에서는 동기식이고 다른 Thread에서는 수신 Object의 Event Loop에서 비동기식입니다. 직접 연결이나 일반 Function 연결도 실제 연결 방식을 확인해야 합니다.

진단을 추가한다면 Signal을 보내는 지점과 Callback 지점에서 각각 사건 종류, cookie, Request 순번, Thread와 관찰 시각을 기록하세요. 비동기 전달에 쓰이는 Pointer는 수신할 때까지 유효해야 합니다. CameraManager Thread의 Callback은 오래 막지 않아야 하며, completeRequest가 반환된 뒤 Pipeline은 해당 Request에 접근하면 안 됩니다.

회귀 시험에서 A와 B를 그림의 가정대로 제어해 B의 Buffer와 상태가 먼저 끝나고 requestCompleted를 A 다음 B 순서로 보내면 통과입니다. Signal을 보내는 지점을 관찰하지 않고 화면 로그만 비교했거나 UVC에서 역순 완료를 재현하지 못했다면 해당 실장치 확인은 보류합니다. Buffer와 Fence의 앞선 맥락은 7장과 8장을 확인하세요.

[Buffer 처리](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) · [Fence 소유권과 회수](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html)
