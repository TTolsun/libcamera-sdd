# 팩토리 등록부터 match() 반복과 장치 반환까지의 추적

코드 검토에서 카메라 ID가 모두 중복으로 거절되면 같은 장치의 매칭이 반복될 수 있다는 지적을 받은 상황입니다. 이 가능성은 정적 추론이며 실제 장치로 재현되지 않았습니다.

## 코드를 바꾸기 전에 {#reader-guide}

| 확인할 것 | 이 장에서 볼 내용 |
|---|---|
| 책임을 나눈 효과 | handler는 카메라를 약하게 참조하므로 순환 소유가 생기지 않고, handler의 마지막 참조가 사라지면 소멸자가 장치 점유를 해제합니다. |
| 처음 열 코드 | `pipelineFactoryMatch()`에서 `match()`의 반복 조건을 확인한 뒤, `registerCamera()`와 `addCamera()`의 중복 ID 처리를 이어서 열어 주십시오. |
| 변경 예시 | 등록이 모두 거절되면 `match()`가 `false`를 반환해야 한다는 요구라면, `void`인 등록 결과를 `addCamera()`에서 `createCamera()`까지 전달할 방법을 점검해 주십시오. |
| 영향 범위 | 등록 함수의 반환형을 바꾸면 다른 handler의 호출부도 점검해야 하며, `false`로 반복이 끝나면 같은 종류의 뒤쪽 장치는 그 반복에서 시도되지 않습니다. |
| 회귀 시험 | 시험 제안으로, 미디어 장치를 점유하는 가짜 handler에 중복 ID를 주고 `match()` 호출이 유한하게 끝나며 장치 점유가 해제되는지 확인합니다. |

[해당 절부터 읽기](#duplicate-camera-id)

## 팩토리 등록 {#factory-registration}

추적은 `match()`보다 앞에서 시작합니다. "누가 handler를 만들 수 있는지"가 먼저 정해지기 때문입니다.

1. `REGISTER_PIPELINE_HANDLER`가 정적 `PipelineHandlerFactory` 객체를 선언합니다.
2. `PipelineHandlerFactoryBase` 생성자가 `registerType()`을 호출합니다.
3. `registerType()`이 `factories()`의 목록 끝에 팩토리를 추가합니다.
4. 나중에 `create()`가 `createInstance()`로 새 handler를 만들고, 팩토리 이름을 붙여 공유 포인터로 돌려줍니다.

`create()` 단계에서는 `match()`를 호출하지 않습니다.

`factories()`의 목록은 함수 안의 정적 변수이므로 처음 사용할 때 초기화됩니다. 다만 이것이 팩토리 **사이의** 등록 순서까지 보장하지는 않습니다. 이름이 겹치는지도 검사하지 않습니다.

장치 전용 처리를 handler에 두는 구조는 공통 부분과 장치 전용 부분을 나누려는 설계 의도에 따른 것입니다.

### 팩토리의 등록과 이후 조회 {#view-factory-registration}

~~~mermaid
flowchart TB
  v1["정적 팩토리 · 자기 등록 요청"]
  v2["등록 함수 · 팩토리 목록에 추가"]
  v3["관리자 · 이름으로 팩토리 조회"]
  v4["팩토리 · 새 handler 생성"]
  v1 -->|"기반 생성자 실행"| v2
  v2 -->|"이후 관리자 초기화, 우선 목록 있음"| v3
  v3 -->|"일치하는 이름 발견"| v4
~~~

## 팩토리 선택 순서 {#factory-selection}

`CameraManager::Private::init()`은 `IPAManager`와 열거기를 만들고 장치를 열거합니다. 생성이나 열거에 실패하면 `-ENODEV`를 반환합니다. 성공하면 `createPipelineHandlers()`를 호출한 뒤에 `devicesAdded` 신호를 같은 함수에 연결합니다. 매칭이 하나도 성공하지 않아도 `init()`은 0을 반환합니다.

`createPipelineHandlers()`의 갈림길은 `pipelines_match_list` 값의 유무입니다.

- **값이 있으면** 목록 순서대로 `getFactoryByName()`을 호출합니다. 찾지 못한 이름은 건너뛰고, 목록을 마치면 반환합니다.
- **값이 없으면** `factories()`의 순서대로 모두 시도합니다.

값은 `GlobalConfiguration`이 만듭니다. 사용자 설정 파일을 먼저 찾고 그다음 전역 후보를 찾은 뒤, 비어 있지 않은 환경 변수를 쉼표로 나누어 덮어씁니다. 파일이 없으면 다음 후보로 넘어가지만, 열기 오류, 해석 오류, 버전 불일치가 생기면 탐색을 끝냅니다.

`devicesAdded`가 발생하면 팩토리 선택부터 다시 수행합니다.

### 팩토리 선택 {#fig-factory-selection}

반복 매칭이 끝나면 다음 이름이나 다음 팩토리를 시도합니다. 목록이 있는 경로에서는 전체 팩토리 경로로 돌아가지 않습니다.

~~~mermaid
flowchart TB
  v1["관리자 · 목록 값 확인"]
  v2["관리자 · 이름 검색"]
  v3["관리자 · 등록 순서 선택"]
  v4["관리자 · 반복 매칭"]
  v5["관리자 · 이름 건너뛰기"]
  v6["관리자 · 반환"]
  v1 -->|"있음"| v2
  v1 -->|"없음"| v3
  v2 -->|"찾음"| v4
  v2 -->|"못 찾음"| v5
  v3 -->|"순서대로"| v4
  v4 -->|"남은 이름 있음"| v2
  v4 -->|"남은 팩토리 있음"| v3
  v4 -->|"남은 것 없음"| v6
  v5 -->|"남은 이름 있음"| v2
  v5 -->|"남은 이름 없음"| v6
~~~

## 반복 매칭 {#match-loop}

`pipelineFactoryMatch()`는 한 팩토리에 대해 **새 handler 생성과 `match()` 호출**을 반복합니다. `true`이면 한 번 더 시도하고, 첫 `false`에서 끝냅니다.

대표적인 흐름은 다음과 같습니다.

1. 첫 handler가 장치를 점유하고 카메라를 등록한 뒤 `true`를 반환합니다.
2. 같은 팩토리가 두 번째 handler를 만듭니다.
3. 검색은 점유한 장치를 건너뜁니다.
4. 남은 장치가 없으면 `false`가 되어 반복이 끝납니다.

반복하는 이유는 소스 주석에 적혀 있습니다. 같은 pipeline의 장치가 여러 개이면 장치마다 handler를 하나씩 만들어 처리하려는 것입니다.

두 가지 함정이 있습니다. 반복 횟수의 상한이 없으므로 계속 `true`를 반환하는 handler는 루프를 끝내지 못합니다. 또한 첫 후보의 초기화가 실패하여 `false`가 되면, 뒤에 같은 종류의 장치가 있어도 이번 반복에서는 시도하지 않습니다.

### 반복과 종료 {#fig-match-loop}

반복 횟수의 상한은 없습니다.

~~~mermaid
flowchart TB
  v1["팩토리 · 새 handler 생성"]
  v2["handler · match 판정"]
  v3["관리자 · 성공 로그"]
  v4["관리자 · 반복 종료"]
  v1 -->|"호출"| v2
  v2 -->|"true"| v3
  v2 -->|"false"| v4
  v3 -->|"다시 시도"| v1
~~~

## 장치 검색 조건 {#device-match}

handler의 `match()`는 `acquireMediaDevice()`를 거쳐 `DeviceEnumerator::search()`를 호출합니다. `search()`는 `busy()`인 장치를 검사 없이 넘기고, 처음 일치한 장치를 돌려줍니다.

`DeviceMatch::match()`는 아래 순서로 판정합니다.

1. 드라이버 이름이 다르면 `false`입니다.
2. 지정한 정확한 이름마다 장치 노드가 있는 entity를 찾습니다. 노드가 없는 동명 entity는 건너뛰고 계속 찾습니다.
3. 정규식마다 entity를 차례로 검사합니다. 부분 일치도 일치로 봅니다.
4. 모두 통과하면 `true`입니다.

엔티티 조건이 하나도 없으면 드라이버 이름만 같아도 통과합니다.

**여기서 추리 문제 하나를 내겠습니다.** 일치하는 entity 두 개의 구성이 같고 순서만 다르면 결과도 같을까요? 정규식에서는 다를 수 있습니다.

| 정규식에 일치하는 entity의 순서 | 결과 |
|---|---|
| 노드 없음, 노드 있음 | 통과 |
| 노드 있음, 노드 없음 | 실패 |
| 노드 없음만 있음 | 실패 |
| 노드 있음, 노드 있음 | 실패 |

원인은 검사 순서입니다. 이미 유효한 일치를 찾았는지를 **노드 검사보다 먼저** 확인합니다. 따라서 두 번째 일치에 노드가 없어도 중복 일치 오류가 됩니다. 이 표는 소스에서 도출했으며 실행으로 시험하지 않았습니다.

### 장치 판정 {#fig-device-match}

후보가 더 없으면 검색 결과는 nullptr입니다.

~~~mermaid
flowchart TB
  v1["열거기 · 점유 확인"]
  v2["DeviceMatch · 드라이버 비교"]
  v3["DeviceMatch · entity 검사"]
  v4["열거기 · 장치 반환"]
  v5["열거기 · 다음 후보"]
  v1 -->|"비점유"| v2
  v1 -->|"점유"| v5
  v2 -->|"일치"| v3
  v2 -->|"불일치"| v5
  v3 -->|"충족"| v4
  v3 -->|"미충족"| v5
~~~

## 점유와 잠금 {#acquire-and-lock}

이름이 비슷하지만 서로 다른 두 단계가 있습니다.

| 단계 | 시점 | 하는 일 |
|---|---|---|
| 점유 `MediaDevice::acquire()` | 매칭 중 | 장치를 열고 객체에 점유 표시를 남깁니다. |
| 잠금 `MediaDevice::lock()` | 카메라 획득 중 | `lockf`로 프로세스 사이의 잠금을 겁니다. |

`busy()`는 점유 표시만 읽습니다. 따라서 `search()`는 다른 프로세스의 잠금을 검사하지 않습니다.

`acquireMediaDevice()`는 검색에 실패해도, 점유에 실패해도 `nullptr`을 반환합니다. 점유에 실패하면 다음 후보를 다시 찾지 않습니다. 성공한 장치만 handler의 목록에 보관하며, handler 소멸자가 `release()`를 호출합니다.

`Camera::acquire()`는 `PipelineHandler::acquire()`를 호출합니다.

- `useCount_`가 0이면 handler의 모든 장치를 잠급니다. 하나라도 실패하면 잠금을 풀고 `false`를 반환합니다.
- `acquireDevice()`가 성공해야 `useCount_`가 늘어납니다. 첫 사용에서 실패하면 잠금을 풀고, 이미 사용 중이면 잠금을 유지합니다.
- 응용 프로그램이 `Camera::release()`를 호출하면, 획득한 카메라에 한해 `PipelineHandler::release()`가 실행됩니다. `useCount_`가 1이던 마지막 해제에서만 잠금을 풀고 점유는 유지합니다. 실행 중인 카메라에서는 `Camera::release()`가 `-EBUSY`를 반환합니다. 점유는 handler 소멸자의 `MediaDevice::release()`가 풉니다.

`Camera::acquire()`의 `-EBUSY`는 원인을 확정하지 않습니다. 카메라 상태 검사에 걸렸거나 `acquireDevice()`가 실패해도 같은 값이 나올 수 있습니다.

### 카메라 획득 {#fig-acquire-and-lock}

첫 사용에서 실패하면 잠금을 풀고, 이미 사용 중이면 기존 잠금을 유지합니다.

~~~mermaid
flowchart TB
  v1["handler · 사용 수 확인"]
  v2["handler · 장치 잠금"]
  v3["handler · acquireDevice"]
  v4["handler · 사용 수 증가"]
  v5["handler · 실패 반환"]
  v1 -->|"첫 사용"| v2
  v1 -->|"사용 중"| v3
  v2 -->|"성공"| v3
  v2 -->|"실패"| v5
  v3 -->|"성공"| v4
  v3 -->|"실패"| v5
~~~

## RkISP1의 분기 {#rkisp1-branches}

`PipelineHandlerRkISP1::match()`를 읽으면 `true`의 조건은 "장치를 찾았다"보다 좁습니다.

| 순서 | 조건 | 결과 |
|---|---|---|
| 1 | 필수 entity를 갖춘 rkisp1 장치를 점유하지 못합니다. | `false` |
| 2 | 하드웨어 리비전이 없습니다. | 오류 로그 후 `false` |
| 3 | ISP, stats, params 열기 또는 main path 초기화에 실패합니다. | `false` |
| 4 | self path가 있는데 초기화에 실패합니다. | `false` |
| 5 | sensor entity별로 `createCamera()`를 호출합니다. | 하나라도 0이면 `true` |

self path가 **없는 것**은 실패가 아닙니다. DW100 dewarper도 필수 조건이 아닙니다.

`createCamera()`는 sensor까지의 경로 초기화, sensor 객체 생성, IPA 로딩 중 하나가 실패하면 0이 아닌 값을 반환합니다. 지원하는 params block 조회에 실패하면 오류 로그를 남기고 기본값으로 계속합니다. 끝까지 가면 sensor의 ID로 `Camera`를 만들고 `registerCamera()`를 호출한 뒤 0을 반환합니다.

sensor 두 개 중 하나만 성공해도 `true`입니다. sensor entity가 없거나 모두 실패하면 `false`입니다. 점유 뒤에 `false`가 되면 handler가 소멸하면서 장치를 반환합니다.

참고로 `match()`의 주석은 실패할 때 직접 해제하는 방법을 허용하는 듯 적고, `acquireMediaDevice()`의 주석은 직접 해제하지 말라고 적습니다. RkISP1은 소멸자에 맡깁니다.

### RkISP1 판정 {#fig-rkisp1-branches}

공통 초기화에는 리비전 확인, 노드 열기, 경로 초기화가 포함됩니다.

~~~mermaid
flowchart TB
  v1["RkISP1 · 장치 점유"]
  v2["RkISP1 · 공통 초기화"]
  v3["RkISP1 · sensor별 생성"]
  v4["RkISP1 · true 반환"]
  v5["RkISP1 · false 반환"]
  v1 -->|"성공"| v2
  v1 -->|"실패"| v5
  v2 -->|"성공"| v3
  v2 -->|"실패"| v5
  v3 -->|"하나 이상"| v4
  v3 -->|"성공 없음"| v5
~~~

## 카메라 등록과 중복 ID {#duplicate-camera-id}

`registerCamera()`는 다음 순서로 동작합니다.

1. handler의 목록에 카메라의 약한 참조를 추가합니다.
2. 장치가 있으면 capture video node 번호를 모아 `SystemDevices` 속성에 넣습니다. 장치가 없는 가상 handler는 이 단계를 건너뜁니다.
3. `addCamera()`를 호출합니다.

`addCamera()`는 관리자 스레드에서 잠금을 잡고 ID를 비교합니다. 중복이면 오류 로그만 남기고 반환합니다. 새 ID이면 목록에 저장한 뒤 잠금을 풀고 `cameraAdded` 신호를 냅니다.

반환형이 `void`이므로 handler는 거절 사실을 알 수 없습니다. 거절되어도 `createCamera()`는 0을 반환하고 `match()`는 `true`가 될 수 있습니다.

거절된 카메라는 관리자 스레드에서 만들었으므로, 마지막 참조가 사라지면 지연 삭제 없이 바로 삭제되고 handler 참조도 함께 풀립니다.

**남은 수수께끼가 있습니다.** 한 handler의 카메라가 모두 거절되면 그 handler를 붙잡는 카메라가 없어집니다. 그러면 반복의 끝에서 장치를 반환하고, 다음 handler가 같은 장치를 다시 점유할 수 있습니다. 이 과정이 끝없이 반복될 가능성이 있습니다. 이는 **정적 추론**이며 실제 장치로 재현하지 않았습니다. 파생 handler가 다른 강한 참조를 보관하면 결과가 달라질 수 있습니다.

### 중복 ID 분기 {#fig-duplicate-camera-id}

두 분기 모두 handler에 결과를 알리지 않습니다.

~~~mermaid
flowchart TB
  v1["관리자 · ID 비교"]
  v2["관리자 · 저장과 신호"]
  v3["관리자 · 오류 로그"]
  v4["handler · 결과 모른 채 진행"]
  v1 -->|"새 ID"| v2
  v1 -->|"중복"| v3
  v2 -->|"반환"| v4
  v3 -->|"반환"| v4
~~~

### 중복 ID 등록의 호출과 반환 {#view-duplicate-camera-id}

~~~mermaid
flowchart TB
  v1["handler · 카메라 등록 호출"]
  v2["관리자 · 저장 없이 반환"]
  v1 -->|"목록에서 같은 ID 발견"| v2
~~~

## 객체 수명과 지연 삭제 {#object-lifetime}

handler를 살려 두는 주체를 찾으면 수명이 풀립니다.

| 소유자 | 대상 | 참조 종류 |
|---|---|---|
| `pipelineFactoryMatch()`의 지역 변수 | handler | 강한 참조, 반복 한 회 동안 |
| `CameraManager::Private` | `Camera` | 강한 참조 |
| 응용 프로그램 | `Camera` | 보관한 공유 포인터는 강한 참조 |
| `Camera::Private` | handler | 강한 참조 |
| handler | `Camera` | 약한 참조 |
| handler | 점유한 `MediaDevice` | 강한 참조 |
| 열거기 | `MediaDevice` | 강한 참조 |

handler가 카메라를 약하게 기록하므로 둘 사이에 순환 소유가 생기지 않습니다. 마지막 카메라가 삭제되어 handler의 마지막 참조가 사라지면, 소멸자가 점유를 해제합니다.

`Camera`의 삭제자는 현재 스레드가 카메라의 소속 스레드이면 바로 삭제하고, 아니면 `deleteLater()`를 사용합니다.

`cleanup()`은 `devicesAdded` 연결을 끊고, 카메라 목록을 비우고, 밀린 지연 삭제를 처리한 뒤에 열거기를 해제합니다. 이 시점에는 이벤트 루프가 돌지 않으므로 지연 삭제를 직접 처리해야 합니다. 외부 참조가 남은 카메라는 이 절차로도 삭제되지 않습니다.

장치가 분리되면 `disconnect()`는 약한 참조 목록을 지역 벡터로 옮긴 뒤 순회합니다. 주석에 따르면 순회 중에 handler가 소멸할 수 있어서 멤버에 다시 접근하지 않으려는 것입니다. 자세한 분리 처리는 다음 장에서 이어 갑니다.

### 삭제 경로 {#fig-object-lifetime}

다른 카메라가 같은 handler를 붙잡고 있으면 장치는 반환되지 않습니다.

~~~mermaid
flowchart TB
  v1["삭제자 · 스레드 확인"]
  v2["삭제자 · 즉시 삭제"]
  v3["삭제자 · 삭제 예약"]
  v4["Camera · handler 참조 해제"]
  v5["handler · 장치 반환"]
  v1 -->|"같음"| v2
  v1 -->|"다름"| v3
  v2 -->|"삭제"| v4
  v3 -->|"예약 처리"| v4
  v4 -->|"마지막이면"| v5
~~~

### 마지막 참조에서 장치 반환까지 {#view-object-lifetime}

~~~mermaid
flowchart TB
  v1["handler · 장치 점유"]
  v2["관리자 · 카메라 참조 해제"]
  v3["Camera 삭제자 · Camera 삭제"]
  v4["handler · handler 소멸"]
  v5["handler · 점유한 장치 반환"]
  v1 -->|"카메라 등록 후 관리자 정지"| v2
  v2 -->|"강한 참조가 남지 않음"| v3
  v3 -->|"handler의 마지막 강한 참조 소멸"| v4
  v4 -->|"점유 장치 목록 정리"| v5
~~~

## 테스트 범위 {#test-coverage}

"테스트가 있다"와 "그 위험을 검증했다"를 나누어 보겠습니다.

| 테스트 | 확인하는 것 | 확인하지 않는 것 | 이번 실행 |
|---|---|---|---|
| `CameraIdTest` | 같은 ID를 1회와 3회 등록해도 카메라가 한 대입니다. | 장치 점유, `SystemDevices`, 실제 장치의 재점유 | 통과 |
| `MediaDeviceTest`의 초기화 | 열거와 vimc 검색 | 제공한 코드 범위에서는 점유, 잠금, 해제 | 미실행 |
| `HotplugTest` | 분리와 재연결 신호의 도착 | handler 소멸, 장치 반환 | 미실행 |

`CameraIdTest`의 가짜 handler는 미디어 장치를 쓰지 않고, 요청 횟수에 이르면 `false`를 반환합니다. 따라서 이 테스트의 통과는 무한 반복 가능성을 반증하지 않습니다.

`HotplugTest`는 uvcvideo 드라이버나 root 권한이 없으면 건너뜁니다.

다음으로 추가한다면 정규식의 entity 순서, 잠금 경합, 장치를 가진 handler의 중복 ID를 권합니다.

