# 카메라 발견과 핸들러 선택

미리보기를 시작하려는데 프로그램은 정상적으로 시작됐어도 고를 카메라가 없을 수 있습니다. 시작 성공은 최초 장치 조사와 초기화가 끝났다는 뜻이지, 촬영할 카메라를 반드시 찾았거나 모든 장치가 준비됐다는 뜻은 아닙니다. 카메라 관리자는 장치를 찾아 목록을 마련하고, 장치별 처리를 맡은 객체와 함께 앱이 촬영할 대상을 준비합니다.

[카메라 발견부터 촬영 시작까지](index.md#fig-discovery) · [발견과 등록의 책임](#map-participants)
{: .chapter-route}

## 시작 성공과 빈 목록 {#normal-flow}

`CameraManager::start()`는 카메라를 찾고 목록을 준비하는 관리자를 시작합니다. `Camera::start()`는 앱이 고르고 획득한 개별 카메라에서 촬영을 시작합니다. 두 단계가 나뉘어 있으므로 관리자가 시작되어도 카메라를 찾거나 획득하고 촬영을 시작했는지는 각각 확인해야 합니다.

첫 프레임을 받으려면 앱은 카메라를 획득한 뒤 출력 설정을 검증하고 적용합니다. 이어서 영상이 담길 버퍼를 준비하고 촬영 한 건을 나타내는 Request를 만들어 버퍼를 연결합니다. `Camera::start()`가 성공하면 Request를 제출하고 완료 신호로 결과를 받습니다. 준비 순서는 `CameraSession::start()`와 `CameraSession::startCapture()`에서 확인합니다.

`CameraManager::start()`는 장치 조사와 초기화를 맡은 전용 관리 스레드의 결과를 기다립니다. 장치를 조사해 모으는 탐색기를 만들지 못하거나 장치 조사에 실패하면 오류를 반환하지만, 카메라를 하나도 만들지 못한 매칭 자체는 시작 실패가 아닙니다.

장치 종류별 처리를 맡는 파이프라인 핸들러는 담당 장치를 찾으면 앱이 사용할 Camera를 만들어 관리자에 등록합니다. 목록이 비었다면 `CameraManager::start()`에서 시작해 핸들러의 `match()`와 등록을 살펴보십시오. 빈 목록만으로는 장치가 없었는지, 아직 준비 중인지, 매칭이 실패했는지 구분할 수 없습니다.

### 발견과 등록의 책임 {#map-participants}

~~~mermaid
flowchart TB
  v1["핸들러"]
  v2["Camera"]
  v3["CameraManager"]
  v4["탐색기"]
  v1 -->|"생성한다"| v2
  v1 -->|"카메라를 등록한다"| v3
  v3 -->|"장치 탐색을 맡긴다"| v4
~~~

## 팩토리 선택과 장치 점유 {#match-loop}

핸들러를 만드는 팩토리는 등록돼 있어도 실제 장치를 찾았다는 뜻은 아닙니다. 관리자는 `pipelines_match_list`가 있으면 그 이름과 순서로 팩토리를 고르고, 없으면 등록된 팩토리를 차례로 시도합니다. 지정한 이름을 찾지 못하면 건너뛰며 목록 밖의 팩토리는 시도하지 않습니다.

`pipelineFactoryMatch()`는 시도할 때마다 새 핸들러를 만들어 `match()`를 호출합니다. `true`면 다시 시도하고 `false`면 그 팩토리의 반복을 끝냅니다. 장치를 맡았다는 표시인 점유가 있으면 다음 검색은 그 장치를 건너뛰지만, UVC 후보의 초기화 실패로 `false`가 나오면 뒤의 후보도 이번 반복에서는 시도하지 않습니다.

### match() 반환값에 따른 재시도와 종료 {#fig-match-loop}

~~~mermaid
flowchart TB
  v1["팩토리 · 새 핸들러 생성"]
  v2["핸들러 · match 판정"]
  v3["관리자 · 성공 로그"]
  v4["관리자 · 반복 종료"]
  v1 -->|"호출"| v2
  v2 -->|"true"| v3
  v2 -->|"false"| v4
  v3 -->|"다시 시도"| v1
~~~

[PipelineHandler 등록과 구현](pipeline-factory-handler-lifetime-vendors.md#vendor-registration)

## 등록 시점과 중복 ID {#startup-notification-order}

핸들러의 `registerCamera()`는 관리 스레드에서 `addCamera()`를 호출합니다. 처음 매칭에서 등록된 카메라는 `start()`가 반환되기 전에 목록에 들어가고, `cameras()`는 잠금으로 보호된 현재 목록의 복사본을 돌려줍니다. 이 조회가 장치 검색을 다시 시작하지는 않습니다.

카메라를 구별하는 ID가 이미 있으면 `addCamera()`는 오류를 남기고 새 카메라를 넣지 않지만, 등록 거절을 핸들러에 반환하지 않습니다. 따라서 `match()`가 `true`여도 등록 성공을 뜻하지 않으며, 모든 등록이 거절되고 다른 강한 참조도 없다면 장치가 반환되어 같은 장치를 반복 시도할 수 있습니다.

늦게 준비된 장치는 나중에 다시 매칭될 수 있으므로 추가를 놓치지 않아야 하는 앱은 cameraAdded에도 연결해야 합니다. 이 알림에서 호출되는 함수는 오래 막히는 작업을 피해야 합니다.

### 호출 스레드와 관리 스레드의 통지 관계 {#view-startup-notification-order}

~~~mermaid
flowchart TB
  v1["호출 스레드 · 관리 스레드 시작"]
  v2["관리 스레드 · 초기화 완료 통지"]
  v1 -->|"초기화 종료와 결과 게시"| v2
~~~

## 앱의 획득과 반환 {#ownership-release-duty}

목록에서 카메라를 찾은 뒤에도 앱은 `acquire()`로 사용권을 얻어야 합니다. CameraSession은 먼저 번호나 ID로 객체를 찾고, 찾은 경우에만 획득합니다. 따라서 선택 실패와 획득 실패는 서로 다르며 목록의 번호도 장치 추가나 제거 뒤에는 다른 카메라를 가리킬 수 있습니다.

매칭 중 `MediaDevice::acquire()`가 남기는 점유는 다른 핸들러의 검색에서 장치를 제외합니다. 반면 카메라 획득 때 핸들러는 첫 사용자에 대해 `MediaDevice::lock()`으로 장치를 잠그고, 준비가 실패하면 잠금을 되돌립니다. 한 카메라를 획득하면 같은 핸들러에 속한 다른 카메라도 다른 libcamera 인스턴스에서 획득하지 못할 수 있으며, 이 제한은 그 핸들러의 모든 카메라를 반환할 때까지 유지됩니다. 획득의 `-EBUSY`는 상태 거절이나 핸들러 준비 실패에도 쓰이므로 원인을 하나로 확정하지 못합니다.

획득한 카메라로 제출한 Request는 완료 신호로 앱에 돌아옵니다. 촬영을 마치고 카메라가 실행 중이면 `Camera::stop()`을 호출해 0이 반환됐는지 확인합니다. 중지에 실패하면 반환 단계로 넘어가지 않습니다. 중지에 성공하면 `release()`를 호출하고 그 반환값도 확인합니다. 모든 카메라를 반환한 다음 `CameraManager::stop()`을 호출합니다. 흐름을 더 살펴보려면 CameraSession의 선택과 `acquire()` 다음으로 Request 제출과 완료 처리를 확인하십시오.

### 상태 검사와 핸들러의 장치 획득 {#fig-ownership-release-duty}

~~~mermaid
flowchart TB
  v1["04 Camera · 연결·상태 검사"]
  v2["05 PipelineHandler · 미디어 장치 잠금"]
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
~~~

[촬영 용도에서 설정 후보까지](stream-candidates-pipeline-limits-developers.md#dev-basic-parts)
