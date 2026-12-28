# IPA의 제품 탑재 조건

검토용 문서

RkISP1 제품에 새 IPA를 넣었는데 예전 모듈이 선택되거나 카메라가 보이지 않을 수 있습니다. IPA는 `Image Processing Algorithm`의 줄임말로, 카메라 통계를 보고 노출이나 색 같은 설정값을 계산하는 모듈입니다. 탑재할 때는 파일 복사에 그치지 말고 식별 정보, 선택 위치, 서명, 실행 결과를 함께 확인해야 합니다.

<details open>
<summary>이 문서의 용어: IPA, RkISP1, API, 버퍼 외 8개</summary>

- **IPA**: 카메라에서 얻은 통계를 바탕으로 노출이나 색 같은 화질 설정값을 계산하는 모듈입니다. 영상 처리 알고리즘이 이 계산을 수행합니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 커널 드라이버의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 파이프라인 핸들러가 있습니다.
- **API**: 프로그램이 다른 소프트웨어의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **버퍼**: 데이터를 담아 두는 메모리 영역입니다. 영상 전체가 항상 하나의 버퍼에 담긴다고 가정하지 말고, 용도와 포맷에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **ELF**: Executable and Linkable 포맷의 줄임말로, Linux에서 실행 파일과 공유 객체에 쓰는 파일 형식입니다. libcamera는 IPA를 실행하기 전에 이 포맷에서 ipaModuleInfo 심벌을 읽어 식별 정보를 확인합니다.
- **포맷**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 패드의 포맷이 맞아야 영상을 흘려보낼 수 있습니다.
- **Meson**: 소스 코드를 실행 파일과 라이브러리로 만드는 과정을 설정하는 빌드 도구입니다. libcamera는 이 도구로 빌드하고 시험을 실행합니다.
- **프로세스**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 프로세스도 두 개가 됩니다.
- **스레드**: 프로세스 안에서 작업을 순서대로 실행하는 흐름입니다. 한 프로세스에 여러 개가 있을 수 있습니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 오픈 소스 라이브러리입니다.
- **하드웨어 리비전**: 하드웨어의 버전을 나타내는 값입니다. 미디어 장치에서 읽으며, 값의 형식은 드라이버마다 다릅니다.
- **센서**: 빛을 받아 픽셀 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

[앱에서 카메라까지의 연결 경로](https://ttolsun.github.io/libcamera-sdd/index.html#fig-stack) · [설치본의 서명 확인 시점](#d1-fig-vendors-signature-and-isolation)

## 공급사 IPA가 갖출 식별 정보와 진입점

공급사는 IPA 공유 객체에서 `ipaModuleInfo`와 `ipaCreate`를 C 언어의 심벌 연결 규약에 따라 내보내야 합니다. `ipaModuleInfo`에는 모듈 API 버전, 핸들러 버전, 이름을 담습니다. RkISP1 예시의 API 버전은 IPA_MODULE_API_VERSION, 즉 1이고 핸들러 버전은 1이며 이름은 `rkisp1`입니다.

`ipaCreate`는 `ipa::rkisp1::IPARkISP1Interface`를 구현한 객체를 만들어 반환해야 합니다. 이 인터페이스는 `rkisp1.mojom`에서 생성되며, 참고할 구현 클래스는 IPARkISP1입니다.

준비와 실행은 init, configure, start, stop에, 버퍼 연결과 해제는 mapBuffers와 unmapBuffers에, 프레임 처리는 `queueRequest`, computeParams, processStats에 구현하십시오. 처리 결과는 paramsComputed, setSensorControls, metadataReady 신호로 핸들러에 전달합니다.

모듈 탐색은 ELF 포맷과 비트 폭, 바이트 순서, `ipaModuleInfo`와 그 크기, API 버전, 이름 문자를 검사합니다. 이 단계에서는 `ipaCreate`를 확인하지 않으므로, 목록에 올랐더라도 진입점은 따로 확인하십시오.

## 핸들러와 맞아야 하는 이름·버전·설치 위치

RkISP1의 Meson 빌드는 `ipa_rkisp1.so`를 `libdir/libcamera/ipa` 경로에 설치합니다. 여기서 libdir은 설치 라이브러리 디렉터리입니다. 선택 기준은 파일 이름이 아니라 `ipaModuleInfo`의 이름과 버전입니다.

`ipa.module_paths`를 설정한 제품이라면 그 경로가 설치 위치보다 먼저입니다. 같은 이름과 버전의 예전 모듈이 남아 있으면 새 설치본 대신 선택되므로 대상 장치의 경로를 확인하십시오.

## 서명과 강제 격리에 따른 실행 방식, 라이선스 확인

서명 검증에 성공하면 IPA는 같은 프로세스의 별도 스레드 방식으로 실행됩니다. 서명이 없거나 검증에 실패하면 별도 프로세스로 격리합니다. `ipa.force_isolation`이 참이어도 격리하며, 서명 검증을 지원하지 않는 빌드는 이 설정과 관계없이 항상 격리합니다.

libcamera 라이브러리에는 해당 빌드의 개인키에 대응하는 공개키가 들어가므로, 같은 개인키로 서명해야 검증을 통과합니다. 서명 파일은 `ipa_rkisp1.so.sign`처럼 설치된 모듈 옆에 두십시오. 설치 후 자동 재서명은 그 libcamera 빌드에서 함께 빌드한 모듈에만 적용됩니다. 트리 밖에서 따로 빌드한 모듈은 자동 서명되지 않으며, 일치하는 서명이 없으면 격리됩니다.

격리를 사용한다면 실행 권한이 있는 `rkisp1_ipa_proxy` 워커도 배포해야 합니다. 설치 실행에서는 `ipa.proxy_paths`를 먼저 찾고 다음으로 IPA_PROXY_DIR를 찾습니다. 코드는 라이선스를 검사하지 않으므로 라이선스 조건은 별도 절차로 확인하십시오.

ipa_sign_module이 참인 Meson 빌드에서 함께 빌드한 모듈이 대상입니다.

### <a id="d1-fig-vendors-signature-and-isolation"></a>설치본의 서명 확인 시점

```mermaid
flowchart TB
  v1["설치 · RPATH 정리 · 설치 중 바이너리가 바뀌어 빌드 때의 서명이 무효가 됩니다."]
  v2["설치 후 · 설치본 재서명 · 설치된 모듈을 대상으로 .sign 파일을 다시 만듭니다."]
  v1 --> v2
  v3["패키징 · 산출물 대조 · 이후 바이너리를 바꿨다면 서명이 여전히 맞는지 확인합니다."]
  v2 --> v3
  v4["실행 · 서명 검증 · 검증 결과가 실행 방식을 정합니다."]
  v3 --> v4
```

## 대상 장치에서 확인할 선택 결과와 실패 징후

대상 장치에서는 어느 파일이 어떤 방식으로 로드됐는지 확인한 뒤, IPA 초기화와 카메라 등록까지 확인하십시오. is signed 로그는 서명 파일을 열었다는 뜻일 뿐 검증 성공을 뜻하지 않습니다. 상당수 로그는 Debug 수준입니다.

격리 워커는 새 사용자 및 네트워크 네임스페이스에서 시작하므로 대상 환경이 이를 허용하는지도 확인해야 합니다. 이것만으로 전체 샌드박스가 보장되지는 않습니다. LIBCAMERA_LOG_FILE이 syslog가 아니면 워커에서는 해제되므로 부모의 로그 파일 외에 표준 오류도 수집하십시오.

| 확인할 징후 | 의미 | 다음 확인 |
| --- | --- | --- |
| loading IPA from | 선택한 파일과 실행 방식이 기록됩니다. | 예상한 설치본인지 대조합니다. |
| signature is not valid | 서명 검증에 실패해 격리 대상입니다. | 설치본 서명과 워커를 확인합니다. |
| `Failed to get proxy worker path` | 실행할 워커를 찾지 못했습니다. | 설치 위치와 실행 권한을 확인합니다. |
| IPA initialization failure | IPA 초기화에 실패했습니다. | 격리 실행이라면 `Call timeout!`과 `Failed to call init` 로그, 워커의 표준 오류를 먼저 보고 워커 실행과 `ipaCreate` 로드를 점검합니다. 이어서 하드웨어 리비전, 센서 지원, 튜닝 파일을 확인합니다. |

[앱 지원 기능과 연결 경로](https://ttolsun.github.io/libcamera-sdd/index.html#key-features) · [IPA 선택과 격리](https://ttolsun.github.io/libcamera-sdd/ipa-loading-isolation-developers.html)
