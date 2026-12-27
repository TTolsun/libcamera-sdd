# 빈 카메라 목록의 지원 판단 조건과 대처

검토용 문서

카메라 시험에서 목록을 요청했는데 아무 장치도 보이지 않을 수 있습니다. 이때 도입을 중단하기 전에 무엇이 확인되었고 무엇이 아직 남았는지 나누어 보겠습니다.

<details open>
<summary>이 문서의 용어: libcamera, API, Kernel, Pipeline Handler 외 14개</summary>

- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **API**: 프로그램이 다른 Software의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **Exit Code**: 프로그램이 끝나면서 돌려주는 숫자입니다. 보통 0은 오류 없이 끝났다는 뜻입니다.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **Dedicated Handler**: 특정 Hardware Platform을 위해 따로 만든 Pipeline Handler입니다. 공식 문서의 지원 목록에 대상 Platform과 함께 적혀 있습니다.
- **Platform**: 카메라를 사용할 칩과 보드, 그 위에서 동작하는 Driver를 묶어 가리키는 말입니다.
- **Generic Handler**: 특정 Platform 하나가 아니라 USB 카메라처럼 같은 방식으로 다룰 수 있는 여러 장치를 맡는 Pipeline Handler입니다.
- **IPU3**: Intel의 일부 프로세서 Platform에서 카메라 영상 신호를 처리하는 Hardware의 3세대 제품입니다.
- **IPU6**: Intel의 일부 프로세서 Platform에서 카메라 영상 신호를 처리하는 Hardware의 6세대 제품입니다.
- **USB**: 컴퓨터와 주변 장치를 연결하여 데이터를 주고받고 전원을 공급할 수 있게 하는 표준 규격입니다.
- **NXP**: 자동차와 산업 기기 등에 쓰이는 프로세서와 반도체를 만드는 회사의 이름입니다.
- **RK3399**: Rockchip이 만든 프로세서 칩의 모델명으로, 연산 장치와 영상 관련 기능을 하나의 칩에 담고 있습니다.
- **ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **Plane**: 영상 한 장의 데이터를 나누어 담는 Memory 영역 하나입니다. 밝기와 색을 서로 다른 영역에 담는 Format은 Plane이 여러 개입니다.
- **Process**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 Process도 두 개가 됩니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

같은 장치라도 목록에 항목이 없을 때와 항목은 있지만 획득에 실패할 때는 다음 시험이 달라집니다. 목록이 비어 있다면 장치와 Handler의 준비 조건부터 확인합니다. 항목은 있지만 획득에 실패했다면 선택한 카메라의 획득 실패 Message를 보존해야 합니다. 목록에 표시되더라도 사용권 획득까지 보장하지 않기 때문입니다.

**cam -l에서 빈 목록이 나오면 미지원 장치일까요?**

[카메라 발견부터 촬영 시작까지 · 카메라 등록](https://ttolsun.github.io/libcamera-sdd/index.html#fig-discovery) · [cam -l의 시작과 목록 결과](#d1-fig-empty-list-verdict)

[카메라 선택과 획득 실패의 코드 경로 추적](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html#selection-acquire-fork)

## cam·카메라 관리자·Handler의 역할 관계

libcamera는 Linux와 Android 등에서 카메라를 다루는 Open Source Library이며, 프로그램이 기능을 요청하는 공통 접점인 API를 제공합니다. 실제 Hardware는 운영체제의 중심인 Kernel에서 장치별 Driver를 통해 다룹니다.

libcamera 안에서는 Pipeline Handler가 장치 종류마다 다른 처리를 맡습니다. 아래에서는 줄여서 Handler라고 부릅니다. Handler가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계를 match라고 합니다.

`cam`은 libcamera를 사용해 카메라를 조회하고 시험하는 명령행 프로그램입니다. `cam`은 먼저 카메라 관리자(`CameraManager`)를 시작합니다. 카메라 관리자는 장치를 찾고 카메라 목록을 관리하는 창구입니다. `cam`은 이 관리자에게서 조회한 시점의 목록을 받아 출력합니다.

목록에 카메라가 보이면 그 카메라를 골라 획득합니다. 획득은 카메라를 사용하겠다고 사용권을 얻는 단계입니다. 그다음에 영상을 받을 방식을 설정하고 Frame을 받습니다. Frame은 영상 한 장입니다.

### 카메라 조회의 역할 분담

```mermaid
flowchart TB
  v1["cam"]
  v2["카메라 관리자"]
  v3["Handler"]
  v1 -->|"시작하고 목록 조회"| v2
  v2 -->|"장치별 처리 분담"| v3
```

## 빈 목록과 미지원 판정의 구분

여기에서는 빈 목록만으로 장치를 '미지원'으로 판정할 수 있는지 판단합니다. 결론은 **빈 목록만으로는 판정할 수 없다**는 것입니다.

확인할 때에는 카메라 목록을 요청하는 `cam -l`을 실행합니다. 정상이라면 `Available cameras:`라는 머리말 아래에 번호가 붙은 카메라 항목이 나옵니다. 목록이 비어 있으면 다음처럼 머리말 아래에 항목이 없습니다.

```
Available cameras:
```

위 예시는 로그 줄을 제외한 목록 부분입니다. 로그는 프로그램이 동작 상황을 남기는 기록입니다.

이 결과는 카메라 관리자가 시작되었고 조회 시점의 목록이 비어 있었다는 뜻입니다. Exit Code가 0이어도 카메라를 찾았다는 뜻은 아니며, 장치 연결과 지원 여부 또는 빈 목록의 원인은 추가로 확인해야 합니다.

아래 그림의 `CamApp`은 `cam` 프로그램의 실행을 맡는 부분입니다. 호출 Thread는 시작과 조회를 요청하는 실행 흐름입니다. `start()`는 카메라 관리자를 시작하는 Function입니다.

### <a id="d1-fig-empty-list-verdict"></a>cam -l의 시작과 목록 결과

조건에 따라 선택되는 분기이며 동시 실행이 아닙니다. 시작에 성공해도 목록은 비어 있을 수 있고, 이 그림은 비어 있는 원인을 나타내지 않습니다.

시작에 성공해도 목록은 비어 있을 수 있습니다. 그림만으로는 빈 목록의 원인을 알 수 없습니다.

```mermaid
flowchart TB
  v1["CamApp#40;호출 Thread#41; · start#40;#41; 호출"]
  v2["CamApp#40;호출 Thread#41; · 시작 오류 출력과 실패 종료"]
  v3["CamApp#40;호출 Thread#41; · 머리말 출력과 목록 조회"]
  v4["CamApp#40;호출 Thread#41; · 항목 없는 빈 목록"]
  v5["CamApp#40;호출 Thread#41; · 항목별 번호와 이름 출력"]
  v1 -->|"시작 실패"| v2
  v1 -->|"시작 성공, -l 지정"| v3
  v3 -->|"항목 없음"| v4
  v3 -->|"항목 있음"| v5
```

목록이 비어 있으면 '미지원'으로 확정하지 않습니다. 이어서 지원 조건과 관찰 결과를 확인합니다.

## <a id="d1-support-scope-classification"></a>장치별 Handler 기재 범위

여기에서는 **대상 장치를 맡을 Handler가 있는지**를 판단합니다. libcamera는 장치마다 다른 처리를 Handler에 맡기므로 도입을 검토할 때에는 이것부터 확인합니다.

Dedicated Handler는 특정 Hardware Platform을 위해 따로 만든 Handler입니다. Platform은 카메라를 사용할 칩과 보드, 그 위에서 동작하는 Driver를 묶어 가리키는 말입니다. Generic Handler는 같은 방식으로 다룰 수 있는 여러 장치를 맡습니다.

아래 표에서 대상 장치의 이름을 찾습니다. 첫째 열은 분류이고, 둘째 열은 공식 문서에 기재된 대상이며, 셋째 열은 판단입니다.

둘째 열의 영문 이름은 회사, 칩, 보드, 영상 처리 Hardware 등을 가리킵니다. 예를 들어 IPU3와 IPU6는 Intel의 일부 Platform에서 카메라 영상 신호를 처리하는 Hardware입니다. USB 비디오 Class는 웹캠 같은 영상 장치가 USB 연결로 컴퓨터와 통신하는 방법을 정한 표준입니다. 괄호 안의 `uvcvideo`와 `simple`은 해당 대상을 맡는 처리의 이름입니다.

| 분류 | 공식 문서에 기재된 대상 | 판단 |
| --- | --- | --- |
| Dedicated Handler | Arm Mali-C55, Intel IPU3, NXP i.MX8MP, Raspberry Pi 3·4·Zero, Rockchip RK3399 | 실제 장치에서 확인합니다. |
| Generic Handler | USB 비디오 Class 카메라(`uvcvideo`), i.MX7·IPU6·Allwinner Sun6i(`simple`) | 실제 장치에서 확인합니다. |
| 미기재 | 위에 없는 대상 | **추가 확인**이 필요합니다. |

도입 후보 장치의 이름이 표에 보이지 않더라도 곧바로 제외하지 않습니다. 이런 장치는 추가 확인이 필요한 대상으로 분류합니다.

지원 여부를 확정하려면 다음 조건을 함께 확인해야 합니다. 빌드는 소스 코드로 실행 파일과 Library를 만드는 과정이나 그 결과물입니다.

1. 대상 장치와 Kernel Driver가 시스템에 있는지 확인합니다.
2. 사용하는 빌드에 해당 Handler가 포함되어 있는지 확인합니다.
3. 시도할 Handler를 제한하는 설정(`pipelines_match_list`)이 있는지 확인합니다. 이 설정에 값이 있으면 목록 밖의 Handler는 시도하지 않습니다.
4. 실행 계정이 장치에 접근할 수 있는지 확인합니다.

문서에 기재되어 있다는 사실은 특정 장치의 동작을 보장하지 않습니다. `vimc`는 실제 카메라 없이 시험하는 데 쓰는 가상 Driver이므로 제품 지원 대상과 구분합니다. `vimc`에서 성공해도 실제 Hardware 지원이 증명되지는 않습니다.

## 목록·획득·Frame의 성공 기준

여기에서는 첫 성공에 도달했는지 판단합니다. 첫 성공은 **목록에 카메라가 1개 이상 보이고, 획득에 성공하고, Frame 1개가 완료되는 것**입니다. 앞 단계의 성공이 다음 단계의 성공을 보장하지 않으므로 세 단계는 따로 기록해야 합니다.

획득 뒤에는 세션 구성이 이어집니다. 세션 구성은 고른 카메라에서 영상을 받기 위한 설정을 준비하는 일입니다. 이때 만드는 기본 설정은 Stream에 대한 것입니다. Stream은 카메라가 영상을 내보내는 출력 하나입니다. Capture는 카메라에서 영상을 받아 오는 일입니다.

아래 표의 열은 차례로 단계, 실행할 명령, 성공의 신호입니다. 명령의 `-c 1`은 1번 카메라를 고른다는 뜻이고, `--capture=1`은 Frame 1개를 Capture한다는 뜻입니다.

| 단계 | 확인 방법 | 성공의 신호 |
| --- | --- | --- |
| 1. 목록 | `cam -l` | 번호가 붙은 카메라 항목 |
| 2. 획득 | `cam -c 1` | 획득 성공 |
| 3. Frame | `cam -c 1 --capture=1` | Frame 1개의 완료 줄 |

목록이 비어 있으면 Capture 단계로 넘어가지 않습니다.

### 획득 성공과 설정 실패의 구별 문구

`cam -c 1`은 카메라를 고른 뒤 획득과 기본 설정까지 시도합니다. 프로그램에서 API를 직접 쓰면 획득 Function `acquire()`가 0을 반환하는 것이 성공입니다. `cam`에는 획득 성공만 알리는 Message가 없으므로 다음 문구로 구분합니다.

- `Using camera … as cam0`는 획득과 세션 구성이 모두 성공했다는 뜻입니다. `cam0`는 `cam`이 첫 번째로 고른 카메라에 붙이는 이름입니다.
- `Failed to get default stream configuration`은 획득에는 성공했고 세션 구성에서 실패했다는 뜻입니다. 이때 2단계는 "획득 성공, 설정 실패"로 나누어 기록합니다.

`Using camera …`는 설정 내용을 담는 대상이 준비되었을 때 출력됩니다. 이 출력은 설정을 카메라에 적용했거나 Frame을 받았다는 뜻은 아닙니다.

아래 그림의 `CameraSession`은 `cam`이 카메라 하나를 고르고, 획득하고, 설정하기 위해 만드는 Object입니다. ID는 여러 카메라 가운데 하나를 구별하는 이름이나 번호입니다.

### cam -c 1의 선택·획득·구성

조건에 따라 선택되는 분기이며 동시 실행이 아닙니다.

```mermaid
flowchart TB
  v1["CameraSession · 번호 또는 ID로 카메라 탐색"]
  v2["CameraSession · 선택 실패 Message 출력"]
  v3["CameraSession · acquire#40;#41; 호출"]
  v4["CameraSession · 획득 실패 Message 출력"]
  v5["CameraSession · 구성 실패 Message 출력"]
  v6["CamApp · Using camera 안내 출력"]
  v1 -->|"Object 없음"| v2
  v1 -->|"Object 있음"| v3
  v3 -->|"획득 실패"| v4
  v3 -->|"획득 성공, 구성 실패"| v5
  v3 -->|"획득 성공, 구성 성공"| v6
```

### Capture Frame의 완료 줄

Capture에서는 Request라는 작업 단위를 카메라에 넣습니다. Request에는 영상을 담을 Memory인 Buffer와 설정 값을 넣습니다.

3단계에서는 `cam -c 1 --capture=1`을 실행하고 완료 줄이 나오는지 확인합니다. 완료 줄은 다음 형태입니다.

```
<seconds>.<6-digit microseconds> (<fps> fps) cam0-stream0 seq: <6-digit number> bytesused: <byte count>
```

`bytesused:` 뒤에는 Byte 수가 나옵니다. 영상 한 장의 데이터를 나누어 담는 Memory 영역 하나를 Plane이라고 합니다. Plane이 여러 개이면 Byte 수를 `/`로 구분합니다.

`cam0: Capture 1 frames`는 Capture를 시작했다는 안내이므로 완료 줄로 세지 않습니다. 취소된 Request(`RequestCancelled`)도 Frame 완료로 세지 않습니다.

세션 구성에 성공해도 Capture를 시작하지 못할 수 있습니다. Capture를 시작한 뒤에도 완료 줄이 나오지 않을 수 있습니다. 두 경우는 관찰 결과에 따라 기록합니다.

### 완료 줄과 실패 Message의 증명 한계

첫 완료 줄은 취소되지 않은 Request 1개가 완료되어 `cam`이 처리했다는 것까지만 증명합니다. 이 줄은 영상 내용의 정상 여부를 증명하지 않습니다. 파일 저장, 화면 표시, 연속 촬영의 성공도 증명하지 않습니다. 이 출력 과정에서는 Buffer의 오류 상태도 검사하지 않습니다.

`Failed to create camera session`만으로는 선택, 획득, 설정 중 어느 단계가 실패했는지 알 수 없습니다. 따라서 전체 출력에서 앞뒤의 원인 Message를 함께 확인해야 합니다.

실행할 때는 원인 Message가 먼저 나옵니다. 다만 `cam`은 Message를 `cerr`와 `cout`이라는 두 출력 통로로 내보냅니다. 두 통로를 합쳐 수집하면 순서가 바뀌어 보일 수 있습니다.

## 관찰 출력별 후속 조치

여기에서는 관찰한 출력에 따라 다음에 할 일을 정합니다.

먼저 상세 로그를 남기면서 목록을 다시 확인합니다. 아래 명령의 `LIBCAMERA_LOG_LEVELS`는 libcamera의 로그 수준을 정하는 값입니다. `DEBUG`는 원인을 찾을 수 있도록 내부 동작까지 자세히 기록하는 수준입니다.

```
LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l
```

아래 표의 왼쪽 열에서 관찰한 내용을 찾은 뒤 오른쪽 열의 안내를 따라 확인합니다. 표에 나오는 Process는 실행 중인 프로그램 하나입니다. Ctrl-C는 실행 중인 `cam`을 중단할 때 누르는 키입니다.

| 관찰한 내용 | 다음 행동 |
| --- | --- |
| `Failed to start camera manager`가 출력됩니다. | 시작 단계의 오류 문구를 보존하고 장치 탐색 환경을 확인합니다. |
| 목록이 비어 있습니다. | Capture 단계로 넘어가지 않습니다. 장치와 Driver, Handler 포함 여부와 설정, 접근 권한, 매칭 로그를 차례로 확인합니다. |
| `Camera 1 not found`가 출력됩니다. | 획득 문제로 보지 말고 목록부터 해결합니다. |
| `Failed to acquire camera …`가 출력됩니다. | 전체 출력에서 앞뒤의 원인 Message를 함께 전달합니다. 다른 Process가 점유했다고 단정하지 않습니다. |
| `Failed to get default stream configuration`이 출력됩니다. | 획득 호출은 성공했고 기본 설정 생성에서 실패했습니다. 2단계는 "획득 성공, 설정 실패"로 나누어 기록합니다. |
| `Failed to update configuration`이나 `Camera configuration invalid`처럼 다른 설정 오류가 출력됩니다. | 획득 이후의 세션 구성 실패로 기록하고, 사용한 옵션과 오류 문구를 보존합니다. |
| `Using camera … as cam0`가 출력됩니다. | 획득과 세션 구성에 성공한 것입니다. Frame 완료를 별도로 확인합니다. 목록에 카메라가 있으면 `cam -c 1 --capture=1`을 실행합니다. |
| `Failed to configure camera`가 출력됩니다. | "획득과 세션 구성 성공, Capture 설정 적용 실패"로 기록하고, 사용한 명령과 전체 출력을 보존합니다. |
| `Failed to start camera session`이 출력됩니다. 전체 출력의 앞뒤에서 `Can't allocate buffers`, `Can't create request`, `Can't set buffer for request`, `Failed to start capture`, `Can't queue request` 같은 원인 Message를 확인합니다. | "획득과 세션 구성 성공, 3단계 실패"로 기록하고, 원인 Message를 포함한 전체 출력을 보존합니다. |
| `cam0: Capture 1 frames`가 출력된 뒤 완료 줄 없이 끝나지 않거나, Ctrl-C를 눌러 `Exiting`이 출력됩니다. | "Frame 미완료"로 기록하고, 시험자가 정한 대기 시간을 함께 기록합니다. Ctrl-C로 끝낸 경우의 Exit Code 0은 성공으로 보지 않습니다. |
| `seq:`와 `bytesused:`가 담긴 완료 줄이 출력됩니다. | Frame 1개가 완료된 것으로 기록합니다. 취소된 Request는 Frame 완료로 세지 않습니다. |

지원을 문의할 때에는 다음 자료를 함께 전달합니다.

- 실행한 명령
- 전체 출력
- Exit Code
- 장치 모델
- 빌드에 포함한 Handler

위의 확인 순서는 원인을 좁히기 위한 제안이며, 원인 판정표가 아닙니다.

## 도입 결정의 적용 조건과 성공 기준

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 해결할 문제 | libcamera는 장치마다 다른 카메라 처리를 Pipeline Handler에 맡기고, 상위 프로그램에는 하나의 API를 제공합니다. |
| 적용 조건 | 대상 장치와 Kernel Driver가 시스템에 있어야 하며, 해당 Handler의 빌드 포함 여부와 Handler 제한 설정, 실행 계정의 접근 권한도 함께 확인해야 합니다. |
| 시작할 곳 | 먼저 지원 범위 표에서 대상 장치가 Dedicated Handler, Generic Handler, 미기재 중 어디에 속하는지 분류해 주십시오. |
| 성공 기준 | 첫 성공은 `cam -l`의 카메라 항목, 획득 성공, Frame 1개 완료를 각각 따로 확인해 기록한 상태입니다. |
| 다음 확인 | 목록이 비어 있으면 `LIBCAMERA_LOG_LEVELS='*:DEBUG' cam -l`을 실행하고, 명령과 전체 출력, Exit Code, 장치 모델, 빌드에 포함한 Handler를 지원 문의에 함께 전달해 주십시오. |

[해당 절부터 읽기](#d1-support-scope-classification)
