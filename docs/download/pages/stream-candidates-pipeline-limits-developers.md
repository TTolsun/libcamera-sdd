# 스트림 후보와 경로 배정

검토용 문서

미리보기와 사진의 원시 데이터를 함께 요청하면 장치에 따라 설정 후보를 받지 못할 수 있습니다. 후보를 받거나 항목을 직접 추가한 뒤에도 검증 과정에서 출력이 사라지거나 포맷이 바뀔 수 있습니다. 카메라는 촬영 전에 장치가 감당할 수 있는 조합을 검사하고 출력 경로를 배정합니다.

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [역할 목록 시험에서 설정 보관까지의 분기](#d1-fig-dev-candidate-flow)

## 촬영 용도에서 설정 후보까지

카메라의 영상 출력 하나를 스트림이라고 합니다. 앱은 미리보기인 Viewfinder와 원시 데이터인 RAW처럼 원하는 용도를 StreamRole로 정해 `Camera::generateConfiguration()`에 넘깁니다. Camera는 상태와 스트림 수를 확인한 뒤 장치별 처리를 맡는 핸들러에 후보 생성을 맡깁니다.

후보는 포맷과 크기 등을 담은 `CameraConfiguration`이며 확정된 설정이 아닙니다. RkISP1과 imx8-isi는 후보를 만들면서 이미 검증하고 조정할 수 있으므로 원래 요청을 따로 보관해야 합니다. 후보가 없으면 `nullptr`을 반환합니다.

예제 프로그램 cam은 스트림 옵션이 없을 때 Viewfinder를 먼저 시험하고 실패하면 RAW를 따로 시험합니다. 옵션이 있으면 그 역할 목록만 시험하며, 후보의 항목 수가 역할 수와 같아도 포맷과 크기까지 같다는 뜻은 아닙니다.

### <a id="d1-fig-dev-candidate-flow"></a>역할 목록 시험에서 설정 보관까지의 분기

```mermaid
flowchart TB
  v1["cam · 역할 목록 결정"]
  v2["핸들러 · 후보 생성"]
  v3["cam · 항목 수 비교"]
  v4["cam · 옵션 반영·validate"]
  v5["cam · 설정 보관"]
  v6["cam · 중단"]
  v1 -->|"목록 하나 시험"| v2
  v2 -->|"결과 반환"| v3
  v3 -->|"실패하고 다음 목록 있음"| v2
  v3 -->|"개수 일치"| v4
  v3 -->|"남은 목록 없음"| v6
  v4 -->|"Valid 또는 Adjusted 허용"| v5
  v4 -->|"반영 실패, Invalid, strict의 Adjusted"| v6
```

## 설정 조정과 적용 전 재검증

앱은 후보를 고치거나 `addConfiguration()`으로 항목을 추가한 뒤 `validate()`를 호출합니다. 추가 자체는 검사하지 않으며 검증 결과가 `Invalid`면 중단합니다. `Adjusted`면 바뀐 항목을 원래 요청과 비교하고, `Valid`여도 후보 생성 중 이미 조정됐을 수 있으니 같은 비교가 필요합니다.

받아들인 설정은 다시 검증해 `Valid`인지 확인한 뒤 사용권을 얻은 카메라에 `Camera::configure()`를 호출합니다. Camera는 상태를 확인하고 기존 스트림 연결을 지운 다음 다시 검증합니다. 이때 `Adjusted`나 `Invalid`면 `-EINVAL`을 반환하고 장치 설정을 시작하지 않습니다.

연결이 끊겼다면 `-ENODEV`가, 설정할 수 없는 상태라면 `-EACCES`가 반환됩니다. 재검증을 통과한 뒤에는 핸들러가 장치에 적용하며, 실패했다면 장치 상태가 일부 바뀌었을 수 있으므로 로그와 상태를 확인합니다. 성공해야 Camera가 활성 스트림을 갱신합니다.

### configure의 거절 분기와 활성 스트림 갱신

```mermaid
flowchart TB
  v1["앱 · configure 호출"]
  v2["Camera · 상태 확인"]
  v3["Camera · 재검증"]
  v4["핸들러 · 하드웨어 구성"]
  v5["Camera · 활성 스트림 갱신"]
  v6["Camera · 오류 반환"]
  v1 -->|"상태 검사"| v2
  v2 -->|"허용 상태"| v3
  v2 -->|"EACCES 또는 ENODEV"| v6
  v3 -->|"Valid"| v4
  v3 -->|"Adjusted 또는 Invalid"| v6
  v4 -->|"성공"| v5
  v4 -->|"실패"| v6
```

[재설정 실패 뒤 남은 스트림](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html#configure-failures)

[미리보기와 RAW의 허용 조건](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html#vendor-basics)

## RkISP1의 출력 경로 배정

RkISP1은 영상을 처리하는 장치의 Main Path와 Self Path에 설정을 배정합니다. 장치 연결 정보에 rkisp1_selfpath가 있으면 경로가 둘이고 없으면 하나입니다. Camera에 등록된 스트림이 둘이어도 두 출력을 동시에 받을 수 있다는 뜻은 아닙니다.

RkISP1은 미리보기와 RAW를 함께 역할로 요청하면 후보를 반환하지 않습니다. 직접 만들거나 수정한 설정에서는 `RkISP1CameraConfiguration::validate()`가 먼저 경로 수를 넘는 뒤쪽 항목을 자른 다음 원시 데이터와 처리 영상을 정리합니다. 경로가 둘일 때 처리 영상, RAW, 처리 영상 순서라면 마지막 항목을 먼저 자르고 RAW도 지워 처리 영상 하나만 남깁니다. 첫 항목이 RAW라면 그 하나만 남습니다.

남은 항목은 Main Path와 Self Path를 차례로 시험합니다. 먼저 조정 없는 시도를 하고, 안 되면 같은 순서로 조정을 허용합니다. Dewarper를 쓰지 않을 때 조정 없는 시도는 경로 검사에서 값이 바뀌면 실패합니다. Dewarper를 쓰면 경로 값의 변경만으로는 실패하지 않고 Dewarper 출력의 검사에서 값이 바뀌면 실패합니다. 두 항목 중 첫째가 양쪽에 맞으면 둘째부터 평가하며, 남은 경로가 모두 거절하면 `Invalid`입니다. 앞서 정한 배정을 되돌려 다른 조합을 찾지는 않으므로 평가 순서가 결과에 영향을 줍니다.

### 경로 수용, 조정, 거절의 분기

```mermaid
flowchart TB
  v1["validate · 개수·RAW 정리"]
  v2["validate · 평가 순서 결정"]
  v3["validate · 무조정 시도"]
  v4["validate · 조정 시도"]
  v5["validate · 경로 확정"]
  v6["validate · Invalid 반환"]
  v1 -->|"남은 항목"| v2
  v2 -->|"항목별 평가"| v3
  v3 -->|"그대로 수용"| v5
  v3 -->|"두 경로 불가"| v4
  v4 -->|"조정해 수용"| v5
  v4 -->|"모두 거절"| v6
  v5 -->|"다음 항목 있음"| v3
```

[영상 노드 시험과 센서 적용](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-developers.html#developer-try-versus-set-format)

## 장치별 차이와 프레임 확인

imx8-isi는 첫 항목이 원시 데이터면 다른 항목도 같은 원시 포맷과 크기로 맞추고, 처리 영상이면 원시 항목을 YUYV로 바꿉니다. 항목이 둘 이상이면 입력 폭 상한은 2048이며 알맞은 센서 크기가 없으면 `Invalid`입니다. Raspberry Pi의 VC4와 PiSP는 원시 항목 하나와 처리 영상 하나를 개수 검사에서 함께 허용하지만 이후 포맷 검사까지 통과해야 합니다.

설정에 성공한 뒤 앱은 촬영할 버퍼와 제어 값을 담은 Request를 큐에 넣습니다. imx8-isi의 `bufferReady()`는 각 버퍼의 완료를 받아 마지막 버퍼까지 끝나면 Request 완료를 알립니다. 두 출력의 프레임을 확인할 때 한 버퍼의 도착만으로 촬영 전체가 끝났다고 판단하지 마십시오.

`RkISP1CameraConfiguration::validate()`에서 절단과 경로 배정 순서를 먼저 읽고, 실제 적용은 `PipelineHandlerRkISP1::configure()`에서 확인하십시오. imx8-isi의 조합을 변경한다면 `ISICameraConfiguration::validate()`와 `PipelineHandlerISI::configure()`를 함께 살펴보고 장치의 경로 지원도 확인합니다. 대상 보드에서는 요청과 최종 항목 수, 포맷 및 크기를 비교하고 `configure()` 반환값과 각 버퍼의 프레임 상태를 확인합니다.

[둘째 미디어 링크 실패 뒤의 상태](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html#dev-link-activation-callers)
