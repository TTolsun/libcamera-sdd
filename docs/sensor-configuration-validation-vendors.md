# 센서 연결과 튜닝

다른 프로그램에서 미리보기가 나오던 센서가 libcamera에서는 시작부터 멈출 수 있습니다. libcamera는 앱을 대신해 센서의 영상 포맷뿐 아니라 노출과 타이밍 정보도 읽기 때문입니다. 사용하는 센서와 보드에서 드라이버가 필요한 정보를 제공하고 요청한 동작이 실제로 나타나는지 확인해야 합니다.

[RkISP1 비RAW 영상의 제어 되먹임](index.md#fig-feedback) · [RAW 센서의 영역 조회와 필수 제어 검사](#fig-vendor-driver-requirements)
{: .chapter-route}

## RAW 센서 정보와 초기화 실패 {#vendor-driver-requirements}

영상 처리 전의 센서 데이터를 RAW라고 합니다. 먼저 센서 로그의 matched by 뒤가 `CameraSensorRaw`인지 확인합니다. 초기화가 실패해 이 로그가 없으면 Failed to create 센서보다 앞선 같은 센서의 오류를 살펴봅니다.

`CameraSensorRaw`는 픽셀 배열의 크롭 경계인 CROP_BOUNDS, 기본 영역인 CROP_DEFAULT, 현재 영역인 CROP을 조회합니다. 하나라도 조회하지 못하면 초기화가 중단되므로 드라이버 공급자에게 세 영역의 지원을 확인합니다.

빛을 받는 시간인 노출과 신호를 키우는 아날로그 게인 외에 수평·수직 여백, 픽셀 속도, 카메라 배치 정보도 필수입니다. 각각 V4L2_CID_EXPOSURE, V4L2_CID_ANALOGUE_GAIN, V4L2_CID_HBLANK, V4L2_CID_VBLANK, V4L2_CID_PIXEL_RATE, V4L2_CID_CAMERA_ORIENTATION이 없으면 오류가 나므로 커널 드라이버를 수정해야 합니다.

검사는 노출 제어의 존재만 확인하므로 값의 단위가 영상의 줄 수인지도 공급자에게 확인합니다. 상하좌우 반전을 쓴다면 반전 제어에 쓸 수 있고 반전으로 바뀐 색 픽셀 배열을 드라이버가 올바르게 알리는지도 확인합니다. CameraSensorLegacy는 배치 제어가 없어도 그 자체로 실패하지 않고 영역 조회 실패에는 기본값을 사용하므로 같은 기준을 적용하지 않습니다.

### RAW 센서의 영역 조회와 필수 제어 검사 {#fig-vendor-driver-requirements}

~~~mermaid
flowchart TB
  v1["CameraSensorRaw · 크롭 영역 조회"]
  v2["CameraSensorRaw · 필수 제어 확인"]
  v3["CameraSensorRaw · 초기화 실패"]
  v4["CameraSensorRaw · 다음 초기화 진행"]
  v5["CameraSensorRaw · 오류 반환"]
  v1 -->|"조회 성공"| v2
  v1 -->|"조회 실패"| v3
  v2 -->|"모두 있음"| v4
  v2 -->|"하나라도 없음"| v5
~~~

[IPA 구현과 설치](pipeline-factory-handler-lifetime-vendors.md#vendor-ipa)

## 게인 변환과 튜닝 준비 {#vendor-helper-tuning}

센서에 쓰는 게인 코드는 실제 배율과 같지 않고 변환 규칙도 센서마다 다릅니다. `CameraSensorHelper`가 코드와 배율을 양방향으로 변환하므로 사용할 libcamera 버전에 해당 모델이 등록되어 있는지 확인하고 없으면 변환을 구현합니다.

화질 조정은 이 변환과 별개입니다. 대상 플랫폼과 센서에 맞는 튜닝 파일을 준비하고 실제 조명과 모드에서 화질을 평가합니다. 같은 센서를 다른 플랫폼에서 지원한다는 사실만으로 파일이 호환되지는 않습니다.

지원 센서 목록에 모델이 있어도 원하는 모드와 튜닝 상태 또는 대상 보드의 검증 여부는 알 수 없습니다. 목록에 없는 센서도 Linux 커널이 지원하면 확장할 수 있지만 필요한 통합 작업량은 따로 확인해야 합니다.

## 센서 모드 확인과 실패 후 조치 {#vendor-sensor-mode-request}

제품에서 원하는 화각과 센서 모드를 확인할 때는 설정 성공만으로 판단하지 않습니다. 성공 후 드라이버가 돌려준 크기와 포맷 코드, 센서에서 읽을 영역인 크롭을 요청과 대조합니다. 이웃 픽셀을 합치는 비닝과 건너뛰는 스키핑은 드라이버 자료로 확인합니다.

설정에 실패하면 검증, 반전, 포맷 설정 중 실패 지점과 실제 장치 상태를 확인한 뒤 다시 설정합니다. 포맷 설정 전에 바뀐 반전이나 RkISP1의 미디어 링크가 바뀐 채 남아 있을 수 있습니다. Raspberry Pi에서는 센서 설정 전에 해제한 버퍼와 지운 External 표시가 복원되지 않을 수 있으므로 구성과 버퍼 할당을 다시 수행해야 합니다.

### 비트 깊이·출력 크기 대조와 포맷 적용 {#fig-vendor-sensor-mode-request}

~~~mermaid
flowchart TB
  v1["센서 구현 · 기본 유효성 검사"]
  v2["센서 구현 · 비트 깊이와 출력 크기 대조"]
  v3["센서 구현 · 유효성 검사 실패로 -EINVAL 반환"]
  v4["센서 구현 · 반전과 포맷 설정 시도"]
  v5["센서 구현 · 일치 항목이 없어 -EINVAL 반환"]
  v1 -->|"통과"| v2
  v1 -->|"거부"| v3
  v2 -->|"일치"| v4
  v2 -->|"불일치"| v5
~~~

[영상 노드 시험과 센서 적용](sensor-configuration-validation-developers.md#developer-try-versus-set-format)

## 프레임 시간과 제어 반영 확인 {#vendor-control-delay}

프레임은 영상 한 장입니다. 별도의 디지털 크롭이 없는 예에서는 출력 폭에 수평 여백을 더한 값과 출력 높이에 수직 여백을 더한 값을 곱한 뒤 픽셀 속도로 나누어 프레임 시간을 계산합니다. 현재 V4L2_CID_HBLANK, V4L2_CID_VBLANK, V4L2_CID_PIXEL_RATE를 읽어 계산하고 연속 영상의 간격과 비교합니다. 다른 모드에서는 계산에 사용할 크기와 조건을 드라이버 자료로 확인합니다. `CameraSensorRaw`의 타이밍 범위는 현재 여백이 아니라 여백의 최솟값과 최댓값으로 만든 범위입니다.

조명과 다른 자동 제어를 고정하고 노출과 게인을 각각 바꿔 영상 버퍼의 sequence에서 밝기가 달라진 프레임을 찾습니다. 요청부터 변화까지의 전체 지연과 센서 쓰기 시도부터 변화까지의 프레임 수를 따로 측정하고 제품 허용 지연과 비교합니다.

DelayedControls의 DEBUG 로그에서 Setting 직전의 프레임 시작 순번으로 쓰기 시점을 살피되 Setting 자체를 쓰기 성공으로 판단하지 않습니다. 쓰기 뒤 지연이 반복해서 다르면 성공 여부를 먼저 확인하고, 센서 사양과 실측이 맞을 때 CameraSensorProperties의 해당 모델 exposureDelay 또는 gainDelay를 조정해 다시 시험합니다.

센서별 지연 정보가 없거나 네 값이 모두 0이면 노출 2, 게인 1, VBLANK 2, HBLANK 2가 기본값으로 쓰이지만 검증된 값은 아닙니다. RkISP1은 HBLANK를 지연 제어에 등록하지 않으며 노출·게인 메타데이터만으로 실제 반영 프레임을 판정할 수 없습니다. 프레임 누락, 정지 후 재시작, 모드 재설정 뒤에도 영상의 밝기 변화를 다시 확인합니다.

### 요청 기록부터 프레임 간격 실측까지 {#fig-vendor-device-comparison}

~~~mermaid
flowchart TB
  v1["검토자 · 요청값 기록"]
  v2["검토자 · 적용 포맷과 영역 확인"]
  v3["검토자 · 현재 타이밍 값으로 계산"]
  v4["검토자 · 프레임 간격 측정·비교"]
  v1 -->|"적용 후"| v2
  v2 -->|"조건 확인"| v3
  v3 -->|"실측 대조"| v4
~~~

[번호와 이력의 한계](frame-control-history-developers.md#history-read)
