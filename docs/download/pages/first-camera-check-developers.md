# 카메라 발견과 첫 Frame

검토용 문서

프로그램에서 manager 시작에는 성공했는데 카메라 목록이 비어 있을 수 있습니다. 시작이 성공했다는 것과 카메라를 찾아 등록했다는 것, 그 카메라를 사용할 수 있게 됐다는 것은 서로 다른 일입니다.

<details open>
<summary>이 문서의 용어: CameraManager, match, Request, UVC 외 13개</summary>

- **CameraManager**: 프로그램이 libcamera에서 카메라를 찾고 목록을 관리할 때 사용하는 창구이며, 전용 Thread에서 동작합니다. 초기화가 성공해도 카메라 목록은 비어 있을 수 있으므로, 빈 목록이 나왔다면 장치 매칭과 카메라 등록 과정을 확인하세요.
- **match**: Handler가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.
- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **UVC**: 웹캠 같은 영상 장치가 범용 직렬 버스 연결을 통해 컴퓨터와 통신하는 방법을 정한 표준입니다.
- **Stream**: Stream은 카메라가 영상을 내보내는 출력 하나를 나타내는 Object입니다. Request는 이 출력에 사용할 Buffer와 Control 값을 담는 별도의 작업 단위입니다. 둘의 역할을 구분해 보세요.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **USB**: 컴퓨터와 주변 장치를 연결하여 데이터를 주고받고 전원을 공급할 수 있게 하는 표준 규격입니다.
- **CameraSession**: \`cam\` 프로그램이 카메라 하나를 고르고, 획득하고, 설정하기 위해 만드는 Object입니다.
- **ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.
- **udev**: Linux에서 장치가 연결되거나 분리되는 것을 감지하고, 장치에 접근할 Node를 관리하는 시스템 구성 요소입니다. libcamera는 이를 이용해 장치를 찾고 변화를 통지받습니다.
- **Dependency Node**: Media Device를 사용하기 전에 먼저 준비되어야 하는 Device Node입니다. Media Device의 구성 요소마다 대응하는 Node가 있을 수 있으며, 아직 없는 Node가 있으면 libcamera는 그 Media Device의 추가를 미룹니다.
- **DEBUG**: 문제의 원인을 찾을 수 있도록 프로그램의 내부 동작까지 자세히 기록하게 하는 로그 수준입니다.
- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 Kernel Interface입니다.
- **Process**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 Process도 두 개가 됩니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

처음에는 CameraManager::start()를 따라가 보시면 좋습니다. 이 Function은 전용 manager Thread가 장치를 조사하고 초기화를 마쳤다고 알릴 때까지 기다리며, 그사이 장치 종류별 처리를 맡는 Pipeline Handler가 match()에서 담당 장치를 찾아 Camera를 만들고 등록합니다. Application은 cameras()로 현재 목록의 복사본을 받은 뒤 acquire()로 사용권을 얻는데 이를 획득이라고 합니다. 획득한 뒤에는 설정 후보를 만들어 configure()로 적용하고, Buffer를 준비해 Request에 담습니다. 이어서 완료 Signal인 requestCompleted를 연결하고 start()를 호출한 다음 queueRequest()로 Request를 제출합니다. 완료 통지를 받으면 Request 상태가 성공인지 확인해야 첫 Frame을 받았다고 판단할 수 있습니다. 촬영을 마치면 stop()으로 중지하고 release()로 사용권을 돌려주며, 이를 반환이라고 합니다. 목록 관리는 CameraManager가, 장치별 구성은 Handler가 맡으므로 빈 목록을 조사할 때는 조회 Function보다 앞선 매칭과 등록 단계를 살피면 됩니다.

[카메라 발견부터 촬영 시작까지 · Handler 매칭](https://ttolsun.github.io/libcamera-sdd/index.html#fig-discovery) · [UVC Factory 발견에서 매칭 성공까지](#d1-view-registered-handler-paradox)

[Stream 후보와 경로](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html) → [Buffer 할당과 등록](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) → [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html)

[제품 구조와 첫 Frame](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html)

## 카메라 발견·등록·사용의 Object 관계

`CameraManager`는 프로그램이 libcamera에 처음 요청을 보내는 창구 Object입니다. libcamera는 카메라를 다루기 위한 Open Source Library입니다. 이 Object는 장치를 찾고 카메라 목록을 관리합니다.

이 일은 manager Thread라고 부르는 전용 Thread에서 합니다. Thread는 실행 중인 프로그램 안에서 작업을 순서대로 실행하는 흐름입니다.

장치를 찾는 일은 탐색기가 맡습니다. 탐색기는 시스템에 있는 장치를 하나씩 확인해 모으는 Object입니다.

찾은 장치 가운데 Media Device는 `MediaDevice`라는 Object로 표현합니다. Media Device는 Kernel이 영상 장치의 구성을 알려 주는 단위입니다. Kernel은 운영체제의 중심 부분입니다.

Pipeline Handler는 장치 종류마다 다른 처리를 맡는 Object이며, 이하에서는 Handler라고 부릅니다. 예를 들어 `uvcvideo` Handler는 USB 영상 장치 표준(UVC)을 따르는 카메라를 맡습니다.

Factory는 Handler Object를 만드는 Object입니다. Factory가 등록되어 있어도 담당할 장치를 찾았다는 뜻은 아닙니다.

Handler는 자신이 맡을 장치를 찾으면 `Camera` Object를 만들어 manager의 목록에 등록합니다. `Camera`는 프로그램이 카메라 한 대를 다룰 때 쓰는 Object입니다.

cam의 실행은 CamApp이 진행하고, 카메라 하나를 선택해 사용하는 일은 CameraSession이 맡습니다.

### 발견과 등록의 책임

```mermaid
flowchart TB
  v1["Handler"]
  v2["Camera"]
  v3["CameraManager"]
  v4["탐색기"]
  v1 -->|"생성한다"| v2
  v1 -->|"카메라를 등록한다"| v3
  v3 -->|"장치 탐색을 맡긴다"| v4
```

## manager 시작부터 종료까지의 정상 흐름

manager 시작 후 카메라 선택 옵션이 있으면 프로그램은 카메라를 골라 사용권을 획득하고 출력 조건을 준비합니다. 목록에 보이는 것과 획득 성공은 별개입니다. Capture 옵션이 있으면 Capture를 시작하고 작업을 마칠 때 중단합니다. 이후 사용권을 반환하고 manager를 종료합니다.

```
manager 시작: 초기화가 끝날 때까지 기다림
목록 조회: 현재 카메라 목록을 복사
선택과 획득: 번호나 ID로 고른 뒤 사용권을 얻음
설정과 Capture: 출력 조건을 정하고 영상을 받음
정리: Capture 중단 후 사용권 반환
종료: manager를 마지막에 멈춤
```

여기에서 ID는 카메라 하나를 다른 카메라와 구별하는 이름입니다.

## 초기화 통지와 목록 조회 시점

`start()`는 manager를 시작하는 Function입니다. 이 Function을 호출한 Thread와 장치를 초기화하는 manager Thread는 서로 다릅니다.

그래서 `start()`는 초기화가 끝났다는 통지를 기다립니다. 호출 Thread가 너무 일찍 목록을 읽지 않게 하기 위해서입니다.

### 호출 Thread와 manager Thread의 통지 관계

아래 그림의 관리 Thread는 manager Thread를 가리킵니다.

```mermaid
flowchart TB
  v1["호출 Thread · 관리 Thread 시작"]
  v2["관리 Thread · 초기화 완료 통지"]
  v1 -->|"초기화 종료와 결과 게시"| v2
```

초기화 결과가 음수이면 관리 Thread에 종료를 요청하고 기다린 뒤 오류를 반환하며, 그 밖에는 0을 반환합니다.

통지가 대기보다 먼저 일어나도 문제가 되지 않습니다. 대기하는 쪽은 통지 자체가 아니라 `initialized_`라는 값을 조건으로 확인하기 때문입니다. 이 값은 `mutex_`라는 잠금 Object가 보호합니다.

Handler는 `registerCamera()` Function으로 카메라를 등록합니다. 이 Function은 manager Thread에서 목록에 카메라를 넣는 `addCamera()`를 바로 호출합니다.

따라서 최초 매칭 중에 등록에 성공한 카메라는 `start()`가 반환하기 전에 목록에 들어갑니다. 매칭은 Handler가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.

예외는 등록하려는 카메라의 ID가 이미 등록된 카메라의 ID와 겹치는 경우입니다. 이때에는 오류를 남기고 목록에 넣지 않습니다.

`start()`가 성공해도 모든 장치가 준비되었다는 뜻은 아닙니다. 늦게 준비된 장치는 이후에 manager Thread에서 다시 매칭될 수 있습니다.

그러므로 장치 추가를 놓치지 않아야 하는 프로그램은 `cameraAdded` 통지도 고려해야 합니다. 카메라가 추가되면 이 통지에 미리 연결해 둔 Function이 호출됩니다. 그 Function에서는 오래 막히는 작업을 하지 않아야 합니다.

## 빈 카메라 목록의 발생 조건

`cameras()`는 manager의 카메라 목록을 돌려주는 Function입니다. 이 Function은 장치를 새로 찾지 않습니다. 잠금을 잡은 채 현재 목록을 복사하기만 합니다.

`cam`에 `-l` 옵션을 주면 이 복사본을 출력합니다. 이 출력의 목록이 비었다면 `cameras()`가 빈 벡터를 돌려주었다는 뜻입니다.

### 시작 성공 후 빈 목록 출력

`CamApp`은 manager 시작이 성공하면 목록의 머리말을 출력하고 복사본의 항목을 하나씩 출력합니다.

```mermaid
flowchart TB
  v1["CamApp · 카메라 관리자 시작"]
  v2["CamApp · 목록 머리말 출력"]
  v3["CameraManager · 현재 카메라 목록 복사"]
  v4["CamApp · 빈 목록 순회 종료"]
  v1 -->|"시작 성공 및 목록 옵션 지정"| v2
  v2 -->|"머리말 출력 후 목록 조회"| v3
  v3 -->|"복사본에 항목 없음"| v4
```

항목이 없으면 반복문이 한 번도 돌지 않으므로 머리말만 남습니다. 반면 `start()`가 실패하면 목록을 출력하는 `run()` Function까지 가지 않고 오류를 출력합니다.

`start()`가 성공해도 목록이 빌 수 있는 이유는 초기화의 성공 조건에 있습니다. 초기화 Function `init()`은 탐색기를 만들지 못하면 `-ENODEV`라는 음수 오류 값을 반환합니다. 장치를 확인하는 `enumerate()`가 실패해도 같은 값을 반환합니다. 그림에서는 이 확인 작업을 장치 열거라고 부릅니다.

반면 Handler의 매칭을 진행하는 `createPipelineHandlers()`는 반환값이 없습니다. 그래서 카메라를 하나도 만들지 못해도 `init()`은 0을 반환합니다.

manager Thread는 `init()`의 결과를 `status_`라는 값에 담고, 잠금을 푼 뒤에 통지합니다. 호출 Thread는 대기를 마치고 이 값을 읽습니다.

### 카메라 목록의 초기화·조회·종료 흐름

시작에 성공해도 등록된 카메라가 없으면 목록은 비어 있습니다. 이 그림은 코드 경로입니다.

```mermaid
flowchart TB
  v1["01 CamApp 호출 Thread · start#40;#41; 호출"]
  v2["02 CamApp 호출 Thread · 대기 시작"]
  v3["03 manager Thread · 탐색기 생성·장치 열거"]
  v4["07 CamApp 호출 Thread · 대기 종료·status#95; 읽기"]
  v5["04 manager Thread · match#40;#41; 반복 시도"]
  v6["06 manager Thread · 결과 설정·잠금 해제 후 통지"]
  v1 -->|"호출 Thread의 대기"| v2
  v1 -->|"manager Thread 시작"| v3
  v2 -->|"조건 확인"| v4
  v3 -->|"열거 성공, Factory 있음"| v5
  v3 -->|"열거 실패 또는 Factory 없음"| v6
```

매칭을 시도하는 Function은 `match()`입니다. manager는 Factory 하나에 대해 시도할 때마다 Handler를 새로 만들어 이 Function을 호출합니다. `true`가 반환되면 또 다른 Handler를 만들어 다시 시도하고, `false`가 반환되면 그 Factory의 반복을 끝냅니다.

```mermaid
flowchart TB
  v1["04 manager Thread · match#40;#41; 반복 시도"]
  v2["05 Pipeline Handler · 카메라 목록 등록"]
  v3["06 manager Thread · 결과 설정·잠금 해제 후 통지"]
  v1 -->|"카메라 등록#40;선택#41;"| v2
  v1 -->|"등록 없이 반환, 다음 시도 있음"| v1
  v1 -->|"false, 남은 Factory 없음#40;등록 없음 가능#41;"| v3
  v2 -->|"추가 등록"| v2
  v2 -->|"match#40;#41; 반환, 다음 시도 있음"| v1
  v2 -->|"false, 남은 Factory 없음"| v3
```

통지한 뒤의 manager Thread는 결과에 따라 다르게 움직입니다. 성공하면 도착하는 Message를 반복해서 처리하는 `exec()`에 들어갑니다. 실패하면 목록과 탐색기를 정리하는 `cleanup()`을 실행하고 끝납니다.

호출 Thread는 manager Thread에 종료를 요청할 때 `exit()`를, 끝나기를 기다릴 때 `wait()`를 호출합니다. 초기화가 실패했을 때에는 `start()` 안에서, 정상 종료 때에는 `CameraManager::stop()` 안에서 호출합니다.

```mermaid
flowchart TB
  v1["06 manager Thread · 결과 설정·잠금 해제 후 통지"]
  v2["07 CamApp 호출 Thread · 대기 종료·status#95; 읽기"]
  v3["08 manager Thread · 통지·cleanup#40;#41; 후 종료"]
  v4["14 manager Thread · 통지 후 exec#40;#41; 처리"]
  v5["09 CamApp 호출 Thread · exit#40;#41;·wait#40;#41; 호출"]
  v6["11 CamApp 호출 Thread · 목록 머리말 출력"]
  v7["15 CamApp 호출 Thread · stop#40;#41;에서 exit#40;#41;·wait#40;#41;"]
  v1 -->|"완료 조건 충족"| v2
  v1 -->|"초기화 실패"| v3
  v1 -->|"초기화 성공"| v4
  v2 -->|"status 음수"| v5
  v2 -->|"성공, -l 지정"| v6
  v2 -->|"성공, -l 미지정#40;run#40;#41;의 나머지 처리 후#41;"| v7
```

초기화가 실패한 경우에는 manager Thread가 끝난 것을 확인한 뒤에 오류를 출력합니다.

```mermaid
flowchart TB
  v1["08 manager Thread · 통지·cleanup#40;#41; 후 종료"]
  v2["09 CamApp 호출 Thread · exit#40;#41;·wait#40;#41; 호출"]
  v3["10 CamApp 호출 Thread · 오류 출력·실패 종료"]
  v1 -->|"manager Thread 종료"| v3
  v2 -->|"대기 완료 후 반환"| v3
```

성공하고 `-l`을 지정한 경우에는 복사본의 항목마다 번호와 이름을 출력합니다.

```mermaid
flowchart TB
  v1["11 CamApp 호출 Thread · 목록 머리말 출력"]
  v2["12 CamApp 호출 Thread · cameras#40;#41; 복사본 받기"]
  v3["13 CamApp 호출 Thread · 항목별 번호·이름 출력"]
  v4["15 CamApp 호출 Thread · stop#40;#41;에서 exit#40;#41;·wait#40;#41;"]
  v1 -->|"목록 요청"| v2
  v2 -->|"복사본 반복"| v3
  v3 -->|"run#40;#41;의 나머지 처리 후"| v4
```

종료 요청을 받으면 `exec()`가 끝나고, manager Thread는 `cleanup()`을 실행한 뒤에 종료합니다.

```mermaid
flowchart TB
  v1["14 manager Thread · 통지 후 exec#40;#41; 처리"]
  v2["15 CamApp 호출 Thread · stop#40;#41;에서 exit#40;#41;·wait#40;#41;"]
  v3["16 manager Thread · exec#40;#41;·cleanup#40;#41; 후 종료"]
  v1 -->|"exec#40;#41; 종료"| v3
  v2 -->|"종료 요청"| v3
```

목록이 비는 분기에는 다음과 같은 것들이 있습니다. udev는 Linux에서 장치의 연결과 분리를 감지하는 시스템 구성 요소이며, libcamera는 이를 이용해 장치를 찾습니다. Dependency Node는 Media Device를 사용하기 전에 먼저 준비되어야 하는 장치 접근 지점입니다.

| 가능한 분기 | 목록에 나타나는 결과 |
| --- | --- |
| 맞는 장치가 없거나 읽지 못해 건너뜁니다. | Handler가 매칭할 대상이 없습니다. |
| udev 탐색에서 장치가 Dependency Node를 기다립니다. | 조회한 시점에는 아직 카메라가 목록에 없고, 나중에 추가될 수 있습니다. |
| 설정한 Handler 목록에 필요한 이름이 없습니다. | 그 Handler를 시도하지 않습니다. |
| `match()`가 `false`를 반환합니다. | 그 시도에서는 카메라가 만들어지지 않습니다. |
| 조회하기 전에 카메라가 제거됩니다. | 복사본에 포함되지 않습니다. |

이 표가 원인의 전부는 아닙니다. 빈 목록 하나로는 어느 분기였는지 알 수 없습니다.

UVC Handler에는 주의할 점이 하나 더 있습니다. 후보 장치의 초기화가 실패해 `match()`가 `false`를 반환하면 `uvcvideo` Factory의 반복이 끝납니다. 따라서 그 호출에서는 뒤에 있는 UVC 후보를 시도하지 않습니다.

## Handler Factory 발견 로그와 빈 목록

DEBUG는 프로그램의 내부 동작까지 자세히 기록하는 로그 수준입니다. 이 수준의 로그에는 Handler 이름이 보이는데 카메라는 한 대도 없을 수 있습니다.

```
Found registered pipeline handler 'uvcvideo'
Found registered pipeline handler 'vimc'
Available cameras:
```

이 결과는 모순이 아닙니다. `Found registered`는 시도할 수 있는 Factory를 찾았다는 기록이며, `match()`를 호출하기 전에 남습니다. 이 문구는 시도할 Handler의 이름과 순서를 정하는 선호 목록이 설정되지 않은 경로에서 출력됩니다.

### <a id="d1-view-registered-handler-paradox"></a>UVC Factory 발견에서 매칭 성공까지

카메라가 생기려면 Factory를 찾은 뒤에도 여러 단계가 성공해야 합니다. UVC Handler는 `match()` 안에서 장치를 맡고 데이터를 초기화한 다음 카메라 등록을 요청합니다.

Factory를 발견하는 단계와 카메라를 등록하는 단계는 다릅니다. 장치 확보나 초기화에 실패하면 등록 전에 false를 반환합니다. ID가 중복된 카메라도 목록에 추가되지 않습니다.

```mermaid
flowchart TB
  v1["CameraManager · 등록된 UVC Factory 발견"]
  v2["UVC Handler · 장치 확보와 데이터 초기화"]
  v3["UVC Handler · 카메라 등록 요청"]
  v4["UVC Handler · 매칭 성공 반환"]
  v1 -->|"Handler 생성 후 match 호출"| v2
  v2 -->|"장치 확보와 초기화 성공"| v3
  v3 -->|"등록 요청 뒤 남은 설정 진행"| v4
```

매칭이 성공하면 `matched`가 들어간 줄이 남습니다. 카메라가 목록에 추가되면 `Adding camera`로 시작하는 줄이 남습니다. 따라서 빈 목록을 조사할 때에는 `Found registered` 줄과 이 두 줄을 구분해서 확인해야 합니다.

두 줄이 없다는 사실만으로는 `match()`가 성공하지 못한 이유까지 알 수 없습니다.

`vimc`는 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 Driver입니다. 이 이름의 Factory를 찾았다는 기록이 `vimc` 장치가 있다는 뜻은 아닙니다.

## <a id="d1-selection-acquire-fork"></a>카메라 Object 선택과 사용권 획득 실패

`CameraSession`은 먼저 카메라 Object를 고르고, 고른 뒤에만 획득합니다. 두 단계의 실패 Message는 서로 다릅니다.

선택은 다음 순서로 진행합니다.

1. 입력 전체가 0보다 큰 숫자이면 1부터 세는 번호로 해석하고, `cameras()` 복사본에서 찾습니다.
2. 찾지 못했으면 같은 문자열을 ID로 삼아 `get()` Function으로 찾습니다.
3. 그래도 없으면 `Camera … not found`를 출력하고 Constructor를 끝냅니다.

Object를 찾으면 카메라의 사용권을 얻는 `acquire()`를 호출합니다. 이 Function이 0이 아닌 값을 반환하면 `Failed to acquire camera …`가 출력됩니다.

```
번호로 해석되면 목록 복사본에서 찾기
없으면 같은 문자열을 ID로 찾기
그래도 없으면 선택 실패로 끝내기
찾았으면 획득 시도
획득이 실패하면 실패 Message를 남기고 끝내기
```

`acquire()`는 먼저 카메라의 연결과 상태를 검사합니다. 검사를 통과하면 Handler에 획득 작업을 맡깁니다.

Handler는 첫 사용자가 카메라를 획득할 때 Media Device를 잠급니다. 그다음에 Handler 종류별 준비 작업을 진행합니다. 성공하면 사용 횟수인 `useCount_`를 늘리고 `true`를 반환합니다.

첫 획득이 중간에 실패하면 잠금을 되돌립니다. Handler가 `true`를 반환하면 카메라 상태는 `Acquired`(획득됨)가 되고, `CameraSession`은 출력 설정의 생성·적용·검증을 진행합니다.

세션 생성이 실패하면 `CamApp`은 `Failed to create camera session`을 출력하고 `-EINVAL`을 반환합니다. `-EINVAL`은 값이나 요청이 올바르지 않음을 알리는 오류 값입니다. 성공하면 첫 번째 카메라를 `cam0`이라는 이름으로 출력합니다.

`CameraSession`의 Destructor는 `camera_`에 카메라 Object가 있으면 사용권을 돌려주는 `release()`를 호출합니다.

### 선택·획득·설정의 실패 분기

아래 그림은 카메라를 획득하는 코드의 분기를 보여 줍니다.

```mermaid
flowchart TB
  v1["01 CameraSession · 번호·ID로 카메라 탐색"]
  v2["02 CameraSession · not found 출력·반환"]
  v3["03 CameraSession · acquire#40;#41; 호출"]
  v4["04 Camera · 연결·상태 검사"]
  v5["13 CamApp · 오류 출력·-EINVAL 반환"]
  v1 -->|"Object 없음"| v2
  v1 -->|"Object 있음"| v3
  v2 -->|"세션 생성 실패#40;해제할 Object 없음#41;"| v5
  v3 -->|"검사 시작"| v4
```

```mermaid
flowchart TB
  v1["04 Camera · 연결·상태 검사"]
  v2["05 PipelineHandler · Media Device 잠금"]
  v3["06 PipelineHandler · acquireDevice#40;#41; 호출"]
  v4["09 CameraSession · 획득 실패 출력·반환"]
  v5["07 PipelineHandler · 장치 잠금 되돌리기"]
  v6["08 PipelineHandler · ++useCount#95;·true 반환"]
  v1 -->|"검사에서 거절"| v4
  v1 -->|"검사 통과"| v2
  v2 -->|"잠금 실패"| v5
  v2 -->|"잠금 성공 또는 기존 사용자 있음"| v3
  v3 -->|"실패, useCount#95;#61;#61;0"| v5
  v3 -->|"실패, useCount#95;#62;0"| v4
  v3 -->|"성공"| v6
```

```mermaid
flowchart TB
  v1["07 PipelineHandler · 장치 잠금 되돌리기"]
  v2["08 PipelineHandler · ++useCount#95;·true 반환"]
  v3["09 CameraSession · 획득 실패 출력·반환"]
  v4["10 Camera · Acquired 전환·0 반환"]
  v5["11 CameraSession · 설정 생성·적용·검증"]
  v6["13 CamApp · 오류 출력·-EINVAL 반환"]
  v1 -->|"false 반환"| v3
  v2 -->|"true 반환"| v4
  v3 -->|"세션 생성 실패"| v6
  v4 -->|"획득 성공"| v5
```

```mermaid
flowchart TB
  v1["11 CameraSession · 설정 생성·적용·검증"]
  v2["12 CameraSession · 설정 실패 출력·반환"]
  v3["13 CamApp · 오류 출력·-EINVAL 반환"]
  v4["14 CamApp · cam0 출력·다음 처리"]
  v5["15 CameraSession Destructor · release#40;#41; 호출·상태별 처리"]
  v1 -->|"설정 실패"| v2
  v1 -->|"설정 성공"| v4
  v2 -->|"세션 생성 실패"| v3
  v3 -->|"camera#95;가 있으면 소멸"| v5
  v4 -->|"실행이 끝나고 세션 소멸"| v5
```

`Failed to create camera session`이라는 문구만으로는 선택, 획득, 설정 중 어느 단계에서 실패했는지 알 수 없습니다.

예를 들어 목록이 비어 있고 ID가 `1`인 카메라도 없을 때 `cam -c 1`을 실행하면, 선택 순서의 3번에서 끝납니다. `acquire()`는 호출되지 않으므로 함께 나오는 `Failed to create camera session`을 획득 실패의 증거로 쓰면 안 됩니다.

실행할 때는 원인 Message가 먼저 나옵니다. 그러나 표준 오류 출력(`cerr`)과 표준 출력(`cout`)을 합쳐 수집하면 순서가 바뀌어 보일 수 있습니다.

`cam`은 획득 실패 Message에 오류 번호를 싣지 않습니다. 그래서 전체 출력에서 앞뒤의 원인 Message를 함께 확인해야 합니다.

획득이 거절되는 지점은 다음과 같습니다. `Available`은 카메라가 아직 획득되지 않은 상태를 나타냅니다. `-EBUSY`는 호출자가 카메라를 획득할 수 없음을 알리는 오류 값입니다.

| 거절된 지점 | 반환값 | 구분에 쓸 로그 |
| --- | --- | --- |
| 연결이 끊긴 카메라 | `-ENODEV` | 이 검사는 별도의 로그를 남기지 않습니다. |
| 상태가 `Available`이 아닌 카메라 | `-EBUSY` | `Camera in … state trying … requiring state Available` 형태 |
| Handler의 획득 실패 | `-EBUSY` | `Pipeline handler in use by another process` |

마지막 문구는 표현 그대로 믿으면 안 됩니다. Handler가 `false`를 반환하면 그 이유와 관계없이 이 문구가 출력됩니다.

UVC에서는 장치 잠금 실패뿐 아니라 비디오 장치 열기 실패도 여기에 해당합니다. 열기 과정에는 장치 열기와 기능 조회가 포함됩니다. Linux의 영상 장치 Interface인 V4L2의 버전 검사와 Streaming 지원 검사도 포함됩니다.

따라서 `-EBUSY`만으로는 다른 Process가 카메라를 점유했다고 확정할 수 없습니다. Process는 실행 중인 프로그램 하나를 뜻합니다.

목록의 번호는 고정 식별자가 아닙니다. 장치가 추가되거나 제거되면 같은 번호가 다른 카메라를 가리킬 수 있습니다. 또한 목록에서 Object를 받아 두었더라도 이후의 획득 성공은 보장되지 않습니다.

## 카메라 사용권의 획득 단계와 반환 책임

'점유'라고 부를 수 있는 단계는 세 가지이므로 섞지 않아야 합니다.

| 단계 | 하는 일 |
| --- | --- |
| `MediaDevice::acquire()` | 매칭 중에 Handler가 장치를 맡아, 다른 Handler의 검색에서 제외되게 합니다. |
| `MediaDevice::lock()` | 카메라를 획득할 때 다른 libcamera Instance와 겹치지 않도록 장치를 잠급니다. 기다리지 않고 바로 성공이나 실패를 반환합니다. |
| `Camera::acquire()` | 위의 잠금과 Handler 작업이 성공하면 카메라 상태를 `Acquired`로 바꿉니다. |

`Camera::acquire()`는 Handler의 Thread에 작업을 맡기고 결과가 나올 때까지 기다립니다. 이미 그 Thread에서 실행 중이라면 작업을 바로 실행합니다. 이 Function의 주석에 있는 '막히지 않는다'는 말은 점유가 풀리기를 기다리지 않는다는 뜻으로 해석합니다.

Handler는 카메라 획득에 성공할 때마다 사용 횟수를 늘리고, 사용권을 반환할 때에는 마지막 사용자인 경우에만 잠금을 풉니다. 그래서 같은 Process에서는 한 Handler에 속한 카메라들을 함께 획득할 수 있습니다.

반환과 종료를 다루는 Function 가운데 이름이 같은 것이 있습니다. `Camera::stop()`은 한 카메라의 Capture를 중단합니다. `CameraManager::stop()`은 manager를 종료합니다.

사용권을 돌려주는 Function은 `release()`입니다. 정리 책임은 다음 순서로 확인합니다.

1. 카메라가 Capture 실행 중(`Running`)이면, Capture를 제어하는 프로그램 코드가 먼저 `Camera::stop()`을 호출하고 반환값이 0인지 확인합니다.
2. 획득에 성공한 쪽이 `release()`를 호출하고 반환값을 확인합니다. `Running`인 카메라의 반환은 `-EBUSY`로 거절됩니다.
3. 프로그램이 보관한 카메라 참조를 내려놓습니다.
4. 모든 카메라를 manager에 돌려준 뒤에 `CameraManager::stop()`을 호출합니다.

### Capture 정지에서 사용권 반납까지

`Running`에서 호출한 `Camera::stop()`은 Handler의 중단 작업이 끝날 때까지 기다립니다.

```mermaid
flowchart TB
  v1["Camera · Capture 정지 시작"]
  v2["Camera · Capture 정지 완료"]
  v3["Camera · 카메라 사용권 반납"]
  v1 -->|"Handler의 정지 작업 반환"| v2
  v2 -->|"호출자의 release 요청"| v3
```

Request는 Capture에 쓸 Memory와 설정값을 담아 카메라에 넣는 작업 단위입니다. Capture를 중단하면 대기 중인 Request는 취소되어 오류 상태로 완료됩니다. 그 뒤에 카메라는 출력 설정을 마친 상태인 `Configured`가 됩니다.

`cam`의 정상 흐름에서는 `CameraSession::stop()`이 `Camera::stop()`을 호출합니다. 그 뒤에 `CameraSession`의 Destructor가 `release()`를 호출합니다. session은 `run()`의 지역 Object이므로 `CameraManager::stop()`보다 먼저 정리됩니다.

`CameraManager::stop()`은 manager Thread에 종료를 요청하고 기다립니다. manager Thread는 목록을 비우고 미뤄 둔 Object를 삭제한 뒤 탐색기를 제거합니다. 이 Function을 호출한 뒤에는 참조가 남아 있더라도 그 참조로 카메라를 사용하지 않아야 합니다.

예외와 주의점은 다음과 같습니다.

`Camera::stop()`과 `release()`는 카메라 상태에 영향을 주는 다른 Function과 겹치지 않도록 호출자가 동기화해야 합니다.

실행 중이 아닌 카메라에 `Camera::stop()`을 호출하면, 분리 여부를 검사하기 전에 0을 반환하고 아무 일도 하지 않습니다. 따라서 반환값 0만으로는 이번 호출이 Capture를 중단했다고 판단할 수 없습니다. Function 주석에는 실행 중이 아닐 때의 `-EACCES` 오류도 적혀 있지만, 이 코드의 구현은 0을 반환합니다.

오류가 반환되면 성공으로 처리해서는 안 됩니다. `Camera::stop()`이 실패했다면 Capture 중단이 완료되었다고 보지 않습니다. `release()`가 실패했다면 카메라가 반환되었다고 보지 않습니다.

Function 주석은 분리된 카메라에 대한 `Camera::stop()`의 오류로 `-ENODEV`를 명시합니다. 다만 실행 중이 아닌 경우에는 0이 먼저 반환됩니다.

`release()`의 상태 검사에는 분리를 허용하는 Argument가 전달됩니다. 그러나 이것이 `Running`에서의 반환까지 허용한다는 뜻은 아닙니다.

`cam`의 오류 처리를 일반 프로그램의 기준으로 삼으면 안 됩니다. `cam`은 `Camera::stop()`이 실패해도 Message만 출력하고 자원 정리를 계속합니다. `release()`의 반환값은 확인하지 않습니다.

또한 어느 session의 시작이 실패해 `run()`이 일찍 반환하면, 앞서 시작한 session의 `CameraSession::stop()` 호출을 건너뜁니다. 일반 프로그램은 이런 실패 경로에서도 이미 시작한 카메라를 중단하고 각 반환값을 확인해야 합니다.

`CameraSession`의 Destructor는 획득 성공 여부가 아니라 카메라 Object가 있는지를 보고 `release()`를 호출합니다. 획득하지 않은 `Available` 상태라면 0을 반환하고 끝납니다.

그러나 여러 사용자가 같은 `Camera` Object를 공유하는 프로그램에서는 획득에 실패한 쪽이 사용권 반환을 호출하지 않도록 설계하는 편이 안전합니다.

## 획득 오류 로그 변경의 확인 지점

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | 카메라 Object를 고르는 단계와 고른 Object를 획득하는 단계가 나뉘어 있어, 서로 다른 실패 Message로 멈춘 구간을 좁힐 수 있습니다. |
| 처음 열 코드 | `CameraSession`에서 번호나 ID로 Object를 고른 뒤 `acquire()`를 호출하는 순서를 먼저 확인해 주십시오. |
| 변경 예시 | 획득 실패 Message에 오류 번호를 추가해 달라는 요구라면, `Failed to acquire camera …`를 출력하는 곳에서 `acquire()`의 반환값을 함께 남기는지 점검해 주십시오. |
| 영향 범위 | 오류 번호를 출력해도 `-EBUSY`는 상태 거절과 Handler의 획득 실패에 모두 쓰이므로, 앞뒤의 원인 로그를 계속 함께 확인해야 합니다. |
| 회귀 시험 | 시험할 때는 빈 목록에서 `cam -c 1`을 실행하면 `Camera 1 not found`가 나오는지 확인합니다. 획득이 거절되는 조건에서는 실패 Message에 반환값이 함께 나오는지도 확인합니다. |

[해당 절부터 읽기](#d1-selection-acquire-fork)
