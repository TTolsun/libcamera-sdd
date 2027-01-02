# IPA 선택과 분리 실행 경계

검토용 문서

미리보기에서 밝기가 달라질 때 카메라를 맡은 코드가 화질까지 직접 계산한다고 생각하기 쉽습니다. 하지만 RkISP1에서는 장치를 제어하는 쪽과 영상 통계로 설정값을 계산하는 쪽이 나뉘어 있고, 계산 모듈이 준비되지 않으면 촬영 전에 해당 카메라의 등록이 멈출 수 있습니다.

[공개 API와 장치별 처리의 책임](https://ttolsun.github.io/libcamera-sdd/index.html#fig-architecture) · [RkISP1 프록시의 선택 분기](#d1-fig-developers-proxy-decision)

## 장치 제어와 화질 계산의 경계

한 프레임의 화질을 살펴볼 때 장치별 제어는 파이프라인 핸들러가 맡고, 영상 통계에서 노출 같은 설정값을 계산하는 일은 IPA가 맡습니다. IPA는 Image Processing 알고리즘의 약자로, 화질 계산을 담당하는 별도 모듈입니다.

핸들러와 IPA 사이에는 호출을 연결하는 프록시가 있습니다. 프록시가 같은 프로세스의 스레드 호출과 별도 프로세스 사이의 호출 차이를 맡으므로 핸들러는 실행 방식마다 호출을 따로 구현하지 않아도 됩니다.

먼저 `IPAManager::createIPA`와 `RkISP1CameraData::loadIPA`에서 프록시 요청과 초기화 결과 처리를 따라가십시오. 프레임 처리에서는 IPARkISP1의 `queueRequest`, computeParams, processStats와 결과를 핸들러에 돌려주는 paramsComputed, setSensorControls, metadataReady 신호를 확인하십시오. 공급사가 이 IPA를 구현할 때는 IPARkISP1Interface를 구현하고 ipaCreate에서 그 객체를 반환합니다.

[IPA 구현과 설치](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html#vendor-ipa)

## 모듈 탐색 순서와 선택 조건

IPA를 요청하기 전에 관리자는 모듈 후보 목록을 만듭니다. ipa.module_paths에 적힌 경로를 순서대로 살피고, 미설치 실행의 빌드 경로와 IPA_MODULE_DIR을 이어서 찾으며 각 탐색 호출에서 찾은 경로는 정렬합니다.

탐색에서는 실행 파일 형식과 비트 폭, 바이트 순서, ipaModuleInfo와 크기, API 버전과 이름 문자를 검사합니다. 다만 객체를 만드는 진입점인 ipaCreate는 이때 확인하지 않으므로 목록에 올랐다는 사실만으로 로드 성공을 보장할 수 없습니다.

RkISP1은 프록시의 `T::name()`과 버전 범위 1부터 1까지를 사용하며 관리자는 처음 일치한 모듈을 고릅니다. 뒤 후보의 버전과 비교하거나 선택한 프록시가 실패했을 때 다음 후보를 시도하지 않으므로 `IPAManager::module`과 `IPAModule::match`에서 선택을 확인하십시오.

## 서명 검증과 실행 방식

일치하는 모듈을 찾으면 관리자는 서명 검증 결과와 실행 조건에 따라 프록시 방식을 정합니다. 서명이 유효하면 Threaded가 같은 프로세스에서 실행되고, 강제 격리나 검증 지원 부재, 파일 읽기 실패 또는 검증 실패는 별도 프로세스를 쓰는 Isolated로 이어집니다.

Threaded 프록시는 모듈 로드와 인터페이스 생성이 모두 성공해야 유효합니다. init은 호출한 스레드에서 실행한 뒤 객체를 IPA 스레드로 옮기며, 그 스레드는 start에서 시작합니다.

확인할 코드는 `IPAManager::isSignatureValid`와 프록시의 isValid 판정입니다. 로그의 is signed는 서명 파일을 열었다는 뜻이므로 검증 성공과 실행 방식을 별도로 확인해야 합니다.

### <a id="d1-fig-developers-proxy-decision"></a>RkISP1 프록시의 선택 분기

```mermaid
flowchart TB
  v1["판정 · 실행 조건 확인 · 강제 격리와 검증 지원 여부에 따라 서명을 확인합니다."]
  v2["성공 · Threaded 생성 · 서명이 유효하면 같은 프로세스에서 모듈을 로드합니다."]
  v1 --> v2
  v3["그 외 · Isolated 생성 · 격리 조건이면 별도 워커를 사용합니다."]
  v1 --> v3
```

## 격리 프록시 생성 뒤의 초기화 실패

격리 프록시가 유효해도 워커가 모듈을 로드했다는 보장은 없습니다. 부모는 워커 생성에서 clone3 성공까지만 확인하므로, 이후 init 요청의 응답을 기다리다 2초가 지나 오류를 받을 수 있습니다.

프록시가 없으면 `RkISP1CameraData::loadIPA`는 `-ENOENT`를 반환하고, ipa\_-\>`init()`이 음수를 반환하면 IPA initialization failure를 기록한 뒤 그 오류를 그대로 돌려줍니다. 두 경우 모두 해당 센서의 카메라 등록 전에 멈추므로 프록시 생성과 초기화, 카메라 ID 등록을 따로 확인하십시오.

격리 실행의 실패라면 Call 시간 초과!과 Failed to call init 로그와 함께 워커의 표준 오류를 보고 워커 실행과 ipaCreate 로드를 점검합니다. 이어서 하드웨어 리비전, 센서 지원과 튜닝 파일을 확인하며, successfully initialized 로그만으로 성공을 판정하지 않습니다.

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

[이번 요청과 다음 자동 계산값](https://ttolsun.github.io/libcamera-sdd/frame-control-history-developers.html#request-value-path)
