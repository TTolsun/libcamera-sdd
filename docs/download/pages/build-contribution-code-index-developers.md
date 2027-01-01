# 빌드 선택과 변경 책임의 코드 색인

검토용 문서

설정 처리 코드를 새로 빌드했는데 시험 목록에 configuration_set이 보이지 않습니다. 공개 API 색인에는 현재 코드와 다른 함수 설명도 나옵니다. 먼저 대상 커밋과 Meson 설정을 고정하고, 시험 등록 여부와 색인의 판을 각각 확인해 주세요.

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [설정 변경의 책임 전달](#d1-fig-developers-responsibility-and-code-index)

## 대상 버전과 빌드 선택

여기서는 공개 libcamera의 프로젝트 버전 0.8.0을 선언한 소스 트리를 기준으로 설명합니다. 제품에 채택된 커밋과 옵션은 별도로 확인해야 합니다. 같은 0.8.0이라도 커밋이 다르면 구현과 문서가 다를 수 있으므로 전체 커밋 식별자와 작업 트리의 변경 여부를 기록해 주세요.

예제로 `Camera::configure()`의 설정 처리 변경을 따라갑니다. Meson에서 test를 `true`로 설정한 뒤 빌드하고 설정 요약의 Sources, Enabled pipelines, Enabled IPA modules, Unit tests를 확인해 주세요. test의 기본값은 `false`이며 활성화하면 시험용 vimc 핸들러와 IPA가 선택에 추가됩니다.

pipelines의 auto는 대상 아키텍처에 맞는 핸들러를 고르고 all은 모두 선택합니다. ipas에 이름이 있어도 대응하는 핸들러가 선택되어야 해당 IPA가 포함됩니다. android, gstreamer, tracing 같은 feature 옵션의 auto는 환경의 의존성에 따라 결과가 달라지므로 요청값과 실제 요약을 함께 보세요.

| 확인 항목 | 판단 |
| --- | --- |
| test | `false`이면 시험을 등록하지 않습니다. `true`로 설정한 뒤 다시 구성하세요. |
| pipelines와 ipas | 요청한 이름과 실제 Enabled 항목을 대조하세요. |
| feature 옵션 | auto는 포함 보장이 아닙니다. 의존성과 실제 요약을 확인하세요. |

## API·ABI 영향과 색인의 판

API는 프로그램이 소스 코드에서 호출하는 함수와 자료형의 약속입니다. ABI는 컴파일된 프로그램과 라이브러리가 함수 호출과 자료 배치를 맞추는 이진 약속입니다. 소스가 다시 컴파일되는지와 기존 실행 파일이 새 라이브러리에서 동작하는지는 따로 확인해야 합니다.

0.y.z에서는 API 또는 ABI가 깨질 때 y를 올리고, 계속되는 개발에는 z를 올리는 규칙입니다. 릴리스 사이의 API·ABI 호환성은 보장되지 않습니다. 현재 공유 라이브러리의 soname은 주 버전과 y를 사용합니다.

공개 색인은 앱이 사용하는 API를, 내부 색인은 구현까지 살피는 개발자를 위한 것입니다. 두 색인의 버전 표시를 Meson의 Sources와 대조하고 전체 커밋도 빌드 기록으로 확인하세요. 표시가 같아도 커밋 일치가 입증되지 않으면 대상 커밋에서 문서를 다시 생성합니다. Git 정보가 없으면 버전 표시가 프로젝트 버전으로 대체될 수 있습니다.

documentation은 기본적으로 auto입니다. Doxygen과 dot이 있으면 공개 및 내부 API 생성 대상이 준비됩니다. 문서 전체 생성에는 Sphinx와 필요한 모듈도 필요하며 doxylink는 1.6.1 이상이어야 합니다. 도구와 의존성을 갖춘 뒤 문서를 빌드하고 생성된 색인을 확인하세요.

## 수정 책임과 관련 장의 코드 색인

설정 변경에서는 앱이 `Camera::generateConfiguration()`으로 설정을 얻어 수정하고 `CameraConfiguration::validate()`의 결과를 살핍니다. 조정된 값은 앱이 수용 여부를 결정합니다. `Camera::configure()`는 획득 상태와 설정의 유효성을 확인한 뒤 `PipelineHandler::configure()`에 처리를 넘깁니다.

핸들러 구현은 검증된 설정을 장치에 적용하고 각 설정에 스트림을 연결합니다. 따라서 앱의 수용 판단을 바꿀지, 공통 검사를 바꿀지, 특정 핸들러의 적용 동작을 바꿀지 먼저 구분하세요. 단일 소유 객체를 오래 빌리는 API를 추가한다면 소유자가 유효성을 보장하는 기간과 빌리는 쪽의 사용 범위를 API에 상세히 문서화해야 합니다.

발견·등록·사용권과 첫 확인, 팩토리·핸들러 선택과 수명, 영상 경로, 프레임 수명, 복구, 호환 계층, 알고리즘, GStreamer, 설정 우선순위·추적·지연 비교에서 각 동작을 이어서 살펴보세요. 호환 앱의 장치 열기 문제는 V4L2CompatManager::openat, 프레임 처리 문제는 CameraStream::process에서 확인합니다. RkISP1 요청 완료 지연은 PipelineHandlerRkISP1::tryCompleteRequest, GStreamer 형식 협상 실패는 gst_libcamera_src_negotiate에서 살펴봅니다.

앱이 카메라를 획득하고 설정을 준비하는 사례입니다.

| 클래스와 함수 | 찾아갈 동작 | 시험과 한계 |
| --- | --- | --- |
| `CameraManager::start()` | [카메라 발견](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html) | configuration_set은 지정된 가상 카메라가 없으면 건너뜁니다. |
| `Camera::configure()`와 `PipelineHandler::configure()` | [스트림 후보와 경로](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html) | configuration_set은 기본·변경·무효 설정을 다루며 제품별 처리를 보장하지 않습니다. |
| `Camera::queueRequest()`와 `PipelineHandler::queueRequest()` | [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) | 캡처는 완료 수를 대조하지만 완료 콜백의 재큐 반환값을 검사하지 않습니다. |
| `Request::addBuffer()` | [버퍼 할당과 등록](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) | buffer_import는 외부 버퍼 경로를 다루지만 완료 콜백의 재큐 반환값을 검사하지 않습니다. |

### <a id="d1-fig-developers-responsibility-and-code-index"></a>설정 변경의 책임 전달

```mermaid
flowchart TB
  v1["생성 · 기본 설정 생성 · 앱이 Camera::generateConfiguration()으로 설정을 받습니다."]
  v2["판단 · 설정 검증과 수용 · 앱이 검증 결과와 조정된 값을 확인합니다."]
  v1 --> v2
  v3["호출 · 공개 함수 검사 · Camera::configure()가 상태와 설정을 검사합니다."]
  v2 --> v3
  v4["적용 · 핸들러 설정 · PipelineHandler::configure() 구현이 설정을 적용하고 스트림을 연결합니다."]
  v3 --> v4
```

## 기존 시험 범위와 회귀 시험

설정 변경 후 Meson 시험 목록에서 camera 묶음의 configuration_set이 등록됐는지 확인하고 실행하세요. 목록에 없다면 빌드 성공과 별개로 test 설정과 다시 구성한 빌드 디렉터리를 확인합니다.

시험이 등록돼도 지정된 vimc 카메라가 없으면 CameraTest는 skip을 반환합니다. `CameraManager` 시작 실패나 스트림이 없는 카메라는 실패입니다. skip은 통과가 아니므로 가상 장치 환경을 갖춘 뒤 다시 실행하세요.

configuration_set은 기본 설정과 크기를 바꾼 설정, 미획득 상태와 무효 설정을 검사합니다. 변경한 조건을 직접 확인하는 회귀 사례를 추가하고 기대 결과와 반환값을 검사하세요. 실제 제품의 센서와 옵션에서도 별도로 실행해야 합니다.

camera_reconfigure는 격리된 vimc IPA의 반복 전후 파일 디스크립터 수를 비교하지만 `startAndStop()`의 반환값을 검사하지 않습니다. 따라서 이 시험의 통과만으로 반복 촬영의 성공을 판단할 수 없습니다.

| 결과 | 다음 행동 |
| --- | --- |
| 미등록 | test 설정과 빌드 구성을 확인합니다. |
| skip | 지정된 가상 카메라를 준비하고 다시 실행합니다. |
| 실패 | 출력과 환경을 살펴 원인을 고친 뒤 해당 시험을 다시 실행합니다. |
| 통과 | 시험의 범위와 한계를 확인하고 변경에 필요한 사례를 추가합니다. |

## 기여 조건과 사람 검토

변경 이유와 동작, 시험 결과를 사람이 이해할 수 있게 정리하고 관련 커밋에 checkstyle.py를 실행하세요. 이 도구는 잠재적 문제와 수정 제안을 보여 줍니다. 오탐이 가능하므로 코드와 스타일 규칙을 사람이 대조해 판단하고 제안된 변경을 무조건 적용하지 않습니다.

libcamera 패치는 공개 libcamera-devel 메일링 리스트에서 검토합니다. 기여자는 변경 이유를 설명하는 커밋 메시지와 각 패치의 Signed-off-by를 준비하고 개발자 원산지 증명에 따른 제출 권한을 확인해야 합니다. 자동 검사 통과는 사람의 검토나 채택을 뜻하지 않습니다.

프로젝트는 사람에게 전달할 코드, 문서, 커밋 메시지, 버그 보고서 등을 생성형 AI로 일부라도 작성한 기여물을 받지 않습니다. AI 에이전트가 메일링 리스트, 채팅, Git 저장소 등 프로젝트 인프라와 상호작용하는 것도 허용하지 않습니다. 사람이 작성한 원문에 사용하는 언어 번역 도구는 이 정책의 적용 범위 밖입니다. 이 원고는 AI가 작성했으므로 기여물로 사용할 수 없습니다.

설정 변경 사례는 대상 커밋의 시험 결과와 제품 실행 결과를 기록한 뒤 설정 우선순위·추적·지연 비교로 이어서 살펴보세요.

[제품 버전·빌드 선택과 변경 영향](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html#vendor-build-impact) · [핸들러 선택](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-developers.html) · [재설정 실패](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-developers.html) · [설정과 지연 측정](https://ttolsun.github.io/libcamera-sdd/runtime-diagnostics-developers.html)
