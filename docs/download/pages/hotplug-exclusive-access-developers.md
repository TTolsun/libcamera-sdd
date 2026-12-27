# 연결 알림과 카메라 사용권

검토용 문서

Android 기기에 외장 카메라를 꽂아 PRESENT 알림을 받았더라도 이어지는 열기까지 성공했다고 볼 수는 없습니다. 분리할 때도 목록에서 사라지는 시점과 카메라 Object가 사라지는 시점은 다를 수 있습니다.

<details open>
<summary>이 문서의 용어: PRESENT, Callback, NOT_PRESENT, HAL 외 14개</summary>

- **PRESENT**: Android Adapter가 카메라가 존재한다고 Framework에 알리는 상태 값입니다. 열기 성공을 보장하지는 않습니다.
- **Callback**: 상태가 바뀌었을 때 호출하도록 미리 등록하는 Function입니다.
- **NOT_PRESENT**: 카메라가 없어졌다고 Framework에 알리는 상태 값입니다.
- **HAL**: Android Framework와 카메라 구현 사이를 잇는 Hardware 추상화 계층입니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Android Framework**: Android에서 Application과 HAL 사이에 있는 시스템 코드입니다. HAL에 카메라 목록 조회와 열기를 요청하고, Callback으로 상태 변화를 전달받습니다.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.
- **API**: 프로그램이 다른 Software의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **USB**: 컴퓨터와 주변 장치를 연결하여 데이터를 주고받고 전원을 공급할 수 있게 하는 표준 규격입니다.
- **Process**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 Process도 두 개가 됩니다.
- **EBUSY**: EBUSY는 현재 상태에서 Request를 처리할 수 없을 때 전달되는 오류입니다. Android 카메라 열기 경로에서는 카메라가 Available 상태가 아니거나 PipelineHandler가 카메라 획득에 실패했을 때 아래 계층에서 전달됩니다. V4L2 호환 계층에서는 예를 들어 Buffer 제어 권한이 없는 파일이 QBUF를 호출하거나, 더 높은 우선순위의 파일이 있는 상태에서 S_FMT을 호출하거나, Mapping이나 실행 상태가 남은 채 count 0의 REQBUFS를 호출할 때 받을 수 있습니다.
- **EUSERS**: EUSERS는 Android 열기 진입점이 EBUSY를 받았을 때 바꾸어 반환하는 오류이며, 다른 Process가 카메라를 사용 중이라는 원인을 확정하지는 않습니다.
- **unbind**: Kernel Driver와 장치의 연결을 끊는 일입니다. Hotplug 시험은 카메라를 실제로 뽑는 대신 이 동작을 사용합니다.
- **bind**: 장치를 Kernel Driver에 연결하는 일입니다. Hotplug 시험은 카메라를 실제로 다시 꽂는 대신 이 동작을 사용합니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

Android Adapter에서는 CameraHalManager::cameraAdded()부터 읽어 보시면 됩니다. 이 Function은 카메라를 분류해 CameraDevice를 만들고 initialize()에 성공하면 목록에 넣으며, 등록된 Callback이 있을 때 존재를 뜻하는 PRESENT를 알립니다. 실제 열기는 CameraHalManager::open()을 거쳐 CameraDevice::open()이 처리하므로, 정보를 준비할 때의 임시 획득과 열기를 위한 획득은 구분해야 합니다. 제거는 cameraRemoved()가 맡으며, 현재 코드는 카메라가 열려 있거나 촬영 중인지 확인하지 않고 CameraDevice를 목록에서 삭제합니다. Application이 Camera 참조를 가지고 있으면 Camera Object는 남을 수 있지만 CameraDevice의 수명은 이와 별개이므로, 사용 중에 분리해도 안전하다고 보장할 수 없습니다. PRESENT와 NOT_PRESENT 알림은 Android에 한정된 동작입니다.

[Application에서 카메라까지의 연결 경로 · Android HAL](https://ttolsun.github.io/libcamera-sdd/index.html#fig-stack) · [등록 여부·분류·Callback에 따른 제거 결과](#d1-fig-dev-removal-branches)

[Android 알림과 열기](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-vendors.html)

## libcamera와 Android 사이의 Object별 책임

Android Framework와 libcamera 사이의 Adapter에서 어떤 Object가 목록과 알림을 맡는지부터 살펴봅니다.

libcamera에서 카메라 목록을 관리하는 Object는 `CameraManager`입니다. 이 Object는 전용 Thread에서 일합니다. Thread는 실행 중인 프로그램 안에서 작업을 순서대로 실행하는 흐름입니다.

카메라 한 대는 `Camera` Object 하나로 나타냅니다. 장치 종류마다 다른 처리는 Pipeline Handler라는 담당 Object가 맡습니다.

Adapter 전체의 카메라 목록은 `CameraHalManager`가 관리합니다. Adapter는 `Camera` 하나를 `CameraDevice` Object로 감싸서 보관합니다.

`CameraManager`는 카메라가 추가되거나 제거되면 Signal을 보냅니다. Signal은 미리 연결해 둔 Function을 호출하는 알림 수단입니다. `CameraHalManager`는 시작할 때 자기 Function을 이 Signal에 연결합니다.

Android Framework는 Adapter에 Callback을 등록합니다. Callback은 상태 변화가 생겼을 때 호출해 달라고 미리 등록해 두는 Function입니다.

Adapter는 이 Callback으로 `PRESENT` 또는 `NOT_PRESENT`를 알립니다. `PRESENT`는 카메라가 존재한다는 상태 값이고, `NOT_PRESENT`는 카메라가 없어졌다는 상태 값입니다. 알릴 때는 카메라를 구별하는 번호인 정수 ID로 카메라를 가리킵니다.

추가와 제거의 Signal은 libcamera의 공통 API에 속합니다. API는 다른 코드가 기능을 사용하는 접점입니다. 반면 `PRESENT`, `NOT_PRESENT`, 정수 ID는 libcamera의 Android Adapter에 속합니다.

대표 흐름은 다음과 같습니다. 여기에서 외장 카메라는 기기 바깥에 연결하는 카메라입니다.

1. Framework가 Callback을 등록합니다.
2. 외장 카메라가 연결됩니다.
3. Adapter가 카메라를 알립니다.
4. Framework가 카메라를 엽니다.
5. 카메라가 제거됩니다.

코드를 읽을 때는 아래 표의 Function부터 보면 됩니다. `CameraManager::Private`는 `CameraManager`의 내부 동작을 구현한 Class이고, `PipelineHandler`는 Pipeline Handler의 Class입니다.

| Class | 먼저 읽을 Function | 역할 |
| --- | --- | --- |
| `CameraManager::Private` | `addCamera`, `removeCamera` | 목록을 바꾼 뒤 `cameraAdded`, `cameraRemoved` Signal을 보냅니다. |
| `CameraHalManager` | `cameraAdded`, `cameraRemoved`, `setCallbacks`, `open` | ID를 정하고 Android에 상태를 알립니다. |
| `CameraDevice` | `initialize`, `open`, `close` | 열기 전에 조회하는 정보를 준비하고 실제 열기를 처리합니다. |
| `Camera` | `acquire`, `release`, `disconnect` | 사용권과 분리 상태를 관리합니다. |
| `PipelineHandler` | `acquire`, `release`, `disconnect` | 장치 잠금과 분리 통지를 담당합니다. |

## 카메라 추가와 PRESENT 알림의 성립 조건

카메라가 추가되면 Adapter는 카메라를 준비해 목록에 넣고 `PRESENT`를 보냅니다. 알림을 보내려면 초기화와 목록 등록에 성공해야 하고, 저장해 둔 Callback `callbacks_`가 있어야 합니다.

1. 먼저 `CameraManager` 쪽의 `addCamera` Function이 카메라의 ID 문자열이 중복인지 검사하고 목록에 넣습니다. ID 문자열은 libcamera가 카메라를 구별하는 이름입니다.
2. 이 Function은 목록의 잠금을 푼 뒤 `cameraAdded` Signal을 보냅니다.
3. `CameraHalManager`가 카메라를 내장인지 외장인지 분류하고 `CameraDevice`를 만듭니다.
4. 이어서 이 Object의 `initialize` Function을 호출해 카메라 정보를 준비합니다.
5. 초기화에 성공하면 Adapter의 목록 `cameras_`에 카메라를 넣고, Callback이 있으면 `PRESENT`를 보냅니다.

```
목록에 추가: ID 문자열의 중복 검사
잠금을 푼 뒤 추가 신호 전송
Adapter: 분류 결정과 CameraDevice 생성
초기화 성공 시 Adapter 목록에 등록
Callback이 있으면 PRESENT 알림
```

### 초기화 결과와 Callback 유무에 따른 추가 처리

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
  v3 -->|"Callback 있음"| v5
  v3 -->|"Callback 없음"| v6
```

예외와 주의점은 다음과 같습니다.

- 이 시점의 알림에는 ID 번호에 대한 조건이 없습니다. 따라서 Callback을 등록한 뒤 내장 카메라가 추가되어도 `PRESENT` 알림이 전달됩니다.
- Callback이 없으면 카메라는 목록에 남고 알림만 나가지 않습니다.
- 초기화에 실패하면 목록 등록과 알림이 모두 없습니다.

## 정수 ID와 Facing의 결정 규칙

Adapter는 추가된 카메라의 정수 ID와 Facing을 정합니다. Facing은 카메라가 앞면, 뒷면, 외장 중 어느 방향으로 보고되는지를 나타내는 값입니다. ID 분류와 Facing 결정은 서로 다른 단계입니다.

판단에는 두 가지 자료를 씁니다. 하나는 카메라가 가진 속성이며, 위치는 `Location`, 회전 각도는 `Rotation`입니다. 다른 하나는 HAL 설정 파일에 카메라별로 적는 항목입니다.

ID 분류는 다음 순서로 합니다.

1. 같은 ID 문자열을 본 적이 있으면 이전 정수 ID와 분류를 그대로 씁니다.
2. 새 카메라의 `Location`이 External이면 외장 후보입니다. 그 밖의 경우는 속성이 없는 경우를 포함해 내장 후보입니다.
3. 새 외장 후보에 Facing이 지정된 설정 항목이 있으면 내장으로 바꿉니다.
4. 내장 카메라는 설정 파일과 항목이 반드시 있어야 합니다. 외장 카메라는 없어도 됩니다.
5. 내장 카메라는 0부터, 외장 카메라는 1000부터 번호를 받습니다.

3번처럼 분류를 바꾸는 이유는 libcamera가 외장으로 보고한 카메라가 실제로는 기기에 내장되어 있을 수 있기 때문입니다. 노트북에 들어 있는 UVC 카메라에서 이런 경우가 흔합니다. UVC는 USB 영상 장치 표준입니다.

### ID 재사용과 외장·내장 번호 후보의 분기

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

Facing과 방향은 다음 조건으로 정합니다. 여기에서 방향은 화면의 회전을 보정하는 각도입니다. 표의 Front는 앞면, Back은 뒷면이며, `EXTERNAL`은 카메라를 기기 바깥에 연결된 것으로 분류한 값입니다.

| 조건 | 결과 |
| --- | --- |
| `Location`이 Front 또는 Back | 속성을 우선합니다. 설정과 다르면 경고만 남깁니다. |
| `Location`이 External | 설정의 Facing을 쓰고, 없으면 `EXTERNAL`입니다. |
| `Location` 없음 | 설정 값을 씁니다. |
| `Rotation` 있음 | `(360 - 값) % 360`을 씁니다. |
| `Rotation` 없음 | 설정 값을 쓰고, 설정이 없으면 0입니다. |

`Rotation` 값을 360에서 빼는 이유는 회전 방향의 기준이 다르기 때문입니다. libcamera의 속성은 반시계 방향이고, Android가 요구하는 값은 시계 방향입니다.

예외와 주의점은 다음과 같습니다.

- 설정의 위치 값은 front와 back만 받고, rotation은 0 이상 360 미만이어야 합니다. 하나라도 어긋나면 파일 전체가 무효입니다.
- 설정 파일이 있어도 열 수 없으면 없는 파일처럼 처리합니다.
- 설정 항목이 없는 외장 카메라에도 "설정에 기술되지 않았다"는 오류 로그가 남습니다. 이 로그만으로는 등록 실패라고 판단할 수 없습니다.
- ID 문자열과 정수 ID의 대응은 Process Memory에만 있고, 카메라를 제거해도 남습니다. Process는 실행 중인 프로그램 하나입니다. 포트를 바꾸거나 재시작한 뒤에도 번호가 같다고 보장할 수 없습니다.
- 새 카메라의 초기화가 실패하면 대응 관계와 카메라 개수를 갱신하지 않습니다.

## Callback 등록 시 외장 카메라 재알림

`setCallbacks`는 Framework가 Callback을 Adapter에 등록할 때 호출하는 Function입니다. 이 Function은 Callback을 저장한 다음, 이미 목록에 있는 카메라 가운데 ID가 1000 이상인 카메라에 대해서만 `PRESENT` 알림을 다시 보냅니다.

목록을 확인할 때는 `mutex_`를 잡습니다. `mutex_`는 Adapter의 목록에 접근하는 Function들이 함께 쓰는 잠금입니다.

```
전달받은 Callback 저장
Adapter 잠금 획득
목록의 카메라를 하나씩 확인
ID가 1000 이상이면 PRESENT 재전송
```

외장 카메라에만 다시 알리는 이유는 코드의 설명에 적혀 있습니다. Android Framework는 Module(Adapter)을 불러올 때 내장 카메라가 이미 존재한다고 가정합니다. 반면 외장 카메라는 Callback 등록보다 먼저 발견될 수 있으므로 명시적으로 알립니다.

예를 들어 외장 카메라를 먼저 꽂고 Callback을 나중에 등록하면, 등록하는 호출 안에서 알림을 받습니다.

### Callback 저장 후 목록 순회와 재전송 대상

Callback 저장은 잠금보다 먼저 일어납니다.

```mermaid
flowchart TB
  v1["Framework · setCallbacks 호출"]
  v2["CameraHalManager · callbacks#95; 저장"]
  v3["CameraHalManager · 목록 순회"]
  v4["CameraHalManager · PRESENT 재전송"]
  v5["CameraHalManager · 재전송 생략"]
  v1 -->|"진입"| v2
  v2 -->|"잠금 획득"| v3
  v3 -->|"외장"| v4
  v3 -->|"내장"| v5
```

예외와 주의점은 다음과 같습니다.

- `callbacks_` 대입은 `mutex_`를 잡기 **전에** 일어납니다. 다른 Thread의 추가, 제거, 열기와 겹치면 동기화되지 않은 접근이 됩니다.
- 추가 처리와 겹치면 같은 카메라의 `PRESENT`가 두 번 갈 가능성이 있습니다. 따라서 알림이 정확히 한 번 온다고 가정할 수 없습니다.
- Callback을 다시 등록하면 외장 카메라의 알림이 반복될 수 있습니다.

## 등록용 임시 획득과 열기용 사용권

`acquire`는 카메라의 사용권을 얻는 Function이고, `release`는 사용권을 돌려주는 Function입니다. Adapter는 카메라를 등록할 때도 사용권을 얻지만, 이것은 열기가 아닙니다.

등록할 때의 임시 획득은 `initialize`에서 이어지는 기능 정보 초기화 단계에서 일어납니다. 이 단계에서는 Stream(영상 출력) 구성과 정적 Metadata를 만든 뒤 사용권을 반환합니다. 정적 Metadata는 카메라를 열기 전에 조회되는 정보입니다. 이 정보를 만들려면 장치에 잠시 접근해야 하므로 임시 획득을 합니다.

실제 열기는 `CameraDevice::open`에서 합니다. 이 Function은 사용권을 얻은 뒤 장치 Struct를 채우고, `close`할 때까지 사용권을 유지합니다. 장치 Struct는 Framework에 넘기는 Object이며, 그 안의 `priv` Pointer는 해당 `CameraDevice`를 가리킵니다.

```
등록: 임시 획득, 정보 생성, 사용권 반환
열기: 사용권 다시 획득
성공하면 장치 Struct를 채우고 사용권 유지
닫기: 영상 처리를 멈춘 뒤 사용권 반환
```

### 등록과 열기의 acquire 결과별 경로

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

예외와 주의점은 다음과 같습니다.

- 등록 시점에 다른 Process가 장치를 잠그고 있으면 임시 획득이 실패합니다. 이 경우 카메라는 등록되지 않고 `PRESENT`도 없습니다.
- 임시 획득에 성공했어도 나중에 열 때는 사용권을 얻지 못할 수 있습니다.
- `close`는 `stop`을 호출한 뒤 `release`를 호출합니다. Object가 먼저 삭제되는 경우는 [카메라 제거](#d1-dev-removal-branches)에서 설명하는 위험에 해당합니다.

## 열기 실패의 계층별 오류 변환

열기에 실패하면 오류 값이 아래 계층에서 위 계층으로 전달됩니다. 이 과정에서 원래의 원인이 합쳐지거나 버려집니다.

열기 진입점은 Android의 열기 요청을 처음 받는 Function입니다. 이 Function은 Adapter의 `CameraHalManager::open`을 호출하고, 이어서 `CameraDevice::open`과 `Camera::acquire`가 호출됩니다. `Camera::acquire`는 다시 Pipeline Handler에 획득을 맡깁니다.

`-ENODEV`는 사용할 카메라가 없거나 분리되었을 때 쓰는 오류 값입니다. `-EBUSY`는 이 경로에서 카메라를 획득할 수 있는 상태가 아니거나 Handler의 획득이 실패했음을 나타냅니다. 표의 Available은 카메라를 획득할 수 있는 상태입니다.

| 계층 | 조건 | 반환 |
| --- | --- | --- |
| `CameraHalManager::open` | Callback 없음 또는 ID 없음 | `-ENODEV` |
| `Camera::acquire` | 분리됨 | `-ENODEV` |
| `Camera::acquire` | Available 상태가 아님 | `-EBUSY` |
| `PipelineHandler::acquire` | 장치 잠금 실패 또는 `acquireDevice` 실패 | `false`, 상위에서 `-EBUSY` |
| Android 열기 진입점 | `-EBUSY` | `-EUSERS` |
| Android 열기 진입점 | 그 밖의 오류 | 그대로 전달 |

이 경로에서 `-EBUSY`가 처음 만들어지는 곳은 `Camera::acquire`입니다. Adapter의 두 `open` Function은 이 값을 바꾸지 않고 위로 전달합니다. 열기 진입점이 반환하는 `-EUSERS`만으로는 다른 Process가 사용 중이라고 확정할 수 없습니다.

아래 그림은 `-EBUSY`가 열기 진입점에 도착하는 마지막 단계만 보여 줍니다. 그림의 `HAL`은 이 열기 진입점을 가리킵니다. 그림의 `Manager`는 Adapter의 `CameraHalManager`이며, libcamera의 `CameraManager`가 아닙니다.

### 열기 진입점에 전달되는 -EBUSY

Manager가 HAL에 -EBUSY를 반환하는 사례입니다. HAL은 이를 -EUSERS로 바꿔 호출자에게 전달하며, 다른 오류는 그대로 전달합니다.

```mermaid
flowchart TB
  v1["HAL · 카메라 열기 요청"]
  v2["Manager · -EBUSY 반환"]
  v1 -->|"장치 열기 결과가 -EBUSY"| v2
```

같은 잠금 방식을 따르는 다른 libcamera Process는 공유 장치를 획득하지 못할 수 있습니다. 같은 Process에서는 획득 횟수를 나타내는 useCount\_를 공유하고 마지막 release에서 잠금을 풉니다.

예외와 주의점은 다음과 같습니다.

- 로그에 "다른 Process가 사용 중"이라고 남아도 실제 원인은 `acquireDevice` 실패일 수 있습니다. Handler는 이 Function에서 획득에 필요한 자원을 준비합니다.
- 열기에 실패하면 결과를 돌려줄 `*device`에 값을 쓰지 않으며, 알림 철회나 재시도는 없습니다.
- 초기화 Function `hal_init`은 초기화 반환값을 버리고 항상 0을 반환합니다. 설정 오류와 시작 실패는 로그로 확인해야 합니다.
- 열기 진입점은 문자열을 숫자로 바꾸는 `atoi`의 결과를 검사하지 않습니다. 따라서 숫자가 아닌 이름이 0으로 해석될 수 있습니다.

## <a id="d1-dev-removal-branches"></a>카메라 제거의 알림 조건과 Object 삭제 위험

카메라가 분리되면 libcamera와 Adapter가 각자의 목록에서 카메라를 지웁니다. 그런데 Callback이 없는 상태에서 Adapter 목록의 외장 카메라를 제거하면 null Pointer를 역참조합니다. 알림이 단순히 누락되는 데 그치지 않고 잘못된 Memory 접근이 됩니다.

1. `Camera::disconnect`가 실행 중 상태를 `Configured`(설정된 상태)로 바꾸고 분리 표시를 한 뒤 `disconnected` Signal을 보냅니다.
2. `removeCamera` Function이 `CameraManager`의 목록에서 카메라를 지우고 `cameraRemoved` Signal을 보냅니다.
3. Adapter가 자기 목록에서 카메라를 찾고, 없으면 바로 반환합니다.
4. ID가 1000 이상이면 Callback이 null인지 검사하지 않고 `NOT_PRESENT`를 알립니다.
5. Adapter가 `CameraDevice`를 삭제합니다.

```
카메라에 분리 표시
관리자 목록에서 지우고 제거 신호 전송
Adapter 목록에 없으면 종료
외장이면 Callback 검사 없이 NOT_PRESENT 알림
CameraDevice 삭제
```

### <a id="d1-fig-dev-removal-branches"></a>등록 여부·분류·Callback에 따른 제거 결과

삭제하기 전에 열려 있는지 또는 실행 중인지 검사하지 않습니다.

CameraHalManager 목록에 등록된 외장 카메라라면 Callback이 없을 때 null Pointer를 역참조합니다. 목록에 없으면 바로 반환합니다.

```mermaid
flowchart TB
  v1["CameraHalManager · 목록에서 검색"]
  v2["CameraHalManager · 바로 반환"]
  v3["CameraHalManager · 알림 없이 삭제"]
  v4["CameraHalManager · NOT#95;PRESENT 후 삭제"]
  v5["CameraHalManager · null 역참조"]
  v1 -->|"미등록"| v2
  v1 -->|"내장"| v3
  v1 -->|"Callback 있음"| v4
  v1 -->|"Callback 없음"| v5
```

예외와 주의점은 다음과 같습니다.

- ID가 1000 미만이면 Callback을 호출하지 않고 삭제합니다.
- Callback을 등록하기 전에 외장 카메라를 제거하는 순서는 안전하다고 볼 수 없습니다.
- 카메라가 열려 있거나 실행 중인지 검사하지 않고 삭제합니다. Framework에 넘긴 장치 Struct와 그 `priv` Pointer가 삭제된 Object를 가리킬 위험이 있습니다.
- Adapter의 `open`이 잠금을 푼 뒤, 진입점이 반환받은 Object를 사용하기 전에도 제거가 끼어들 수 있습니다.
- 분리된 `Camera`에 새로 `acquire`를 호출하면 `-ENODEV`입니다. 반면 `release`는 분리 상태에서도 허용합니다. 따라서 분리 후에는 모든 호출이 실패한다고 일반화할 수 없습니다.
- 대기 중인 Request(영상 촬영 작업)를 처리하는 일은 남은 과제로 표시되어 있습니다.

## Adapter 잠금의 Deadlock과 Callback Reentrancy 위험

Adapter는 `mutex_`를 잡은 채 다른 Thread의 작업을 기다리거나 Framework의 Callback을 호출합니다. 이 때문에 Deadlock과 Reentrancy의 위험이 있습니다.

첫째 위험은 Deadlock입니다. Deadlock은 둘 이상의 실행 흐름이 서로 상대의 작업이 끝나기를 기다려 진행하지 못하는 상태입니다. Deadlock은 다음 순서에서 생길 수 있습니다.

1. Adapter의 `open`이 `mutex_`를 잡습니다.
2. `Camera::acquire`가 `CameraManager` Thread에 blocking 호출(끝날 때까지 기다리는 호출)을 보냅니다.
3. 그 Thread가 `cameraAdded`나 `cameraRemoved`에서 같은 `mutex_`를 기다리고 있으면, 두 Thread가 서로를 기다리게 됩니다.

```
호출 Thread: Adapter 잠금 획득
관리자 Thread: 추가나 제거를 처리하며 같은 잠금 대기
호출 Thread: 관리자 Thread의 획득 작업 완료 대기
결과: 서로 대기
```

### mutex\_ 대기와 blocking acquire의 상호 대기

```mermaid
flowchart TB
  v1["호출 Thread · Mutex#95; 획득"]
  v2["CameraManager Thread · Mutex#95; 대기"]
  v3["호출 Thread · blocking acquire 대기"]
  v4["두 Thread · 서로 대기"]
  v1 -->|"이벤트 겹침"| v2
  v1 -->|"열기 계속"| v3
  v2 -->|"잠금 미해제"| v4
  v3 -->|"응답 없음"| v4
```

둘째 위험은 Reentrancy입니다. Reentrancy는 Function이 끝나기 전에 같은 Object의 Function이 다시 호출되는 것입니다. 추가, 제거, 재알림의 Callback은 잠금 안에서 호출됩니다. `mutex_`는 같은 Thread가 거듭 잡을 수 있는 재귀 잠금이 아닙니다. 따라서 Callback이 같은 Thread에서 `open`이나 카메라 정보를 조회하는 Function `getCameraInfo`를 동기 호출하면 안전하지 않습니다.

Deadlock 순서에는 예외가 있습니다. 등록 중의 임시 획득은 이미 `CameraManager` Thread에서 실행되므로 blocking 호출이 직접 호출로 바뀝니다. 다른 Thread의 완료를 기다리는 단계가 없으므로, 임시 획득은 위의 Deadlock 순서에 해당하지 않습니다. 이 예외는 Deadlock에 관한 것이며, Reentrancy 위험에 대한 예외가 아닙니다.

## 기존 시험의 검증 범위와 Adapter 통합 시험

libcamera의 `hotplug-cameras` 시험은 UVC 장치를 unbind한 뒤 다시 bind하고, `CameraManager`의 제거 신호와 추가 신호를 각각 1000ms 안에 받는지 확인합니다. unbind는 Kernel Driver와 장치의 연결을 끊는 일이고, bind는 장치를 Driver에 연결하는 일입니다.

`statemachine` 시험은 카메라 상태 전이와 잘못된 상태에서의 호출을 확인합니다.

`hotplug-cameras` 시험을 하려면 `uvcvideo` Driver가 적재되어 있어야 합니다. 이 Driver는 UVC 장치를 맡는 Kernel Driver입니다. `statemachine` 시험에는 시험할 장치가 있어야 합니다.

두 시험 모두 Adapter의 `PRESENT` 알림, ID 분류, Callback이 없는 경우, 동시성, 열린 장치의 제거는 검증하지 않습니다. 따라서 다음 통합 시험을 우선 추가해야 합니다.

1. Callback 등록 전의 외장 카메라 추가와 제거
2. 설정에 따른 분류와 재연결 ID
3. 열기 실패의 반환값
4. 열기와 제거의 경합(여러 실행 흐름이 겹치는 상황)
5. 열린 장치의 제거

사내 코드에서는 `cameraRemoved`가 `NOT_PRESENT`를 호출하기 전에 `callbacks_`가 null인지 검사하는지부터 확인해야 합니다.

## Callback 없는 제거의 수정 범위와 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | `CameraHalManager`는 ID와 알림을, `Camera`는 사용권과 분리 상태를, `CameraDevice`는 실제 열기를 맡으므로 실패가 발생한 계층을 나누어 추적할 수 있습니다. |
| 처음 열 코드 | `CameraHalManager`의 `cameraRemoved`를 먼저 열고, 이어서 `setCallbacks`와 `open`을 확인해 주십시오. |
| 변경 예시 | Callback이 없을 때도 안전하게 제거해야 한다면 `NOT_PRESENT` 호출 전의 `callbacks_` null 검사와, `mutex_`를 잡기 전에 일어나는 `callbacks_` 대입을 함께 점검해 주십시오. |
| 영향 범위 | null 검사를 추가해도 열림 여부를 확인하지 않고 `CameraDevice`를 삭제하는 위험은 남으므로 Object 수명은 따로 검토해야 합니다. |
| 회귀 시험 | Callback 등록 전에 외장 카메라를 연결했다가 제거한 뒤 Callback을 등록하는 시험을 추가하고, 잘못된 Memory 접근과 해당 카메라의 `PRESENT`가 없기를 기대 결과로 삼으십시오. |

[해당 절부터 읽기](#d1-dev-removal-branches)
