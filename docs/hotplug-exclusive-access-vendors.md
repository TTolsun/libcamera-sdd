# Android 카메라 열기와 결과 전달

외장 카메라를 연결해 사진을 찍으려는데 연결 알림을 받았어도 카메라가 열리지 않을 수 있습니다. Android와 libcamera를 잇는 어댑터가 등록할 때 잠시 얻은 사용권을 돌려주고, 실제로 열 때 다시 얻기 때문입니다. 촬영이 끝난 뒤에도 사진 변환과 앞선 Request의 결과 전달을 기다려야 할 수 있습니다.

[앱에서 카메라까지의 연결 경로](index.md#fig-stack) · [등록 시점별 알림과 열기 결과](#fig-vendor-present-not-open)
{: .chapter-route}

## 외장 분류와 연결 알림 {#vendor-parts}

어댑터는 현재 프로세스에서 등록에 성공한 적이 없는 카메라를 새 카메라로 분류합니다. 외장으로 보고된 카메라도 HAL 설정의 location이 front나 back이면 내장으로 분류하며, 위치 보고가 없거나 내장으로 보고되면 내장 후보로 봅니다. 내장 등록에는 유효한 설정 파일과 해당 카메라 항목이 필요합니다.

등록에 성공한 같은 libcamera ID가 다시 연결되면 이전 분류와 Android 번호를 재사용합니다. 프레임워크가 상태 변화를 받으려고 미리 등록한 함수인 콜백이 있으면 등록 성공 직후 PRESENT를 보냅니다. 콜백보다 먼저 등록된 외장 카메라는 목록에 남아 있을 때 setCallbacks에서 알리지만, 추가 처리와 겹치거나 콜백을 다시 등록하면 알림이 중복될 수 있습니다.

알림이 없으면 등록과 설정 로그를 확인합니다. 설정 파일 내용이 잘못되면 HAL configuration file is not valid가 기록되고 카메라 관리자 초기화가 실패하지만, 모듈 init은 0을 반환합니다.

### 등록 시점별 알림과 열기 결과 {#fig-vendor-present-not-open}

~~~mermaid
flowchart TB
  v1["어댑터 · 외장 카메라 등록"]
  v2["어댑터 · 바로 PRESENT 알림"]
  v3["어댑터 · setCallbacks에서 PRESENT 알림"]
  v4["프레임워크 · 열기 요청"]
  v5["어댑터 · 열기 성공"]
  v6["어댑터 · 오류 반환"]
  v1 -->|"콜백 있음"| v2
  v1 -->|"콜백 없음"| v3
  v2 -->|"알림 수신 후"| v4
  v3 -->|"알림 수신 후"| v4
  v4 -->|"검사 통과"| v5
  v4 -->|"검사 실패"| v6
~~~

## 등록과 열기의 사용권 {#vendor-present-not-open}

`CameraDevice::initialize()`는 카메라의 특성을 담은 정보와 영상 출력 구성을 준비하려고 사용권을 잠시 얻은 뒤 돌려줍니다. 획득이나 초기화가 실패하면 목록에 등록하지 않으므로 PRESENT도 없습니다. 내장 카메라에서 위치 속성이 없으면 설정에 Facing이, 회전 속성이 없으면 rotation이 필요합니다.

열기에서는 `CameraHalManager::open()`이 콜백과 카메라 목록을 확인하고 `CameraDevice::open()`이 사용권을 다시 얻어 close까지 유지합니다. 알림 뒤 장치가 빠지거나 사용권을 얻지 못하면 열기는 실패하며 자동 재시도나 알림 철회는 없습니다.

열기 결과가 `-ENODEV`면 콜백 등록과 ID, 분리 여부를 확인합니다. `-EUSERS`는 이미 열린 카메라나 다른 프로세스의 사용뿐 아니라 장치 자원 획득 실패도 포함하므로 원인을 단정하지 마십시오. 고객사는 오류와 로그를 기록하고 재시도 및 사용자 안내를 제품 정책으로 정해야 합니다.

### 등록과 열기의 acquire 결과별 경로 {#fig-dev-temporary-acquire}

~~~mermaid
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
~~~

[앱의 획득과 반환](first-camera-check-developers.md#ownership-release-duty)

## 제거와 잠금 위험 {#dev-removal-branches}

`CameraHalManager::cameraRemoved()`는 목록에 없는 카메라면 반환하고, 내장 카메라는 콜백 유무와 관계없이 알림 없이 삭제합니다. 그림에서 콜백 있음과 콜백 없음으로 갈라지는 두 경로는 외장 카메라에만 해당합니다. 외장 카메라는 NOT_PRESENT를 알린 뒤 삭제하지만 콜백이 없는지 검사하지 않으므로 콜백 등록 전 제거에서 잘못된 메모리 접근이 발생할 수 있습니다. 열린 상태나 촬영 중인지도 확인하지 않아 프레임워크가 삭제된 `CameraDevice`를 가리킬 위험이 있습니다.

어댑터는 목록을 보호하는 mutex_를 잡은 채 콜백을 호출합니다. 콜백이 끝나기 전에 같은 객체로 다시 들어가는 재진입이 일어나 그 자리에서 open이나 getCameraInfo를 동기 호출하면 안전하지 않습니다. 열기가 잠금을 잡고 관리자 스레드의 획득 작업을 기다리는 동안 그 스레드도 같은 잠금을 기다리면 서로 멈출 수 있습니다.

등록 중 임시 획득은 관리자 스레드에서 직접 실행되므로 이 상호 대기 순서에는 해당하지 않지만 재진입 위험은 남습니다. 고객사는 콜백 없는 제거와 열린 장치의 제거, 열기와 제거가 겹치는 경우를 시험하고 콜백 검사와 객체 수명을 함께 점검해야 합니다.

### 등록 여부·분류·콜백에 따른 제거 결과 {#fig-dev-removal-branches}

~~~mermaid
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
~~~

## 촬영 완료와 JPEG 출력 {#jpeg-post-processing}

촬영 한 건을 묶은 Request가 정상 완료되면 어댑터는 셔터를 알리고 결과 정보를 만든 뒤 필요한 후처리를 시작합니다. 출력별 버퍼와 상태를 기록하는 Camera3RequestDescriptor는 모든 출력 작업이 끝날 때까지 결과를 기다립니다. PostProcessorWorker가 JPEG 변환을 맡으므로 셔터를 받았어도 사진 데이터는 아직 준비되지 않았을 수 있습니다.

Direct 출력은 Android 버퍼에 바로 촬영하지만 Internal과 Mapped 출력은 원본을 읽어 목적지 버퍼에 씁니다. 후자의 목적지 버퍼를 써도 되는지 알려 주는 Fence는 작업 전에 최대 300 ms를 기준으로 기다리며 실패하면 남은 Fence를 release_fence로 돌려줍니다.

원본을 찾지 못하거나 Fence 대기, 목적지 준비, 인코딩에 실패하면 해당 버퍼를 오류로 표시하고 CAMERA3_MSG_ERROR_BUFFER를 알립니다. 다른 출력 버퍼는 각자의 상태를 유지하지만 요청 기술자 전체에도 오류가 표시되어 partial_result는 1로 설정되지 않습니다. libjpeg 경로에서는 공간 부족이 오류로 바뀌지 않을 수 있으므로 고객사는 버퍼 상태뿐 아니라 JPEG 크기와 실제 디코딩도 확인해야 합니다. ChromeOS의 JEA 인코더는 별도로 확인합니다.

### JPEG 출력의 후처리 흐름 {#fig-developers-jpeg-post-processing}

~~~mermaid
flowchart TB
  v1["완료 · 셔터 알림 · 후처리 결과보다 먼저 촬영 시점을 알립니다."]
  v2["준비 · 원본과 목적지 확인 · 목적지 Fence를 기다리고 버퍼를 준비합니다."]
  v1 --> v2
  v3["인코딩 · worker의 JPEG 변환 · 작업 스레드가 원본을 읽어 JPEG를 만듭니다."]
  v2 --> v3
  v4["통지 · 버퍼 상태 반영 · 확인된 실패는 버퍼 오류가 되고 남은 작업이 없으면 기술자가 완료됩니다."]
  v3 --> v4
~~~

[버퍼 완료와 요청 알림 순서](request-queue-completion-developers.md#order)

## 결과 순서와 정지 중 수명 {#ordered-delivery}

JPEG가 필요한 A 다음에 미리보기만 필요한 B를 접수하면 B가 먼저 끝나도 결과는 A의 후처리가 끝날 때까지 기다립니다. `CameraDevice::sendCaptureResults()`는 준비된 결과 정보와 출력 버퍼를 접수 순서대로 process_capture_result 콜백을 통해 Android 카메라 프레임워크에 돌려줍니다. B의 셔터는 B의 촬영 완료 때 알리므로 A의 결과보다 먼저 도착할 수 있습니다. Request 전체가 실패하면 셔터와 후처리 없이 요청 오류를 알리고 모든 출력 버퍼를 오류로 반환합니다. 다만 어댑터는 기술자를 큐에 넣은 뒤 `Camera::queueRequest`의 반환값을 확인하지 않습니다. 요청이 즉시 거부되면 해당 기술자와 그 뒤의 결과가 대기할 수 있습니다.

`flush()`는 카메라를 정지하지만 `CameraStream::flush`는 호출하지 않으므로 반환만으로 후처리 결과가 모두 전달됐다고 볼 수 없습니다. `CameraDevice::stop`은 기술자를 비운 뒤 스트림을 해제하며, 내부 버퍼 해제도 작업 스레드 종료 대기보다 앞섭니다. 실행 중인 후처리가 해제된 기술자나 버퍼에 접근할 가능성은 코드 검토에서 확인된 위험이며 실행으로 재현된 결함은 아닙니다.

고객사는 후처리 중 flush와 close, 재구성을 반복해 Request별 결과와 버퍼 반환, 남은 Fence를 확인해야 합니다. 종료 경로를 바꿀 때는 새 작업 접수를 막고 실행 중 작업과 결과 처리를 마친 뒤 기술자와 버퍼를 해제하는 순서를 점검합니다.

### 먼저 끝난 요청이 기다리는 순서 {#fig-developers-ordered-delivery}

~~~mermaid
flowchart TB
  v1["접수 · A 다음 B · 두 기술자가 접수 순서대로 큐에 놓입니다."]
  v2["A 완료 · A 셔터와 후처리 · A는 JPEG 변환이 끝나기를 기다립니다."]
  v1 --> v2
  v3["B 완료 · B 셔터 · B는 완료되었지만 결과는 A 뒤에 머뭅니다."]
  v2 --> v3
  v4["A 종료 · A와 B 전달 · A의 결과를 보낸 다음 B의 결과를 보냅니다."]
  v3 --> v4
~~~

[중지와 설정 전환 뒤 재시작](stream-candidates-pipeline-limits-vendors.md#stop)
