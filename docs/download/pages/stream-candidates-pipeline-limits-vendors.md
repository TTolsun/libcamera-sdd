# 출력 설정과 외부 버퍼 회수 및 촬영 재시작

검토용 문서

미리보기 화면이 켜졌다고 해서 요청한 원시 영상까지 함께 나오거나 화면에 쓰던 메모리를 곧바로 촬영에 쓸 수 있는 것은 아닙니다. 카메라를 다루는 라이브러리인 libcamera는 장치에 맞게 출력을 구성하고 버퍼를 처리하지만, 제품이 허용할 결과와 외부 메모리의 회수 조건은 고객사가 정하고 확인해야 합니다.

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [후보 유무와 검사 결과에 따른 시험 분기](#d1-fig-vendor-raw-and-preview)

## 미리보기와 RAW의 허용 조건

미리보기와 함께 센서의 가공 전 데이터인 RAW를 받으려면 두 출력이 모두 필요합니다. libcamera가 조합의 설정 후보를 만들지 못해 `nullptr`을 반환하면 해당 조합을 중단합니다. 그림의 직접 추가 시험은 필요한 각 단일 역할의 후보를 먼저 확보한 경우에만 진행하며, 하나라도 없으면 건너뜁니다.

`CameraConfiguration`의 `validate()` 전후로 스트림 수와 포맷, 크기를 원래 요청과 비교합니다. `Invalid`이거나 필수 출력이 빠지면 중단하고, `Adjusted`이면 변경된 값이 제품 요구를 충족하는지 판단한 뒤 `Camera::configure()`가 0을 반환하는지 확인합니다.

현재 RkISP1과 imx8-isi 구성은 처리 영상과 RAW를 동시에 제공하지 않습니다. 이 조합이 필수라면 고객사는 장치의 경로 지원과 함께 `PipelineHandlerRkISP1::configure()` 또는 `PipelineHandlerISI::configure()`를 살펴야 합니다.

### <a id="d1-fig-vendor-raw-and-preview"></a>후보 유무와 검사 결과에 따른 시험 분기

```mermaid
flowchart TB
  v1["시험 담당자 · 두 순서의 역할 조합을 요청합니다"]
  v2["시험 담당자 · 후보를 원래 요청과 항목별로 비교합니다"]
  v3["시험 담당자 · 한 역할 후보에 다른 항목을 직접 추가합니다"]
  v4["시험 담당자 · 구성마다 validate#40;#41;를 호출하고 비교합니다"]
  v5["시험 담당자 · configure#40;#41;를 호출합니다"]
  v6["시험 담당자 · 해당 구성의 시험을 중단합니다"]
  v1 -->|"후보 있음"| v2
  v1 -->|"nullptr"| v3
  v2 -->|"비교 기록 후"| v3
  v3 -->|"두 순서 각각"| v4
  v4 -->|"요구 충족"| v5
  v4 -->|"Invalid 또는 요구 미충족"| v6
  v5 -->|"반환값이 0이 아님"| v6
```

[RkISP1의 출력 경로 배정](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html#dev-rkisp1-paths)

## <a id="d1-vendor-plane-layout"></a>외부 버퍼의 플레인 배치

화면 장치가 쓰던 버퍼를 카메라에 맡기려면 앞선 사용이 끝났거나 그 종료를 알리는 신호를 함께 전달해야 합니다. 공급사와 누가 버퍼를 제공하고 삭제할지 합의합니다. 외부 버퍼를 누가 언제 회수할지는 공급 계약에 명시합니다. Fence를 회수하는 것과 메모리를 반환하는 것은 별개입니다. 공급사에 메모리를 반환하기 전에 카메라와 다른 모든 사용자의 버퍼 사용이 끝났고 계약상 반환 조건이 충족됐는지 확인합니다. 불확실하면 반환을 미룹니다.

영상 메모리의 각 구획인 플레인마다 fd, 시작 위치 오프셋, 길이 length를 장치 포맷과 대조합니다. 버퍼는 두 플레인이고 장치는 하나를 요구한다면 첫 오프셋은 0, 둘째는 첫 length와 같아야 하며 두 fd는 같은 메모리를 가리켜야 합니다.

장치도 두 플레인을 요구하면 연속성 검사를 거치지 않지만 큐 등록 시 오프셋은 전달되지 않습니다. 공급사에 실제 플레인 값과 장치의 플레인 수, 0이 아닌 오프셋 지원 여부를 확인합니다.

### 같은 fd 안의 플레인과 틈의 메모리 위치

```mermaid
flowchart TB
  v1["플레인 0 · 오프셋 0"]
  v2["틈 · 오프셋 307200"]
  v3["플레인 1 · 오프셋 311296"]
  v1 -->|"메모리에서 인접"| v2
  v2 -->|"메모리에서 인접"| v3
```

[플레인 위치와 메모리 연속성](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html#dev-offset-contiguity)

## 부분 신호 뒤 Fence 회수

앞선 버퍼 사용의 종료를 알리는 Fence를 이름 있는 변수에 담아 `Request::addBuffer()`에 전달합니다. 반환값이 0이고 Fence가 유효할 때만 버퍼가 책임을 맡으며, 거절되면 호출자가 남은 Fence를 다시 쓰거나 닫습니다.

Request의 Fence 대기가 시작된 뒤 300ms 안에 두 버퍼 중 하나의 신호만 오면 Request 전체가 취소됩니다. 300ms는 Fence 대기 상한이며 완료 통지까지의 기한은 아닙니다. 신호가 온 Fence는 라이브러리가 닫고, 앱은 Request 완료 뒤 각 버퍼의 `releaseFence()`를 호출해 신호가 오지 않은 Fence를 회수합니다.

기본 `reuse()`로 Request를 비우거나 새 Request를 만든 뒤 버퍼를 다시 등록합니다. 앞선 사용이 계속 중이면 회수한 유효한 Fence도 함께 넘기고, 앱이 직접 메모리에 쓰기 전에는 버퍼가 돌아왔고 앞선 사용이 끝났는지 확인합니다.

### 두 버퍼의 서로 다른 Fence 상태

```mermaid
flowchart TB
  v1["라이브러리 · A Fence 닫기"]
  v2["라이브러리 · 두 버퍼 취소"]
  v3["앱 · A 회수 결과 null"]
  v4["앱 · B Fence 회수"]
  v1 -->|"300ms 만료"| v2
  v2 -->|"버퍼 A 확인"| v3
  v2 -->|"버퍼 B 확인"| v4
```

[외부 버퍼는 누가 회수하나요?](#d1-vendor-plane-layout)

[신호 도착과 만료 및 취소](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html#dev-signal-cancel)

## 촬영 성공과 동시 처리량

`Camera::queueRequest()`의 반환값 0은 촬영 작업인 Request를 접수했다는 뜻입니다. 앱은 완료 통지에서 RequestComplete와 사용할 버퍼의 FrameSuccess를 모두 확인한 뒤에 정상 영상으로 셉니다.

접수 뒤 장치 등록이 실패하면 Request가 취소될 수 있습니다. `FrameCancelled` 버퍼는 상태 외의 메타데이터를 사용하지 않고, FrameError 영상도 정상 영상으로 취급하지 않습니다.

동시 처리량은 접수 건수가 아니라 동시에 장치에 등록된 Request 수와 유효 프레임 결과로 확인합니다. UVC의 기본 버퍼 4개와 공통 파이프라인의 Request 한도 32는 다른 자원이며 실제 장치가 32개를 받아들인다는 뜻은 아닙니다.

### 접수 이후 갈리는 두 결과

```mermaid
flowchart TB
  v1["접수 · Request 접수 · 상위 검사를 통과하면 Camera::queueRequest()가 0을 반환합니다."]
  v2["등록 · 장치 등록 성공 · 장치가 버퍼를 받아들이면 이후 버퍼 완료를 기다립니다."]
  v1 --> v2
  v3["등록 · 장치 등록 실패 · 등록 오류가 나면 공통 파이프라인이 Request를 취소합니다."]
  v1 --> v3
  v4["완료 · 결과 확인 · 완료 통지에서 Request 상태와 프레임 상태를 각각 확인합니다."]
  v2 --> v4
  v3 --> v4
```

[버퍼 완료와 요청 알림 순서](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#order)

## 중지와 설정 전환 뒤 재시작

미리보기를 다시 시작하기 전에는 `stop()` 반환값과 장치 오류 로그를 확인하고, 접수한 Request마다 완료 통지와 버퍼별 Fence를 회수합니다. 중지나 회수가 불확실하면 재사용을 보류하고, Request를 다시 준비한 뒤 `start()`가 0을 반환할 때 제출합니다.

제품의 작업 큐에는 제출 시점의 촬영 회차를 함께 저장합니다. 재제출 직전에 현재 회차와 다르면 그 작업을 버려 이전 촬영의 늦은 작업이 새 미리보기에 섞이지 않게 합니다.

설정 전환이 실패해도 장치가 이전 설정으로 돌아간 것은 아닙니다. 촬영을 멈춘 채 로그를 확인하고, 장치 적용 중 실패했다면 바뀐 미디어 링크와 포맷을 다시 읽어 의도한 경로와 다를 때 원인을 바로잡습니다. 연결이 끊겼다면 이전 Camera로 재시도하지 않고 다시 연결된 카메라를 찾아 `acquire()`로 사용권을 얻습니다. 복구할 설정을 정해 다시 검증하고 필요한 출력을 확인한 뒤 `configure()`가 0을 반환하면 새 스트림과 버퍼, Request를 준비하고 `start()` 성공을 확인합니다.

전환 실패 후 제품 복구 시험에서 `configure()` 또는 `start()` 중 하나라도 실패하면 Request 제출을 보류합니다. 필요한 각 출력이 실제로 생성되는지 확인하고, 각 출력의 실제 크기와 픽셀 포맷을 해당 출력에 적용된 설정과 비교합니다. Request가 완료되더라도 필요한 출력이 없거나 크기 또는 픽셀 포맷이 일치하지 않으면 복구되지 않은 것으로 판정합니다.

### 이전 회차 작업의 두 가지 처리

```mermaid
flowchart TB
  v1["중지 중 · 후속 작업의 보관 · 완료 통지를 받은 제품이 Request의 재제출 작업을 자체 큐에 둡니다."]
  v2["재시작 · 새 촬영 회차의 시작 · 카메라가 다시 실행 중 상태가 됩니다."]
  v1 --> v2
  v3["회차 없음 · 이전 작업의 재제출 · 다른 접수 조건을 만족하면 이전 Request가 새 촬영에 섞일 수 있습니다."]
  v2 --> v3
  v4["회차 확인 · 이전 작업의 폐기 · 제품이 회차 불일치를 확인하고 재제출 없이 자원을 회수합니다."]
  v2 --> v4
```

[재설정 실패 뒤 남은 스트림](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html#configure-failures)
