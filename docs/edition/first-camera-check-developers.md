# CameraManager 목록 생성과 획득 실패 경로

`Failed to create camera session`이 보인다는 이유로 획득 코드의 수정을 요청받을 수 있습니다. 이 문구만으로는 선택, 획득, 설정 중 어느 단계에서 실패했는지 알 수 없습니다.

## 코드를 바꾸기 전에 {#reader-guide}

| 확인할 것 | 이 장에서 볼 내용 |
|---|---|
| 책임을 나눈 효과 | 카메라 객체를 고르는 단계와 고른 객체를 획득하는 단계가 나뉘어 있어, 서로 다른 실패 메시지로 멈춘 구간을 좁힐 수 있습니다. |
| 처음 열 코드 | `CameraSession`에서 번호나 ID로 객체를 고른 뒤 `acquire()`를 호출하는 순서를 먼저 확인해 주십시오. |
| 변경 예시 | 획득 실패 메시지에 오류 번호를 추가해 달라는 요구라면, `Failed to acquire camera …`를 출력하는 곳에서 `acquire()`의 반환값을 함께 남기는지 점검해 주십시오. |
| 영향 범위 | 오류 번호를 출력해도 `-EBUSY`는 상태 거절과 handler의 획득 실패에 모두 쓰이므로, 앞뒤의 원인 로그를 계속 함께 확인해야 합니다. |
| 회귀 시험 | 시험 제안으로, 빈 목록에서 `cam -c 1`을 실행하면 `Camera 1 not found`가 나오고, 획득이 거절되는 조건에서는 실패 메시지에 반환값이 함께 나오는지 확인합니다. |

[해당 절부터 읽기](#selection-acquire-fork)

## 빈 스냅샷의 생성 경로 {#empty-snapshot-path}

`cam -l`의 빈 목록은 `cameras()`가 빈 벡터를 돌려주었다는 뜻입니다. 이 함수는 장치를 새로 찾지 않고, 잠금을 잡은 채 **현재 목록을 복사**하기만 합니다.



### 빈 카메라 목록의 출력 경로 {#view-empty-snapshot-path}

~~~mermaid
flowchart TB
  v1["CamApp · 카메라 관리자 시작"]
  v2["CamApp · 목록 머리말 출력"]
  v3["CameraManager · 현재 카메라 목록 복사"]
  v4["CamApp · 빈 목록 순회 종료"]
  v1 -->|"시작 성공 및 목록 옵션 지정"| v2
  v2 -->|"머리말 출력 후 목록 조회"| v3
  v3 -->|"복사본에 항목 없음"| v4
~~~

항목이 없으면 반복문이 한 번도 돌지 않으므로 머리말만 남습니다. `start()`가 실패하면 `run()`까지 가지 않고 오류를 출력합니다.

`start()`가 성공했는데도 목록이 빌 수 있는 이유는 초기화의 성공 조건에 있습니다. `init()`은 탐색기를 만들지 못하거나 `enumerate()`가 실패하면 `-ENODEV`를 반환합니다. 반면 handler를 매칭하는 `createPipelineHandlers()`는 반환값이 없어서, 카메라를 하나도 만들지 못해도 `init()`은 0을 반환합니다.

| 가능한 분기 | 목록에 나타나는 결과 |
|---|---|
| 맞는 장치가 없거나 읽지 못해 건너뜁니다. | handler가 매칭할 대상이 없습니다. |
| udev 탐색에서 장치가 의존 노드를 기다립니다. | 조회한 시점에는 아직 없고, 나중에 추가될 수 있습니다. |
| 설정한 handler 목록에 필요한 이름이 없습니다. | 그 handler를 시도하지 않습니다. |
| `match()`가 `false`를 반환합니다. | 그 시도에서는 카메라가 만들어지지 않습니다. |
| 조회하기 전에 카메라가 제거됩니다. | 복사본에 포함되지 않습니다. |

이 표는 원인의 전부가 아닙니다. 빈 목록 하나로는 어느 분기였는지 알 수 없습니다.

UVC handler에는 주의할 점이 하나 더 있습니다. 후보 장치의 초기화가 실패해 `match()`가 `false`를 반환하면 `uvcvideo` factory의 반복이 끝납니다. 따라서 그 호출에서는 뒤에 있는 UVC 후보를 시도하지 않습니다.

### 빈 목록까지의 경계 {#fig-empty-snapshot-path}

시작에 성공해도 등록된 카메라가 없으면 목록은 비어 있습니다. 이 그림은 코드 경로이며, 실측 실행에서 어느 원인으로 비었는지는 나타내지 않습니다.

~~~mermaid
flowchart TB
  v1["01 CamApp 호출 스레드 · start#40;#41; 호출"]
  v2["02 CamApp 호출 스레드 · 대기 시작"]
  v3["03 manager 스레드 · 탐색기 생성·장치 열거"]
  v4["07 CamApp 호출 스레드 · 대기 종료·status#95; 읽기"]
  v5["04 manager 스레드 · match#40;#41; 반복 시도"]
  v6["06 manager 스레드 · 결과 설정·잠금 해제 후 통지"]
  v1 -->|"호출 스레드의 대기"| v2
  v1 -->|"manager 스레드 시작"| v3
  v2 -->|"조건 확인"| v4
  v3 -->|"열거 성공, factory 있음"| v5
  v3 -->|"열거 실패 또는 factory 없음"| v6
~~~

~~~mermaid
flowchart TB
  v1["04 manager 스레드 · match#40;#41; 반복 시도"]
  v2["05 pipeline handler · 카메라 목록 등록"]
  v3["06 manager 스레드 · 결과 설정·잠금 해제 후 통지"]
  v1 -->|"카메라 등록#40;선택#41;"| v2
  v1 -->|"등록 없이 반환, 다음 시도 있음"| v1
  v1 -->|"false, 남은 factory 없음#40;등록 없음 가능#41;"| v3
  v2 -->|"추가 등록"| v2
  v2 -->|"match#40;#41; 반환, 다음 시도 있음"| v1
  v2 -->|"false, 남은 factory 없음"| v3
~~~

~~~mermaid
flowchart TB
  v1["06 manager 스레드 · 결과 설정·잠금 해제 후 통지"]
  v2["07 CamApp 호출 스레드 · 대기 종료·status#95; 읽기"]
  v3["08 manager 스레드 · 통지·cleanup#40;#41; 후 종료"]
  v4["14 manager 스레드 · 통지 후 exec#40;#41; 처리"]
  v5["09 CamApp 호출 스레드 · exit#40;#41;·wait#40;#41; 호출"]
  v6["11 CamApp 호출 스레드 · 목록 머리말 출력"]
  v7["15 CamApp 호출 스레드 · stop#40;#41;에서 exit#40;#41;·wait#40;#41;"]
  v1 -->|"완료 조건 충족"| v2
  v1 -->|"초기화 실패"| v3
  v1 -->|"초기화 성공"| v4
  v2 -->|"status 음수"| v5
  v2 -->|"성공, -l 지정"| v6
  v2 -->|"성공, -l 미지정#40;run#40;#41;의 나머지 처리 후#41;"| v7
~~~

~~~mermaid
flowchart TB
  v1["08 manager 스레드 · 통지·cleanup#40;#41; 후 종료"]
  v2["09 CamApp 호출 스레드 · exit#40;#41;·wait#40;#41; 호출"]
  v3["10 CamApp 호출 스레드 · 오류 출력·실패 종료"]
  v1 -->|"manager 스레드 종료"| v3
  v2 -->|"대기 완료 후 반환"| v3
~~~

~~~mermaid
flowchart TB
  v1["11 CamApp 호출 스레드 · 목록 머리말 출력"]
  v2["12 CamApp 호출 스레드 · cameras#40;#41; 복사본 받기"]
  v3["13 CamApp 호출 스레드 · 항목별 번호·이름 출력"]
  v4["15 CamApp 호출 스레드 · stop#40;#41;에서 exit#40;#41;·wait#40;#41;"]
  v1 -->|"목록 요청"| v2
  v2 -->|"복사본 반복"| v3
  v3 -->|"run#40;#41;의 나머지 처리 후"| v4
~~~

~~~mermaid
flowchart TB
  v1["14 manager 스레드 · 통지 후 exec#40;#41; 처리"]
  v2["15 CamApp 호출 스레드 · stop#40;#41;에서 exit#40;#41;·wait#40;#41;"]
  v3["16 manager 스레드 · exec#40;#41;·cleanup#40;#41; 후 종료"]
  v1 -->|"exec#40;#41; 종료"| v3
  v2 -->|"종료 요청"| v3
~~~

## 초기화 통지와 조회 시점 {#startup-notification-order}

`start()`를 호출한 스레드와 장치를 초기화하는 manager 스레드는 서로 다릅니다. 호출 스레드가 너무 일찍 목록을 읽지 않도록 `start()`는 **초기화 완료 통지를 기다립니다.**



### 초기화 완료 통지 {#view-startup-notification-order}

~~~mermaid
flowchart TB
  v1["호출 스레드 · 관리 스레드 시작"]
  v2["관리 스레드 · 초기화 완료 통지"]
  v1 -->|"초기화 종료와 결과 게시"| v2
~~~

통지가 대기보다 먼저 일어나도 문제가 되지 않습니다. 대기하는 쪽은 통지 자체가 아니라 `initialized_` 값을 조건으로 확인하며, 이 값은 `mutex_`로 보호됩니다.

`registerCamera()`는 manager 스레드에서 `addCamera()`를 바로 호출합니다. 따라서 최초 매칭 중에 등록에 성공한 카메라는 `start()`가 반환하기 전에 목록에 들어갑니다. 중복 ID는 예외이며, 오류를 남기고 목록에 넣지 않습니다.

다만 `start()`의 성공이 '모든 장치가 준비되었다'는 뜻은 아닙니다. 늦게 준비된 장치는 이후에 manager 스레드에서 다시 매칭될 수 있습니다. 그러므로 장치 추가를 놓치지 않아야 하는 프로그램은 `cameraAdded` 통지도 고려해야 합니다. 이 통지를 처리하는 코드에서는 오래 막히는 작업을 하지 않아야 합니다.

## 등록된 handler와 빈 목록 {#registered-handler-paradox}

DEBUG 로그에는 handler 이름이 두 개 보였는데 카메라는 한 대도 없었습니다.

```text
Found registered pipeline handler 'uvcvideo'
Found registered pipeline handler 'vimc'
Available cameras:
```

모순이 아닙니다. `Found registered`는 **시도할 수 있는 factory를 찾았다**는 기록이며, `match()`를 호출하기 전에 남습니다. 이 문구는 선호 handler 목록이 설정되지 않은 경로에서 출력됩니다.



### 팩토리 발견과 카메라 등록의 구분 {#view-registered-handler-paradox}

~~~mermaid
flowchart TB
  v1["CameraManager · 등록된 UVC 팩토리 발견"]
  v2["UVC 핸들러 · 장치 확보와 데이터 초기화"]
  v3["UVC 핸들러 · 카메라 등록 요청"]
  v4["UVC 핸들러 · 매칭 성공 반환"]
  v1 -->|"핸들러 생성 후 match 호출"| v2
  v2 -->|"장치 확보와 초기화 성공"| v3
  v3 -->|"등록 요청 뒤 남은 설정 진행"| v4
~~~

제공된 출력에는 매칭 성공을 알리는 `matched` 줄과 카메라 추가를 알리는 `Adding camera` 줄이 없었습니다. 그러나 `match()`가 성공하지 못한 이유까지는 이 로그로 알 수 없습니다. 함께 출력된 `No IPA found` 경고도 빈 목록의 원인이라고 입증되지 않았습니다.

실측 자료는 다음과 같이 구분해서 읽어야 합니다.

| 구분 | 확인한 결과 |
|---|---|
| 실행 1: DEBUG를 켠 목록 조회 | handler 2개 기록, 빈 목록, 종료 코드 0 |
| 실행 2: `cam -c 1` | `Camera 1 not found`, 종료 코드 1 |
| 별도의 API 관측 | `start()`는 0, `cameras().size()`는 0, `stop()`은 반환 |

API 관측에 기록된 빌드 조건은 `uvcvideo`였고, DEBUG 로그에는 `vimc`도 있습니다. 따라서 두 기록을 같은 빌드의 결과로 묶지 않습니다. `vimc`가 등록되어 있었다는 사실도 `vimc` 장치를 시험했다는 뜻은 아닙니다.

## 카메라 선택과 획득 실패 {#selection-acquire-fork}

`CameraSession`은 **먼저 카메라 객체를 고르고, 고른 뒤에만 획득합니다.** 두 단계의 실패 메시지는 서로 다릅니다.

선택은 다음 순서로 진행합니다.

1. 입력 전체가 0보다 큰 숫자이면 1부터 세는 번호로 해석하고, `cameras()` 복사본에서 찾습니다.
2. 찾지 못했으면 같은 문자열을 ID로 삼아 `get()`을 호출합니다.
3. 그래도 없으면 `Camera … not found`를 출력하고 생성자를 끝냅니다.

`cam -c 1`의 실측이 바로 3번의 경우입니다. 목록이 비어 번호 1이 없었고, ID가 `1`인 카메라도 없었습니다. **`acquire()`는 호출되지 않았으므로** 함께 나온 `Failed to create camera session`을 획득 실패의 증거로 쓰면 안 됩니다. 실행 순서로는 원인 메시지가 먼저이지만, `cerr`와 `cout`을 합쳐 수집하면 순서가 바뀌어 보일 수 있습니다. 실측에서도 바뀌어 나타났습니다.

객체를 찾은 뒤 `acquire()`가 0이 아닌 값을 반환하면 `Failed to acquire camera …`가 출력됩니다. `cam`은 이 메시지에 오류 번호를 싣지 않으므로 전체 출력에서 앞뒤의 원인 메시지를 함께 확인합니다.

| 거절된 지점 | 반환값 | 구분에 쓸 로그 |
|---|---|---|
| 연결이 끊긴 카메라 | `-ENODEV` | 이 검사는 별도의 로그를 남기지 않습니다. |
| 상태가 `Available`이 아닌 카메라 | `-EBUSY` | `Camera in … state trying … requiring state Available` 형태 |
| handler의 획득 실패 | `-EBUSY` | `Pipeline handler in use by another process` |

마지막 문구는 표현 그대로 믿으면 안 됩니다. handler가 `false`를 반환하면 이유와 관계없이 이 문구가 남습니다. UVC에서는 장치 잠금 실패뿐 아니라 비디오 장치 열기 실패도 여기에 해당합니다. 열기 과정에는 장치 열기, 기능 조회, V4L2 버전과 스트리밍 지원 검사가 포함됩니다. 따라서 **`-EBUSY`만으로 다른 프로세스의 점유를 확정할 수 없습니다.** 이 실패들은 이번에 재현하지 않았습니다.

번호는 고정 식별자가 아닙니다. 장치가 추가되거나 제거되면 같은 번호가 다른 카메라를 가리킬 수 있습니다. 또한 목록에서 객체를 받아 두었더라도 이후의 획득 성공은 보장되지 않습니다.

### 선택 실패와 획득 실패의 갈림길 {#fig-selection-acquire-fork}

실측한 cam -c 1은 '객체 없음' 갈래에서 끝났습니다. 획득 갈래는 코드 경로이며 실행하지 않았습니다.

~~~mermaid
flowchart TB
  v1["01 CameraSession · 번호·ID로 카메라 탐색"]
  v2["02 CameraSession · not found 출력·반환"]
  v3["03 CameraSession · acquire#40;#41; 호출"]
  v4["04 Camera · 연결·상태 검사"]
  v5["13 CamApp · 오류 출력·-EINVAL 반환"]
  v1 -->|"객체 없음"| v2
  v1 -->|"객체 있음"| v3
  v2 -->|"세션 생성 실패#40;해제할 객체 없음#41;"| v5
  v3 -->|"검사 시작"| v4
~~~

~~~mermaid
flowchart TB
  v1["04 Camera · 연결·상태 검사"]
  v2["05 PipelineHandler · media device 잠금"]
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

~~~mermaid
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
~~~

~~~mermaid
flowchart TB
  v1["11 CameraSession · 설정 생성·적용·검증"]
  v2["12 CameraSession · 설정 실패 출력·반환"]
  v3["13 CamApp · 오류 출력·-EINVAL 반환"]
  v4["14 CamApp · cam0 출력·다음 처리"]
  v5["15 CameraSession 소멸자 · release#40;#41; 호출·상태별 처리"]
  v1 -->|"설정 실패"| v2
  v1 -->|"설정 성공"| v4
  v2 -->|"세션 생성 실패"| v3
  v3 -->|"camera#95;가 있으면 소멸"| v5
  v4 -->|"실행이 끝나고 세션 소멸"| v5
~~~

## 사용권과 반환 책임 {#ownership-release-duty}

'점유'라고 부를 수 있는 단계가 세 가지이므로 섞지 않아야 합니다.

| 단계 | 하는 일 |
|---|---|
| `MediaDevice::acquire()` | 매칭 중에 handler가 장치를 맡아, 다른 handler의 검색에서 제외되게 합니다. |
| `MediaDevice::lock()` | 카메라를 획득할 때 다른 libcamera 인스턴스와 겹치지 않도록 잠급니다. 기다리지 않고 바로 성공이나 실패를 반환합니다. |
| `Camera::acquire()` | 위의 잠금과 handler 작업이 성공하면 카메라 상태를 `Acquired`로 바꿉니다. |

`Camera::acquire()`는 handler의 스레드에 작업을 맡기고 결과가 나올 때까지 기다립니다. 이미 그 스레드라면 바로 실행합니다. 공식 설명의 '막히지 않는다'는 말은 점유가 풀리기를 기다리지 않는다는 뜻으로 해석합니다.

handler는 첫 사용자일 때 장치를 잠그고, 성공할 때마다 사용 횟수를 늘립니다. 반환할 때에는 마지막 사용자인 경우에만 잠금을 풉니다. 첫 획득이 중간에 실패하면 잠금을 되돌립니다. 같은 프로세스에서는 한 handler의 카메라들을 함께 획득할 수 있습니다.

반환과 종료의 책임은 다음 순서로 확인합니다. 이름이 같은 `Camera::stop()`은 한 카메라의 캡처를 중단하고, `CameraManager::stop()`은 manager를 종료합니다.

1. 카메라가 실행 중(`Running`)이면, 캡처를 제어하는 프로그램 코드가 먼저 `Camera::stop()`을 호출하고 반환값이 0인지 확인합니다.
2. 획득에 성공한 쪽이 `release()`를 호출하고 반환값을 확인합니다. `Running`인 카메라의 반환은 `-EBUSY`로 거절됩니다.
3. 프로그램이 보관한 카메라 참조를 내려놓습니다.
4. 모든 카메라를 manager에 돌려준 뒤에 `CameraManager::stop()`을 호출합니다.

`Camera::stop()`과 `release()`는 카메라 상태에 영향을 주는 다른 함수와 겹치지 않도록 호출자가 동기화해야 합니다.

`Running`에서 호출한 `Camera::stop()`은 handler의 중단 작업이 끝날 때까지 기다립니다. 대기 중인 요청은 취소되어 오류 상태로 완료되고, 카메라는 `Configured`가 됩니다. 실행 중이 아니라면 분리 여부를 검사하기 전에 0을 반환하고 아무 일도 하지 않습니다. 따라서 반환값 0만으로는 이번 호출이 캡처를 중단했다고 판단할 수 없습니다. 함수 주석에는 실행 중이 아닐 때의 `-EACCES`도 적혀 있지만, 확인한 구현은 0을 반환합니다.

오류가 반환되면 성공한 것으로 처리하지 않아야 합니다. `Camera::stop()`이 실패했다면 캡처 중단이 완료되었다고 보지 않고, `release()`가 실패했다면 카메라가 반환되었다고 보지 않습니다. 함수 주석은 분리된 카메라에 대한 `Camera::stop()`의 오류로 `-ENODEV`를 명시합니다. 다만 위에서 설명한 것처럼 실행 중이 아닌 경우에는 0이 먼저 반환됩니다. `release()`의 상태 검사에는 분리를 허용하는 인자가 전달되지만, 이것이 `Running`에서의 반환까지 허용한다는 뜻은 아닙니다. 분리될 때 카메라 상태가 어떻게 바뀌는지는 이번에 확인하지 않았습니다.

`cam`은 정상 흐름에서 `CameraSession::stop()`이 `Camera::stop()`을 호출합니다. 그 뒤에 `CameraSession`의 소멸자가 `release()`를 호출합니다. session은 `run()`의 지역 객체이므로 `CameraManager::stop()`보다 먼저 정리됩니다.

다만 `cam`의 오류 처리를 일반 프로그램의 기준으로 삼으면 안 됩니다. `cam`은 `Camera::stop()`이 실패해도 메시지만 출력하고 자원 정리를 계속하며, `release()`의 반환값은 확인하지 않습니다. 또한 어느 session의 시작이 실패하여 `run()`이 일찍 반환하면, 앞서 시작한 session의 `CameraSession::stop()` 호출을 건너뜁니다. 일반 프로그램은 이런 실패 경로에서도 이미 시작한 카메라를 중단하고 각 반환값을 확인해야 합니다.

이 소멸자는 획득 성공 여부가 아니라 카메라 객체가 있는지를 보고 `release()`를 호출합니다. 획득하지 않은 `Available` 상태라면 0을 반환하고 끝납니다. 그러나 여러 사용자가 같은 `Camera` 객체를 공유하는 프로그램에서는 획득에 실패한 쪽이 반환을 호출하지 않도록 설계하는 편이 안전합니다. 이는 코드 구조를 보고 드리는 권고이며, 문제를 재현한 것은 아닙니다. 같은 객체를 여러 스레드에서 동시에 획득하는 경우의 동작도 이번에 확인하지 않았습니다.

`CameraManager::stop()`은 manager 스레드에 종료를 요청하고 기다립니다. 그 스레드는 목록을 비우고, 지연된 객체 삭제를 처리한 뒤, 탐색기를 제거합니다. `CameraManager::stop()` 이후에는 남아 있는 참조로 카메라를 사용하지 않아야 합니다.

### 캡처 정지에서 사용권 반납까지 {#view-ownership-release-duty}

~~~mermaid
flowchart TB
  v1["Camera · 캡처 정지 시작"]
  v2["Camera · 캡처 정지 완료"]
  v3["Camera · 카메라 사용권 반납"]
  v1 -->|"핸들러의 정지 작업 반환"| v2
  v2 -->|"호출자의 release 요청"| v3
~~~

