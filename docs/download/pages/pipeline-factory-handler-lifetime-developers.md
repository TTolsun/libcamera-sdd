# Handler 선택과 장치 점유

검토용 문서

match()가 한 번 성공했는데도 관리자가 Handler를 또 만드는 장면을 만나면 중복 동작처럼 보일 수 있습니다. 이 반복은 아직 맡지 않은 장치가 더 있는지 새 Object로 확인하는 과정입니다.

<details open>
<summary>이 문서의 용어: match, ID, API, libcamera 외 24개</summary>

- **match**: Handler가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.
- **ID**: 여러 대상 가운데 특정한 하나를 구별하기 위해 붙이는 이름이나 번호입니다.
- **API**: 프로그램이 다른 Software의 기능을 정해진 방식으로 요청하고 사용할 수 있게 하는 접점입니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **Kernel**: 운영체제의 중심 부분입니다. 프로그램의 요청을 받아 Driver를 통해 Hardware를 움직입니다.
- **Pipeline Handler**: 장치 종류마다 다른 처리를 맡는 담당자입니다. 예를 들어 \`uvcvideo\` Handler는 USB 비디오 Class 카메라를 맡습니다.
- **Macro**: 전처리 단계에서 정의에 따라 토큰으로 확장되는 이름입니다. C와 C++에서 사용하며, 값이나 코드 조각을 나타내거나 Argument를 받을 수 있습니다.
- **Shared Pointer**: Shared Pointer는 여러 곳에서 Object의 소유권을 나누어 갖게 하는 C++ 도구입니다. 공유 소유자가 하나라도 남아 있으면 Object가 유지됩니다. 마지막 소유자가 사라지면 삭제 작업이 실행됩니다. Object가 예상보다 오래 유지되는 이유를 조사할 때는 보관된 Shared Pointer를 확인하세요.
- **Media Link**: 한 장치의 Source Pad와 다른 장치의 Sink Pad를 잇는 연결이며, 활성화 상태를 Flag로 나타냅니다.
- **IPA**: 카메라에서 얻은 통계를 바탕으로 노출이나 색 같은 화질 설정값을 계산하는 Module입니다. 영상 처리 Algorithm이 이 계산을 수행합니다.
- **Environment Variable**: 프로그램을 실행할 때 이름과 값으로 전달하는 설정입니다.
- **DeviceMatch**: Driver 이름과 entity 조건으로 원하는 Media Device를 설명하는 검색 조건입니다.
- **Regular Expression**: 찾으려는 문자열의 모양을 기호로 나타내는 표기입니다.
- **Process**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 Process도 두 개가 됩니다.
- **RkISP1**: Rockchip의 일부 칩 등에 들어가는 ISP와 이를 움직이는 Kernel Driver의 이름입니다. libcamera에는 이 ISP를 맡는 같은 이름의 Pipeline Handler가 있습니다.
- **ISP**: 이미지 Sensor가 내보낸 원시 데이터를 색 보정과 잡음 제거 등을 거쳐 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- **Sensor**: 빛을 받아 Pixel 값으로 바꾸어 영상 데이터를 내보내는 부품입니다.
- **stats**: RkISP1의 ISP가 만든 영상 통계를 받는 Device Node입니다. IPA는 이 통계를 보고 다음 설정값을 계산합니다.
- **params**: RkISP1의 ISP에 처리 설정값을 전달하는 Device Node입니다.
- **Hardware Revision**: Hardware의 버전을 나타내는 값입니다. Media Device에서 읽으며, 값의 형식은 Driver마다 다릅니다.
- **DW100**: 렌즈 때문에 휘거나 비틀린 영상의 형태를 바로잡는 데 쓰는 Hardware 장치의 모델 이름입니다.
- **Params Block**: RkISP1의 ISP에 전달하는 처리 설정값을 기능별로 나눈 묶음입니다. Driver가 지원하는 묶음의 종류는 다를 수 있습니다.
- **Video Node**: 프로그램이 영상 데이터를 주고받을 때 여는 V4L2 Device Node입니다.
- **Event Loop**: Event Loop는 Thread에 도착한 Event와 Message를 반복해서 꺼내 처리합니다. Event Loop가 실행되지 않으면 그 Thread에 맡긴 지연 삭제도 자동으로 처리되지 않습니다. 따라서 종료 순서를 확인하세요.
- **vimc**: 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 Driver입니다.
- **Hotplug**: 시스템이 동작하는 중에 장치를 연결하거나 분리하는 것입니다.
- **Root Privileges**: Linux에서 시스템의 모든 설정과 장치를 바꿀 수 있는 최고 관리자 권한입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

Pipeline Handler를 만드는 Object를 Factory라고 하며, REGISTER_PIPELINE_HANDLER로 등록된 Factory의 create()가 새 Handler를 만들면 관리자가 match()를 호출합니다. match()가 담당 장치를 점유하고 카메라를 등록해 true를 반환하면 관리자는 새 Handler로 다시 시도하고, false를 반환하면 그 Factory의 반복을 마칩니다. 점유는 Handler가 장치를 쓰고 있다고 표시하는 일이고, Application이 Camera::acquire()로 얻는 사용권과는 다릅니다. 등록된 Camera가 Handler를 계속 붙잡지만, 중복 ID로 등록이 모두 거절되고 다른 강한 참조가 없으면 장치가 다시 반환될 수 있으므로 같은 장치를 반복해서 시도하는지 확인해야 합니다.

[공개 API와 장치별 처리의 책임 · Pipeline Handler](https://ttolsun.github.io/libcamera-sdd/index.html#fig-architecture) · [match() 반환값에 따른 재시도와 종료](#d1-fig-match-loop)

[새 보드와 Handler](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html)

## Handler 관련 Object와 처리 흐름

### 관리자·열거기·Handler의 역할 관계

libcamera는 카메라를 다루는 Library입니다. 그 안에서 장치를 찾고 카메라 목록을 관리하는 Object가 `CameraManager`이며, 아래에서는 관리자라고 부릅니다. 관리자는 전용 Thread에서 일합니다. Thread는 실행 중인 프로그램 안에서 작업을 순서대로 실행하는 흐름입니다.

관리자는 열거기를 사용합니다. 열거기는 시스템의 장치를 조사하여 목록으로 가지고 있는 Object입니다.

목록에 담기는 것은 Media Device입니다. 운영체제의 중심 부분을 Kernel이라고 합니다. Kernel의 Media Device 하나를 libcamera 안에서 나타내는 Object가 `MediaDevice`입니다.

Media Device는 entity라고 부르는 구성 요소들로 이루어집니다. entity 가운데에는 Device Node가 있는 것이 있습니다. Device Node는 entity를 열어 사용할 수 있게 운영체제가 제공하는 접근 지점입니다.

장치 종류마다 다른 처리를 맡는 Object는 Pipeline Handler이며, 아래에서는 Handler라고 부릅니다. Handler를 새로 만드는 Object는 Factory입니다.

Handler는 맡을 장치를 찾으면 `Camera` Object를 만듭니다. Application은 이 Object로 카메라를 사용합니다.

### 등록·사용·반환의 정상 흐름

1. Factory가 Factory 목록에 등록됩니다.
2. 관리자가 장치를 열거합니다. 열거는 시스템의 장치를 조사하여 목록으로 만드는 일입니다.
3. 관리자가 Factory를 골라 Handler를 만듭니다.
4. Handler가 장치를 찾아 점유합니다. 점유는 그 장치를 쓰고 있다는 표시를 남기는 일입니다.
5. Handler가 카메라를 관리자에 등록합니다.
6. Application이 카메라를 획득하여 사용하고 해제합니다. 획득은 사용권을 얻는 일입니다.
7. 카메라와 Handler가 삭제되면서 장치의 점유가 풀립니다.

## Factory 등록

Factory 등록은 Handler를 만들 수 있는 Object를 명단에 올리는 일입니다. 명단에 있다고 해서 담당할 장치를 찾았다는 뜻은 아닙니다.

누가 Handler를 만들 수 있는지가 먼저 정해지므로, 등록은 장치를 찾는 단계보다 앞에 있습니다.

1. Macro가 정적 Factory Object를 선언합니다. Macro는 컴파일하기 전에 정해진 코드로 바뀌는 C++의 이름이며, 여기에서 쓰는 것은 `REGISTER_PIPELINE_HANDLER`입니다.
2. Factory의 기반 Class는 Constructor에서 Factory를 등록하는 Function을 호출합니다. 이 Class의 이름은 `PipelineHandlerFactoryBase`입니다.
3. 등록 Function `registerType()`은 Factory를 목록 끝에 추가합니다.
4. 이 목록은 `factories()` Function이 돌려줍니다.

선언되는 Object의 타입은 `PipelineHandlerFactory`입니다.

나중에 Handler가 필요하면 Factory의 `create()` Function을 호출합니다. 이 Function은 내부의 `createInstance()`로 새 Handler를 만듭니다. 그리고 Factory 이름을 붙여 Shared Pointer로 돌려줍니다. Shared Pointer는 여러 곳에서 같은 Object를 함께 가리키며, 가리키는 곳이 남아 있으면 Object가 사라지지 않게 하는 C++의 도구입니다.

장치를 찾는 Function인 `match()`는 `create()` 단계에서 호출하지 않습니다.

Factory 목록은 Function 안의 정적 Variable이므로 처음 사용할 때 초기화됩니다. 소스 주석에 따르면 Media Link 순서에 의존하지 않고 초기화되게 하려는 것입니다.

장치 전용 처리를 Handler에 두는 구조는 공통 부분과 장치 전용 부분을 나누려는 설계 의도에 따른 것입니다.

다만 정적 Variable을 쓴다고 해서 Factory **사이의** 등록 순서까지 보장되지는 않습니다. Factory 이름이 겹치는지도 검사하지 않습니다.

### 자기 등록과 이름 조회를 거친 Handler 생성

등록한 Factory를 관리자가 나중에 조회하는 방법은 설정에 따라 다릅니다. 시도할 Handler의 이름과 순서를 적은 설정 값을 아래에서는 우선 목록이라고 부릅니다.

우선 목록이 있으면 목록의 이름으로 Factory를 조회합니다. 목록이 없으면 등록 순서대로 모든 Factory를 시도합니다. 아래 그림은 우선 목록이 있는 경로만 보여 줍니다.

```mermaid
flowchart TB
  v1["정적 Factory · 자기 등록 요청"]
  v2["등록 Function · Factory 목록에 추가"]
  v3["관리자 · 이름으로 Factory 조회"]
  v4["Factory · 새 Handler 생성"]
  v1 -->|"기반 Constructor 실행"| v2
  v2 -->|"이후 관리자 초기화, 우선 목록 있음"| v3
  v3 -->|"일치하는 이름 발견"| v4
```

## Factory 선택 순서

Factory 선택은 관리자가 어느 Factory를 어떤 순서로 시도할지 정하는 일입니다.

관리자의 초기화 Function은 `CameraManager::Private::init()`입니다. 이 Function은 먼저 `IPAManager` Object를 만듭니다. 이름에 있는 IPA는 화질 설정값을 계산하는 영상 처리 Algorithm Module을 뜻합니다.

이어서 열거기를 만들고 장치를 열거합니다. 열거기 생성이나 열거에 실패하면 오류 값 `-ENODEV`를 반환합니다.

성공하면 Factory를 선택하는 `createPipelineHandlers()` Function을 호출합니다. 그 뒤에 열거기의 신호를 같은 Function에 연결합니다. 신호는 연결해 둔 Function을 실행시키는 알림이며, 여기에서 연결하는 것은 `devicesAdded`입니다. 따라서 이 신호가 발생하면 Factory 선택부터 다시 수행합니다.

선택 방법은 우선 목록이 있는지에 따라 나뉩니다. 우선 목록에 해당하는 설정 값은 `pipelines_match_list`입니다.

- **값이 있으면** 목록 순서대로 이름에 맞는 Factory를 찾습니다. 찾는 Function은 `getFactoryByName()`입니다. 찾지 못한 이름은 건너뛰고, 목록을 마치면 반환합니다. 목록 밖의 Factory는 시도하지 않습니다.
- **값이 없으면** 등록 목록의 순서대로 모든 Factory를 시도합니다.

GlobalConfiguration은 사용자 설정 파일과 전역 후보를 순서대로 찾습니다. 비어 있지 않은 Environment Variable이 있으면 그 값으로 목록을 덮어씁니다. 파일이 없으면 다음 후보를 찾지만 열기나 해석 오류 또는 버전 불일치가 나면 탐색을 끝냅니다.

Factory를 하나 고르면 관리자는 매칭을 시도합니다. 매칭은 Handler가 자신이 맡을 장치를 찾아 카메라를 구성해 보는 단계입니다.

반복 매칭은 같은 Factory로 새 Handler를 만들어 매칭하는 일을 되풀이하는 것입니다. 매칭이 한 번 실패하면 반복이 끝나고, 다음 이름이나 다음 Factory로 넘어갑니다.

### 우선 목록 유무에 따른 시도 경로

반복 매칭이 끝나면 다음 이름이나 다음 Factory를 시도합니다. 목록이 있는 경로에서는 전체 Factory 경로로 돌아가지 않습니다.

```mermaid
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
  v4 -->|"남은 Factory 있음"| v3
  v4 -->|"남은 것 없음"| v6
  v5 -->|"남은 이름 있음"| v2
  v5 -->|"남은 이름 없음"| v6
```

매칭이 하나도 성공하지 않아도 `init()`은 0을 반환합니다.

## 새 Handler를 사용하는 반복 매칭

매칭을 수행하는 것은 Handler의 `match()` Function이며, 결과를 `true`나 `false`로 반환합니다.

관리자의 `pipelineFactoryMatch()` Function은 Factory 하나를 받아 매칭을 반복합니다. 반복할 때마다 **새 Handler를 만들고** 매칭을 시도합니다. `true`이면 한 번 더 시도하고, 첫 `false`에서 끝냅니다.

```
반복:
    Factory로 새 Handler 생성
    Handler의 match() 호출
    false이면 반복 종료
    true이면 성공을 기록하고 다시 시도
```

대표적인 흐름은 다음과 같습니다.

1. 첫 Handler가 장치를 점유하고 카메라를 등록한 뒤 `true`를 반환합니다.
2. 같은 Factory가 두 번째 Handler를 만듭니다.
3. 두 번째 Handler의 검색은 이미 점유한 장치를 건너뜁니다.
4. 남은 장치가 없으면 `false`가 되어 반복이 끝납니다.

반복하는 이유는 소스 주석에 적혀 있습니다. 같은 Pipeline의 장치가 여러 개이면 장치마다 Handler를 하나씩 만들어 처리하려는 것입니다.

### <a id="d1-fig-match-loop"></a>match() 반환값에 따른 재시도와 종료

반복 횟수의 상한은 없습니다.

match()가 true를 반환하면 새 Handler를 만들어 다시 시도하고 false에서 반복을 끝냅니다. 반복 횟수에는 상한이 없습니다.

```mermaid
flowchart TB
  v1["Factory · 새 Handler 생성"]
  v2["Handler · match 판정"]
  v3["관리자 · 성공 로그"]
  v4["관리자 · 반복 종료"]
  v1 -->|"호출"| v2
  v2 -->|"true"| v3
  v2 -->|"false"| v4
  v3 -->|"다시 시도"| v1
```

반복 횟수에는 상한이 없습니다. 따라서 계속 `true`를 반환하는 Handler가 있으면 반복이 끝나지 않습니다.

또한 첫 후보의 초기화가 실패하여 `false`가 되면 반복이 끝납니다. 뒤에 같은 종류의 장치가 있어도 이번 반복에서는 시도하지 않습니다.

## 장치 검색 조건

Handler의 match()가 사용하는 acquireMediaDevice()는 DeviceEnumerator::search()로 장치를 찾은 뒤 점유를 시도합니다. 검색할 때는 busy()로 이미 점유된 장치를 건너뛰고 DeviceMatch에 처음 일치하는 장치를 반환합니다. Driver 이름이 일치해야 합니다. 정확한 이름으로 지정한 각 entity도 이름이 일치하고 Device Node가 있어야 합니다. 검색 후보가 없거나 검색 후 점유에 실패하면 acquireMediaDevice()는 nullptr을 반환합니다.

`DeviceMatch::match()`는 아래 순서로 판정합니다.

1. Driver 이름이 다르면 `false`입니다.
2. 지정한 정확한 이름마다 Device Node가 있는 entity를 찾습니다. 이름은 같지만 Node가 없는 entity는 건너뛰고 계속 찾습니다.
3. Regular Expression마다 entity를 차례로 검사합니다. 이름의 일부만 맞아도 일치로 봅니다.
4. 모두 통과하면 `true`입니다.

### 점유·Driver·entity 검사 분기

후보가 더 없으면 검색 결과는 nullptr입니다.

```mermaid
flowchart TB
  v1["열거기 · 점유 확인"]
  v2["DeviceMatch · Driver 비교"]
  v3["DeviceMatch · entity 검사"]
  v4["열거기 · 장치 반환"]
  v5["열거기 · 다음 후보"]
  v1 -->|"비점유"| v2
  v1 -->|"점유"| v5
  v2 -->|"일치"| v3
  v2 -->|"불일치"| v5
  v3 -->|"충족"| v4
  v3 -->|"미충족"| v5
```

entity 조건이 하나도 없으면 Driver 이름만 같아도 통과합니다.

Regular Expression 검사는 정확한 이름 검사와 규칙이 다릅니다. 이름이 Regular Expression에 맞고 Device Node도 있는 entity를 찾은 것을 여기에서는 유효한 일치라고 부릅니다. Regular Expression마다 다음 규칙이 적용됩니다.

- 유효한 일치를 찾기 전에 나온 Node 없는 entity는 건너뜁니다.
- 끝까지 유효한 일치가 없으면 `false`입니다.
- 유효한 일치를 찾은 뒤에 이름이 맞는 entity가 또 나오면 중복 일치 오류가 되어 `false`입니다.

마지막 규칙은 두 번째 entity에 Node가 없어도 적용됩니다. 이미 유효한 일치를 찾았는지를 **Node 검사보다 먼저** 확인하기 때문입니다. 따라서 일치하는 entity의 구성이 같아도 순서에 따라 결과가 다를 수 있습니다.

| Regular Expression에 일치하는 entity의 순서 | 이 Regular Expression 검사의 결과 |
| --- | --- |
| Node 없음, Node 있음 | 통과 |
| Node 있음, Node 없음 | 중복 일치 오류로 실패 |
| Node 없음만 있음 | 유효한 일치가 없어 실패 |
| Node 있음, Node 있음 | 중복 일치 오류로 실패 |

## 장치 점유와 Process 잠금

점유와 잠금은 이름이 비슷하지만 서로 다른 단계입니다. 점유는 매칭 중에 장치를 쓰고 있다는 표시를 남기는 일입니다. 잠금은 카메라를 획득할 때 다른 Process의 사용을 막는 일입니다. Process는 실행 중인 프로그램 하나입니다.

점유를 맡는 Function은 `MediaDevice::acquire()`입니다. 이 Function은 장치를 열고 Object에 점유 표시를 남깁니다.

잠금을 맡는 Function은 `MediaDevice::lock()`입니다. 이 Function은 Process 사이의 잠금을 겁니다. 이때 파일이나 장치에 잠금을 걸거나 푸는 `lockf` Function을 사용합니다.

### 매칭 중의 장치 점유

`acquireMediaDevice()`는 검색으로 찾은 장치를 점유합니다. 점유에 성공한 장치만 Handler의 장치 목록에 보관합니다. Handler가 소멸할 때에는 Destructor가 장치의 `release()`를 호출하여 점유를 풉니다.

### 카메라 획득 중의 잠금

잠금은 카메라를 사용하는 동안 다른 libcamera Process의 사용을 막으려는 것입니다. 같은 방식을 따르는 참여자 사이에서 유효합니다.

Application이 `Camera::acquire()`를 호출하면 이 Function은 `PipelineHandler::acquire()`를 호출합니다. Handler는 자신을 사용 중인 횟수를 `useCount_`에 기록합니다. 잠금 다음에는 카메라별 준비를 하는 `acquireDevice()` Function을 호출합니다.

```
useCount_가 0이면 Handler의 모든 장치 잠금
    하나라도 실패하면 잠금을 풀고 false 반환
acquireDevice()로 카메라별 준비
    성공하면 useCount_ 증가
```

`acquireDevice()`가 실패하면 `useCount_`는 늘어나지 않습니다. 첫 사용에서 실패하면 잠금을 풀고, 이미 사용 중이면 잠금을 유지합니다.

### 사용 횟수에 따른 잠금과 카메라 준비

첫 사용에서 실패하면 잠금을 풀고, 이미 사용 중이면 기존 잠금을 유지합니다.

```mermaid
flowchart TB
  v1["Handler · 사용 수 확인"]
  v2["Handler · 장치 잠금"]
  v3["Handler · acquireDevice"]
  v4["Handler · 사용 수 증가"]
  v5["Handler · 실패 반환"]
  v1 -->|"첫 사용"| v2
  v1 -->|"사용 중"| v3
  v2 -->|"성공"| v3
  v2 -->|"실패"| v5
  v3 -->|"성공"| v4
  v3 -->|"실패"| v5
```

### 마지막 사용 해제에 따른 잠금 해제

Application이 `Camera::release()`를 호출하면, 획득한 카메라에 한해 `PipelineHandler::release()`가 실행됩니다. `useCount_`가 1이던 마지막 해제에서만 잠금을 풉니다. 이때에도 점유는 유지합니다.

### 잠금 확인과 실패 반환값의 한계

점유 표시를 읽는 `busy()`는 잠금을 확인하지 않습니다. 따라서 장치 검색은 다른 Process의 잠금을 검사하지 않습니다.

`acquireMediaDevice()`는 검색에 실패해도, 점유에 실패해도 `nullptr`을 반환합니다. 점유에 실패하면 다음 후보를 다시 찾지 않습니다.

실행 중인 카메라에서는 `Camera::release()`가 `-EBUSY`를 반환합니다.

`Camera::acquire()`가 반환하는 `-EBUSY`는 원인을 확정하지 않습니다. 카메라 상태 검사에 걸렸거나 `acquireDevice()`가 실패해도 같은 값이 나올 수 있습니다.

## RkISP1의 매칭 성공 조건

`PipelineHandlerRkISP1`은 RkISP1 장치를 맡는 Handler입니다. 이 Handler의 `match()`는 장치를 찾는 것만으로는 `true`를 반환하지 않으며, 카메라를 하나 이상 만들어야 합니다.

아래 내용에 필요한 용어는 다음과 같습니다.

- ISP는 이미지 Sensor의 원시 데이터를 사용할 수 있는 영상으로 바꾸는 처리 장치입니다.
- stats는 ISP가 만든 영상 통계를 받는 Device Node입니다.
- params는 ISP에 처리 설정값을 전달하는 Device Node입니다.
- Main Path와 Self Path는 RkISP1 ISP의 두 출력 경로입니다.
- Sensor는 빛을 받아 영상 데이터를 내보내는 부품입니다.

순서 2의 Hardware Revision은 Hardware의 버전을 나타내는 값입니다.

| 순서 | 조건 | 결과 |
| --- | --- | --- |
| 1 | 필수 entity를 갖춘 RkISP1 장치를 점유하지 못합니다. | `false` |
| 2 | Hardware Revision이 없습니다. | 오류 로그 후 `false` |
| 3 | ISP, stats, params Node 열기 또는 Main Path 초기화에 실패합니다. | `false` |
| 4 | Self Path가 있는데 초기화에 실패합니다. | `false` |
| 5 | Sensor entity마다 `createCamera()`를 호출합니다. | 하나라도 0이면 `true` |

표의 마지막 Function `createCamera()`는 Sensor 하나에 대한 카메라를 만듭니다. 끝까지 성공하면 Sensor의 ID를 가진 `Camera`를 만듭니다. ID는 대상을 구별하는 이름이나 번호입니다. 그다음에 카메라를 등록하는 `registerCamera()` Function을 호출하고 0을 반환합니다.

### 공통 초기화와 Sensor별 생성 결과

공통 초기화에는 Hardware Revision 확인, Node 열기, 경로 초기화가 포함됩니다.

```mermaid
flowchart TB
  v1["RkISP1 · 장치 점유"]
  v2["RkISP1 · 공통 초기화"]
  v3["RkISP1 · Sensor별 생성"]
  v4["RkISP1 · true 반환"]
  v5["RkISP1 · false 반환"]
  v1 -->|"성공"| v2
  v1 -->|"실패"| v5
  v2 -->|"성공"| v3
  v2 -->|"실패"| v5
  v3 -->|"하나 이상"| v4
  v3 -->|"성공 없음"| v5
```

Self Path가 **없는 것**은 실패가 아닙니다. 영상의 휘어짐을 바로잡는 Hardware인 DW100도 필수 조건이 아닙니다.

`createCamera()`는 다음 중 하나가 실패하면 0이 아닌 값을 반환합니다.

- Sensor까지의 경로 초기화
- Sensor Object 생성
- IPA 로딩

반면 실패해도 카메라 생성을 계속하는 조회가 있습니다. `createCamera()`는 지원하는 Params Block이 무엇인지 조회합니다. Params Block은 ISP에 전달하는 처리 설정값을 기능별로 나눈 묶음입니다. 이 조회에 실패하면 오류 로그를 남기고, 기본값을 사용하여 카메라 생성을 계속합니다.

Sensor 두 개 중 하나만 성공해도 `true`입니다. Sensor entity가 없거나 모두 실패하면 `false`입니다. 장치를 점유한 뒤에 `false`가 되면 Handler가 소멸하면서 장치를 반환합니다.

`match()`의 주석은 실패할 때 직접 해제하는 방법을 허용하는 듯 적혀 있습니다. 반면 `acquireMediaDevice()`의 주석은 직접 해제하지 말라고 적혀 있습니다. RkISP1은 해제를 Destructor에 맡깁니다.

## <a id="d1-duplicate-camera-id"></a>카메라 등록과 중복 ID

카메라 등록은 Handler가 만든 카메라를 Handler와 관리자의 목록에 올리는 일입니다. Handler의 `registerCamera()` Function은 다음 순서로 동작합니다.

1. Handler의 목록에 카메라의 Weak Reference를 추가합니다. Weak Reference는 대상을 가리키지만 대상의 수명은 연장하지 않는 참조입니다.
2. Handler가 점유한 장치가 있으면 Video Node의 장치 번호를 모읍니다. Video Node는 프로그램이 영상 데이터를 주고받을 때 여는 Device Node입니다. 여기에서는 영상을 받아 내는 Video Node의 장치 번호를 모읍니다. 모은 번호는 카메라의 `SystemDevices` 속성에 넣습니다.
3. 관리자에 카메라를 추가하는 `addCamera()` Function을 호출합니다.

점유한 장치가 없는 가상 Handler는 2번 단계를 건너뜁니다.

`addCamera()`는 관리자 Thread에서 목록을 보호하는 Mutex를 잡고 카메라 ID를 비교합니다. 새 ID면 카메라를 목록에 저장합니다. 그 뒤에 Mutex를 풀고 `cameraAdded` Signal을 냅니다.

### ID 판정과 결과 없는 반환

두 분기 모두 Handler에 결과를 알리지 않습니다.

```mermaid
flowchart TB
  v1["관리자 · ID 비교"]
  v2["관리자 · 저장과 신호"]
  v3["관리자 · 오류 로그"]
  v4["Handler · 결과 모른 채 진행"]
  v1 -->|"새 ID"| v2
  v1 -->|"중복"| v3
  v2 -->|"반환"| v4
  v3 -->|"반환"| v4
```

### 중복 카메라의 저장 거절과 성공 오인

ID가 중복이면 `addCamera()`는 오류 로그만 남기고 반환합니다.

```mermaid
flowchart TB
  v1["Handler · 카메라 등록 호출"]
  v2["관리자 · 저장 없이 반환"]
  v1 -->|"목록에서 같은 ID 발견"| v2
```

이 Function의 반환형은 `void`이므로 Handler는 거절 사실을 알 수 없습니다. 거절되어도 `createCamera()`는 0을 반환하고 `match()`는 `true`가 될 수 있습니다.

거절된 카메라는 관리자 Thread에서 만든 것입니다. 따라서 마지막 참조가 사라지면 삭제를 뒤로 미루지 않고 바로 삭제되며, 카메라가 가진 Handler 참조도 함께 풀립니다.

한 Handler의 카메라가 모두 거절되면 그 Handler를 참조하는 카메라가 없어집니다. 그러면 반복 한 회가 끝날 때 장치를 반환하고, 다음 Handler가 같은 장치를 다시 점유할 수 있습니다.

이 경우에는 같은 과정이 끝없이 반복될 가능성이 있습니다. 다만 파생 Handler가 다른 강한 참조를 보관하면 결과가 달라질 수 있습니다. 강한 참조는 대상이 살아 있게 유지하는 참조입니다.

## Object 수명과 지연 삭제

Object 수명은 Handler를 누가 살려 두는지에 따라 정해집니다. 강한 참조는 대상이 살아 있게 유지하고, Weak Reference는 유지하지 않습니다.

| 소유자 | 대상 | 참조 종류 |
| --- | --- | --- |
| `pipelineFactoryMatch()`의 지역 Variable | Handler | 강한 참조, 반복 한 회 동안 |
| `CameraManager::Private` | `Camera` | 강한 참조 |
| Application | `Camera` | 보관한 Shared Pointer는 강한 참조 |
| `Camera::Private` | Handler | 강한 참조 |
| Handler | `Camera` | Weak Reference |
| Handler | 점유한 `MediaDevice` | 강한 참조 |
| 열거기 | `MediaDevice` | 강한 참조 |

Handler가 카메라를 Weak Reference로 기록하므로 둘 사이에 순환 소유가 생기지 않습니다. 마지막 카메라가 삭제되어 Handler의 마지막 참조가 사라지면, Handler의 Destructor가 점유를 해제합니다.

`Camera`의 삭제자는 현재 Thread를 확인합니다. 카메라의 소속 Thread면 바로 삭제합니다. 아니면 `deleteLater()`를 사용하여, 소속 Thread가 나중에 삭제하도록 요청합니다. 이 방식이 지연 삭제입니다.

### Thread에 따른 삭제와 Handler 참조 해제

다른 카메라가 같은 Handler를 붙잡고 있으면 장치는 반환되지 않습니다.

```mermaid
flowchart TB
  v1["삭제자 · Thread 확인"]
  v2["삭제자 · 즉시 삭제"]
  v3["삭제자 · 삭제 예약"]
  v4["Camera · Handler 참조 해제"]
  v5["Handler · 장치 반환"]
  v1 -->|"같음"| v2
  v1 -->|"다름"| v3
  v2 -->|"삭제"| v4
  v3 -->|"예약 처리"| v4
  v4 -->|"마지막이면"| v5
```

### 관리자 정지에서 장치 반환까지의 참조 해제

관리자를 정리하는 `cleanup()` Function은 다음 순서로 동작합니다.

1. `devicesAdded` 연결을 끊습니다.
2. 카메라 목록을 비웁니다.
3. 밀린 지연 삭제를 처리합니다.
4. 열거기를 해제합니다.

소스 주석에 따르면, 열거기가 Media Device를 삭제하기 전에 카메라가 모두 삭제되게 하려는 순서입니다. 이 시점에는 Event Loop가 돌지 않으므로 지연 삭제를 직접 처리해야 합니다. Event Loop는 Thread가 도착한 이벤트와 Message를 차례로 꺼내 처리하는 반복 작업입니다.

```mermaid
flowchart TB
  v1["Handler · 장치 점유"]
  v2["관리자 · 카메라 참조 해제"]
  v3["Camera 삭제자 · Camera 삭제"]
  v4["Handler · Handler 소멸"]
  v5["Handler · 점유한 장치 반환"]
  v1 -->|"카메라 등록 후 관리자 정지"| v2
  v2 -->|"강한 참조가 남지 않음"| v3
  v3 -->|"Handler의 마지막 강한 참조 소멸"| v4
  v4 -->|"점유 장치 목록 정리"| v5
```

관리자와 Application은 Camera를, Camera는 Handler를, Handler는 점유한 장치를 강하게 참조합니다. Handler는 Camera를 약하게 참조합니다. Application의 Camera 참조가 남으면 관리자를 정지해도 삭제와 장치 반환이 미뤄집니다.

외부 참조가 남은 카메라는 이 절차로도 삭제되지 않습니다.

장치가 분리되면 Handler의 disconnect()가 등록된 카메라들에 장치 분리를 알립니다.

## 중복 ID·장치 초기화·Hotplug 시험 범위

테스트가 있다는 것과 위험을 검증했다는 것은 서로 다릅니다. 아래 표는 테스트마다 확인하는 범위를 구분합니다.

표에 나오는 vimc는 실제 카메라 없이 시험하는 데 쓰는 가상 미디어 Driver입니다. Hotplug는 시스템이 동작하는 중에 장치를 연결하거나 분리하는 것입니다.

| 테스트 | 확인하는 것 | 확인하지 않는 것 |
| --- | --- | --- |
| `CameraIdTest` | 같은 ID를 1회와 3회 등록해도 카메라가 한 대입니다. | 장치 점유, `SystemDevices`, 실제 장치의 재점유 |
| `MediaDeviceTest`의 초기화 | 열거와 vimc 검색 | 초기화 코드 범위의 점유, 잠금, 해제 |
| `HotplugTest` | 분리와 재연결 신호의 도착 | Handler 소멸, 장치 반환 |

추가할 테스트로는 다음 세 가지를 권합니다.

- Regular Expression의 entity 순서
- 잠금 경합
- 장치를 가진 Handler의 중복 ID

`CameraIdTest`의 가짜 Handler는 Media Device를 쓰지 않고, 요청 횟수에 이르면 `false`를 반환합니다. 따라서 이 테스트의 결과는 무한 반복 가능성을 반증하지 않습니다.

`HotplugTest`로 검증하려면 uvcvideo Driver와 Root Privileges가 필요합니다. Root Privileges는 Linux에서 시스템의 모든 설정과 장치를 바꿀 수 있는 최고 관리자 권한입니다.

## 중복 ID 처리 변경의 영향과 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | Handler는 카메라를 약하게 참조하므로 순환 소유가 생기지 않고, Handler의 마지막 참조가 사라지면 Destructor가 장치 점유를 해제합니다. |
| 처음 열 코드 | `pipelineFactoryMatch()`에서 `match()`의 반복 조건을 확인한 뒤, `registerCamera()`와 `addCamera()`의 중복 ID 처리를 이어서 열어 주십시오. |
| 변경 예시 | 등록이 모두 거절되면 `match()`가 `false`를 반환해야 한다는 요구라면, `void`인 등록 결과를 `addCamera()`에서 `createCamera()`까지 전달할 방법을 점검해 주십시오. |
| 영향 범위 | 등록 Function의 반환형을 바꾸면 다른 Handler의 호출부도 점검해야 하며, `false`로 반복이 끝나면 같은 종류의 뒤쪽 장치는 그 반복에서 시도되지 않습니다. |
| 회귀 시험 | 시험 제안으로, Media Device를 점유하는 가짜 Handler에 중복 ID를 주고 `match()` 호출이 유한하게 끝나며 장치 점유가 해제되는지 확인합니다. |

[해당 절부터 읽기](#d1-duplicate-camera-id)
