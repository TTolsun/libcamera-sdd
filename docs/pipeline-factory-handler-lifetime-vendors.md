# 새 보드의 기본 지원과 추가 구현

새 보드에서 첫 프레임을 얻으려면 기존 장치 처리와 센서 지원을 확인한 뒤 필요한 부분만 구현해야 합니다. 카메라가 목록에 나타나는지부터 시작해 센서 정보와 화질 계산을 준비하고, 실제 영상으로 모드와 제어 반영을 확인합니다.

[앱에서 카메라까지의 연결 경로](index.md#fig-stack) · [cam -l의 시작과 목록 결과](#fig-empty-list-verdict)
{: .chapter-route}

## 기존 지원과 첫 프레임 확인 {#support-scope-classification}

장치별 카메라 처리를 맡는 파이프라인 핸들러가 이미 보드의 장치를 지원하는지 먼저 확인합니다. 공식 문서에는 전용 핸들러의 예로 Intel IPU3와 Raspberry Pi 3·4·Zero가 있고, 범용 핸들러에는 USB 비디오 클래스 카메라용 uvcvideo와 i.MX7 등을 위한 simple이 있습니다. 목록에 없으면 추가 조사가 필요하고, 목록에 있어도 대상 보드에서의 동작을 따로 확인해야 합니다.

cam -l에 번호가 붙은 카메라가 보이면 cam -c 1로 획득과 기본 설정 생성을 시도합니다. Using camera … as cam0는 두 단계의 성공을 뜻합니다. Failed to get default 스트림 configuration은 획득한 뒤 설정 생성에 실패했다는 뜻이므로 핸들러를 새로 만들기 전에 설정 실패를 조사합니다.

이어서 cam -c 1 `--capture=1`에서 완료 줄을 확인합니다. 시작 안내나 취소된 Request는 완료로 세지 않습니다. 완료 줄 하나는 취소되지 않은 Request 하나의 완료만 보여 주므로 영상 내용과 화면 표시, 연속 촬영을 따로 확인합니다.

빈 목록이나 종료 코드 0만으로 미지원이라 판단하지 않습니다. 장치와 커널 드라이버, 핸들러의 빌드 포함 여부와 시도 설정, 접근 권한을 확인하고 다시 시험합니다.

### cam -l의 시작과 목록 결과 {#fig-empty-list-verdict}

~~~mermaid
flowchart TB
  v1["CamApp#40;호출 스레드#41; · start#40;#41; 호출"]
  v2["CamApp#40;호출 스레드#41; · 시작 오류 출력과 실패 종료"]
  v3["CamApp#40;호출 스레드#41; · 머리말 출력과 목록 조회"]
  v4["CamApp#40;호출 스레드#41; · 항목 없는 빈 목록"]
  v5["CamApp#40;호출 스레드#41; · 항목별 번호와 이름 출력"]
  v1 -->|"시작 실패"| v2
  v1 -->|"시작 성공, -l 지정"| v3
  v3 -->|"항목 없음"| v4
  v3 -->|"항목 있음"| v5
~~~

[시작 성공과 빈 목록](first-camera-check-developers.md#normal-flow)

## PipelineHandler 등록과 구현 {#vendor-registration}

기존 핸들러가 장치를 맡지 못한다고 확인되면 `PipelineHandler`를 상속하고 `match()`를 구현한 뒤 `REGISTER_PIPELINE_HANDLER`로 이름을 등록합니다.

UVC는 PipelineHandlerUVC를 uvcvideo라는 이름으로 등록합니다. 새 이름이 기존 등록 이름과 중복되지 않는지 확인합니다.

같은 장치를 반복해서 시도한다면 장치 점유와 카메라 등록을 확인하고 중복 카메라 ID로 등록이 거절됐는지 로그를 조사합니다.

### 목록 유무와 반환값에 따른 팩토리 반복 {#fig-preferred-list}

~~~mermaid
flowchart TB
  v1["관리자 · 선호 목록 값을 확인합니다."]
  v2["관리자 · 목록의 다음 이름을 찾습니다."]
  v3["관리자 · 등록된 다음 팩토리를 고릅니다."]
  v4["관리자 · 선택한 팩토리로 새 핸들러를 만든 뒤 match#40;#41;를 호출합니다."]
  v5["관리자 · 탐색을 마칩니다."]
  v1 -->|"목록 있음"| v2
  v1 -->|"목록 없음"| v3
  v2 -->|"모르는 이름 건너뛰기"| v2
  v2 -->|"아는 이름"| v4
  v2 -->|"남은 이름 없음"| v5
  v3 -->|"팩토리 있음"| v4
  v3 -->|"남은 팩토리 없음"| v5
  v4 -->|"true면 반복"| v4
  v4 -->|"false, 목록 있음"| v2
  v4 -->|"false, 목록 없음"| v3
~~~

[팩토리 선택과 장치 점유](first-camera-check-developers.md#match-loop)

## RAW 센서 드라이버 요구사항 {#vendor-driver-requirements}

영상 처리 전 센서 데이터인 RAW를 사용하는 경우 센서 로그의 matched by 뒤가 `CameraSensorRaw`인지 확인합니다. 초기화 실패로 이 로그가 없다면 Failed to create 센서보다 앞선 같은 센서의 오류부터 살펴봅니다.

`CameraSensorRaw`는 픽셀 배열의 크롭 경계인 CROP_BOUNDS, 기본 영역인 CROP_DEFAULT, 현재 영역인 CROP을 조회합니다. 하나라도 실패하면 초기화가 중단되므로 드라이버 공급자에게 세 영역의 지원을 요청합니다.

빛을 받는 시간인 노출과 신호를 키우는 아날로그 게인, 수평·수직 여백, 픽셀 속도, 카메라 배치 정보가 필요합니다. 각각 V4L2_CID_EXPOSURE, V4L2_CID_ANALOGUE_GAIN, V4L2_CID_HBLANK, V4L2_CID_VBLANK, V4L2_CID_PIXEL_RATE, V4L2_CID_CAMERA_ORIENTATION 중 하나라도 없으면 오류가 나므로 커널 드라이버를 수정해야 합니다.

검사는 노출 제어의 존재만 확인하므로 단위가 영상의 줄 수인지도 공급자에게 확인합니다. 반전을 쓴다면 반전 제어가 쓰기 가능하고 변경된 색 픽셀 배열을 드라이버가 올바르게 알리는지도 확인합니다. CameraSensorLegacy는 배치 제어가 없어도 그 자체로 실패하지 않고 영역 조회 실패에는 기본값을 사용하므로 같은 실패 기준을 적용하지 않습니다.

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

## CameraSensorHelper와 튜닝 {#vendor-helper-tuning}

센서에 쓰는 게인 코드는 실제 신호 증폭 배율과 같지 않으며 변환 규칙도 센서마다 다릅니다. `CameraSensorHelper`가 코드와 배율을 양방향으로 변환하므로 사용할 libcamera 버전에 해당 모델이 등록되어 있는지 확인하고 없으면 변환을 구현합니다.

화질을 조정하는 튜닝은 게인 변환과 별개입니다. 대상 플랫폼과 센서에 맞는 튜닝 파일을 준비하고 제품에서 사용할 조명과 모드로 화질을 평가합니다. 같은 센서를 다른 플랫폼에서 지원한다는 사실만으로 파일을 재사용하지 않습니다.

지원 센서 목록에 모델이 있어도 원하는 모드와 튜닝 상태, 대상 보드의 검증 여부는 알 수 없습니다. 목록에 없는 센서도 Linux 커널이 지원하면 확장할 수 있지만 필요한 통합 작업량은 따로 확인합니다.

## IPA 구현과 설치 {#vendor-ipa}

영상 통계로 노출과 색 등을 계산하는 별도 모듈을 IPA라고 합니다. 대상 핸들러와 이름 및 버전이 맞고 제품 요구를 충족하면 기존 모듈을 사용합니다. 센서만 바뀌었다면 먼저 `CameraSensorHelper`의 게인 변환과 튜닝 파일을 확인하고, 필요한 계산이 없을 때 핸들러의 인터페이스에 맞춰 IPA를 구현하거나 수정합니다.

공유 객체는 ipaModuleInfo와 ipaCreate를 C 연결 규약으로 내보내야 합니다. 새 핸들러에는 pipeline_ipa_mojom_mapping을 등록하고, 새 IPA는 supported_ipas와 ipas 선택지에 연결해 빌드에서 선택되게 합니다. shared_module의 설치와 ipa_names도 설정하고 핸들러에서 프록시 클래스와 최소·최대 버전을 지정해 `IPAManager::createIPA`를 호출합니다.

설치본이 선택됐는지 ipa.module_paths와 모듈의 이름 및 버전을 확인합니다. 서명 검증이 가능하고 검증에 성공하면 IPA는 같은 프로세스의 별도 스레드에서 실행됩니다. 다만 ipa.force_isolation이 참이면 격리되며, 서명 검증을 지원하지 않는 빌드나 서명이 없거나 검증에 실패한 경우에도 별도 프로세스로 격리됩니다. 아래 그림의 설치 후 재서명은 서명 대상에 포함해 libcamera와 함께 빌드한 모듈의 사례입니다. 설치 후 바이너리가 바뀌면 서명을 다시 확인합니다. 따로 빌드한 모듈은 자동 서명되지 않으므로 격리에 필요한 실행 가능 워커와 사용자·네트워크 네임스페이스 환경도 준비합니다.

### 설치본의 서명 확인 시점 {#fig-vendors-signature-and-isolation}

~~~mermaid
flowchart TB
  v1["설치 · RPATH 정리 · 설치 중 바이너리가 바뀌어 빌드 때의 서명이 무효가 됩니다."]
  v2["설치 후 · 설치본 재서명 · 설치된 모듈을 대상으로 .sign 파일을 다시 만듭니다."]
  v1 --> v2
  v3["패키징 · 산출물 대조 · 이후 바이너리를 바꿨다면 서명이 여전히 맞는지 확인합니다."]
  v2 --> v3
  v4["실행 · 서명 검증 · 검증 결과가 실행 방식을 정합니다."]
  v3 --> v4
~~~

[서명 검증과 실행 방식](ipa-loading-isolation-developers.md#proxy-decision)

## 센서 모드 확인과 실패 후 조치 {#vendor-sensor-mode-request}

제품에 필요한 화각과 센서 모드는 설정 성공만으로 판정하지 않습니다. 성공 후 드라이버가 돌려준 크기와 포맷 코드, 센서에서 읽을 영역인 크롭을 요청과 대조합니다. 이웃 픽셀을 합치는 비닝과 일부 픽셀을 건너뛰는 스키핑은 드라이버 자료로 확인합니다.

설정에 실패하면 검증, 반전, 포맷 설정 중 실패 지점과 실제 장치 상태를 확인한 뒤 다시 설정합니다.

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

[센서 설정의 결정과 적용](sensor-configuration-validation-developers.md#developer-sensor-mode-model)

## 결과 반환과 실제 장치 상태 {#vendor-ipa-results}

RkISP1 IPA의 정상 경로에서는 요청받은 프레임 번호로 결과를 돌려줘야 합니다. 처리된 영상을 만드는 비RAW의 computeParams는 paramsComputed와 bytesused를, processStats는 metadataReady와 메타데이터를 반환합니다. RAW의 processStats도 통계 버퍼 없이 bufferId 0을 처리하고 metadataReady를 반환하는지 확인합니다.

결과 신호가 빠지면 Request가 완료되지 않을 수 있으므로 반복 촬영에서 프레임별 반환과 완료를 대조합니다. 통계 버퍼가 취소되면 IPA 호출과 metadataReady가 없으므로 Request 완료만으로 IPA 처리 성공을 판정하지 않습니다. 신호와 완료를 확인해도 영상과 통계의 프레임 일치, 메타데이터 정확성은 별도 시험이 필요합니다.

ISI 경로는 별도로 확인합니다. 획득에 성공한 뒤 크로스바 라우트를, configure에 성공한 뒤 장치 사이의 연결인 미디어 링크와 각 패드의 포맷을 장치에서 다시 읽습니다. 공통 포맷 전달은 코드와 크기만 비교하므로 요구하는 색 공간도 따로 대조합니다. 설정 전에 미디어 링크가 꺼져 있다는 사실만으로는 결함이라 판단하지 않습니다.

ISI 설정이 중간에 실패하면 앞서 적용된 미디어 링크와 포맷이 남을 수 있습니다. media-ctl -p로 실제 미디어 링크를 확인하고 저장된 상태를 반환하는 `flags()`와 비교한 뒤 재시도 방식을 정합니다. 별개의 RkISP1 경로에서 쓰는 disableLinks 방식은 변경 가능한 미디어 링크를 끄고 다시 맞추지만 미디어 장치 전체에 적용되므로 그 방식을 고려한다면 다른 카메라의 사용 여부를 먼저 확인합니다.

### 라우트와 포맷의 적용 시점 {#map-vendor-candidate-and-active-route-part-2}

~~~mermaid
flowchart TB
  v1["탐색 · 경로 기록과 표 작성 · 이때 미디어 링크와 라우트를 바꾸거나 라우트 표를 장치에 쓰지 않습니다."]
  v2["처음 · 첫 획득의 표 적용 · 라우트 표 적용에 실패하면 카메라 획득도 실패합니다."]
  v1 --> v2
  v3["이후 · 이미 획득한 경우 · 이미 획득한 카메라가 있으면 라우트 표를 다시 적용하지 않습니다."]
  v1 --> v3
  v4["구성 · 미디어 링크와 포맷 설정 · 미디어 링크를 먼저 켜고 센서 포맷을 뒤의 장치들에 전달합니다."]
  v2 --> v4
  v3 --> v4
  v5["확인 · 성공 뒤 상태 판정 · 라우트는 획득 성공 뒤에, 미디어 링크와 포맷은 구성 성공 뒤에 확인합니다."]
  v4 --> v5
~~~

[포맷 전파와 색 공간 검사](media-links-format-negotiation-developers.md#dev-format-propagation-and-color-space)

## 프레임 시간과 제어 반영 확인 {#vendor-control-delay}

프레임은 영상 한 장입니다. 별도의 디지털 크롭이 없는 예에서는 출력 폭에 수평 여백을 더한 값과 출력 높이에 수직 여백을 더한 값을 곱한 뒤 픽셀 속도로 나누어 프레임 시간을 계산합니다. 현재 V4L2_CID_HBLANK, V4L2_CID_VBLANK, V4L2_CID_PIXEL_RATE를 읽어 계산하고 연속 영상의 간격과 비교합니다. 다른 모드에서는 계산에 사용할 크기와 조건을 드라이버 자료로 확인합니다. `CameraSensorRaw`의 타이밍 범위는 현재 여백이 아니라 여백의 최솟값과 최댓값으로 만든 범위입니다.

조명과 다른 자동 제어를 고정하고 노출과 게인을 각각 바꿔 영상 버퍼의 sequence에서 밝기가 달라진 프레임을 찾습니다. 요청부터 변화까지의 전체 지연과 센서 쓰기 시도부터 변화까지의 프레임 수를 따로 측정하고 전체 지연을 제품 허용치와 비교합니다.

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
