# Request 취소와 재사용

검토용 문서

Request 하나는 촬영 한 건을 나타냅니다. 중지할 때 일부 Request는 이미 장치로 넘어가고 다른 Request는 차례를 기다릴 수 있습니다. 장치별 처리를 맡는 파이프라인 핸들러에서는 장치별 코드가 장치에 넘긴 Request를 완료해야 합니다. 그다음 공통 코드가 대기 중인 Request를 취소합니다.

Fence는 버퍼의 이전 사용이 끝났는지 알려 주는 신호입니다. 요청이 취소돼도 신호가 오지 않은 Fence는 버퍼에 남을 수 있습니다. 따라서 완료 통지만 보고 다시 제출하면 실패할 수 있습니다.

`PipelineHandler::stop()`은 아직 제출하지 않은 Request를 별도 큐로 옮긴 뒤 `stopDevice()`를 호출합니다. 장치에 넘긴 Request는 장치별 코드가 완료해야 합니다. 그다음 공통 코드가 대기 중인 Request를 순서대로 취소하므로 앞선 장치 Request부터 정리할 수 있습니다. 이는 중지 코드가 지켜야 할 순서입니다. UVC에서 `streamOff`가 실패하면 장치의 취소 통지가 오지 않을 수 있습니다. 그때는 장치가 멈추고 버퍼 사용이 끝났는지 확인할 때까지 해당 요청과 버퍼를 재사용하지 않습니다.

Request를 다시 사용할 때는 `Request::reuse()`로 상태를 초기화합니다. 이때 설정과 결과는 비워집니다.

`ReuseBuffers`로 버퍼를 유지해도 Fence는 남을 수 있습니다. Request 완료 뒤 버퍼별로 회수와 사용 종료를 확인하고 카메라가 다시 실행 중일 때 제출하십시오.

[UVC의 한 프레임 Request와 완료 · Request](https://ttolsun.github.io/libcamera-sdd/index.html#fig-frame) · [공통 중지 함수의 정리 순서](#d1-fig-developers-stop)

[Request 처리와 복구](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html)

## 중지와 재시작의 카메라 상태 전이

`Camera::stop()`은 카메라가 실행 중이 아니면 바로 0을 반환합니다. 실행 중이라도 접근 검사에 실패하면 상태를 바꾸지 않고 오류 코드를 반환합니다. 검사를 통과하면 상태를 CameraStopping으로 바꾸고 `PipelineHandler::stop()`이 끝날 때까지 기다립니다. 그 뒤 상태를 CameraConfigured로 바꾸고 0을 반환합니다.

start 함수는 설정을 완료한 상태에서만 진행합니다. 파이프라인 시작에 성공해야 상태를 CameraRunning으로 바꿉니다. 호출자는 start와 stop처럼 상태에 영향을 주는 함수가 서로 겹치지 않게 동기화해야 합니다.

| 단계 | 카메라 상태 | 새 Request 접수 |
| --- | --- | --- |
| 중지 전 | CameraRunning | 접수 검사 진행 |
| 중지 처리 | CameraStopping | 접근 오류 |
| 실행 중인 카메라의 중지 성공 | CameraConfigured | 접근 오류 |
| 시작 성공 | CameraRunning | 접수 검사 재개 |

## 장치 Request와 대기 Request의 취소 책임

`PipelineHandler` 클래스의 stop 함수는 `waitingRequests_`를 지역 큐와 맞바꾼 뒤 `stopDevice`를 호출합니다. 장치에 넘긴 Request는 `stopDevice`가 완료해야 하고, 지역 큐의 Request는 공통 코드가 cancel과 doQueueRequest를 차례로 호출해 정리합니다.

대기 중인 Request도 doQueueRequest에서 순번을 받아 `queuedRequests_`에 잠시 들어갑니다. 취소 표시가 있으므로 queueRequestDevice를 호출하지 않고 `completeRequest`에서 완료 처리합니다.

### <a id="d1-fig-developers-stop"></a>공통 중지 함수의 정리 순서

완료 처리 중에 대기 Request를 장치에 다시 넣지 않도록 막고, 앞서 장치에 넣은 Request부터 끝내기 위해서입니다. 이 순서는 `stopDevice` 함수가 장치 쪽 Request를 모두 완료한다는 조건에서 유지됩니다.

```mermaid
flowchart TB
  v1["진입 · 큐 분리 · 완료 처리가 다시 제출하지 못하도록 대기 Request를 지역 큐로 옮깁니다."]
  v2["장치 · stopDevice 호출 · 장치에 넘긴 Request를 장치별 구현이 먼저 완료합니다."]
  v1 --> v2
  v3["대기 · 남은 Request의 순차 취소 · 지역 큐의 순서대로 cancel과 doQueueRequest를 호출합니다."]
  v2 --> v3
  v4["종료 · 빈 큐 검사 · 두 Request 큐가 비었는지 검사하고 Request 순번을 0으로 돌립니다."]
  v3 --> v4
```

## 완료 통지와 지연 콜백의 처리 시점

`completeRequest` 함수는 선두 Request가 끝났을 때만 `queuedRequests_`에서 꺼내 통지합니다. 중지 중 같은 실행 흐름에서 직접 호출된 콜백이 Request를 초기화해 `queueRequest`를 부르면, 카메라 상태가 실행 중이 아니어서 `-EACCES`를 받습니다.

다른 스레드의 슬롯이나 앱 작업 큐는 `stop()`이 반환한 뒤에도 실행될 수 있습니다. 재시작 직후의 재제출을 조사할 때는 작업을 예약한 촬영 회차와 실행한 회차를 대조하십시오. 두 회차가 다르면 이전 작업을 버리고 그 Request를 재제출하지 않습니다. · [촬영 회차를 대조하는 시험](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html#repeat-verdict)

UVC에서는 `stopDevice`가 호출한 `streamOff`가 성공하면 취소된 버퍼가 `imageBufferReady`를 거쳐 처리되고 Request가 완료됩니다.

`streamOff`가 실패하면 이 취소 통지가 발생하지 않는데도 반환값을 확인하지 않고 releaseBuffers를 호출하며, 남은 Request는 빈 큐 검사에 걸릴 수 있습니다. 완료가 확인되지 않은 요청과 버퍼는 재사용하지 않습니다. 장치가 멈췄고 해당 버퍼를 더 이상 사용하지 않는지 확인한 뒤에만 복구를 진행합니다.

## 두 재사용 방식과 남은 Fence

Request가 완료된 뒤 reuse 함수를 호출하면 Request 상태가 `Pending`으로 돌아가고 controls와 메타데이터가 비워집니다. 결과 값을 먼저 옮기고 필요한 설정은 다시 넣어야 합니다. 처리 중인 Request를 reuse 함수가 거절해 줄 것이라고 기대하면 안 됩니다.

`ReuseBuffers`를 지정하면 기존 버퍼를 다시 연결하고, 기본 방식에서는 연결을 비우므로 `addBuffer`로 버퍼를 다시 연결해야 합니다. 두 방식 모두 버퍼의 Fence를 회수하지 않지만, 남은 Fence를 즉시 거절하는 검사는 `addBuffer`에만 있습니다.

중지로 감시자와 타이머가 사라져도 버퍼에는 Fence가 남을 수 있습니다. Request 완료 뒤 각 버퍼에서 `releaseFence()`로 남은 Fence를 넘겨받아 관리합니다. 회수는 소유권만 옮기므로 신호 등으로 앞선 작업이 끝났는지 확인한 뒤 재제출하십시오. · [등록·신호·만료별 회수 책임](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html#dev-ownership-results)

다음 촬영에도 새 Fence가 필요하면 `ReuseBuffers` 대신 기본 방식을 쓰고 `addBuffer`로 버퍼와 Fence를 함께 등록합니다.

### ReuseBuffers 경로의 Fence 분기

```mermaid
flowchart TB
  v1["통지 후 · Request 상태 초기화 · reuse 함수가 같은 버퍼를 Request에 다시 연결합니다."]
  v2["미회수 · 이전 Fence의 재대기 · 재제출하면 prepare가 남은 Fence를 기다리며 신호가 없으면 시간 초과가 납니다."]
  v1 --> v2
  v3["회수 · 이전 Fence의 분리 · releaseFence로 분리하고 버퍼 사용 가능 조건을 확인한 뒤 제출합니다."]
  v1 --> v3
```

## 즉시 거절과 접수 후 취소의 재제출 실패

Camera 클래스의 `queueRequest`는 상태, Request의 카메라, `Pending` 여부, controls, 버퍼와 스트림을 검사합니다. 이 검사에서 거절되면 해당 호출에 대한 완료 통지를 기다리지 말고 반환값을 처리해야 합니다.

0을 반환했다는 것은 파이프라인 호출을 비동기로 넘겼다는 뜻입니다. 이후 queueRequestDevice가 실패하면 cancelRequest가 취소와 `completeRequest`를 진행하며, 앞 Request가 끝나지 않았다면 통지는 뒤로 밀립니다.

다른 스레드에서 `queueRequest`와 stop을 겹쳐 부를 때의 메시지 도착 순서는 여기서 확인한 코드만으로 확정하지 않습니다. 앱은 재제출과 중지를 조정하고, 라이브러리의 내부 전달 순서를 추측해 회수 책임을 생략하지 않아야 합니다.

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

stop 함수를 바꿀 때는 장치 Request와 대기 Request를 함께 남긴 상태에서 통지 순서와 두 큐의 비움을 확인해 보세요. 완료 콜백의 즉시 재제출, 늦은 재제출, Fence가 남은 두 재사용 방식도 별도 사례로 시험해야 합니다.

UVC 정지 실패는 성공 경로 시험에 포함되지 않으므로 오류 주입 사례로 남겨 두세요. 시작에 실패한 뒤 상태와 버퍼 해제도 확인하세요. 다만 재시작에 성공했다고 해서 이전 Request가 자동으로 초기화되거나 다시 제출된다고 가정하지 마세요.

[큐 검사 순서와 인덱스 반환](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html#dev-queue-index) · [Fence 회수와 Request 재사용](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html#dev-release-reuse) · [UVC 버퍼 등록과 오류 전파](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#uvc) · [중지 직후의 회수 누락 판정](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html#stop)

[파일별 제어 권한과 공유 풀](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-developers.html)

[ISP 완료 조건](https://ttolsun.github.io/libcamera-sdd/isp-completion-conditions-developers.html)

[cam 호출과 파일 저장](https://ttolsun.github.io/libcamera-sdd/native-app-cam-output-developers.html)

[GStreamer 재협상](https://ttolsun.github.io/libcamera-sdd/gstreamer-negotiation-developers.html)

[GStreamer 샘플 수명](https://ttolsun.github.io/libcamera-sdd/gstreamer-memory-lifetime-developers.html)

[Android 요청과 결과](https://ttolsun.github.io/libcamera-sdd/android-hal-request-lifetime-developers.html)

[설정과 지연 측정](https://ttolsun.github.io/libcamera-sdd/runtime-diagnostics-developers.html)
