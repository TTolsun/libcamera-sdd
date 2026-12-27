# 중지 시 취소 순서와 Request 재사용 조건

검토용 문서

장치에 넣은 요청과 아직 넣지 않은 요청은 취소를 맡는 코드가 다릅니다. 완료 통지, 요청 초기화, 재제출 접수가 각각 무엇을 보장하는지 따라가면 다시 쓸 수 있는 시점을 판단할 수 있습니다.

<details open>
<summary>이 문서의 용어: UVC, Request, EACCES, Thread 외 1개</summary>

- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **Request**: Capture에 사용할 Buffer와 제어 값을 담아 카메라 Queue에 넣는 작업 단위입니다.
- **EACCES**: EACCES는 Camera의 queueRequest Function을 호출할 때 카메라가 요구되는 상태에 있지 않다는 뜻의 오류 코드입니다. 이 Function은 카메라가 실행 중인 Running 상태일 때만 요청을 받으므로, 시작하기 전이나 중지하는 중처럼 다른 상태에서는 요청을 대기열에 넣지 않고 거절합니다. 코드에서는 -EACCES로 반환하며, 앞의 음수 부호는 성공을 뜻하는 0과 구분하여 실패임을 알려 줍니다. 다만 카메라 연결이 끊어진 경우에는 상태보다 먼저 확인하여 -ENODEV를 반환합니다.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 카메라에서는 영상 데이터의 저장과 장치 간 전달에 사용할 수 있으며, 용도와 Format에 따라 영상 전체 또는 일부를 담을 수 있습니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

**중지 Function은 왜 대기 요청을 먼저 따로 옮기면서도 그 요청의 취소는 장치 정지 뒤에 처리할까요?**

[UVC의 한 Frame 요청과 완료 · Request](https://ttolsun.github.io/libcamera-sdd/index.html#fig-frame) · [공통 중지 Function의 정리 순서](#d1-fig-developers-stop)

## 중지와 재시작의 카메라 상태 전이

Camera Class의 stop Function은 실행 중이 아니면 바로 0을 반환합니다. 실행 중이면 상태를 CameraStopping으로 바꾸고, Pipeline의 stop Function이 끝날 때까지 기다린 뒤 CameraConfigured로 바꿉니다.

start Function은 설정 완료 상태에서만 진행하며 Pipeline 시작에 성공해야 CameraRunning으로 바꿉니다. 호출자는 start와 stop처럼 상태에 영향을 주는 Function을 서로 겹치지 않게 동기화해야 합니다.

| 단계 | 카메라 상태 | 새 요청 접수 |
| --- | --- | --- |
| 중지 전 | CameraRunning | 접수 검사 진행 |
| 중지 처리 | CameraStopping | 접근 오류 |
| 중지 반환 | CameraConfigured | 접근 오류 |
| 시작 성공 | CameraRunning | 접수 검사 재개 |

## 장치 요청과 대기 요청의 취소 책임

PipelineHandler Class의 stop Function은 waitingRequests\_를 지역 대기열과 맞바꾼 뒤 stopDevice를 호출합니다. 장치에 넘긴 요청은 stopDevice가 완료해야 하고, 지역 대기열의 요청은 공통 코드가 cancel과 doQueueRequest를 차례로 호출해 정리합니다.

대기 요청도 doQueueRequest에서 순번을 받고 queuedRequests\_에 잠시 들어갑니다. 취소 표시가 있으므로 queueRequestDevice를 호출하지 않고 completeRequest로 이동합니다.

### <a id="d1-fig-developers-stop"></a>공통 중지 Function의 정리 순서

완료 처리가 대기 요청을 장치에 다시 넣는 일을 막고, 앞서 장치에 넣은 요청부터 끝내기 위해서입니다. stopDevice Function이 장치 쪽 요청을 모두 완료한다는 조건에서 이 순서가 유지됩니다.

```mermaid
flowchart TB
  v1["진입 · 대기열 분리 · 완료 처리가 다시 제출하지 못하도록 대기 요청을 지역 대기열로 옮깁니다."]
  v2["장치 · stopDevice 호출 · 장치에 넘긴 요청을 장치별 구현이 먼저 완료합니다."]
  v1 --> v2
  v3["대기 · 남은 요청의 순차 취소 · 지역 대기열의 순서대로 cancel과 doQueueRequest를 호출합니다."]
  v2 --> v3
  v4["종료 · 빈 대기열 검사 · 두 요청 대기열이 비었는지 검사하고 요청 순번을 0으로 돌립니다."]
  v3 --> v4
```

## 완료 통지와 지연 Callback의 처리 시점

completeRequest Function은 선두 요청이 끝났을 때만 queuedRequests\_에서 꺼내 통지합니다. 중지 중 같은 실행 흐름에서 직접 호출된 Callback이 요청을 초기화해 queueRequest를 부르면, 카메라 상태가 실행 중이 아니어서 -EACCES를 받습니다.

Signal의 수신 Object가 다른 Thread에 속하면 Slot은 나중에 실행될 수 있습니다. 응용이 직접 만든 작업 대기열도 후속 처리를 늦출 수 있으므로, stop의 반환을 응용의 모든 Callback 작업이 끝났다는 보장으로 해석하면 안 됩니다.

UVC에서는 stopDevice가 streamOff를 호출하며 성공한 경우 취소 Buffer가 imageBufferReady를 거쳐 Request 완료로 이어집니다. streamOff가 실패하면 이 취소 통지가 발생하지 않는데도 반환값을 확인하지 않고 releaseBuffers를 호출하며, 남은 요청은 빈 대기열 검사에 걸릴 수 있습니다.

## 두 재사용 방식과 남은 Fence

Request 완료 뒤 reuse Function을 호출하면 요청 상태가 RequestPending으로 돌아가고 controls와 metadata가 비워집니다. 결과 값을 먼저 옮기고 필요한 설정은 다시 넣어야 하며, 이 Function이 처리 중인 요청을 거절해 줄 것이라고 기대하면 안 됩니다.

ReuseBuffers를 지정하면 기존 Buffer를 다시 연결하고, 기본 방식은 연결을 비워 addBuffer를 다시 요구합니다. 두 방식 모두 Buffer의 Fence를 회수하지 않지만, 남은 Fence를 즉시 거절하는 검사는 addBuffer에만 있습니다.

중지에 따른 cancel은 감시자와 타이머를 지워도 Fence를 Buffer에 남길 수 있습니다. 재사용할 Buffer마다 releaseFence를 호출해 반환된 Fence의 수명을 처리해야 합니다. 이 호출은 Fence의 소유권만 넘기므로, 회수한 Fence의 신호 등으로 앞선 Buffer 사용이 끝났는지 확인한 뒤 제출하세요. 다음 촬영에도 새 Fence가 필요하면 ReuseBuffers 대신 기본 방식을 쓰고 addBuffer로 Buffer와 Fence를 함께 등록합니다.

### ReuseBuffers 경로의 Fence 분기

```mermaid
flowchart TB
  v1["통지 후 · 요청 상태 초기화 · reuse Function이 같은 Buffer를 요청에 다시 연결합니다."]
  v2["미회수 · 이전 Fence의 재대기 · 재제출하면 prepare가 남은 Fence를 기다리며 신호가 없으면 시간 초과가 납니다."]
  v1 --> v2
  v3["회수 · 이전 Fence의 분리 · releaseFence로 분리하고 Buffer 사용 가능 조건을 확인한 뒤 제출합니다."]
  v1 --> v3
```

## 즉시 거절과 접수 후 취소의 재제출 실패

Camera Class의 queueRequest는 상태, 요청의 카메라, RequestPending 여부, controls, Buffer와 Stream을 검사합니다. 이 검사에서 거절되면 해당 호출에 대한 완료 통지를 기다리지 말고 반환값을 처리해야 합니다.

0 반환은 Pipeline 호출을 비동기로 넘겼다는 뜻입니다. 이후 queueRequestDevice가 실패하면 cancelRequest가 취소와 completeRequest를 진행하며, 앞 요청이 끝나지 않았다면 통지는 뒤로 밀립니다.

다른 Thread에서 queueRequest와 stop을 겹쳐 부를 때의 Message 도착 순서는 여기서 확인한 코드만으로 확정하지 않습니다. 응용은 재제출과 중지를 조정하고, Library의 내부 전달 순서를 추측해 회수 책임을 생략하지 않아야 합니다.

### 재제출 실패의 두 관측 경로

```mermaid
flowchart TB
  v1["호출 · 접수 검사 · queueRequest가 상태와 요청 내용을 검사합니다."]
  v2["즉시 · 호출 오류 반환 · 검사에 실패하면 음수 값을 반환하며 완료 통지 경로에 들어가지 않습니다."]
  v1 --> v2
  v3["접수 후 · 장치 등록 취소 · 0 반환 뒤 장치 등록에 실패하면 취소 상태의 Request 완료로 이어집니다."]
  v1 --> v3
```

## 중지 경로 변경의 회귀 점검

stop Function을 바꿀 때는 장치 요청과 대기 요청을 함께 남긴 상태에서 통지 순서와 두 대기열의 비움을 확인해 보세요. 완료 Callback의 즉시 재제출, 늦은 재제출, Fence가 남은 두 재사용 방식도 별도 사례로 시험해야 합니다.

UVC 정지 실패는 성공 경로 시험에 포함되지 않으므로 오류 주입 사례로 남기시기 바랍니다. 시작 실패 뒤 상태와 Buffer 해제도 확인하되, 재시작 성공이 이전 요청의 자동 초기화나 재제출을 뜻한다고 가정하지 마세요.

[Queue 검사 순서와 Index 반환](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html#dev-queue-index) · [Fence 회수와 Request 재사용](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html#dev-release-reuse) · [UVC Buffer 등록과 오류 전파](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#uvc) · [중지 직후의 회수 누락 판정](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-vendors.html#stop)
