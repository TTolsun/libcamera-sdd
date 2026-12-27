# 새 보드와 Pipeline Handler

검토용 문서

공급받은 Handler를 빌드에 넣었는데 로그에 시도한 흔적이 보이지 않을 수 있습니다. 시도 기록은 디버그 로그이므로 먼저 로그 수준을 확인하고, 디버그 로그를 켜도 흔적이 없다면 매칭 코드를 고치기 전에 선호 목록이 그 Handler를 제외하고 있지 않은지 확인해야 합니다.

<details open>
<summary>이 문서의 용어: libcamera, Inheritance, match, DEBUG 외 20개</summary>

- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Inheritance**: 이미 있는 Class의 기능을 물려받아 새 Class를 만드는 C++의 방법입니다.
- **match**: Handler가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.
- **DEBUG**: 문제의 원인을 찾을 수 있도록 프로그램의 내부 동작까지 자세히 기록하게 하는 로그 수준입니다.
- **ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- **Environment Variable**: 프로그램을 실행할 때 이름과 값으로 전달하는 설정입니다.
- **Exit Code**: 프로그램이 끝나면서 돌려주는 숫자입니다. 보통 0은 오류 없이 끝났다는 뜻입니다.
- **Format**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 흘려보낼 수 있습니다.
- **Secure Execution Environment**: 실행 파일을 실행한 사용자보다 높은 권한으로 동작할 때처럼 Linux가 보안을 위해 일부 기능을 제한하는 상태입니다. 이때 libcamera는 일부 Environment Variable을 읽지 않을 수 있습니다. Android처럼 이 상태를 검사하지 않는 환경에서는 평소처럼 읽습니다.
- **USB**: 컴퓨터와 주변 장치를 연결하여 데이터를 주고받고 전원을 공급할 수 있게 하는 표준 규격입니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- **Sensor**: 빛을 받아 Pixel 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.
- **Pad**: 장치에서 데이터가 들어오거나 나가는 연결 지점입니다. 들어오는 쪽이 Sink Pad이고 나가는 쪽이 Source Pad입니다.
- **Media Link**: 한 장치의 Source Pad와 다른 장치의 Sink Pad를 잇는 연결이며, 활성화 상태를 Flag로 나타냅니다.
- **Active Route**: 한 subdev 내부에서 Sink 쪽 Stream과 Source 쪽 Stream이 현재 이어지도록 설정된 Route입니다.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **Formatter**: Sensor에서 영상 입력 장치로 가는 경로 중간에서 Pixel 데이터의 Format을 맞추는 장치입니다. 제품 구성에 따라 없을 수 있습니다.
- **ISI**: i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 Image Sensing Interface입니다.
- **Color Space**: 색의 원색, 전달 Function, YCbCr 인코딩, 값의 범위를 정하는 정보입니다.
- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.
- **RGB**: 빨강, 초록, 파랑의 세 가지 색 성분을 조합하여 Pixel의 색을 나타내는 방식입니다.
- **Crossbar**: 여러 Sensor 입력을 ISI Pipe에 연결하는 전환 장치입니다.
- **Competing Link**: 사용할 경로의 장치에 이어져 있지만 그 경로에는 쓰지 않는 다른 Media Link입니다. 어떤 장치는 여러 Media Link를 함께 켤 수 없어서 이런 Media Link를 먼저 꺼야 합니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

기존 Handler가 대상 장치를 맡을 수 있다면 LIBCAMERA_PIPELINES_MATCH_LIST나 설정 파일의 pipelines_match_list로 시도할 이름과 순서를 정하며, 목록이 있으면 목록 밖의 Handler는 시도하지 않습니다. 맡을 Handler가 없다면 libcamera의 PipelineHandler를 Inheritance를 적용한 Class에서 match()를 구현하고 REGISTER_PIPELINE_HANDLER로 등록합니다. match()는 필요한 Media Device를 찾아 점유하고 카메라 구성에 성공하면 true를, 더 맡을 대상이 없거나 구성하지 못하면 false를 반환해야 하며, true이면 새 Handler Object로 다시 시도합니다. 첫 확인에서는 LIBCAMERA_LOG_LEVELS=Camera:DEBUG로 Camera 범주의 디버그 로그를 켜 주십시오. 그다음 Found 로그만 보지 말고 matched 로그와 기대한 카메라 ID가 모두 나타나는지 확인해 주십시오.

[카메라 발견부터 촬영 시작까지 · Handler 매칭](https://ttolsun.github.io/libcamera-sdd/index.html#fig-discovery) · [목록 유무와 반환값에 따른 Factory 반복](#d1-fig-preferred-list)

[Handler 선택](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-developers.html) · [Media Link와 Format](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html)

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

## 선호 목록이 정하는 시도 범위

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

## 카메라 경로의 구성 요소와 정상 조건

Sensor가 내보낸 영상 데이터는 여러 장치를 차례로 지나 영상 입력 장치에 도착합니다. 장치에서 데이터가 들어오거나 나가는 연결 지점을 Pad라고 합니다. 들어오는 쪽은 Sink Pad이고, 나가는 쪽은 Source Pad입니다.

한 장치의 Source Pad와 다른 장치의 Sink Pad를 잇는 연결이 Media Link입니다. Media Link는 켜져 있거나 꺼져 있습니다.

Route는 한 장치 안에서 Sink Pad와 Source Pad를 이어 주는 설정입니다. 지금 이어지도록 설정된 Route를 Active Route라고 합니다.

Format은 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 Pad의 Format이 맞아야 영상을 보낼 수 있습니다.

libcamera는 Linux 등에서 카메라를 다루는 Open Source Library입니다. libcamera에서 장치 종류별 처리를 맡는 부분을 Pipeline Handler라고 하며, 줄여서 Handler라고 부릅니다.

정상이라고 판단하려면 필요한 Media Link가 켜져 있어야 합니다. 각 Pad에서 다시 읽은 Format도 요구와 맞아야 합니다. 이 값들은 정해지는 시점이 서로 다르므로 알맞은 시점에 읽어야 합니다.

경로 설정이 한 번 실패한 뒤 다시 시도해도 필요한 Media Link가 꺼져 있을 수 있습니다. 그러므로 재시도 횟수를 늘리기 전에 장치의 실제 상태를 확인해야 합니다.

## 후보 경로와 실제 장치 상태의 대조

여기에서 판단할 것은 경로를 찾았다는 결과가 실제 장치 상태와도 맞는지입니다.

### 후보 경로와 Media Link 활성화의 구분

다음은 설명을 위한 구성 예시이며 실제 보드가 아닙니다. 이 예시에서는 Sensor가 Formatter에 연결되어 있습니다. Formatter는 경로 중간에서 Pixel 데이터의 Format을 맞추는 장치입니다.

`crossbar`는 여러 Sensor 입력을 영상 처리 통로에 연결하는 전환 장치입니다. 예시의 Formatter에는 Source Pad가 두 개 있습니다. 두 Pad는 각각 Media Link A와 Media Link B로 `crossbar`에 이어져 있습니다.

MediaPipeline이 찾은 후보 경로가 실제로 켜진 경로와 같지는 않습니다. 탐색이 도달한 Sink Pad에서 A 쪽 Route만 활성이면 A만 후보가 되지만, Active Route를 얻지 못하면 모든 Source Pad가 후보가 됩니다. A Media Link를 켜더라도 장치가 요청한 Format을 그대로 받아들이는지는 따로 확인해야 합니다.

### Formatter Active Route에 따른 Media Link 후보 선택

구성 예시입니다. 후보 선택은 Media Link가 켜졌는지와 관계가 없습니다.

```mermaid
flowchart TB
  v1["MediaPipeline · Formatter의 Active Route 조회"]
  v2["MediaPipeline · Media Link A만 후보로 선택"]
  v3["MediaPipeline · Media Link A와 B를 모두 후보로 확장"]
  v1 -->|"A만 활성"| v2
  v1 -->|"이 Sink의 Active Route를 얻지 못함"| v3
```

### ISI Route, Media Link, Format의 확정 시점

ISI는 i.MX8 계열에서 영상 입력을 받아 크기와 Format을 처리하는 장치입니다. ISI를 맡는 Handler에서는 장치 상태가 세 시점에 나누어 정해집니다.

1. 장치를 찾는 `match` 단계에서는 경로를 기록하고, `crossbar`에 적용할 Route 목록인 Route 표를 만듭니다. 경로를 기록하는 `MediaPipeline`의 처리는 Media Link와 Route를 바꾸지 않습니다. 이 단계에서는 Route 표를 `crossbar` 장치에 쓰지 않습니다.
2. 카메라 사용권을 얻는 것을 획득이라고 합니다. 처음 획득할 때 Route 표를 장치에 적용합니다.
3. 카메라를 설정하는 `configure` 단계에서는 Media Link를 먼저 켭니다. 그다음 Sensor Format을 설정하고 뒤의 장치들에 차례로 전달합니다.

Route 표 적용이 실패하면 카메라 획득도 실패합니다. 이미 획득한 카메라가 있으면 Route 표를 다시 적용하지 않습니다.

따라서 `crossbar`의 Route는 획득이 성공한 뒤에 읽어 판정합니다. Media Link와 Format은 `configure`가 성공한 뒤에 읽어 판정합니다. `configure` 전에 Media Link가 꺼져 있다는 사실만으로는 결함이라고 판정할 수 없습니다.

### Route와 Format의 적용 시점

```mermaid
flowchart TB
  v1["탐색 · 경로 기록과 표 작성 · 이때 Media Link와 Route를 바꾸거나 Route 표를 장치에 쓰지 않습니다."]
  v2["처음 · 첫 획득의 표 적용 · Route 표 적용에 실패하면 카메라 획득도 실패합니다."]
  v1 --> v2
  v3["이후 · 이미 획득한 경우 · 이미 획득한 카메라가 있으면 Route 표를 다시 적용하지 않습니다."]
  v1 --> v3
  v4["구성 · Media Link와 Format 설정 · Media Link를 먼저 켜고 Sensor Format을 뒤의 장치들에 전달합니다."]
  v2 --> v4
  v3 --> v4
  v5["확인 · 성공 뒤 상태 판정 · Route는 획득 성공 뒤에, Media Link와 Format은 구성 성공 뒤에 확인합니다."]
  v4 --> v5
```

### Route, Media Link, 실제 Format의 판정 항목

Kernel은 운영체제의 중심 부분이며 Driver를 통해 Hardware를 움직입니다. `media-ctl -p`처럼 Kernel에 다시 조회하는 방법을 쓰면 실제 Media Link 상태를 알 수 있습니다.

Media Link의 상태를 나타내는 표시를 Flag라고 합니다. `MEDIA_LNK_FL_ENABLED` Flag는 Media Link가 켜진 상태를 나타냅니다. `MEDIA_LNK_FL_IMMUTABLE` Flag는 프로그램에서 켜짐 상태를 바꿀 수 없음을 나타냅니다.

Format에는 데이터 표현 방식을 나타내는 값인 코드가 들어 있습니다. Color Space는 색의 기준과 값의 범위 등을 정하는 정보입니다.

아래 표의 첫 열은 확인할 값이고, 둘째 열은 그 값에서 볼 내용입니다.

| 확인할 값 | 볼 내용 |
| --- | --- |
| Route 상태 | 장치 안에서 활성으로 이어진 Sink Pad와 Source Pad |
| Media Link 상태 | 장치 사이 Media Link의 두 Flag |
| 실제 Format | 각 Pad에서 다시 읽은 코드, 크기, Color Space |

기대하는 결과는 필요한 경로가 이어져 있고 Format이 요구와 맞는 것입니다. 결과가 다르면 경로 탐색에 성공했더라도 정상으로 판정하지 않습니다.

### Format 전달에서 빠지는 Color Space 비교

Format을 차례로 전달하는 공통 처리는 코드와 크기만 비교합니다. 따라서 Color Space가 달라도 통과합니다.

요구하는 Color Space가 있다면 Pad마다 Format을 읽어 비교해야 합니다. 이때 읽는 대상은 장치에 적용 중인 Format이며, 코드에서는 `ActiveFormat`으로 가리킵니다.

### Route 후보 확장과 Color Space 변환의 특수 조건

다음 경우에는 탐색이 모든 Source Pad를 후보로 삼습니다. 다른 Sink Pad에 Active Route가 있어도 결과는 같습니다.

- 장치가 라우팅을 지원하지 않는 경우
- 도달한 Sink Pad의 Active Route가 없는 경우
- 장치 열기나 조회가 실패한 경우
- Route의 Source Pad 번호가 잘못된 경우

그러므로 경로 탐색에 성공했다는 사실만으로 Route가 올바르다고 판단해서는 안 됩니다.

V4L2는 Linux에서 프로그램이 영상 장치를 제어할 때 사용하는 Kernel Interface입니다. Driver가 Color Space로 `V4L2_COLORSPACE_DEFAULT`를 돌려주면 libcamera의 Color Space 값은 비어 있는 상태(`std::nullopt`)가 됩니다.

RGB는 빨강, 초록, 파랑으로 색을 나타내는 방식입니다. libcamera가 알 수 없는 코드에 기본값이 아닌 Color Space가 붙어 있으면, libcamera는 경고를 남기고 RGB 인코딩으로 가정하여 변환합니다.

## 설정 실패 후 재시도 조건과 시험 범위

여기에서 판단할 것은 같은 설정을 그대로 다시 시도해도 되는지입니다.

### 부분 적용된 설정과 Media Link 상태 Cache

예시에서 Sensor 쪽 Media Link를 켠 뒤 Crossbar 쪽 Media Link 활성화에 실패하면 앞서 켠 Media Link가 남습니다. Format 전파 중 실패한 경우에도 이미 적용한 설정은 되돌리지 않으므로 실패가 원상 복구를 뜻하지 않습니다.

libcamera는 Media Link 상태를 따로 저장해 두며, 이 저장된 값을 여기에서는 Cache라고 부릅니다. `flags()`는 장치를 다시 조회하지 않고 Cache의 Media Link 상태를 반환합니다.

Cache는 libcamera가 Media Link를 켜거나 끄는 데 성공하면 갱신됩니다. 그러므로 `flags()`만 확인해서는 다른 주체가 바꾼 장치 상태를 발견할 수 없습니다.

### 실패 단계 식별과 장치 상태 재조회

다음 순서로 확인하십시오.

1. 실패한 단계를 로그와 반환값으로 구분합니다. 예를 들어 ISI를 맡는 Handler는 Media Link를 켜지 못하면 `Failed to set up pipe links`라는 로그를 남깁니다.
2. `media-ctl -p`처럼 Kernel에 다시 조회하는 방법으로 실제 Media Link 상태를 확인합니다. Route와 활성 Format도 장치에서 다시 조회합니다.
3. 조회한 Media Link 상태를 `flags()` 값과 비교합니다.
4. 사용하는 Handler가 재시도 때 Media Link를 어떻게 다루는지 확인합니다.

### Kernel 조회, Cache 대조, 복구 검토의 순서

권장하는 점검 순서이며 코드가 자동으로 수행하는 복구 절차가 아닙니다.

실패 단계와 반환값을 확인하고 Media Link와 Route 및 Format을 Kernel에서 다시 조회합니다. Media Link 상태를 flags() Cache와 비교한 뒤 Handler의 Media Link 재설정 방식을 확인합니다.

```mermaid
flowchart TB
  v1["개발자 · 실패한 단계와 반환값 확인"]
  v2["개발자 · Media Link와 Route와 Format을 Kernel에서 다시 조회"]
  v3["개발자 · 조회한 Media Link 상태와 flags#40;#41; Cache 비교"]
  v4["개발자 · Handler의 Media Link 재설정 방식 확인"]
  v1 -->|"장치 재조회"| v2
  v2 -->|"Cache 대조"| v3
  v3 -->|"복구 방법 검토"| v4
```

### Cache와 장치의 Media Link 상태 불일치 복구

`initLinks`는 Cache에 켜짐으로 기록된 Media Link를 건너뜁니다. 그러므로 Cache는 켜짐인데 장치는 꺼짐이면, `initLinks`만 재시도해서는 그 Media Link가 다시 켜지지 않을 수 있습니다.

이때는 `rkisp1` Handler의 방식을 검토합니다. 이 Handler는 Rockchip의 영상 처리 장치를 맡습니다.

이 방식은 `disableLinks`로 변경 가능한 Media Link를 모두 꺼서 장치 상태와 Cache를 맞춘 뒤, 필요한 Media Link를 다시 켭니다.

다만 `disableLinks`는 Media Device 전체에 적용됩니다. Media Device는 Kernel이 관련 장치와 연결을 묶어 관리하는 단위입니다. 따라서 같은 Media Device를 다른 카메라가 사용 중인지 먼저 확인해야 합니다.

### 시험별 검증 범위와 미수행 항목

시험마다 확인하는 범위가 다르므로, 시험 결과는 그 범위 안에서만 믿어야 합니다. 예를 들어 `color-space` 시험은 Color Space 값과 문자열 사이의 변환만 검사합니다. 이 시험은 Pad 사이에서 Format을 맞추는 과정을 검사하지 않습니다.

필요한 조건이 갖추어지지 않으면 시험이 검사를 수행하지 못할 수 있습니다. 이런 결과는 통과로 보지 않아야 합니다. 예를 들어 Media Link Flag 변경을 검사하는 `media_device_link_test`가 검사를 수행하지 못하면 그 동작은 검증되지 않은 것입니다. 크기 보정을 검사하는 `test_formats`도 마찬가지입니다.

자사 보드에서는 다음 세 가지를 각각 시험 항목으로 두어야 합니다.

- 활성화 실패
- 비활성 Route
- Color Space만 다른 Format

### Handler별 잔여 상태와 Object 상태의 한계

Handler마다 실패 뒤에 남는 상태가 다릅니다. 예를 들어 `simple` Handler는 Competing Link를 끄면서 경로를 설정합니다. Competing Link는 사용할 경로의 장치에 이어져 있지만 그 경로에는 쓰지 않는 Media Link입니다.

`configure`가 실패하면 카메라 Object의 상태는 갱신되지 않습니다. 이전 상태가 설정 완료를 뜻하는 Configured였더라도 Hardware가 이전 구성으로 돌아갔다는 뜻은 아닙니다.
