# Request 취소와 재사용

검토용 문서

카메라를 중지할 때 어떤 Request는 이미 장치에 있고 어떤 Request는 아직 차례를 기다립니다. 완료 통지를 받았다고 곧바로 다시 제출하면 카메라 상태나 남은 Fence 때문에 실패할 수 있습니다.

<details open>
<summary>이 문서의 용어: Request, Fence, UVC, EACCES 외 2개</summary>

- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **Fence**: Fence는 앞선 작업이 끝났는지 알 수 있도록 준비 신호를 File Descriptor로 감싼 Object입니다. Buffer에 기존 Fence가 남아 있으면 Request::addBuffer()가 -EEXIST를 반환할 수 있습니다. Buffer를 다시 등록할 때 남아 있는 Fence를 확인하세요.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **EACCES**: Camera::queueRequest는 카메라가 Running 상태가 아니면 Request를 Queue에 넣지 않고 -EACCES를 반환합니다. 다만 연결이 끊겼는지를 상태보다 먼저 확인하므로, 연결이 끊긴 카메라에는 -ENODEV를 반환합니다.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

PipelineHandler::stop()은 아직 제출하지 않은 Request를 별도 Queue로 옮긴 뒤 stopDevice()를 호출하며, 장치에 넘긴 Request는 장치별 코드가 완료해야 합니다. 그다음 공통 코드가 대기 Request를 순서대로 취소하므로 앞선 장치 Request부터 정리할 수 있습니다. 다시 사용할 때는 Request::reuse()로 상태를 초기화하되 설정과 결과가 비워진다는 점을 고려해야 합니다. ReuseBuffers로 Buffer 연결을 유지해도 Fence는 자동으로 회수되지 않으므로 releaseFence()로 처리하고, 카메라가 다시 실행 중일 때 제출해야 합니다.

[UVC의 한 Frame Request와 완료 · Request](https://ttolsun.github.io/libcamera-sdd/index.html#fig-frame) · [공통 중지 Function의 정리 순서](#d1-fig-developers-stop)

[Request 처리와 복구](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html)

## 중지와 재시작의 카메라 상태 전이

Camera Class의 stop Function은 실행 중이 아니면 바로 0을 반환합니다. 실행 중이면 상태를 CameraStopping으로 바꾸고, Pipeline의 stop Function이 끝날 때까지 기다린 뒤 CameraConfigured로 바꿉니다.

start Function은 설정을 완료한 상태에서만 진행합니다. Pipeline 시작에 성공해야 상태를 CameraRunning으로 바꿉니다. 호출자는 start와 stop처럼 상태에 영향을 주는 Function이 서로 겹치지 않게 동기화해야 합니다.

| 단계 | 카메라 상태 | 새 Request 접수 |
| --- | --- | --- |
| 중지 전 | CameraRunning | 접수 검사 진행 |
| 중지 처리 | CameraStopping | 접근 오류 |
| 중지 반환 | CameraConfigured | 접근 오류 |
| 시작 성공 | CameraRunning | 접수 검사 재개 |

## 장치 Request와 대기 Request의 취소 책임

PipelineHandler Class의 stop Function은 waitingRequests\_를 지역 Queue와 맞바꾼 뒤 stopDevice를 호출합니다. 장치에 넘긴 Request는 stopDevice가 완료해야 하고, 지역 Queue의 Request는 공통 코드가 cancel과 doQueueRequest를 차례로 호출해 정리합니다.

대기 중인 Request도 doQueueRequest에서 순번을 받아 queuedRequests\_에 잠시 들어갑니다. 취소 표시가 있으므로 queueRequestDevice를 호출하지 않고 completeRequest에서 완료 처리합니다.

### <a id="d1-fig-developers-stop"></a>공통 중지 Function의 정리 순서

완료 처리가 대기 Request를 장치에 다시 넣는 일을 막고, 앞서 장치에 넣은 Request부터 끝내기 위해서입니다. stopDevice Function이 장치 쪽 Request를 모두 완료한다는 조건에서 이 순서가 유지됩니다.

```mermaid
flowchart TB
  v1["진입 · Queue 분리 · 완료 처리가 다시 제출하지 못하도록 대기 Request를 지역 Queue로 옮깁니다."]
  v2["장치 · stopDevice 호출 · 장치에 넘긴 Request를 장치별 구현이 먼저 완료합니다."]
  v1 --> v2
  v3["대기 · 남은 Request의 순차 취소 · 지역 Queue의 순서대로 cancel과 doQueueRequest를 호출합니다."]
  v2 --> v3
  v4["종료 · 빈 Queue 검사 · 두 Request Queue가 비었는지 검사하고 Request 순번을 0으로 돌립니다."]
  v3 --> v4
```

## 완료 통지와 지연 Callback의 처리 시점

completeRequest Function은 선두 Request가 끝났을 때만 queuedRequests\_에서 꺼내 통지합니다. 중지 중 같은 실행 흐름에서 직접 호출된 Callback이 Request를 초기화해 queueRequest를 부르면, 카메라 상태가 실행 중이 아니어서 -EACCES를 받습니다.

Signal의 수신 Object가 다른 Thread에 속하면 Slot은 나중에 실행될 수 있습니다. Application이 직접 만든 작업 Queue도 후속 처리를 늦출 수 있으므로, stop의 반환을 Application의 모든 Callback 작업이 끝났다는 보장으로 해석하면 안 됩니다.

UVC에서는 stopDevice가 호출한 streamOff가 성공하면 취소된 Buffer가 imageBufferReady를 거쳐 처리되고 Request가 완료됩니다. streamOff가 실패하면 이 취소 통지가 발생하지 않는데도 반환값을 확인하지 않고 releaseBuffers를 호출하며, 남은 Request는 빈 Queue 검사에 걸릴 수 있습니다.

## 두 재사용 방식과 남은 Fence

Request 완료 뒤 reuse Function을 호출하면 Request 상태가 Pending으로 돌아가고 controls와 Metadata가 비워집니다. 결과 값을 먼저 옮기고 필요한 설정은 다시 넣어야 하며, 이 Function이 처리 중인 Request를 거절해 줄 것이라고 기대하면 안 됩니다.

ReuseBuffers를 지정하면 기존 Buffer를 다시 연결하고, 기본 방식에서는 연결을 비우므로 addBuffer로 Buffer를 다시 연결해야 합니다. 두 방식 모두 Buffer의 Fence를 회수하지 않지만, 남은 Fence를 즉시 거절하는 검사는 addBuffer에만 있습니다.

중지에 따른 cancel은 감시자와 타이머를 지워도 Fence를 Buffer에 남길 수 있습니다. 재사용할 Buffer마다 releaseFence를 호출해 반환된 Fence의 수명을 처리해야 합니다. 이 호출은 Fence의 소유권만 넘기므로, 회수한 Fence의 신호 등으로 앞선 Buffer 사용이 끝났는지 확인한 뒤 제출하세요. 다음 촬영에도 새 Fence가 필요하면 ReuseBuffers 대신 기본 방식을 쓰고 addBuffer로 Buffer와 Fence를 함께 등록합니다.

### ReuseBuffers 경로의 Fence 분기

```mermaid
flowchart TB
  v1["통지 후 · Request 상태 초기화 · reuse Function이 같은 Buffer를 Request에 다시 연결합니다."]
  v2["미회수 · 이전 Fence의 재대기 · 재제출하면 prepare가 남은 Fence를 기다리며 신호가 없으면 Timeout이 납니다."]
  v1 --> v2
  v3["회수 · 이전 Fence의 분리 · releaseFence로 분리하고 Buffer 사용 가능 조건을 확인한 뒤 제출합니다."]
  v1 --> v3
```

## 즉시 거절과 접수 후 취소의 재제출 실패

Camera Class의 queueRequest는 상태, Request의 카메라, Pending 여부, controls, Buffer와 Stream을 검사합니다. 이 검사에서 거절되면 해당 호출에 대한 완료 통지를 기다리지 말고 반환값을 처리해야 합니다.

0을 반환했다는 것은 Pipeline 호출을 비동기로 넘겼다는 뜻입니다. 이후 queueRequestDevice가 실패하면 cancelRequest가 취소와 completeRequest를 진행하며, 앞 Request가 끝나지 않았다면 통지는 뒤로 밀립니다.

다른 Thread에서 queueRequest와 stop을 겹쳐 부를 때의 Message 도착 순서는 여기서 확인한 코드만으로 확정하지 않습니다. Application은 재제출과 중지를 조정하고, Library의 내부 전달 순서를 추측해 회수 책임을 생략하지 않아야 합니다.

### 재제출 실패의 두 관측 경로

```mermaid
flowchart TB
  v1["호출 · 접수 검사 · queueRequest가 상태와 Request 내용을 검사합니다."]
  v2["즉시 · 호출 오류 반환 · 검사에 실패하면 음수 값을 반환하며 완료 통지 경로에 들어가지 않습니다."]
  v1 --> v2
  v3["접수 후 · 장치 등록 취소 · 0 반환 뒤 장치 등록에 실패하면 취소 상태의 Request 완료로 이어집니다."]
  v1 --> v3
```

## 중지 경로 변경의 회귀 점검

stop Function을 바꿀 때는 장치 Request와 대기 Request를 함께 남긴 상태에서 통지 순서와 두 Queue의 비움을 확인해 보세요. 완료 Callback의 즉시 재제출, 늦은 재제출, Fence가 남은 두 재사용 방식도 별도 사례로 시험해야 합니다.

UVC 정지 실패는 성공 경로 시험에 포함되지 않으므로 오류 주입 사례로 남기시기 바랍니다. 시작 실패 뒤 상태와 Buffer 해제도 확인하되, 재시작 성공이 이전 Request의 자동 초기화나 재제출을 뜻한다고 가정하지 마세요.

[Queue 검사 순서와 Index 반환](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html#dev-queue-index) · [Fence 회수와 Request 재사용](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html#dev-release-reuse) · [UVC Buffer 등록과 오류 전파](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#uvc) · [중지 직후의 회수 누락 판정](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html#stop)

[파일별 제어 권한과 공유 풀](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-developers.html)
