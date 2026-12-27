# 공급사 Handler의 도입 판정과 장치 점유 수명

검토용 문서

공급사 Handler를 포함한 제품에서 카메라가 목록에 나타나지 않을 수 있습니다. 먼저 해당 Handler가 실제로 시도되었는지 확인하면 설정 문제와 장치 매칭 실패를 구분할 수 있습니다.

<details open>
<summary>이 문서의 용어: Exit Code, ID, libcamera, Pipeline Handler 외 13개</summary>

- **Exit Code**: 프로그램이 끝나면서 돌려주는 숫자입니다. 보통 0은 오류 없이 끝났다는 뜻입니다.
- **ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **match**: Handler가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- **Environment Variable**: 프로그램을 실행할 때 이름과 값으로 전달하는 설정입니다.
- **USB**: 컴퓨터와 주변 장치를 연결하여 데이터를 주고받고 전원을 공급할 수 있게 하는 표준 규격입니다.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **Secure Execution Environment**: 실행 파일을 실행한 사용자보다 높은 권한으로 동작할 때처럼 Linux가 보안을 위해 일부 기능을 제한하는 상태입니다. 이때 libcamera는 일부 Environment Variable을 읽지 않을 수 있습니다. Android처럼 이 상태를 검사하지 않는 환경에서는 평소처럼 읽습니다.
- **Inheritance**: 이미 있는 Class의 기능을 물려받아 새 Class를 만드는 C++의 방법입니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- **Regular Expression**: 찾으려는 문자열의 모양을 기호로 나타내는 표기입니다.
- **Hardware Revision**: Hardware의 버전을 나타내는 값입니다. Media Device에서 읽으며, 값의 형식은 Driver마다 다릅니다.
- **Process**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 Process도 두 개가 됩니다.
- **Shared Pointer**: Shared Pointer는 여러 곳에서 Object의 소유권을 나누어 갖게 하는 C++ 도구입니다. 공유 소유자가 하나라도 남아 있으면 Object가 유지됩니다. 마지막 소유자가 사라지면 삭제 작업이 실행됩니다. Object가 예상보다 오래 유지되는 이유를 조사할 때는 보관된 Shared Pointer를 확인하세요.
- **DEBUG**: 문제의 원인을 찾을 수 있도록 프로그램의 내부 동작까지 자세히 기록하게 하는 로그 수준입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

같은 장치에서 선호 목록을 정의하고 공급사 이름을 제외한 실행과 포함한 실행을 비교한다고 가정해 보겠습니다. 목록에 이름이 없으면 해당 Handler는 목록을 통한 시도 대상이 아닙니다. 두 실행의 Exit Code가 모두 0일 수 있으므로 시도와 성공 로그, 기대한 카메라 ID를 함께 확인해 합격 여부를 판단해야 합니다.

**선호 목록이 있으면 다른 Handler도 시도할까요?**

[카메라 발견부터 촬영 시작까지 · Handler 매칭](https://ttolsun.github.io/libcamera-sdd/index.html#fig-discovery) · [목록 유무와 반환값에 따른 Factory 반복](#d1-fig-preferred-list)

[장치 검색 결과가 없을 때의 점유 상태와 Driver 및 entity 판정](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-developers.html#device-match)

## 장치 탐색에서 카메라 구성까지의 흐름

적용 여부를 판단하려면 관리자, Handler, Factory, 장치의 관계를 알아야 합니다. 관리자는 libcamera에서 장치를 찾고 카메라 목록을 관리하는 창구이며, 이름은 `CameraManager`입니다.

Pipeline Handler는 장치 종류별 처리를 맡으며, Factory는 그 Handler를 새로 만듭니다. Factory가 등록되어도 장치를 찾았다는 뜻은 아니며, 관리자가 생성한 Handler의 match()로 장치 탐색과 카메라 구성을 시도합니다.

여기에서 장치는 Media Device를 말합니다. Media Device는 운영체제의 중심 부분인 Kernel이 제공합니다. Handler는 쓸 장치를 점유합니다. 점유란 장치를 자신만 쓰겠다고 잡아 두어 다른 Handler가 건너뛰게 하는 일입니다.

`match()`가 참(true)을 반환하면 같은 Factory의 새 Handler가 다시 시도합니다. 거짓(false)을 반환하면 그 Factory의 시도가 끝납니다.

### 장치 탐색의 담당 관계

```mermaid
flowchart TB
  v1["카메라 관리자"]
  v2["Factory"]
  v3["Handler"]
  v4["Media Device"]
  v1 -->|"선택하여 생성 요청"| v2
  v2 -->|"새 Object 생성"| v3
  v3 -->|"찾아서 점유"| v4
```

### 매칭 성공의 로그와 카메라 ID

정상이라면 공급사 Handler를 시도한 기록과 성공 기록이 로그에 남고, 카메라 목록에 기대한 ID가 나타납니다. 로그는 프로그램이 남기는 동작 기록입니다. ID는 카메라 하나를 구별하는 이름입니다.

확인에는 `cam`이라는 명령행 프로그램을 사용합니다. 아래 명령은 내부 동작까지 기록하는 `DEBUG` 수준의 로그를 켜고 카메라 목록을 출력한 뒤, Exit Code를 보여 줍니다. Exit Code는 프로그램이 끝나면서 돌려주는 숫자입니다.

`LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?`

`Found` 로그는 해당 Handler를 시도했다는 뜻이며, 장치를 찾았다는 뜻이 아닙니다. 성공은 `matched` 로그와 `Available cameras:` 아래의 카메라 목록으로 확인합니다.

### 시도 로그 누락과 선호 목록

공급사 Handler를 빌드에 포함해 납품받았는데도 로그에 시도 기록이 없을 수 있습니다. 빌드는 소스 코드를 실행 파일과 Library로 만드는 과정입니다.

이때는 장치 결함을 따지기 전에 시험 환경의 선호 목록부터 확인해 주십시오. 선호 목록은 시도할 Handler의 이름과 순서를 정하는 설정입니다. 목록에 없는 Handler는 시도되지 않기 때문입니다.

## Exit Code 0과 카메라 ID의 합격 기준

도입 검사의 합격 기준을 정할 때는 Exit Code 0만으로 정상이라고 판정하지 마십시오. 보통 0은 프로그램이 오류 없이 끝났다는 뜻입니다. 그러나 시도한 Handler가 서로 다르고 카메라가 하나도 없는 실행도 0으로 끝날 수 있습니다.

합격 기준에는 Exit Code와 함께 **카메라 ID 목록**까지 넣으시기를 권합니다.

### 선호 목록 값별 시험 명령

선호 목록은 Environment Variable `LIBCAMERA_PIPELINES_MATCH_LIST`로 지정할 수 있습니다. Environment Variable은 프로그램을 실행할 때 이름과 값으로 전달하는 설정입니다.

아래 명령의 `uvcvideo`는 USB 비디오 Class 카메라를 맡는 Handler입니다. `vimc`는 실제 카메라 없이 시험하는 가상 미디어 Driver를 맡는 Handler입니다. Driver는 Kernel이 Hardware를 움직일 때 쓰는 Software입니다. `invalid`는 등록되지 않은 이름을 시험하기 위한 값입니다.

표의 왼쪽 열은 실행할 명령이고, 오른쪽 열은 기대하는 시도 범위입니다. 위에서부터 차례로 실행해 주십시오. 두 Handler는 빌드에 포함되어 있어야 시도됩니다.

| 실행 명령 | 기대하는 시도 범위 |
| --- | --- |
| `unset LIBCAMERA_PIPELINES_MATCH_LIST; LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | 설정 파일에 목록이 없으면 등록된 Handler 전체 |
| `LIBCAMERA_PIPELINES_MATCH_LIST=invalid LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | 시도 없음 |
| `LIBCAMERA_PIPELINES_MATCH_LIST=invalid,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | `uvcvideo` |
| `LIBCAMERA_PIPELINES_MATCH_LIST=vimc,uvcvideo,uvcvideo LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | `vimc`, `uvcvideo`, `uvcvideo` 순서 |
| `LIBCAMERA_PIPELINES_MATCH_LIST= LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?` | 설정 파일에 목록이 있으면 그 목록, 없으면 등록된 Handler 전체 |

### matched 로그 누락의 불합격 판정

실행할 때마다 `Found` 로그, `matched` 로그, `Available cameras:` 아래의 목록, Exit Code를 적어 주십시오.

`matched` 로그가 한 번도 없으면 어떤 `match()`도 성공하지 않았다고 해석합니다. 이때는 Exit Code가 0이어도 합격으로 판정하지 마십시오.

### 설정 파일 상태의 동반 기록

시도 범위는 설정 파일의 목록에 따라서도 달라집니다. 따라서 실행 결과와 함께 설정 파일의 상태도 남겨 두어야 결과를 비교할 수 있습니다.

## <a id="d1-preferred-list"></a>선호 목록이 정하는 시도 범위

여기에서 판단할 것은 현재 설정에서 공급사 Handler가 시도되는지입니다. 선호 목록은 우선순위만 정하는 설정이 아닙니다. 목록이 있으면 **시도 범위 자체가 목록으로 좁아집니다.**

목록은 Environment Variable `LIBCAMERA_PIPELINES_MATCH_LIST`나 설정 파일의 `pipelines_match_list` 항목으로 지정합니다. Environment Variable에 값이 있으면 설정 파일의 목록보다 우선합니다.

정상이라면 목록을 쓰지 않거나, 목록에 공급사 Handler의 등록 이름이 들어 있습니다.

### <a id="d1-fig-preferred-list"></a>목록 유무와 반환값에 따른 Factory 반복

목록이 있으면 목록의 이름만 시도합니다. 어느 경로에서든 match()가 false를 반환해야 다음 대상으로 넘어갑니다.

목록이 있으면 그 목록에 있는 이름만 시도하고 모르는 이름은 건너뜁니다. match()가 false를 반환해야 다음 대상으로 넘어갑니다.

```mermaid
flowchart TB
  v1["관리자 · 선호 목록 값을 확인합니다."]
  v2["관리자 · 목록의 다음 이름을 찾습니다."]
  v3["관리자 · 등록된 다음 Factory를 고릅니다."]
  v4["관리자 · 선택한 Factory로 새 Handler를 만든 뒤 match#40;#41;를 호출합니다."]
  v5["관리자 · 탐색을 마칩니다."]
  v1 -->|"목록 있음"| v2
  v1 -->|"목록 없음"| v3
  v2 -->|"모르는 이름 건너뛰기"| v2
  v2 -->|"아는 이름"| v4
  v2 -->|"남은 이름 없음"| v5
  v3 -->|"Factory 있음"| v4
  v3 -->|"남은 Factory 없음"| v5
  v4 -->|"true면 반복"| v4
  v4 -->|"false, 목록 있음"| v2
  v4 -->|"false, 목록 없음"| v3
```

### Environment Variable과 설정 파일의 조회 경로

Environment Variable을 바꾸지 말고, Application과 같은 실행 환경에서 아래 순서로 확인해 주십시오.

1. `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l; echo $?`를 실행해 어떤 방식으로 시도했는지 봅니다. `Found listed`는 목록으로 시도했다는 뜻이고, `Found registered`는 등록된 Factory 전체를 시도했다는 뜻입니다. 둘 다 없으면 목록의 이름이 모두 등록되어 있지 않은지 확인합니다.
2. `printenv LIBCAMERA_PIPELINES_MATCH_LIST; echo $?`를 실행해 Environment Variable의 상태를 봅니다. 설정하지 않았으면 Exit Code가 1입니다. 빈 문자열이면 빈 줄이 출력되고 Exit Code가 0입니다.
3. 사용자 설정 파일 `$XDG_CONFIG_HOME/libcamera/configuration.yaml`을 확인합니다. `XDG_CONFIG_HOME`은 사용자 설정 파일의 위치를 정하는 Environment Variable입니다. 이 Variable이 설정되어 있지 않으면 `~/.config/libcamera/configuration.yaml`을 확인합니다.
4. 사용자 설정 파일이 없으면 시스템 설정 파일을 확인합니다. `XDG_CONFIG_HOME`이 빈 문자열이어도 사용자 설정 파일은 읽지 않습니다.

시스템 설정 파일의 위치는 빌드의 설치 위치 설정(`prefix`, `sysconfdir`, `datadir`)에 따라 달라집니다. 예를 들어 설치 위치 아래의 `etc`와 `share` 디렉터리를 사용하는 빌드는 다음 순서로 찾습니다. 먼저 `etc` 아래의 `libcamera/configuration.yaml`을 확인합니다. 이 파일이 없으면 `share` 아래의 `libcamera/configuration.yaml`을 확인합니다.

첫 번째 파일이 있으면, 열기나 해석에 실패하거나 `version`이 1이 아니어도 두 번째 파일로 넘어가지 않습니다.

실제 위치를 알려면 Application이 사용하는 libcamera를 만든 빌드의 생성 설정을 아래 명령으로 조회해 주십시오. 빌드 디렉터리가 `build`가 아니면 명령에 적힌 경로를 바꿔야 합니다.

```
grep -E "LIBCAMERA_(SYSCONF|DATA)_DIR" build/config.h
```

출력된 `LIBCAMERA_SYSCONF_DIR` 아래의 `configuration.yaml`을 먼저 확인합니다. 그 파일이 없으면 `LIBCAMERA_DATA_DIR` 아래의 `configuration.yaml`을 확인합니다.

설정 파일은 아래 형식으로 작성합니다.

```
version: 1
configuration:
  pipelines_match_list:
    - vimc
    - uvcvideo
```

### 목록 상태별 Factory 시도 동작

아래 표에서는 현재 상태와 같은 줄을 찾아 읽습니다. '동작'은 관리자가 하는 일이고, '주의할 점'은 판단할 때 놓치기 쉬운 내용입니다.

| 설정 상태 | 동작 | 주의할 점 |
| --- | --- | --- |
| 목록 값 없음 | 등록된 Factory를 모두 시도합니다. | 등록 순서를 사양으로 가정하지 않습니다. |
| 목록 값 있음 | 목록의 순서대로 시도합니다. | 목록 밖의 Factory는 시도하지 않습니다. |
| 모르는 이름 | 건너뜁니다. | 경고 로그가 없습니다. |
| 같은 이름의 반복 | 적은 횟수만큼 다시 시도합니다. | 중복을 제거하지 않습니다. |
| Environment Variable이 빈 문자열 | 덮어쓰지 않습니다. | 설정 파일에 목록이 있으면 그 목록이 유지됩니다. |

공급사 Handler가 시도 범위에 들어 있지 않으면 목록의 이름 철자와 Environment Variable의 값을 확인해 주십시오.

### 오타·빈 목록·보안 실행의 예외

모든 이름에 오타가 있어도 전체 시도로 되돌아가지 않습니다.

반면 설정 파일의 목록이 이름이 하나도 없는 `[]`이고 Environment Variable에 값이 없으면, 등록된 Factory를 모두 시도합니다. 이때도 Environment Variable에 값이 있으면 그 값을 따릅니다.

사용자 설정 파일이 있으면, 해석에 실패하거나 `version`이 1이 아니어도 시스템 설정 파일로 넘어가지 않습니다. 이때는 `Configuration` 오류 로그를 확인해 주십시오.

Secure Execution Environment에서는 Environment Variable을 읽지 않을 수 있습니다. Secure Execution Environment는 실행한 사용자보다 높은 권한으로 동작할 때처럼 Linux가 일부 기능을 제한하는 상태입니다.

## 공급사 Handler의 등록과 반환 조건

여기에서는 공급사 Handler가 시도 대상이 될 수 있는지와 `match()`가 올바르게 반환하는지를 판단합니다.

공급사 Handler는 PipelineHandler를 Inheritance하여 구현하고 REGISTER_PIPELINE_HANDLER로 이름과 함께 등록해야 시도 대상이 됩니다. 등록하면 해당 Handler를 만드는 Factory가 목록에 들어갑니다.

### 빌드 포함·등록 이름·카메라 ID 점검

아래 표는 위에서부터 차례로 확인합니다. 가운데 열은 확인할 것이고, 마지막 열은 해당 항목에 문제가 있을 때 보이는 모습이나 관련 동작입니다.

| 확인 순서 | 확인할 것 | 관련 모습과 동작 |
| --- | --- | --- |
| 1 | Handler가 빌드에 포함되었는지 확인합니다. | 목록 없이 실행해도 `Found registered` 로그에 이름이 없습니다. |
| 2 | 등록 이름이 다른 Handler와 겹치지 않는지 확인합니다. | 이름 검색은 처음 일치한 Factory만 고릅니다. |
| 3 | 선호 목록을 쓴다면 같은 이름을 넣었는지 확인합니다. | 시도 로그 없이 지나갑니다. |
| 4 | `matched` 로그와 카메라 ID를 확인합니다. | 시도는 했지만 조건에 맞는 장치가 없거나 초기화에 실패한 것일 수 있습니다. |

이름이 겹치는지는 코드가 검사하지 않으므로 공급사가 관리해야 합니다.

### match()의 true·false 반환 계약

공급사의 `match()`는 반환값에 맞는 일을 해야 합니다. 관리자는 false가 반환될 때까지 새 Handler를 만들어 호출을 반복하기 때문입니다.

성공해서 true를 반환하려면 Handler가 필요한 장치를 점유하고, 카메라를 만들어 등록해야 합니다. 그러면 같은 Factory의 새 Handler가 다시 시도합니다.

카메라를 만들지 못했으면 false를 반환해야 합니다. 그러면 반복이 끝나고, 그 Handler가 소멸하면서 점유한 장치를 반환합니다. 소멸은 Handler가 없어지는 것을 뜻합니다.

### 반복 지속을 일으킬 수 있는 true 반환

- 장치를 점유하지 않고 true를 반환하면, 다음 Handler도 같은 조건에서 다시 true를 반환할 수 있습니다.
- 카메라를 만들지 않고 true를 반환하면, Handler가 소멸하면서 장치를 반환하므로 다음 Handler가 같은 장치를 다시 점유할 수 있습니다.
- 등록한 카메라가 중복 ID로 모두 거절되어도 같은 현상이 생길 수 있습니다.

### RkISP1 Handler의 실패·성공 반환 조건

RkISP1 Handler는 조건에 맞는 장치를 점유하지 못하거나 Hardware 버전인 Hardware Revision 확인 또는 Device Node 초기화에 실패하면 false를 반환합니다. 빛을 받아 영상 데이터를 내보내는 Sensor마다 카메라를 만들어 보고, 하나 이상 만들었을 때 true를 반환합니다.

## 미인식 장치의 매칭 조건

자사 장치가 잡히지 않는다면 Handler가 요구하는 조건과 장치의 구성이 맞는지를 판단합니다. 조건은 Driver 이름과 entity로 정합니다. entity는 Media Device를 이루는 구성 요소입니다.

Device Node는 entity를 열어 사용할 수 있게 운영체제가 제공하는 접근 지점입니다. 아래에서 'Node'는 Device Node를 뜻합니다.

Regular Expression은 찾으려는 문자열의 모양을 기호로 나타내는 표기입니다. Handler는 entity 이름의 조건을 정확한 이름이나 Regular Expression으로 지정합니다.

### Driver 이름과 entity 조건표

아래 표를 위에서부터 채워 주십시오. '공통 규칙'은 판정 방식이고, 'RkISP1 예'는 한 Handler의 예시입니다. 예시 값은 모든 Handler의 공통 규칙이 아닙니다. '자사 값'에는 자사 장치의 내용을 적습니다.

필수 entity는 반드시 있어야 하는 것이고, 선택 entity는 Handler가 따로 판단하는 것입니다. 추가 초기화는 조건이 맞은 뒤에 Handler가 더 하는 준비 작업입니다.

| 판정 항목 | 공통 규칙 | RkISP1 예 | 자사 값 |
| --- | --- | --- | --- |
| 점유 상태 | 이미 점유한 장치는 검사하지 않습니다. | 동일 |  |
| Driver 이름 | 정확히 같아야 합니다. | RkISP1 |  |
| 필수 entity | 이름이 같고 Device Node가 있어야 합니다. | rkisp1_isp, rkisp1_resizer_mainpath, rkisp1_mainpath, rkisp1_stats, rkisp1_params |  |
| Regular Expression entity | 이름의 부분 일치를 허용하며, 순서 규칙을 따릅니다. | 사용하지 않음 |  |
| 선택 entity | Handler가 따로 판단합니다. | rkisp1_selfpath |  |
| 추가 초기화 | Handler가 정합니다. | Hardware Revision, Node 열기, Sensor별 카메라 생성 |  |

### Regular Expression entity의 순서별 판정

Regular Expression 하나마다 장치가 가진 entity 목록을 정해진 순서대로 검사합니다. 아래 표의 왼쪽 열은 이름이 일치한 entity가 나타나는 순서이고, 오른쪽 열은 판정 결과입니다.

| 이름이 일치한 entity의 순서 | 결과 |
| --- | --- |
| Node 있음 하나 | 성공합니다. |
| Node 있음 다음에 일치 항목이 또 있음 (Node 유무와 무관) | 실패합니다. `Multiple entities match regex` 오류가 남습니다. |
| Node 없음 다음에 Node 있음 하나 | Node 없는 항목을 건너뛰고 성공합니다. |
| Node 없는 항목만 있음 | 실패합니다. |

### 빈 entity 조건과 매칭 이후의 실패

필수 entity 조건과 Regular Expression 조건이 모두 비어 있으면 Driver 이름만으로 일치합니다. 의도하지 않은 장치를 점유하지 않도록 필요한 entity를 조건에 넣어 주십시오.

장치가 조건표에 맞아도 초기화에 실패하면 카메라가 생기지 않습니다. 또한 `match()`가 성공해도 카메라 목록 등록까지 보장되지는 않습니다. 중복 ID는 거절되기 때문입니다.

## 카메라 release() 이후의 장치 반환 시점

Application의 코드를 검토할 때는 카메라 사용을 끝내는 일과 Handler가 장치를 반환하는 일을 구분해 주십시오. 카메라를 `release()`했다고 해서 Handler가 장치를 반환하는 것은 아닙니다.

목록에서 고른 카메라의 사용권을 얻는 일을 획득(`acquire`)이라고 하며, `release()`는 그 사용권을 돌려주는 Function입니다. 카메라를 사용하는 동안에는 다른 libcamera Process가 쓰지 못하도록 장치에 잠금을 겁니다. Process는 실행 중인 프로그램 하나입니다. 이 잠금은 같은 방식을 따르는 참여자 사이에서 유효합니다.

### 강한 참조에 따른 Handler 수명

관리자의 카메라 목록과 Application이 보관한 Shared Pointer는 Camera를 살아 있게 유지하는 강한 참조입니다. Camera도 자신을 만든 Handler를 강하게 참조하므로 Application이 참조를 보관하면 장치 점유가 유지될 수 있으며, Handler의 마지막 강한 참조가 사라져야 소멸과 점유 해제가 일어납니다.

### release·정지·소멸의 해제 범위

아래 표의 가운데 열은 해당 동작으로 풀리는 것이고, 마지막 열은 그 뒤에도 남는 것입니다. 열거기는 시스템의 장치를 찾아 목록으로 관리하는 부분입니다.

| 동작 | 풀리는 것 | 남는 것 |
| --- | --- | --- |
| 마지막 `Camera::release()` | Process 사이의 잠금 | Handler의 장치 점유 |
| `CameraManager` 정지 | 관리자가 가진 카메라 참조 | Application이 가진 카메라 참조 |
| Handler 소멸 | 장치 점유 | 열거기가 살아 있는 동안의 장치 Object |

### 관리자 정지 전의 카메라 참조 해제

종료할 때는 Application이 가진 카메라 참조를 먼저 놓은 뒤 관리자를 정지하기를 권합니다.

### 참조 해제 순서에 따른 장치 반환 결과

Application의 카메라 참조를 모두 놓은 뒤에 관리자를 정지해야 합니다. 정지 뒤에 마지막 참조를 놓으면 삭제 요청이 처리되지 않아 Handler와 장치 점유가 남을 수 있습니다.

```mermaid
flowchart TB
  v1["Handler · 장치를 점유하고 카메라를 등록합니다."]
  v2["Camera · Process 사이의 잠금을 겁니다."]
  v3["Camera · release#40;#41;로 잠금을 풉니다. 점유는 남습니다."]
  v4["관리자 · 정지하며 자신의 카메라 참조를 놓습니다."]
  v5["Handler · 소멸하며 점유한 장치를 반환합니다."]
  v6["Application · 참조를 늦게 놓아 반환이 보장되지 않습니다."]
  v1 -->|"카메라 사용"| v2
  v1 -->|"사용 없이 종료"| v4
  v2 -->|"사용 종료"| v3
  v3 -->|"관리자 정지"| v4
  v4 -->|"참조를 먼저 놓음"| v5
  v4 -->|"참조가 남음"| v6
```

### 장치 점유 기간 안의 잠금 구간

점유는 Handler가 장치를 잡아 둔 동안 이어지고, 잠금은 Application이 카메라를 사용하는 동안에만 걸립니다.

```mermaid
flowchart TB
  v1["Handler · 장치 점유"]
  v2["Handler · 장치 잠금"]
  v3["Handler · 장치 잠금 해제"]
  v4["Handler · 장치 점유 해제"]
  v1 -->|"Application이 카메라 사용 획득"| v2
  v2 -->|"마지막 사용 반환"| v3
  v3 -->|"Handler의 마지막 강한 참조 소멸"| v4
```

## 적용 결정의 점검 조건

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 해결할 문제 | 선호 목록을 사용하면 시도할 Handler의 범위와 순서를 설정으로 정할 수 있습니다. |
| 적용 조건 | 공급사 Handler가 빌드에 포함되어 있고, 등록 이름이 다른 Handler와 겹치지 않아야 합니다. |
| 시작할 곳 | Application과 같은 실행 환경에서 `LIBCAMERA_PIPELINES_MATCH_LIST` Environment Variable과 설정 파일의 `pipelines_match_list`를 확인해 실제로 적용되는 선호 목록이 있는지 살펴봐 주십시오. 목록이 정의되어 있으면 그 목록에 공급사 Handler 이름이 있는지 확인해 주십시오. 목록이 없으면 기본 동작으로 등록된 Factory를 모두 시도하므로, 이름을 넣기 위한 목록을 새로 만들지 말고 그대로 두십시오. |
| 성공 기준 | DEBUG 로그에서 공급사 Handler의 시도와 `matched` 기록을 확인하고, 카메라 목록에 기대한 ID가 나타나야 합니다. |
| 다음 확인 | 시도 기록이 없으면 목록의 이름 철자와 Environment Variable의 우선 적용 여부를 확인하고, 목록 없이 실행해도 `Found registered`에 이름이 없으면 공급사에 빌드 포함 여부를 문의해 주십시오. |

[해당 절부터 읽기](#d1-preferred-list)
