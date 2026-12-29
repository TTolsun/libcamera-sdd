# IPA 로드와 격리 경계

검토용 문서

RkISP1 로그에서 격리 프록시가 만들어진 것처럼 보이는데 IPA 초기화는 실패할 수 있습니다. IPA는 `Image Processing Algorithm`의 줄임말로, 영상 통계로 화질 설정값을 계산하는 모듈입니다. 핵심은 모듈 선택, 프록시 생성, 초기화 성공을 서로 다른 판정으로 읽는 것입니다.

<details open>
<summary>이 문서의 용어: IPA, RkISP1, 프로세스, match 외 8개</summary>

- **IPA**: 카메라에서 얻은 통계를 바탕으로 노출이나 색 같은 화질 설정값을 계산하는 모듈입니다. 영상 처리 알고리즘이 이 계산을 수행합니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 커널 드라이버의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 파이프라인 핸들러가 있습니다.
- **프로세스**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 프로세스도 두 개가 됩니다.
- **match**: 핸들러가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.
- **스레드**: 프로세스 안에서 작업을 순서대로 실행하는 흐름입니다. 한 프로세스에 여러 개가 있을 수 있습니다.
- **센서**: 빛을 받아 픽셀 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.
- **ELF**: Executable and Linkable 포맷의 줄임말로, Linux에서 실행 파일과 공유 객체에 쓰는 파일 형식입니다. libcamera는 IPA를 실행하기 전에 이 포맷에서 ipaModuleInfo 심벌을 읽어 식별 정보를 확인합니다.
- **포맷**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 패드의 포맷이 맞아야 영상을 흘려보낼 수 있습니다.
- **API**: 프로그램이 다른 소프트웨어의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **ENOENT**: ENOENT는 필요한 대상을 찾거나 얻지 못했음을 나타내는 오류 코드입니다. Request에 맞는 버퍼나 캐시, 빈 버퍼 인덱스가 없을 때와 `RkISP1CameraData::loadIPA`가 IPA 프록시를 받지 못했을 때에도 반환됩니다.
- **버퍼**: 데이터를 담아 두는 메모리 영역입니다. 영상 전체가 항상 하나의 버퍼에 담긴다고 가정하지 말고, 용도와 포맷에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **하드웨어 리비전**: 하드웨어의 버전을 나타내는 값입니다. 미디어 장치에서 읽으며, 값의 형식은 드라이버마다 다릅니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [RkISP1 프록시의 선택 분기](#d1-fig-developers-proxy-decision)

## 핸들러에서 IPA까지의 객체 관계와 호출 경계

`RkISP1CameraData::loadIPA`는 IPA를 요청하고 프록시를 받습니다. 핸들러가 프록시를 통해 호출하므로 같은 프로세스 실행과 격리 실행의 차이를 프록시가 맡습니다.

코드는 `IPAManager::createIPA`부터 여십시오. 이어서 `IPAManager::module`과 `IPAModule::match`, `IPAManager::isSignatureValid`, 프록시의 isValid 판정을 확인합니다. 이 목록은 읽는 순서이며 확장 지점 안내가 아닙니다.

| 구성 요소 | 맡는 일 |
| --- | --- |
| RkISP1 핸들러 | IPA 요청과 초기화 결과 처리 |
| IPAManager | 모듈 선택과 프록시 방식 결정 |
| 프록시 | 스레드 호출 또는 프로세스 간 호출 연결 |
| IPARkISP1 | 하드웨어와 센서에 맞는 초기화 및 알고리즘 처리 |

## 모듈 탐색 순서와 이름·버전 대조

모듈 탐색은 ELF 포맷과 비트 폭, 바이트 순서, `ipaModuleInfo`와 그 크기, API 버전, 이름 문자를 검사합니다. 이 단계에서는 `ipaCreate`를 확인하지 않으므로, 목록에 올랐더라도 진입점은 따로 확인하십시오.

모듈 탐색은 IPAManager를 생성할 때 수행합니다. `ipa.module_paths`에 적힌 순서, 미설치 실행의 빌드 경로, IPA_MODULE_DIR 순으로 목록을 만들며 각 탐색 호출에서 찾은 경로는 정렬합니다.

RkISP1은 프록시의 `T::name()`과 버전 범위 1\~1로 조회합니다. 관리자는 조건에 맞는 첫 모듈을 고릅니다. 뒤의 후보와 버전을 비교하지 않고, 고른 모듈의 프록시가 실패해도 다음 후보를 시도하지 않습니다.

## 서명 확인 결과에 따른 스레드·격리 프록시 결정

격리 여부를 한곳에서 정하므로 핸들러가 서명 조건별 호출 방식을 따로 구현하지 않아도 됩니다. 검증 지원이 없는 빌드, 강제 격리, 파일 읽기 실패, 검증 실패는 모두 Isolated 경로입니다.

Threaded 생성자는 load와 createInterface가 모두 성공해야 유효 상태가 됩니다. init은 호출 스레드에서 실행한 뒤 객체를 IPA 스레드로 옮기며, 스레드는 start에서 시작합니다.

이름과 버전이 맞는 모듈을 찾은 경우입니다.

### <a id="d1-fig-developers-proxy-decision"></a>RkISP1 프록시의 선택 분기

```mermaid
flowchart TB
  v1["판정 · 실행 조건 확인 · 강제 격리와 검증 지원 여부에 따라 서명을 확인합니다."]
  v2["성공 · Threaded 생성 · 서명이 유효하면 같은 프로세스에서 모듈을 로드합니다."]
  v1 --> v2
  v3["그 외 · Isolated 생성 · 격리 조건이면 별도 워커를 사용합니다."]
  v1 --> v3
```

## 모듈 부재와 프록시 생성 실패의 반환 흐름

맞는 모듈이 없으면 createIPA는 별도 로그 없이 `nullptr`를 반환합니다. RkISP1의 loadIPA는 프록시 생성 실패를 `-ENOENT`로 돌려주고 해당 센서의 카메라는 등록되지 않습니다. 등록에 성공한 카메라가 하나도 없으면 match는 `false`입니다.

Isolated의 isValid는 워커의 모듈 로드 성공까지 보장하지 않습니다. 부모는 clone3 성공까지만 확인합니다. 워커의 초기화 실패 값은 양수인데 main은 음수만 검사하므로, successfully initialized 로그도 성공 근거로 충분하지 않습니다. 이는 템플릿을 정적으로 확인한 결과입니다.

IPA 생성 단계에는 아직 공유 버퍼가 없으므로 여기서 실패하면 버퍼를 해제하는 절차로 이어지지 않습니다.

워커 생성은 성공했지만 이후 응답을 받지 못하는 경우입니다.

### 격리 생성 뒤에 드러나는 실패

```mermaid
flowchart TB
  v1["생성 · 워커 프로세스 분기 · 부모는 자식의 실행과 모듈 로드 결과를 아직 받지 않습니다."]
  v2["호출 · init 요청 · 메시지를 보낸 뒤 동기 응답을 기다립니다."]
  v1 --> v2
  v3["2초 · 응답 시간 초과 · 응답 대기 시간이 지나면 오류를 반환합니다."]
  v2 --> v3
  v4["반환 · 초기화 실패 처리 · RkISP1은 IPA initialization failure를 기록합니다."]
  v3 --> v4
```

### 로드와 격리 로그의 해석

대상 장치에서는 어느 파일이 어떤 방식으로 로드됐는지 확인한 뒤, IPA 초기화와 카메라 등록까지 확인하십시오. is signed 로그는 서명 파일을 열었다는 뜻일 뿐 검증 성공을 뜻하지 않습니다. 상당수 로그는 Debug 수준입니다.

격리 워커는 새 사용자 및 네트워크 네임스페이스에서 시작하므로 대상 환경이 이를 허용하는지도 확인해야 합니다. 이것만으로 전체 샌드박스가 보장되지는 않습니다. LIBCAMERA_LOG_FILE이 syslog가 아니면 워커에서는 해제되므로 부모의 로그 파일 외에 표준 오류도 수집하십시오.

| 확인할 징후 | 의미 | 다음 확인 |
| --- | --- | --- |
| loading IPA from | 선택한 파일과 실행 방식이 기록됩니다. | 예상한 설치본인지 대조합니다. |
| signature is not valid | 서명 검증에 실패해 격리 대상입니다. | 설치본 서명과 워커를 확인합니다. |
| `Failed to get proxy worker path` | 실행할 워커를 찾지 못했습니다. | 설치 위치와 실행 권한을 확인합니다. |
| IPA initialization failure | IPA 초기화에 실패했습니다. | 격리 실행이라면 `Call timeout!`과 `Failed to call init` 로그, 워커의 표준 오류를 먼저 보고 워커 실행과 `ipaCreate` 로드를 점검합니다. 이어서 하드웨어 리비전, 센서 지원, 튜닝 파일을 확인합니다. |

[객체 수명과 지연 삭제](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-developers.html#object-lifetime) · [가져오기 실패와 memoryType\_](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html#dev-import-failure) · [공급사 IPA의 구현과 탑재](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html#vendor-ipa)

[제어 적용 지연](https://ttolsun.github.io/libcamera-sdd/frame-control-history-developers.html)
