# CameraHalManager 알림·열기 흐름과 실패 원인

검토용 문서

연결과 분리를 반복하는 시험을 설계하다 보면 콜백을 등록하기 전에 외장 카메라가 빠지는 순서를 만나게 됩니다. 코드상 이 순서는 알림 누락에 그치지 않고 잘못된 메모리 접근으로 이어질 수 있습니다.

<details open>
<summary>이 문서의 용어: ID, API, PRESENT, EXTERNAL 외 6개</summary>

- **ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.
- **API**: 프로그램이 다른 소프트웨어의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **PRESENT**: Android 어댑터가 카메라가 존재한다고 프레임워크에 알리는 상태 값입니다. 열기 성공을 보장하지는 않습니다.
- **EXTERNAL**: 카메라가 기기의 앞면이나 뒷면이 아니라 기기 바깥에 연결된 것으로 분류됨을 나타내는 방향 값입니다.
- **EBUSY**: 이 Android 열기 경로에서 EBUSY는 카메라가 Available 상태가 아니거나 PipelineHandler의 획득이 실패했을 때 아래 계층에서 올라오는 오류입니다.
- **HAL**: Android 프레임워크와 카메라 구현 사이를 잇는 하드웨어 추상화 계층입니다.
- **EUSERS**: EUSERS는 Android 열기 진입점이 EBUSY를 받았을 때 바꾸어 반환하는 오류이며, 다른 프로세스가 카메라를 사용 중이라는 원인을 확정하지는 않습니다.
- **WSL**: Windows 안에서 Linux 환경과 프로그램을 실행할 수 있게 하는 Microsoft의 기능입니다.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **SKIP**: 필요한 조건이 갖추어지지 않아 시험의 검증을 건너뛰었음을 나타내며 통과를 뜻하지 않는 결과 표시입니다.

다른 용어는 용어집에서 찾을 수 있습니다.

</details>

## 코드를 바꾸기 전에

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | `CameraHalManager`는 ID와 알림을, `Camera`는 사용권과 분리 상태를, `CameraDevice`는 실제 열기를 맡으므로 실패가 발생한 계층을 나누어 추적할 수 있습니다. |
| 처음 열 코드 | `CameraHalManager`의 `cameraRemoved`를 먼저 열고, 이어서 `setCallbacks`와 `open`을 확인해 주십시오. |
| 변경 예시 | 콜백이 없을 때도 안전하게 제거해야 한다면 `NOT_PRESENT` 호출 전의 `callbacks_` 널 검사와, `mutex_`를 잡기 전에 일어나는 `callbacks_` 대입을 함께 점검해 주십시오. |
| 영향 범위 | 널 검사를 추가해도 열림 여부를 확인하지 않고 `CameraDevice`를 삭제하는 위험은 남으므로 객체 수명은 따로 검토해야 합니다. |
| 회귀 시험 | 콜백 등록 전에 외장 카메라를 연결했다가 제거한 뒤 콜백을 등록하는 시험을 추가하고, 잘못된 메모리 접근과 해당 카메라의 `PRESENT`가 없기를 기대 결과로 삼으십시오. |

[해당 절부터 읽기](#d1-dev-removal-branches)

## 출발 클래스와 함수

**핵심:** 알림 신호는 공통 API에 속하고, `PRESENT`·`NOT_PRESENT`와 정수 ID는 libcamera의 Android 어댑터에 속합니다.

| 클래스 | 먼저 읽을 함수 | 역할 |
| --- | --- | --- |
| `CameraManager::Private` | `addCamera`, `removeCamera` | 목록을 바꾼 뒤 `cameraAdded`, `cameraRemoved` 신호를 보냅니다. |
| `CameraHalManager` | `cameraAdded`, `cameraRemoved`, `setCallbacks`, `open` | ID를 정하고 Android에 상태를 알립니다. |
| `CameraDevice` | `initialize`, `open`, `close` | 정적 정보를 준비하고 실제 열기를 처리합니다. |
| `Camera` | `acquire`, `release`, `disconnect` | 사용권과 분리 상태를 관리합니다. |
| `PipelineHandler` | `acquire`, `release`, `disconnect` | 장치 잠금과 분리 통지를 담당합니다. |

**대표 흐름:** 콜백 등록, 외장 카메라 연결, 알림, 열기, 제거의 순서로 따라가시면 됩니다. 아래 절들은 이 순서의 분기를 하나씩 설명합니다.

이 장의 Android 어댑터 설명은 정적 대조 결과입니다. Android 빌드와 하드웨어 실행은 하지 않았습니다.

## 카메라 추가와 PRESENT

**핵심:** `cameraAdded`는 초기화와 목록 등록에 성공하고 `callbacks_`가 있을 때 `PRESENT`를 보냅니다.

1. `addCamera`가 ID 문자열의 중복을 검사하고 목록에 넣습니다.
2. 잠금을 푼 뒤 `cameraAdded` 신호를 보냅니다.
3. `CameraHalManager`가 분류를 정하고 `CameraDevice`를 만들어 `initialize`를 호출합니다.
4. 성공하면 `cameras_`에 넣습니다.
5. `callbacks_`가 있으면 `PRESENT`를 보냅니다.

**주의점**

- 이 시점의 알림에는 ID 조건이 없습니다. 따라서 콜백 등록 뒤에 추가되는 내장 카메라도 `PRESENT`를 받습니다.
- 콜백이 없으면 카메라는 목록에 남고 알림만 나가지 않습니다.
- 초기화에 실패하면 목록 등록과 알림이 모두 없습니다.

### 추가에서 PRESENT까지

추가 시점의 알림에는 ID 1000 이상이라는 조건이 없습니다.

```mermaid
flowchart TB
  v1["CameraManager · 목록 추가 후 신호"]
  v2["CameraHalManager · 분류와 초기화"]
  v3["CameraHalManager · cameras#95; 등록"]
  v4["CameraHalManager · 알림 없이 반환"]
  v5["CameraHalManager · PRESENT 호출"]
  v6["CameraHalManager · 등록만 유지"]
  v1 -->|"cameraAdded"| v2
  v2 -->|"성공"| v3
  v2 -->|"실패"| v4
  v3 -->|"콜백 있음"| v5
  v3 -->|"콜백 없음"| v6
```

## 콜백 등록 시점의 재알림

**핵심:** `setCallbacks`는 이미 목록에 있는 카메라 중 ID가 1000 이상인 것에만 `PRESENT`를 다시 보냅니다.

**이유:** 코드 설명에 따르면 내장 카메라는 Android 프레임워크가 모듈을 불러올 때 이미 존재한다고 가정합니다. 외장 카메라는 콜백보다 먼저 발견될 수 있으므로 명시적으로 알립니다.

**예시:** 외장 카메라를 먼저 꽂고 콜백을 나중에 등록하면, 등록하는 호출 안에서 알림을 받습니다.

**주의점**

- `callbacks_` 대입은 `mutex_`를 잡기 **전에** 일어납니다. 다른 스레드의 추가·제거·열기와 겹치면 동기화되지 않은 접근이 됩니다.
- 추가 처리와 겹치면 같은 카메라의 `PRESENT`가 두 번 갈 가능성이 있습니다. "정확히 한 번"이라고 가정하시면 안 됩니다.
- 콜백을 다시 등록하면 외장 알림이 반복될 수 있습니다.

경합에 관한 두 항목은 정적 추론이며 재현하지 않았습니다. 프레임워크가 호출을 직렬화하는지는 확인하지 않았습니다.

### 등록 시점의 재알림

콜백 저장은 잠금보다 먼저 일어납니다.

```mermaid
flowchart TB
  v1["프레임워크 · setCallbacks 호출"]
  v2["CameraHalManager · callbacks#95; 저장"]
  v3["CameraHalManager · 목록 순회"]
  v4["CameraHalManager · PRESENT 재전송"]
  v5["CameraHalManager · 재전송 생략"]
  v1 -->|"진입"| v2
  v2 -->|"잠금 획득"| v3
  v3 -->|"외장"| v4
  v3 -->|"내장"| v5
```

## <a id="d1-dev-removal-branches"></a>제거 알림의 분기

**핵심:** 콜백이 없는 상태에서 목록의 외장 카메라를 제거하면 null 포인터를 역참조합니다. 알림이 단순히 누락되는 것이 아닙니다.

**제거 순서**

1. `Camera::disconnect`가 실행 중 상태를 `Configured`로 바꾸고 분리 표시를 한 뒤 `disconnected` 신호를 보냅니다.
2. `removeCamera`가 관리자 목록에서 지우고 `cameraRemoved` 신호를 보냅니다.
3. 어댑터가 자기 목록에서 찾습니다. 없으면 바로 반환합니다.
4. ID가 1000 이상이면 콜백의 널 검사 없이 `NOT_PRESENT`를 호출합니다.
5. `CameraDevice`를 삭제합니다.

**주의점**

- ID가 1000 미만이면 콜백을 호출하지 않고 삭제합니다.
- 콜백 등록 전의 제거는 안전하다고 볼 수 없습니다. 실제 증상과 Android에서의 발생 여부는 확인하지 않았습니다.
- 열림이나 실행 여부를 검사하지 않고 삭제합니다. 프레임워크에 넘긴 장치 구조체와 그 `priv` 포인터가 삭제된 객체를 가리킬 위험이 있습니다.
- `open`이 잠금을 푼 뒤 진입점이 반환된 객체를 사용하기 전에도 제거가 끼어들 수 있습니다.

분리된 `Camera`에 새로 `acquire`를 호출하면 `-ENODEV`입니다. 반면 `release`는 분리 상태에서도 허용합니다. 따라서 "분리 후에는 모든 호출이 실패한다"고 일반화하시면 안 됩니다. 대기 중인 요청의 처리는 남은 과제로 표시되어 있습니다.

### 어댑터의 제거 분기

삭제 전에 열림이나 실행 여부를 검사하지 않습니다.

```mermaid
flowchart TB
  v1["CameraHalManager · 목록에서 검색"]
  v2["CameraHalManager · 바로 반환"]
  v3["CameraHalManager · 알림 없이 삭제"]
  v4["CameraHalManager · NOT#95;PRESENT 후 삭제"]
  v5["CameraHalManager · null 역참조"]
  v1 -->|"미등록"| v2
  v1 -->|"내장"| v3
  v1 -->|"콜백 있음"| v4
  v1 -->|"콜백 없음"| v5
```

## 임시 획득과 실제 열기

**핵심:** 카메라를 등록할 때도 `acquire`를 호출하지만, 이것은 열기가 아닙니다.

| 구분 | 호출 위치 | 획득 뒤의 동작 |
| --- | --- | --- |
| 초기화용 임시 획득 | `initialize`에서 이어지는 기능 정보 초기화 | 스트림 구성과 정적 메타데이터를 만든 뒤 `release`합니다. |
| 실제 열기 | `CameraDevice::open` | 장치 구조체를 채우고, `close`할 때까지 사용권을 유지합니다. |

**이유:** 정적 정보를 만들려면 장치에 잠시 접근해야 하고, 그 정보는 열기 전에 조회됩니다.

**예시:** 등록 시점에 다른 프로세스가 장치를 잠그고 있으면 임시 획득이 실패합니다. 이 경우 카메라는 등록되지 않고 `PRESENT`도 없습니다.

**주의점**

- 임시 획득이 성공했어도 나중의 열기 시점에는 사용권을 얻지 못할 수 있습니다.
- `close`는 `stop`을 호출한 뒤 `release`를 호출합니다. 객체가 먼저 삭제되는 경우는 위의 제거 위험에 해당합니다.

### 임시 획득과 열기

등록 때의 사용권은 반환되며, 열 때 다시 얻습니다.

```mermaid
flowchart TB
  v1["CameraDevice · 임시 acquire"]
  v2["기능 정보 초기화 · 정보 생성 후 release"]
  v3["CameraHalManager · 등록 중단"]
  v4["CameraDevice · open의 acquire"]
  v5["CameraDevice · 사용권 유지"]
  v6["CameraDevice · 오류 반환"]
  v1 -->|"성공"| v2
  v1 -->|"실패"| v3
  v2 -->|"이후 열기"| v4
  v4 -->|"성공"| v5
  v4 -->|"실패"| v6
```

## ID·설정·facing의 우선순위

**핵심:** ID 분류와 facing 결정은 서로 다른 단계입니다.

**ID 분류**

1. 같은 ID 문자열을 본 적이 있으면 이전 정수 ID와 분류를 그대로 씁니다.
2. 새 카메라의 `Location`이 External이면 외장 후보이고, 그 밖(속성 없음 포함)은 내장 후보입니다.
3. 새 외장 후보에 facing이 지정된 설정 항목이 있으면 내장으로 바꿉니다.
4. 내장은 설정 파일과 항목이 필수입니다. 외장은 없어도 됩니다.
5. 내장은 0부터, 외장은 1000부터 번호를 받습니다.

**facing과 방향**

| 조건 | 결과 |
| --- | --- |
| `Location`이 Front 또는 Back | 속성을 우선합니다. 설정과 다르면 경고만 남깁니다. |
| `Location`이 External | 설정 facing을 쓰고, 없으면 EXTERNAL입니다. |
| `Location` 없음 | 설정 값을 씁니다. |
| `Rotation` 있음 | `(360 - 값) % 360`을 씁니다. |
| `Rotation` 없음 | 설정 값을 쓰고, 설정이 없으면 0입니다. |

**주의점**

- 설정은 위치로 front와 back만 받고 rotation은 0 이상 360 미만이어야 합니다. 하나라도 어긋나면 파일 전체가 무효입니다.
- 설정 파일이 있어도 열 수 없으면 없는 파일처럼 처리됩니다.
- 설정 항목이 없는 외장 카메라에도 "설정에 기술되지 않았다"는 오류 로그가 남습니다. 이 로그만으로 등록 실패라고 판단하시면 안 됩니다.
- ID 대응은 프로세스 메모리에만 있고 제거해도 남습니다. 포트 변경이나 재시작 뒤에도 같다고 보장할 수 없습니다.
- 새 카메라의 초기화가 실패하면 대응 관계와 개수를 갱신하지 않습니다.

### ID를 정하는 순서

번호 후보는 초기화에 성공해야 새 대응 관계로 저장됩니다.

```mermaid
flowchart TB
  v1["CameraHalManager · ID 문자열 검색"]
  v2["CameraHalManager · 이전 ID 재사용"]
  v3["CameraHalManager · 위치와 설정 확인"]
  v4["CameraHalManager · 외장 번호 후보"]
  v5["CameraHalManager · 내장 번호 후보"]
  v1 -->|"본 적 있음"| v2
  v1 -->|"처음 봄"| v3
  v3 -->|"1000부터"| v4
  v3 -->|"0부터"| v5
```

## 잠금과 재진입의 위험

**핵심:** 어댑터는 `mutex_`를 잡은 채 다른 스레드의 작업을 기다리거나 프레임워크 콜백을 호출합니다.

**교착 가능성**

1. `open`이 `mutex_`를 잡습니다.
2. `Camera::acquire`가 `CameraManager` 스레드에 blocking 호출을 보내고 완료를 기다립니다.
3. 그 스레드가 `cameraAdded`나 `cameraRemoved`에서 같은 `mutex_`를 기다리고 있으면, 서로 기다리게 됩니다.

등록 중의 임시 획득은 이미 `CameraManager` 스레드에서 실행되므로 blocking 호출이 직접 호출로 바뀝니다.

**재진입 위험**

추가·제거·재알림의 콜백은 잠금 안에서 호출됩니다. `mutex_`는 재귀 잠금이 아니므로, 콜백이 같은 스레드에서 `open`이나 `getCameraInfo`를 동기 호출하면 안전하지 않습니다.

**주의점:** 두 위험은 정적 추론입니다. 재현하지 않았고, 프레임워크가 실제로 동기 재진입을 하는지도 확인하지 않았습니다.

### 교착이 가능한 순서

정적 추론으로 확인한 가능성이며, 재현한 결과는 아닙니다.

```mermaid
flowchart TB
  v1["호출 스레드 · mutex#95; 획득"]
  v2["CameraManager 스레드 · mutex#95; 대기"]
  v3["호출 스레드 · blocking acquire 대기"]
  v4["두 스레드 · 서로 대기"]
  v1 -->|"이벤트 겹침"| v2
  v1 -->|"열기 계속"| v3
  v2 -->|"잠금 미해제"| v4
  v3 -->|"응답 없음"| v4
```

## 계층별 반환값의 변화

**핵심:** 아래 계층의 원인이 위로 올라가면서 합쳐지거나 버려집니다.

| 계층 | 조건 | 반환 |
| --- | --- | --- |
| `CameraHalManager::open` | 콜백 없음 또는 ID 없음 | `-ENODEV` |
| `Camera::acquire` | 분리됨 | `-ENODEV` |
| `Camera::acquire` | Available 상태가 아님 | `-EBUSY` |
| `PipelineHandler::acquire` | 장치 잠금 실패 또는 `acquireDevice` 실패 | `false`, 상위에서 `-EBUSY` |
| Android 열기 진입점 | `-EBUSY` | `-EUSERS` |
| Android 열기 진입점 | 그 밖의 오류 | 그대로 전달 |

**배타의 범위**

- handler의 첫 획득에서 관련 media device를 모두 잠급니다. 잠금은 파일 디스크립터가 유효하지 않거나 `lockf`가 실패하면 실패합니다.
- 같은 프로세스에서는 `useCount_`를 공유하고, 마지막 `release`에서 잠금을 풉니다.
- 로그에 "다른 프로세스가 사용 중"이라고 남아도 `acquireDevice` 실패일 수 있습니다.

**주의점**

- 열기에 실패하면 `*device`를 쓰지 않으며, 알림 철회나 재시도는 없습니다.
- `hal_init`은 초기화 반환값을 버리고 항상 0을 반환합니다. 설정 오류와 시작 실패는 로그로 확인해야 합니다.
- 열기 진입점은 `atoi` 결과를 검사하지 않아, 숫자가 아닌 이름이 0으로 해석될 수 있습니다.

### 카메라 열기의 -EBUSY 응답 사례

Manager가 HAL에 -EBUSY를 반환하는 사례입니다. HAL은 이를 -EUSERS로 바꿔 호출자에게 전달하며, 다른 오류는 그대로 전달합니다.

```mermaid
flowchart TB
  v1["HAL · 카메라 열기 요청"]
  v2["Manager · -EBUSY 반환"]
  v1 -->|"장치 열기 결과가 -EBUSY"| v2
```

## 시험 범위와 남은 확인

**핵심:** 이번 WSL 환경의 시험은 모두 건너뛰었습니다. 통과한 것이 아닙니다.

| 시험 | 확인하려는 범위 | 이번 결과 |
| --- | --- | --- |
| `hotplug-cameras` | UVC를 unbind·bind한 뒤 `CameraManager`의 제거·추가 신호를 각각 1000ms 안에 받는지 확인합니다. | `uvcvideo`가 적재되지 않아 SKIP(77)입니다. |
| `statemachine` | 카메라 상태 전이와 잘못된 상태의 호출을 확인합니다. | 장치가 없어 SKIP(77)입니다. |

두 시험 모두 어댑터의 `PRESENT` 알림, ID 분류, 콜백 부재, 동시성, 열린 장치의 제거는 검증하지 않습니다.

**우선 추가할 통합 시험**

1. 콜백 등록 전의 외장 추가와 제거
2. 설정에 따른 분류와 재연결 ID
3. 열기 실패의 반환값
4. 열기와 제거의 경합
5. 열린 장치의 제거

**다음 행동:** `cameraRemoved`의 `NOT_PRESENT` 호출에 `callbacks_` 널 검사가 있는지 사내 코드에서 먼저 확인해 주십시오.
