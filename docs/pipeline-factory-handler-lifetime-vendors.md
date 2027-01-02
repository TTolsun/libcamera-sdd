# 새 보드의 핸들러와 IPA

파이프라인 핸들러는 장치별 제어를 맡습니다. 영상 알고리즘 모듈인 `IPA`는 화질 관련 계산을 맡습니다. 예를 들어 RkISP1의 IPA는 영상 통계를 이용해 노출을 계산합니다. 새 보드의 장치를 기존 핸들러가 맡을 수 있다면 그 핸들러를 시도합니다. 맡을 핸들러가 없다면 `PipelineHandler`를 상속해 구현하고 등록합니다.

빌드에 넣은 핸들러가 시도됐는지 보려면 먼저 현재 환경에서 `LIBCAMERA_LOG_LEVELS=Camera:DEBUG cam -l`을 실행합니다. 로그와 카메라 목록을 함께 보관하고, 설정을 바꾸기 전에 `printenv LIBCAMERA_PIPELINES_MATCH_LIST`로 선호 목록도 기록합니다.

`Found listed`는 선호 목록에서, `Found registered`는 전체 등록 목록에서 시도할 핸들러를 찾았다는 뜻입니다. 어느 쪽도 카메라 등록을 보장하지 않습니다. 이름이 빠졌다면 빌드와 선호 목록을, 이름이 보인다면 장치 매칭과 카메라 등록 결과를 확인합니다. 등록 이름이 겹치면 먼저 선택된 팩토리가 어느 구현을 만드는지도 확인합니다.

기존 핸들러가 대상 장치를 맡을 수 있다면 `LIBCAMERA_PIPELINES_MATCH_LIST`나 설정 파일의 `pipelines_match_list`로 시도할 이름과 순서를 정합니다. 목록이 있으면 목록 밖의 핸들러는 시도하지 않습니다.

장치를 맡을 핸들러가 없다면 libcamera의 `PipelineHandler`를 상속한 클래스에서 `match()`를 구현하고 `REGISTER_PIPELINE_HANDLER`로 등록합니다.

`match()`는 필요한 미디어 장치를 찾아 점유하고 카메라 구성에 성공하면 `true`를, 더 맡을 대상이 없거나 구성하지 못하면 `false`를 반환해야 합니다. `true`이면 새 핸들러 객체로 다시 시도합니다.

대상 핸들러가 `matched`를 기록했더라도 `cam -l`의 목록에 기대한 카메라 ID가 있는지 확인합니다. 핸들러가 장치를 찾은 것과 관리자가 그 카메라를 등록한 것은 별개의 결과입니다. 여러 핸들러가 매칭됐다면 `Adding camera`로 시작하는 메시지 한 줄에서 카메라 ID와 `for pipeline handler` 뒤의 이름을 함께 확인합니다.

[카메라 발견부터 촬영 시작까지 · 핸들러 매칭](index.md#fig-discovery) · [목록 유무와 반환값에 따른 팩토리 반복](#fig-preferred-list)
{: .chapter-route}

[핸들러 선택](pipeline-factory-handler-lifetime-developers.md) · [미디어 링크와 포맷](media-links-format-negotiation-developers.md)

## 공급사 핸들러의 등록과 반환 조건 {#vendor-registration}

여기에서는 공급사 핸들러가 시도 대상이 될 수 있는지와 `match()`가 올바르게 반환하는지를 판단합니다.

공급사 핸들러가 매칭 대상이 되려면 `PipelineHandler`를 상속해 구현하고 `REGISTER_PIPELINE_HANDLER`로 이름과 함께 등록해야 합니다. 등록하면 해당 핸들러를 만드는 팩토리가 목록에 들어갑니다.

### 빌드 포함·등록 이름·카메라 ID 점검 {#vendor-registration-part-1}

아래 표는 위에서부터 차례로 확인합니다. 가운데 열은 확인할 것이고, 마지막 열은 해당 항목에 문제가 있을 때 보이는 모습이나 관련 동작입니다.

| 확인 순서 | 확인할 것 | 관련 모습과 동작 |
|---|---|---|
| 1 | 핸들러가 빌드에 포함되었는지 확인합니다. | 목록 없이 실행해도 `Found registered` 로그에 이름이 없습니다. |
| 2 | 등록 이름이 다른 핸들러와 겹치지 않는지 확인합니다. | 이름 검색은 처음 일치한 팩토리만 고릅니다. |
| 3 | 선호 목록을 쓴다면 같은 이름을 넣었는지 확인합니다. | 시도 로그 없이 지나갑니다. |
| 4 | `matched` 로그와 카메라 ID를 확인합니다. | 시도는 했지만 조건에 맞는 장치가 없거나 초기화에 실패한 것일 수 있습니다. |

이름이 겹치는지는 코드가 검사하지 않으므로 공급사가 관리해야 합니다.

### match()의 true·false 반환 계약 {#vendor-registration-part-2}

공급사의 `match()`는 반환값에 맞는 일을 해야 합니다. 관리자는 `false`가 반환될 때까지 새 핸들러를 만들어 호출을 반복하기 때문입니다.

성공해서 `true`를 반환하려면 핸들러가 필요한 장치를 점유하고, 카메라를 만들어 등록해야 합니다. 그러면 같은 팩토리의 새 핸들러가 다시 시도합니다.

핸들러는 카메라를 만들지 못했으면 `false`를 반환해야 합니다. 그러면 반복이 끝나고 핸들러가 소멸하면서 점유한 장치를 반환합니다.

### 반복 지속을 일으킬 수 있는 true 반환 {#vendor-registration-part-3}

- 장치를 점유하지 않고 `true`를 반환하면, 다음 핸들러도 같은 조건에서 다시 `true`를 반환할 수 있습니다.
- 카메라를 만들지 않고 `true`를 반환하면, 핸들러가 소멸하면서 장치를 반환하므로 다음 핸들러가 같은 장치를 다시 점유할 수 있습니다.
- 등록한 카메라가 중복 ID로 모두 거절되어도 같은 현상이 생길 수 있습니다.

### RkISP1 핸들러의 실패·성공 반환 조건 {#vendor-registration-part-4}

`PipelineHandlerRkISP1::match`는 먼저 조건에 맞는 장치를 점유하고 하드웨어 리비전을 확인한 뒤 장치 노드와 출력 경로를 초기화합니다. 이 단계 중 하나라도 실패하면 `false`를 반환합니다. 초기화가 끝나면 연결된 센서마다 카메라를 만들려고 시도하고, 하나 이상 만들면 `true`를 반환합니다.

## 공급사 IPA의 구현과 탑재 {#vendor-ipa}

IPA는 영상 통계로 노출과 색 등을 계산합니다. 대상 핸들러와 이름·버전이 맞고 하드웨어·센서·화질 요구를 충족하면 기존 모듈을 사용합니다. 센서만 바뀌었다면 센서 헬퍼와 튜닝 파일로 지원 가능한지 먼저 확인하십시오. 호환되는 IPA가 없거나 필요한 계산이 빠졌을 때 해당 핸들러의 인터페이스에 맞춰 구현하거나 수정합니다.

기존 모듈을 평가할 때는 대상 센서의 게인 변환과 튜닝 파일을 확인하고, 같은 장면에서 노출과 색이 제품 기준에 맞는지 측정하십시오. 격리 실행이면 실행 가능한 워커와 사용자·네트워크 네임스페이스를 만들 수 있는 환경도 필요합니다. 초기화와 등록 후에는 요청마다 결과 신호와 완료 통지가 돌아오는지 확인합니다. 완료만으로 영상과 통계가 같은 프레임인지, 메타데이터가 정확한지는 알 수 없습니다. · [게인 변환과 튜닝 파일 확인](sensor-configuration-validation-vendors.md#vendor-helper-tuning)

### 공급사 IPA가 갖출 식별 정보와 진입점 {#module-symbols}

공급사는 IPA 공유 객체에서 `ipaModuleInfo`와 `ipaCreate`를 C 언어의 심벌 연결 규약에 따라 내보내야 합니다. `ipaModuleInfo`에는 모듈 API 버전, 핸들러 버전, 이름을 담습니다. RkISP1 예시의 API 버전은 IPA_MODULE_API_VERSION, 즉 1이고 핸들러 버전은 1이며 이름은 `rkisp1`입니다.

`ipaCreate`는 `ipa::rkisp1::IPARkISP1Interface`를 구현한 객체를 만들어 반환해야 합니다. 이 인터페이스는 `rkisp1.mojom`에서 생성되며, 참고할 구현 클래스는 IPARkISP1입니다.

준비와 실행은 init, configure, start, stop에, 버퍼 연결과 해제는 mapBuffers와 unmapBuffers에, 프레임 처리는 `queueRequest`, computeParams, processStats에 구현하십시오. 처리 결과는 paramsComputed, setSensorControls, metadataReady 신호로 핸들러에 전달합니다.

| 연결 지점 | 기존·신규 인터페이스별 작업 |
| --- | --- |
| 인터페이스와 생성 대상 | 기존 것은 해당 mojom의 인터페이스를 구현합니다. 새것은 mojom에 정의합니다. 새 핸들러라면 둘 중 어느 쪽이든 IPA 헤더용 meson.build의 pipeline_ipa_mojom_mapping에 핸들러 이름과 mojom 파일을 등록합니다. |
| IPA 빌드 선택 | IPA 소스 최상위 meson.build의 supported_ipas에 핸들러와 IPA 이름을 연결합니다. 새 IPA 이름은 meson_options.txt의 ipas 선택지에도 추가하고 빌드에서 선택되게 합니다. |
| 모듈 설치와 서명 대상 | 새 모듈의 meson.build에서 shared_module을 ipa_install_dir에 설치하고 ipa_names에 모듈 이름을 추가합니다. ipa_sign_module이 참이면 서명용 custom_target도 둡니다. ipa_names는 설치 후 재서명 목록에 쓰입니다. |
| 핸들러의 IPA 요청 | createIPA의 템플릿 인자에 프록시 클래스를 지정하고 최소 버전, 최대 버전 순으로 넘깁니다. 모듈 이름은 프록시 클래스의 `name()` 값과 같아야 합니다. IPA 이름을 첫 번째 인자로 받는 오버로드는 지원 중단 예정이므로 새 핸들러에서는 절대 사용하면 안 됩니다. 예시인 `RkISP1CameraData::loadIPA`는 템플릿 인자로 `ipa::rkisp1::IPAProxyRkISP1`을 지정하고, 최소 버전 1과 최대 버전 1을 넘깁니다. |
| 신호 연결 순서 | 프록시가 없는지 먼저 확인한 뒤 이벤트 인터페이스의 신호를 연결하고 init을 호출합니다. RkISP1은 setSensorControls, paramsComputed, metadataReady를 연결합니다. |

### 모듈 설치와 선택 위치 {#match-and-install}

RkISP1의 Meson 빌드는 `ipa_rkisp1.so`를 `libdir/libcamera/ipa` 경로에 설치합니다. 여기서 libdir은 설치 라이브러리 디렉터리입니다. 선택 기준은 파일 이름이 아니라 `ipaModuleInfo`의 이름과 버전입니다.

`ipa.module_paths`를 설정한 제품이라면 그 경로가 설치 위치보다 먼저입니다. 같은 이름과 버전의 예전 모듈이 남아 있으면 새 설치본 대신 선택되므로 대상 장치의 경로를 확인하십시오.

### 서명 및 워커 준비 {#signature-and-isolation}

서명 검증에 성공하면 IPA는 같은 프로세스의 별도 스레드 방식으로 실행됩니다. 서명이 없거나 검증에 실패하면 별도 프로세스로 격리합니다. `ipa.force_isolation`이 참이어도 격리하며, 서명 검증을 지원하지 않는 빌드는 이 설정과 관계없이 항상 격리합니다.

libcamera 라이브러리에는 해당 빌드의 개인키에 대응하는 공개키가 들어가므로, 같은 개인키로 서명해야 검증을 통과합니다. 서명 파일은 `ipa_rkisp1.so.sign`처럼 설치된 모듈 옆에 두십시오. 설치 후 자동 재서명은 그 libcamera 빌드에서 함께 빌드한 모듈에만 적용됩니다. 트리 밖에서 따로 빌드한 모듈은 자동 서명되지 않으며, 일치하는 서명이 없으면 격리됩니다.

격리를 사용한다면 실행 권한이 있는 `rkisp1_ipa_proxy` 워커도 배포해야 합니다. 설치 실행에서는 `ipa.proxy_paths`를 먼저 찾고 다음으로 IPA_PROXY_DIR를 찾습니다. 코드는 라이선스를 검사하지 않으므로 라이선스 조건은 별도 절차로 확인하십시오.

ipa_sign_module이 참인 Meson 빌드에서 함께 빌드한 모듈이 대상입니다.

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

### 대상 장치에서 확인할 선택 결과와 실패 징후 {#target-checks}

대상 장치에서 선택된 모듈과 실행 방식을 기록한 다음 IPA 초기화 성공과 대상 카메라 ID 등록을 각각 확인합니다.

| 판정할 상황 | 합격 근거와 다음 확인 |
| --- | --- |
| 진입점 누락 | 모듈 목록에 올라도 ipaCreate는 확인되지 않은 상태입니다. C 연결 규약으로 내보냈는지 보고, 실행 방식에 맞게 ipaCreate 로드 오류나 워커의 표준 오류를 확인합니다. |
| 일치하는 모듈 없음 | createIPA는 별도 로그 없이 `nullptr`를 반환하고 RkISP1은 `-ENOENT`로 처리합니다. ipaModuleInfo의 이름과 버전, 모듈 탐색 경로를 대조합니다. |
| 서명 파일 발견과 검증 성공 | is signed는 서명 파일을 열었다는 뜻일 뿐입니다. 스레드 실행을 기대한다면 DEBUG 로그의 signature is valid를 확인합니다. not valid이면 설치본 서명을 다시 확인합니다. |
| 격리 워커의 실행 조건 | 실행 권한이 있는 워커를 배포하고 대상 환경이 새 사용자·네트워크 네임스페이스를 허용하는지 확인합니다. LIBCAMERA_LOG_FILE이 syslog가 아니면 워커에서 해제되므로 표준 오류를 수집합니다. |
| 초기화와 카메라 등록 | 프록시 생성이나 워커의 successfully initialized 로그만으로 합격시키지 않습니다. IPA의 init 성공을 확인하고, 기대한 카메라 ID가 등록됐는지도 따로 확인합니다. |

[서명 확인 결과에 따른 스레드·격리 프록시 결정](ipa-loading-isolation-developers.md#proxy-decision) · [로드와 격리 로그의 해석](ipa-loading-isolation-developers.md#ipa-diagnostics)

## 공급사 IPA의 결과 반환 의무와 완료 확인 {#vendor-ipa-results}

공급사 IPA가 계산을 마치고도 결과 신호를 내지 않으면 Request가 완료되지 않을 수 있습니다. 참조 구현인 IPARkISP1처럼 정상 경로마다 요청받은 프레임 번호로 결과를 반환하는지 확인해야 합니다.

아래 시험은 인수할 때 수행할 항목이며, 이미 통과했다는 기록이 아닙니다. 신호 반환과 Request 완료를 확인해도 메타데이터 값의 정확성, 같은 프레임의 영상과 통계라는 사실, 모든 시점의 중지 안전성까지 증명되지는 않습니다.

| 상황 | 반환 신호와 프레임 | 시험과 판정 한계 |
| --- | --- | --- |
| 비RAW의 computeParams | 같은 프레임의 paramsComputed와 bytesused | 버퍼 등록으로 이어지는지 확인하며 매개변수 값의 정확성은 별도 판정 |
| 비RAW의 processStats | 같은 프레임의 metadataReady와 메타데이터 | Request 완료까지 확인하며 메타데이터 유효성은 별도 판정 |
| RAW의 processStats | 같은 프레임의 metadataReady와 메타데이터 | 통계 버퍼 없이 bufferId 0을 처리하는지 확인 |
| 통계 버퍼 취소 | IPA 호출과 metadataReady 없음 | RequestComplete만으로 IPA 처리를 통과 판정하지 않음 |
| 결과 신호 누락 주입 | 정상 반환이 없는 실패 사례 | `Pending` 지속과 후속 통지 정체를 관찰하며 자동 복구는 기대하지 않습니다. Request가 남은 채 중지하면 assertion이 활성화된 빌드에서 실패할 수 있으므로(코드 추론, 실장치 미관찰), 프로세스가 중단되어도 되는 격리된 시험 환경에서 수행합니다. |
| 반복 촬영 | 각 Request의 프레임에 한 번씩 반환하는지 기록 | 누락과 중복을 확인하되 핸들러가 모든 중복을 검출한다고 보지 않음 |

[ISP 완료 조건](isp-completion-conditions-developers.md)

## 선호 목록이 정하는 시도 범위 {#preferred-list}

공급사 핸들러가 빌드에 포함돼 있어도 선호 목록에서 빠지면 관리자가 시도하지 않습니다. 먼저 앱에 실제로 적용되는 목록을 확인하십시오.

목록은 환경 변수 `LIBCAMERA_PIPELINES_MATCH_LIST`나 설정 파일의 `pipelines_match_list` 항목으로 지정합니다. 환경 변수에 값이 있으면 설정 파일의 목록보다 우선합니다.

목록을 지정했다면 공급사 핸들러의 등록 이름이 있는지 확인하십시오. 관리자는 목록 순서대로 등록된 이름만 시도하며, 모르는 이름은 건너뜁니다. 목록을 지정하지 않으면 등록된 모든 팩토리가 대상입니다.

### 목록 유무와 반환값에 따른 팩토리 반복 {#fig-preferred-list}

어느 경우든 `match()`가 `true`를 반환하면 같은 팩토리에서 새 핸들러를 만들어 다시 시도합니다. `false`를 반환해야 다음 대상으로 넘어갑니다.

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

### 환경 변수와 설정 파일의 조회 경로 {#preferred-list-part-1}

환경 변수를 바꾸지 말고, 앱과 같은 실행 환경에서 아래 순서로 확인해 주십시오.

1. `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?`를 실행해 어떤 방식으로 시도했는지 봅니다. `Found listed`는 목록으로 시도했다는 뜻이고, `Found registered`는 전체 등록 목록에서 해당 팩토리를 찾았다는 뜻입니다. 이 줄은 매칭을 시도하기 전에 출력되므로 전체 순회나 카메라 등록이 끝났다는 증거가 아닙니다. 둘 다 없으면 목록의 이름이 모두 등록되어 있지 않은지 확인합니다.
2. `printenv LIBCAMERA_PIPELINES_MATCH_LIST; echo $?`를 실행해 환경 변수의 상태를 봅니다. 설정하지 않았으면 종료 코드가 1입니다. 빈 문자열이면 빈 줄이 출력되고 종료 코드가 0입니다.
3. 사용자 설정 파일 `$XDG_CONFIG_HOME/libcamera/configuration.yaml`을 확인합니다. `XDG_CONFIG_HOME`은 사용자 설정 파일의 위치를 정하는 환경 변수입니다. 이 변수가 설정되어 있지 않으면 `~/.config/libcamera/configuration.yaml`을 확인합니다.
4. 사용자 설정 파일이 없으면 시스템 설정 파일을 확인합니다. `XDG_CONFIG_HOME`이 빈 문자열이어도 사용자 설정 파일은 읽지 않습니다.

시스템 설정 파일의 위치는 빌드의 설치 위치 설정(`prefix`, `sysconfdir`, `datadir`)에 따라 달라집니다. 예를 들어 설치 위치 아래의 `etc`와 `share` 디렉터리를 사용하는 빌드는 `etc` 아래의 `libcamera/configuration.yaml`을 먼저 찾고, 파일이 없으면 `share` 아래의 `libcamera/configuration.yaml`을 찾습니다.

첫 번째 파일이 있으면, 열기나 해석에 실패하거나 `version`이 1이 아니어도 두 번째 파일로 넘어가지 않습니다.

실제 위치를 알려면 앱이 사용하는 libcamera를 만든 빌드의 생성 설정을 아래 명령으로 조회해 주십시오. 빌드 디렉터리가 `build`가 아니면 명령에 적힌 경로를 바꿔야 합니다.

```bash
grep -E "LIBCAMERA_(SYSCONF|DATA)_DIR" build/config.h
```

출력된 `LIBCAMERA_SYSCONF_DIR` 아래의 `configuration.yaml`을 먼저 찾고, 파일이 없으면 `LIBCAMERA_DATA_DIR` 아래의 `configuration.yaml`을 찾습니다.

설정 파일은 아래 형식으로 작성합니다.

```yaml
version: 1
configuration:
  pipelines_match_list:
    - vimc
    - uvcvideo
```

### 목록 상태별 팩토리 시도 동작 {#preferred-list-part-2}

아래 표에서는 현재 상태와 같은 줄을 찾아 읽습니다. '동작'은 관리자가 하는 일이고, '주의할 점'은 판단할 때 놓치기 쉬운 내용입니다.

| 설정 상태 | 동작 | 주의할 점 |
|---|---|---|
| 목록 값 없음 | 등록된 팩토리를 모두 시도합니다. | 등록 순서를 사양으로 가정하지 않습니다. |
| 목록 값 있음 | 목록의 순서대로 시도합니다. | 목록 밖의 팩토리는 시도하지 않습니다. |
| 모르는 이름 | 건너뜁니다. | 경고 로그가 없습니다. |
| 같은 이름의 반복 | 적은 횟수만큼 다시 시도합니다. | 중복을 제거하지 않습니다. |
| 환경 변수가 빈 문자열 | 덮어쓰지 않습니다. | 설정 파일에 목록이 있으면 그 목록이 유지됩니다. |

공급사 핸들러가 시도 범위에 들어 있지 않으면 목록의 이름 철자와 환경 변수의 값을 확인해 주십시오.

### 오타·빈 목록·보안 실행의 예외 {#preferred-list-part-3}

모든 이름에 오타가 있어도 전체 시도로 되돌아가지 않습니다.

반면 설정 파일의 목록이 이름이 하나도 없는 `[]`이고 환경 변수에 값이 없으면, 등록된 팩토리를 모두 시도합니다. 이때도 환경 변수에 값이 있으면 그 값을 따릅니다.

사용자 설정 파일이 있으면, 해석에 실패하거나 `version`이 1이 아니어도 시스템 설정 파일로 넘어가지 않습니다. 이때는 `Configuration` 오류 로그를 확인해 주십시오.

보안 실행 환경에서는 환경 변수를 읽지 않을 수 있습니다. 보안 실행 환경은 실행한 사용자보다 높은 권한으로 동작할 때처럼 Linux가 일부 기능을 제한하는 상태입니다.

## 종료 코드 0과 카메라 ID의 합격 기준 {#same-exit-code}

서로 다른 핸들러를 시도한 두 실행이 모두 0으로 끝나도 한쪽에는 카메라가 하나도 없을 수 있습니다.

보드 인수 시험에서는 종료 코드와 **카메라 ID 목록**을 함께 기록하고, 대상 ID가 있는지 확인하십시오. · [시작 성공 뒤 빈 목록이 나오는 경로](first-camera-check-developers.md#empty-snapshot-path)

### 선호 목록 값별 시험 명령 {#same-exit-code-part-1}

선호 목록은 환경 변수 `LIBCAMERA_PIPELINES_MATCH_LIST`로 지정할 수 있습니다. 환경 변수는 프로그램을 실행할 때 이름과 값으로 전달하는 설정입니다.

아래 명령에서 `uvcvideo`는 USB 비디오 클래스 카메라를, `vimc`는 실제 카메라 없이 시험하는 가상 미디어 드라이버를 맡는 핸들러입니다. `invalid`는 등록되지 않은 이름을 시험하기 위한 값입니다.

표의 왼쪽 열은 실행할 명령이고, 오른쪽 열은 기대하는 시도 범위입니다. 위에서부터 차례로 실행해 주십시오. 두 핸들러는 빌드에 포함되어 있어야 시도됩니다.

| 실행 명령 | 기대하는 시도 범위 |
|---|---|
| `unset LIBCAMERA_PIPELINES_MATCH_LIST; LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | 설정 파일에 목록이 없으면 등록된 핸들러 전체 |
| `LIBCAMERA_PIPELINES_MATCH_LIST=invalid LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | 시도 없음 |
| `LIBCAMERA_PIPELINES_MATCH_LIST=invalid,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | `uvcvideo` |
| `LIBCAMERA_PIPELINES_MATCH_LIST=vimc,uvcvideo,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | `vimc`, `uvcvideo`, `uvcvideo` 순서 |
| `LIBCAMERA_PIPELINES_MATCH_LIST= LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | 설정 파일에 목록이 있으면 그 목록, 없으면 등록된 핸들러 전체 |

### matched 로그 누락의 불합격 판정 {#same-exit-code-part-2}

실행할 때마다 `Found` 로그, `matched` 로그, `Available cameras:` 아래의 목록, 종료 코드를 적어 주십시오.

성공을 기대하는 시험에서 `matched` 로그가 한 번도 없으면 어떤 `match()`도 성공하지 않았다고 해석하며, 종료 코드가 0이어도 합격으로 판정하지 마십시오. invalid만 사용하는 음성 대조에서는 시도가 없는 것이 정상입니다. 로그 수집과 필터를 확인할 수 없으면 판정을 보류하십시오.

### 설정 파일 상태의 동반 기록 {#same-exit-code-part-3}

시도 범위는 설정 파일의 목록에 따라서도 달라집니다. 따라서 실행 결과와 함께 설정 파일의 상태도 남겨 두어야 결과를 비교할 수 있습니다.

## 실제 경로의 판정 {#vendor-path-overview}

정상이라고 판단하려면 필요한 미디어 링크가 켜져 있어야 합니다. 각 패드에서 다시 읽은 포맷도 요구와 맞아야 합니다. 이 값들은 정해지는 시점이 서로 다르므로 알맞은 시점에 읽어야 합니다.

경로 설정이 한 번 실패한 뒤 다시 시도해도 필요한 미디어 링크가 꺼져 있을 수 있습니다. 그러므로 재시도 횟수를 늘리기 전에 장치의 실제 상태를 확인해야 합니다.

[센서에서 ISI까지의 연결 요소와 처리 순서](media-links-format-negotiation-developers.md#parts-and-connections)

## 후보 경로와 실제 장치 상태의 대조 {#vendor-candidate-and-active-route}

찾은 경로가 실제 장치 상태와도 맞는지 판단해야 합니다.

### 후보 경로와 미디어 링크 활성화의 구분 {#vendor-candidate-and-active-route-part-1}

경로 탐색에 성공했다는 사실만으로는 라우트가 올바르게 설정되었다고 판정할 수 없습니다. 탐색이 도달한 싱크 패드에 활성 라우트가 없으면, 다른 싱크 패드에 활성 라우트가 있어도 모든 소스 패드가 후보가 됩니다.

[센서 경로 탐색과 활성 라우트](media-links-format-negotiation-developers.md#dev-route-candidates-and-call-order)

### 보드의 미디어 링크와 포맷 시험 {#fig-vendor-candidate-and-active-route}

예를 들어 경로 중간에 포매터가 있는 보드라면, 카메라 획득과 구성에 성공한 뒤 라우트, 미디어 링크, 각 패드의 포맷을 장치에서 다시 조회해 의도한 값과 대조하십시오. 공통 포맷 전달은 코드와 크기만 비교하므로, 구성이 성공해도 색 공간이 요구와 다를 수 있습니다. 의도하지 않은 경로가 켜져 있거나 포맷이 요구와 다르면 불합격으로 판정하십시오.

### ISI 라우트, 미디어 링크, 포맷의 확정 시점 {#vendor-candidate-and-active-route-part-2}

라우트 표 적용이 실패하면 카메라 획득도 실패합니다. 이미 획득한 카메라가 있으면 라우트 표를 다시 적용하지 않습니다.

따라서 `crossbar`의 라우트는 획득 성공 후에, 미디어 링크와 포맷은 `configure` 성공 후에 읽어 판정합니다. `configure` 전에 미디어 링크가 꺼져 있다는 사실만으로는 결함이라고 판정할 수 없습니다.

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

### 라우트, 미디어 링크, 실제 포맷의 판정 항목 {#vendor-candidate-and-active-route-part-3}

커널은 운영체제의 중심 부분이며 드라이버를 통해 하드웨어를 움직입니다. `media-ctl -p`처럼 커널에 다시 조회하는 방법을 쓰면 실제 미디어 링크 상태를 알 수 있습니다.

`MEDIA_LNK_FL_ENABLED` 플래그는 미디어 링크가 켜진 상태를, `MEDIA_LNK_FL_IMMUTABLE` 플래그는 프로그램에서 켜짐 상태를 바꿀 수 없음을 나타냅니다.

포맷에는 데이터 표현 방식을 나타내는 값인 코드가 들어 있습니다. 색 공간은 색의 기준과 값의 범위 등을 정하는 정보입니다.

아래 표의 첫 열은 확인할 값이고, 둘째 열은 그 값에서 볼 내용입니다.

| 확인할 값 | 볼 내용 |
|---|---|
| 라우트 상태 | 장치 안에서 활성으로 이어진 싱크 패드와 소스 패드 |
| 미디어 링크 상태 | 장치 사이 미디어 링크의 두 플래그 |
| 실제 포맷 | 각 패드에서 다시 읽은 코드, 크기, 색 공간 |

필요한 경로가 이어져 있고 포맷이 요구와 맞아야 합니다. 결과가 다르면 경로 탐색에 성공했더라도 정상으로 판정하지 않습니다.

### 포맷 전달에서 빠지는 색 공간 비교 {#vendor-candidate-and-active-route-part-4}

요구하는 색 공간이 있다면 패드마다 포맷을 읽어 비교해야 합니다. 이때 읽는 대상은 장치에 적용 중인 포맷이며, 코드에서는 `ActiveFormat`으로 가리킵니다.

### 색 공간의 확인 {#vendor-candidate-and-active-route-part-5}

색 공간 값이 비어 있거나, libcamera가 알 수 없는 코드여서 RGB 인코딩으로 가정했다는 경고가 남는 경우에는 요구한 색 공간이 확인된 것으로 판정하지 말고 드라이버의 지원 내용과 실제 출력을 확인하십시오.

[포맷 전파의 코드·크기·색 공간 처리](media-links-format-negotiation-developers.md#dev-format-propagation-and-color-space)

## 설정 실패 후 재시도 조건과 시험 범위 {#vendor-retry-and-test-trust}

여기에서 판단할 것은 같은 설정을 그대로 다시 시도해도 되는지입니다.

### 부분 적용된 설정과 미디어 링크 상태 캐시 {#vendor-retry-and-test-trust-part-1}

실패 전에 켜진 링크와 적용된 포맷은 남을 수 있습니다. 같은 설정을 다시 시도하기 전에 커널이 보고하는 상태와 핸들러가 기억하는 값을 대조하십시오.

[구성 실패 후의 잔존 설정](media-links-format-negotiation-developers.md#dev-state-after-configure-failure)

libcamera는 미디어 링크 상태를 따로 저장해 두며, 이 저장된 값을 여기에서는 캐시라고 부릅니다. `flags()`는 장치를 다시 조회하지 않고 캐시의 미디어 링크 상태를 반환합니다.

캐시는 libcamera가 미디어 링크를 켜거나 끄는 데 성공하면 갱신됩니다. 그러므로 `flags()`만 확인해서는 다른 주체가 바꾼 장치 상태를 발견할 수 없습니다.

### 실패 단계 식별과 장치 상태 재조회 {#vendor-retry-and-test-trust-part-2}

다음 순서로 확인하십시오.

1. 실패한 단계를 로그와 반환값으로 구분합니다. 예를 들어 ISI를 맡는 핸들러는 미디어 링크를 켜지 못하면 `Failed to set up pipe links`라는 로그를 남깁니다.
2. `media-ctl -p`처럼 커널에 다시 조회하는 방법으로 실제 미디어 링크 상태를 확인합니다. 라우트와 활성 포맷도 장치에서 다시 조회합니다.
3. 조회한 미디어 링크 상태를 `flags()` 값과 비교합니다.
4. 사용하는 핸들러가 재시도 때 미디어 링크를 어떻게 다루는지 확인합니다.

### 커널 조회, 캐시 대조, 복구 검토의 순서 {#fig-vendor-retry-and-test-trust}

권장하는 점검 순서이며 코드가 자동으로 수행하는 복구 절차가 아닙니다.

특히 커널에서는 꺼진 링크를 `flags()`가 켜진 것으로 표시하는지 확인하십시오.

~~~mermaid
flowchart TB
  v1["개발자 · 실패한 단계와 반환값 확인"]
  v2["개발자 · 미디어 링크와 라우트와 포맷을 커널에서 다시 조회"]
  v3["개발자 · 조회한 미디어 링크 상태와 flags#40;#41; 캐시 비교"]
  v4["개발자 · 핸들러의 미디어 링크 재설정 방식 확인"]
  v1 -->|"장치 재조회"| v2
  v2 -->|"캐시 대조"| v3
  v3 -->|"복구 방법 검토"| v4
~~~

### 캐시와 장치의 미디어 링크 상태 불일치 복구 {#vendor-retry-and-test-trust-part-3}

`initLinks`는 캐시에 켜짐으로 기록된 미디어 링크를 건너뜁니다. 그러므로 캐시는 켜짐인데 장치는 꺼짐이면, `initLinks`만 재시도해서는 그 미디어 링크가 다시 켜지지 않을 수 있습니다.

이때는 `rkisp1` 핸들러의 방식을 검토합니다. 이 핸들러는 Rockchip의 영상 처리 장치를 맡습니다.

이 방식은 `disableLinks`로 변경 가능한 미디어 링크를 모두 꺼서 장치 상태와 캐시를 맞춘 뒤, 필요한 미디어 링크를 다시 켭니다.

다만 `disableLinks`는 미디어 장치 전체에 적용됩니다. 미디어 장치는 커널이 관련 장치와 연결을 묶어 관리하는 단위입니다. 따라서 같은 미디어 장치를 다른 카메라가 사용 중인지 먼저 확인해야 합니다.

### 시험별 검증 범위와 미수행 항목 {#vendor-retry-and-test-trust-part-5}

시험마다 확인하는 범위가 다르므로, 시험 결과는 그 범위 안에서만 믿어야 합니다. 예를 들어 `color-space` 시험은 색 공간 값과 문자열 사이의 변환만 검사합니다. 이 시험은 패드 사이에서 포맷을 맞추는 과정을 검사하지 않습니다.

필요한 조건이 갖추어지지 않으면 시험이 검사를 수행하지 못할 수 있습니다. 이런 결과는 통과로 보지 않아야 합니다. 예를 들어 미디어 링크 플래그 변경을 검사하는 `media_device_link_test`가 검사를 수행하지 못하면 그 동작은 검증되지 않은 것입니다. 크기 보정을 검사하는 `test_formats`도 마찬가지입니다.

자사 보드에서는 다음 세 가지를 각각 시험 항목으로 두어야 합니다.

- 활성화 실패
- 비활성 라우트
- 색 공간만 다른 포맷

### 핸들러별 잔여 상태와 객체 상태의 한계 {#vendor-retry-and-test-trust-part-4}

`configure()`가 실패해도 이전의 `Configured` 표시가 남을 수 있습니다. 이 표시만으로 장치가 원래 구성으로 복구됐다고 판정하지 마십시오.
