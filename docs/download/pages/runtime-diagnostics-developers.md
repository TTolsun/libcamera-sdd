# 설정 우선순위와 재현 가능한 지연 측정

검토용 문서

설정을 바꿨는데 지연 값이 그대로라면 먼저 실행 중인 libcamera가 어느 설정을 선택했고 실제로 어떤 처리 경로를 사용했는지 확인합니다. 설정 파일의 존재와 측정값의 변화만으로는 적용 여부나 비교 구간의 일치를 증명할 수 없습니다.

추적 도구 LTTng는 특정 지점의 시각을 기록합니다. 영상 알고리즘 모듈 IPA의 호출 구간은 앱 전체 지연과 다릅니다. Debayer는 Bayer 원본에서 색 영상을 만듭니다. CPU로 처리하는 경로와 EGL을 통해 GPU로 처리하는 경로가 있습니다. 실제 경로와 측정 시작·종료 지점을 확인해 비교합니다.

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [설정 파일 선택 경로](#d1-fig-developers-configuration-lookup)

## 설정 파일 탐색과 적용 값

GlobalConfiguration은 `CameraManager`에 묶인 전역 설정을 읽습니다. 사용자 파일을 먼저 찾고, 없을 때 시스템 설정과 데이터 디렉터리를 차례로 확인합니다. 파일은 병합하지 않고 처음 발견한 파일 하나만 사용합니다.

`XDG_CONFIG_HOME`이 정의되지 않았을 때만 HOME/.config를 사용합니다. `XDG_CONFIG_HOME`이 빈 문자열이면 사용자 경로를 건너뜁니다. ENOENT가 아닌 열기 오류, 파싱 오류 또는 version이 1이 아닌 경우에는 탐색을 멈추고 파일 설정을 적용하지 않습니다. 이후 환경 변수 처리는 계속합니다.

데이터 경로 상수에는 이미 libcamera 디렉터리가 포함됩니다. 안내 문서의 추가 libcamera 경로와 다르므로 빌드에 지정된 경로를 확인하십시오.

각 후보의 결과에 따라 세 가지 중 하나를 선택합니다.

| 순서 | 설정 파일 후보 |
| --- | --- |
| 사용자 | XDG_CONFIG_HOME/libcamera/configuration.yaml |
| 시스템 | LIBCAMERA_SYSCONF_DIR/configuration.yaml |
| 데이터 | LIBCAMERA_DATA_DIR/configuration.yaml |

### <a id="d1-fig-developers-configuration-lookup"></a>설정 파일 선택 경로

```mermaid
flowchart TB
  v1["후보 · 순서대로 선택 · 사용자, 시스템, 데이터 순서로 확인합니다."]
  v2["없음 · ENOENT · 다음 후보를 확인하고 후보가 없으면 파일 없이 종료합니다."]
  v1 --> v2
  v3["유효 · 파일 사용 · 선택한 파일을 사용하고 탐색을 종료합니다."]
  v1 --> v3
  v4["오류 · 탐색 중단 · 다른 열기 오류나 파싱 또는 버전 오류면 파일 없이 종료합니다."]
  v1 --> v4
```

## 환경 변수의 덮어쓰기 범위

GlobalConfiguration은 아래 여섯 환경 변수가 비어 있지 않으면 해당 설정을 교체합니다. 목록도 기존 목록에 추가하지 않습니다. LIBCAMERA_IPA_FORCE_ISOLATION은 0을 포함해 비어 있지 않은 모든 값에서 `true`가 됩니다.

환경 변수는 `utils::secure_getenv`로 읽습니다. 보안 실행에서 차단되는지는 빌드의 secure_getenv 또는 issetugid 지원에 달려 있으며 둘 다 없으면 getenv를 사용합니다. 설정 노드의 값이 실제 사용으로 이어지는지도 해당 사용처에서 확인해야 합니다.

IPAManager의 force_isolation 읽기는 HAVE_IPA_PUBKEY 조건 안에 있습니다. `IPAProxy::resolvePath`는 proxy_paths의 각 항목을 디렉터리로 보고 워커 파일 이름을 붙입니다. 설정 경로 다음에는 설치 전이면 빌드 경로만, 설치본이면 IPA_PROXY_DIR을 확인합니다. 함수 주석과 안내 문서의 표현보다 구현이 우선입니다.

예를 들어 LIBCAMERA_RPI_TUNING_FILE은 IPA별 예외입니다. 값이 비어 있지 않으면 `IPAProxy::configurationFile`이 호출하는 ipaConfigurationFile이 파일 존재를 검사하지 않고 config_paths보다 먼저 반환합니다. 반환된 경로가 실제로 열렸는지는 별도로 확인하십시오.

| 환경 변수 | 대상과 사용처 |
| --- | --- |
| LIBCAMERA_IPA_CONFIG_PATH | ipa.config_paths, IPAProxy 설정 파일 탐색 |
| LIBCAMERA_IPA_FORCE_ISOLATION | ipa.force_isolation, IPAManager |
| LIBCAMERA_IPA_MODULE_PATH | ipa.module_paths, IPAManager |
| LIBCAMERA_IPA_PROXY_PATH | ipa.proxy_paths, `IPAProxy::resolvePath` |
| `LIBCAMERA_PIPELINES_MATCH_LIST` | `pipelines_match_list`, 파이프라인 선호 목록 |
| LIBCAMERA_SOFTISP_MODE | software_isp.mode, SoftwareIsp 처리 경로 선택 |

## 로그와 LTTng 추적 지점

기본 로그는 표준 오류로 출력됩니다. LIBCAMERA_LOG_FILE은 출력 대상을 지정하고 syslog도 선택할 수 있습니다. `LIBCAMERA_LOG_LEVELS`에 Configuration:DEBUG,Benchmark:INFO처럼 범주와 수준을 지정하고, LIBCAMERA_LOG_COLOR로 색상을 조정합니다. 기본 로그 확인 절차와 IPA 조회 및 격리는 관련 기존 문서를 참조하십시오.

LTTng는 특정 지점의 시각을 기록합니다. Meson의 tracing 설정과 lttng-ust 의존성이 설치본에 반영되었는지 확인하고, 사용자 공간의 libcamera 이벤트를 활성화한 세션에서 앱을 실행하십시오. 추적 지원이 없으면 일반 Macro는 인자를 빈 함수에 전달하고 IPA 시작과 종료 Macro는 코드를 만들지 않습니다.

실제 IPA 이벤트 이름은 ipa_call_begin과 ipa_call_end입니다. 안내 문서의 start와 finish 표기와 다르며 IPA 추적 분석기도 begin과 end를 짝짓습니다. 실제 호출 위치와 짝이 맞는 수집 결과를 대상 파이프라인에서 확인하십시오. 이 스크립트는 IPA 호출 구간을 분석하며 앱 전체 지연을 뜻하지 않습니다.

추적 지원이 포함된 빌드와 LTTng 사용자 공간 추적 환경이 필요합니다.

### 추적 수집 절차

```mermaid
flowchart TB
  v1["준비 · 지원 확인 · 실행할 libcamera의 추적 지원을 확인합니다."]
  v2["설정 · 세션과 이벤트 활성화 · libcamera 사용자 공간 이벤트를 선택합니다."]
  v1 --> v2
  v3["실행 · 세션 시작과 앱 실행 · 정해진 입력으로 이벤트를 수집합니다."]
  v2 --> v3
  v4["분석 · 세션 중지와 확인 · 실제 이벤트 이름과 짝을 확인합니다."]
  v3 --> v4
```

## 지연 구간과 벤치마크 경계

`PipelineHandler::queueRequest`의 request_queue와 `PipelineHandler::doQueueRequest`의 request_device_queue 사이에는 Fence 준비와 장치 큐 한도 대기가 포함될 수 있습니다. 두 이벤트의 차이를 순수 장치 처리 시간으로 부르지 마십시오.

`Request::Private::completeBuffer`의 추적은 대기 버퍼 집합에서 해당 버퍼를 제거하기 전입니다. `PipelineHandler::completeBuffer`는 그 전에 `bufferCompleted`를 발신합니다. `Request::Private::complete`는 상태를 바꾼 뒤 request_complete를 기록하며, `PipelineHandler::completeRequest`는 제출 순서에 따라 `Camera::requestComplete`를 호출합니다. 따라서 request_complete와 앱의 `requestCompleted` 관찰 시각은 다를 수 있습니다.

`Request::reuse`는 재사용 추적을 기록한 뒤 상태와 제어 값을 초기화합니다. `ReuseBuffers`는 기존 버퍼를 다시 연결하지만 Fence는 재사용하지 않습니다. Fence를 사용하는 경우 `ReuseBuffers` 플래그를 사용하지 마십시오. 호출 시 request_queue와 request_device_queue는 Request 포인터를, request_complete와 request_complete_buffer는 `Request::Private` 포인터를 받으므로 주소가 같다고 가정하지 마십시오. 동시 Request마다 서로 다른 앱 cookie를 할당하고, 앱 로그의 제출 번호와 재사용 경계를 함께 기록하십시오. 주소나 cookie는 반복될 수 있으며 빌드마다 디코딩된 필드도 다를 수 있습니다. 확인 가능한 정보를 대조해 유일하게 연결되는 이벤트만 매칭하고, 모호한 구간은 제외하십시오. 자세한 완료 절차는 Request 완료와 재사용 문서를 참조하십시오.

Benchmark는 기본적으로 30 프레임을 건너뛰고 다음 30 프레임을 측정합니다. software_isp.measure.skip과 software_isp.measure.number로 바꾸며 number가 0이면 측정하지 않습니다. 설정한 프레임 수에 도달한 finishFrame에서 개별 프레임 값이 아닌 총 시간과 프레임당 평균 집계값을 기록합니다.

`DebayerCpu::process`는 DMA 동기화 전 startFrame부터 동기화 해제 뒤 finishFrame까지 측정합니다. 조회표 갱신, 매핑과 처리 스레드 대기는 포함하고 캡처, 처리 전 대기와 출력 신호는 제외합니다. 매핑 실패 시 finishFrame 없이 반환하지만 해당 프레임은 측정 프레임 수에 포함됩니다. 따라서 실패 시간은 합계에서 빠지고 평균의 분모에는 포함되어 평균이 왜곡될 수 있습니다. 마지막 측정 프레임에서 매핑에 실패하면 결과가 출력되지 않습니다.

`DebayerEGL::process`는 startFrame부터 GPU 처리, 필요할 때의 CPU 통계와 출력 동기화를 거친 finishFrame까지 측정합니다. 처리 실패 경로에서도 finishFrame을 호출하므로 실패 시간도 집계에 포함됩니다. 실패가 발생한 실행의 내장 집계값은 성공 결과로 사용하지 말고 버린 뒤 실패 없이 다시 측정하거나 별도 계측으로 프레임별 결과를 수집하십시오. `SwStatsCpu::processFrame`의 별도 측정은 통계를 계산하는 프레임만 다루며 Debayer 결과와 합산하거나 같은 구간으로 비교하지 않습니다.

완료 이벤트와 앱의 관찰 시각은 서로 다른 지점입니다.

### Request 완료와 앱 관찰

```mermaid
flowchart TB
  v1["제출 · request_queue · 준비 대기가 시작될 수 있습니다."]
  v2["장치 · request_device_queue · 취소 확인 전 지점입니다. 이미 취소된 Request는 장치 큐 호출 없이 완료됩니다."]
  v1 --> v2
  v3["완료 · request_complete · Request 상태를 변경한 뒤 기록합니다."]
  v2 --> v3
  v4["통지 · requestCompleted 발신 · 제출 순서를 기다린 뒤 앱에 알릴 수 있습니다."]
  v3 --> v4
  v5["재사용 · request_reuse · Request를 초기화하고 다시 제출할 수 있습니다."]
  v4 --> v5
```

## 같은 입력의 변경 전후 비교

예를 들어 두 실행 모두 DebayerCpu를 사용하도록 YAML 최상위에 version: 1을 두고, 그 형제인 configuration 아래 software_isp에 mode: cpu와 threads: 2 또는 threads: 4를 중첩합니다. LIBCAMERA_SOFTISP_MODE 환경 변수의 간섭을 제거하고, 같은 카메라와 해상도, 픽셀 포맷, 프레임 속도, 노출 조건, 버퍼 수와 앱을 고정한 채 threads만 바꾸어 비교하십시오. 각 실행에서 선택된 파일과 환경 변수, 빌드, 측정 시작과 끝, skip과 number, CPU 부하 및 전원과 주파수 조건을 기록합니다. 값은 예시이며 성능 향상을 보장하지 않습니다.

먼저 GlobalConfiguration의 선택 결과와 Benchmark가 읽을 값을 확인하고, 실제 SoftwareIsp 처리 경로를 확인한 다음 동일한 구간에서 실패 없이 수집한 집계값을 반복 비교하십시오. 프레임별 비교가 필요하면 별도로 계측하십시오. gpu 설정은 실제 GPU 사용의 증거가 아닙니다. SoftwareIsp 구현은 EGL 지원 빌드에서 디스플레이를 찾지 못하면 CPU를 선택하며, EGL 지원이 없는 빌드도 CPU 경로를 사용합니다. 로그만으로 경로가 확정되지 않으면 해당 객체 생성 지점을 관찰하십시오.

설정 오류, 취소, 버퍼 오류와 CPU 매핑 실패 또는 EGL 처리 실패를 기록합니다. 실패가 발생한 실행의 내장 집계값은 버리고 실패 없이 다시 측정하거나 별도 계측으로 프레임별 결과를 수집하십시오. 수집되지 않은 이벤트나 로그는 적용 성공의 증거가 아닙니다. 제품 수용 시험은 첫 프레임 문서의 설정 고정과 지연 수용 시험으로 이어집니다.

변경 대상 하나를 제외한 시험 조건을 고정합니다.

### 동일 입력 비교 절차

```mermaid
flowchart TB
  v1["기준 · 기준 조건 기록 · 설정 후보와 입력 및 측정 구간을 기록합니다."]
  v2["확인 · 실제 경로 확인 · 선택된 설정과 CPU 또는 EGL 사용을 확인합니다."]
  v1 --> v2
  v3["변경 · 단일 값 변경 · 동일한 입력과 측정 조건으로 다시 실행합니다."]
  v2 --> v3
  v4["판독 · 성공 표본 비교 · 실패와 취소를 분리해 반복 결과를 비교합니다."]
  v3 --> v4
```

[설정 고정과 지연 수용 시험](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html#vendor-latency-test) · [카메라 발견](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html) · [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) · [Request 취소와 재사용](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html) · [IPA 선택과 격리](https://ttolsun.github.io/libcamera-sdd/ipa-loading-isolation-developers.html) · [새 보드·핸들러·IPA](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html)

[빌드와 기여·코드 색인](https://ttolsun.github.io/libcamera-sdd/build-contribution-code-index-developers.html)
