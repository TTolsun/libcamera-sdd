# 중지·재설정과 Request 재사용

검토용 문서

미리보기를 멈췄는데도 마지막 화면에 쓰인 버퍼가 곧바로 다시 사용 가능한 것은 아닙니다. 촬영 한 건을 나타내는 Request가 끝나더라도 장치의 사용이나 버퍼의 이전 작업이 끝났는지 따로 확인해야 합니다.

[UVC의 한 프레임 Request와 완료](https://ttolsun.github.io/libcamera-sdd/index.html#fig-frame) · [공통 중지 함수의 정리 순서](#d1-fig-developers-stop)

## 장치 Request와 대기 Request의 취소

한 프레임의 Request는 이미 장치에 넘어갔을 수도 있고 차례를 기다릴 수도 있습니다. 장치별 설정과 촬영을 맡는 파이프라인 핸들러의 `PipelineHandler::stop()`부터 열어 두 경우의 책임이 갈리는 지점을 살펴봅니다.

공통 코드는 `waitingRequests_`를 지역 큐로 옮긴 뒤 `stopDevice()`를 호출합니다. 큐를 먼저 분리하면 `stopDevice()`에서 완료를 처리하는 동안 대기 Request가 다시 장치에 제출되는 일을 막을 수 있습니다. 장치별 구현이 이미 넘긴 Request를 완료하면 공통 코드가 대기 Request에 cancel과 doQueueRequest를 순서대로 호출합니다.

취소된 대기 Request는 순번을 받아 `queuedRequests_`에 들어가지만 장치에 다시 제출되지 않고 `completeRequest`에서 완료됩니다. 앞선 장치 Request부터 정리되는 순서는 `stopDevice`가 장치 쪽 Request를 모두 완료해야 유지됩니다.

### <a id="d1-fig-developers-stop"></a>공통 중지 함수의 정리 순서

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

[중지와 설정 전환 뒤 재시작](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html#stop)

## 늦은 완료 통지와 버퍼 재사용

`completeRequest`는 `queuedRequests_`의 맨 앞 Request가 끝나야 이를 꺼내 완료를 알립니다. 중지 중 같은 실행 흐름의 콜백에서 바로 `queueRequest`를 호출하면 카메라가 실행 중이 아니므로 `-EACCES`를 받습니다.

다른 스레드나 앱 작업 큐의 콜백은 `stop()`이 돌아온 뒤 실행될 수 있습니다. 재시작 뒤에는 작업을 예약한 촬영 회차와 실행한 회차를 비교하고 다르면 이전 작업과 재제출을 버립니다. 시작에 성공해야 카메라는 다시 실행 상태가 되며 시작과 중지는 호출자가 겹치지 않게 조정합니다.

완료 뒤 `Request::reuse()`는 상태를 `Pending`으로 돌리고 설정과 결과를 비우므로 결과를 먼저 옮기고 설정을 다시 넣습니다. `ReuseBuffers`는 버퍼 연결을 유지하지만 기본 방식은 `addBuffer`로 다시 연결해야 하며 처리 중인 Request를 reuse가 거절한다고 기대하면 안 됩니다.

버퍼의 이전 사용이 끝났는지 알려 주는 신호인 Fence는 어느 방식에서도 남을 수 있습니다. 각 버퍼에서 `releaseFence()`로 남은 Fence를 넘겨받고 이전 사용이 끝났는지 확인합니다. 새 Fence가 필요하면 기본 방식으로 `addBuffer`에 버퍼와 Fence를 함께 등록합니다.

### ReuseBuffers 경로의 Fence 분기

```mermaid
flowchart TB
  v1["통지 후 · Request 상태 초기화 · reuse 함수가 같은 버퍼를 Request에 다시 연결합니다."]
  v2["미회수 · 이전 Fence의 재대기 · 재제출하면 prepare가 남은 Fence를 기다리며 신호가 없으면 시간 초과가 납니다."]
  v1 --> v2
  v3["회수 · 이전 Fence의 분리 · releaseFence로 분리하고 버퍼 사용 가능 조건을 확인한 뒤 제출합니다."]
  v1 --> v3
```

[남은 Fence 회수와 버퍼 재사용](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html#dev-release-reuse)

## 재설정 실패 뒤 남은 스트림

촬영을 멈춘 뒤 새 설정 B의 적용이 핸들러에서 실패해도 이전 설정 A의 출력 경로인 스트림이 활성 목록에 남을 수 있습니다. `Camera::configure()`는 핸들러가 성공한 뒤에야 목록을 교체하므로 실패한 입력 설정을 A의 정상 설정으로 취급하지 않습니다.

시험용 핸들러에서 이후 `start()`가 성공하고 이전 Request가 나머지 검사도 통과하면 `queueRequest()`가 0을 반환할 수 있습니다. 스트림 포인터가 같다는 검사만으로 크기와 포맷이 맞거나 장치에 A의 설정이 남았다는 사실을 보장할 수는 없습니다.

USB 영상 장치 규격인 UVC에서는 `setFormat()`이 성공해도 반환 포맷이 요청과 다르면 오류를 내며 이전 포맷으로 되돌리는 처리가 없습니다. 이전 객체를 실제 장치에 다시 제출하지 말고 사용할 설정의 `configure()`가 성공한 뒤 그 스트림으로 버퍼와 Request를 새로 준비합니다. `start()`까지 성공하면 제출할 수 있습니다.

[재시작 후 실제 출력 확인하기](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html#stop)

### configure 내부의 갱신 경계

```mermaid
flowchart TB
  v1["진입 · 상태 조건 확인 · Acquired 또는 Configured 상태의 연결된 Camera만 다음으로 진행합니다."]
  v2["초기화 · 스트림 포인터 제거 · 입력 설정의 스트림 연결을 nullptr로 바꿉니다."]
  v1 --> v2
  v3["검증 · 입력 설정 재검증 · Valid인 결과만 핸들러에 전달합니다."]
  v2 --> v3
  v4["적용 · 핸들러 설정 수행 · 0이 아닌 값은 그대로 호출자에게 반환합니다."]
  v3 --> v4
  v5["갱신 · 활성 목록 교체 · 성공한 핸들러의 스트림으로 목록과 설정을 채운 뒤 Configured로 바꿉니다."]
  v4 --> v5
```

[설정 조정과 적용 전 재검증](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html#dev-configure-revalidation)

## 즉시 거절과 접수 후 취소

`Camera::queueRequest`는 카메라 상태와 Request의 소속 및 `Pending` 상태, 제어 목록, 버퍼와 스트림을 검사합니다. 제어 목록에는 노출 시간처럼 촬영에 적용할 제어 값을 담습니다. 목록의 infoMap이 이 카메라의 제어 정보 맵을 가리키지 않으면 `-EINVAL`로 거절하므로 Request의 제어 목록을 통째로 교체하지 말고 기존 목록에 필요한 값을 설정합니다. 여기서 음수로 거절되면 그 호출의 완료 통지를 기다리지 말고 반환값을 처리합니다.

[Request 재개를 허용하는 시점](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html#stop)

0은 파이프라인으로 비동기 전달했다는 뜻입니다. 이후 queueRequestDevice가 실패하면 cancelRequest가 취소와 `completeRequest`를 진행하며 앞선 Request가 끝나지 않았다면 완료 통지도 기다립니다.

UVC에서는 `streamOff`가 실패해 취소 통지가 오지 않을 수 있는데도 releaseBuffers가 호출됩니다. 완료되지 않은 Request와 버퍼는 장치가 멈추고 버퍼 사용이 끝났는지 확인할 때까지 재사용하지 않습니다. 다음으로 `stopDevice`와 `imageBufferReady`를 살펴보고 앱에서는 중지와 재제출을 조정합니다.

### 재제출 실패의 두 관측 경로

```mermaid
flowchart TB
  v1["호출 · 접수 검사 · queueRequest가 상태와 Request 내용을 검사합니다."]
  v2["즉시 · 호출 오류 반환 · 검사에 실패하면 음수 값을 반환하며 완료 통지 경로에 들어가지 않습니다."]
  v1 --> v2
  v3["접수 후 · 장치 등록 취소 · 0 반환 뒤 장치 등록에 실패하면 취소 상태의 Request 완료로 이어집니다."]
  v1 --> v3
```
