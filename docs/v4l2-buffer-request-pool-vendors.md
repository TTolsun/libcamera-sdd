# 기존 V4L2 앱 연결

미리보기가 잘 나오던 앱을 다른 카메라에 연결해도 같은 화면이 바로 나타나는 것은 아닙니다. 기존 앱의 장치 호출을 libcamera에 이어 주는 호환 계층이 있지만, 앱이 사용하는 촬영 방식과 호출 순서가 지원 범위에 들어야 합니다.

[앱에서 카메라까지의 연결 경로](index.md#fig-stack) · [원본 fd 하나의 캡처 흐름](#fig-vendors-normal-capture-flow)
{: .chapter-route}

## 기존 앱의 지원 범위와 촬영 순서 {#normal-capture-flow}

호환 계층은 단일 평면 VIDEO_CAPTURE, MMAP 메모리와 스트림 하나를 지원합니다. USERPTR, DMABUF 입력, 다중 평면 캡처나 여러 스트림이 필요하면 그대로 연결할 수 없습니다. VIDIOC_ 접두어를 뺀 지원 ioctl은 QUERYCAP, ENUMINPUT, G_INPUT, S_INPUT, G_PRIORITY, S_PRIORITY, ENUM_FMT, ENUM_FRAMESIZES, G_FMT, TRY_FMT, `S_FMT`, `REQBUFS`, QUERYBUF, PREPARE_BUF, `QBUF`, `DQBUF`, EXPBUF, `STREAMON`, `STREAMOFF`, G_PARM, S_PARM입니다. QUERYCTRL, G_CTRL, S_CTRL을 포함한 목록 밖의 ioctl은 ENOTTY로 실패합니다.

빌드에서 meson의 v4l2 옵션은 기본값 auto이며 명시적으로 켜려면 -Dv4l2=enabled를 지정합니다. 설치 후 libcamerify -d 뒤에 앱 실행 명령을 붙이면 로그가 켜집니다. 호환 계층의 장치 연결은 `V4L2CompatManager::openat`에서 확인합니다. 연 노드의 장치 번호가 카메라에 연결된 SystemDevices 목록과 일치하지 않으면 실제 장치가 그대로 열리고 로그에 No camera found for와 경로가 남습니다.

QUERYCAP의 드라이버가 libcamera인지 확인한 뒤 원본 파일 디스크립터 하나로 포맷 설정과 버퍼 준비를 진행합니다. `S_FMT`은 요청한 포맷과 크기를 조정할 수 있으므로 반환값을 확인하고, QUERYBUF와 MMAP 뒤 색인 0부터 `QBUF`한 다음 `STREAMON`을 호출합니다.

open 성공과 QUERYCAP 결과만으로 카메라 사용권까지 얻었다고 볼 수는 없습니다. 로그에 Failed to acquire camera가 나오면 설정을 이어가지 말고 프로세스를 종료한 뒤 다시 시작합니다.

### 원본 fd 하나의 캡처 흐름 {#fig-vendors-normal-capture-flow}

~~~mermaid
flowchart TB
  v1["준비 · 장치와 포맷 설정 · open, QUERYCAP, 포맷과 크기 열거, S_FMT 순으로 호출합니다."]
  v2["버퍼 · MMAP 버퍼 확보 · REQBUFS 뒤 버퍼마다 QUERYBUF와 MMAP을 호출하며 PROT_READ와 MAP_SHARED를 지정합니다."]
  v1 --> v2
  v3["시작 · 버퍼 접수와 시작 · 색인 0부터 QBUF한 뒤 STREAMON을 호출합니다."]
  v2 --> v3
  v4["반복 · 영상 수신과 반납 · poll, DQBUF, 영상 처리, 같은 색인의 QBUF를 반복합니다."]
  v3 --> v4
  v5["종료 · 정지와 자원 해제 · STREAMOFF, 모든 munmap, count 0의 REQBUFS, close 순으로 호출합니다."]
  v4 --> v5
~~~

## 파일별 제어권과 공유 풀 {#buffer-ownership}

파일 디스크립터는 열린 파일 객체를 가리키는 번호입니다. 같은 프로세스에서 A를 열고 dup으로 복제한 뒤 같은 카메라를 B로 따로 열면 번호는 셋이지만 파일 객체는 둘이며, 버퍼와 촬영 한 건을 나타내는 Request의 풀은 하나를 공유합니다.

V4L2CameraProxy는 파일 객체를 기준으로 버퍼 제어권을 관리하므로 A가 소유자이면 A의 복제본도 그 권한을 씁니다. B에서 `QBUF`하면 색인 검사를 통과한 뒤에도 `EBUSY`를 받을 수 있고, 더 높은 우선순위의 다른 파일이 있으면 소유자도 `S_FMT`이나 `STREAMON`에서 `EBUSY`를 받을 수 있습니다.

`S_FMT`은 포맷 검사 전에 제어권을 얻으므로 설정이 실패해도 권한이 남을 수 있습니다. 완료 통지에는 파일 객체에 저장된 원본 번호를 쓰므로 원본을 닫고 복제본만 남기는 사용은 피하고, dup2와 fcntl을 통한 복제도 가로채지 않으므로 사용하지 않습니다.

### 파일 객체와 참조 수의 변화 {#fig-developers-files-and-proxy}

~~~mermaid
flowchart TB
  v1["A 열기 · 첫 파일 객체 생성 · 프록시의 refcount_가 1이 되고 이때 V4L2Camera의 open이 카메라를 획득합니다."]
  v2["A 복제 · 같은 객체 공유 · 복제 fd는 A의 파일 객체를 가리키며 refcount_는 1 그대로입니다."]
  v1 --> v2
  v3["B 열기 · 별도 객체 생성 · B는 새 파일 객체와 eventfd를 가지며 같은 프록시의 refcount_가 2가 됩니다."]
  v2 --> v3
~~~

[UVC 프레임의 메모리와 슬롯](buffer-planes-import-developers.md#dev-allocation)

## 반환된 버퍼 개수와 결과 인계 {#wait-and-complete}

`REQBUFS`에 네 개를 요청했더라도 앱의 배열과 반복 횟수는 실제 반환된 count에 맞춥니다. 반환된 개수만큼 QUERYBUF와 MMAP을 수행하고, 영상 버퍼를 다른 처리부에 넘겼다면 그쪽 사용이 끝난 뒤에만 다시 `QBUF`하거나 해제합니다. 버퍼 설정의 진입점은 `V4L2CameraProxy::vidioc_reqbufs`입니다.

`V4L2Camera::qbuf`는 시작 전 `QBUF`에서 해당 색인의 Request에 버퍼를 붙여 제출 대기 목록에 두고, 시작 후에는 바로 제출합니다. 완료되면 `V4L2Camera::requestComplete`가 결과를 저장하고 앱에 알리지만, `DQBUF`는 실제 완료 색인을 고르는 대신 색인을 순서대로 반환합니다.

받은 순서대로 같은 색인을 다시 `QBUF`하고 반환 색인과 영상 내용이 맞는지 시험합니다. 논블로킹 파일에서 `DQBUF`가 `EAGAIN`을 반환하면 poll로 다시 기다리며, ERROR 플래그가 있는 영상은 정상 결과로 사용하지 않습니다.

### Request 결과가 앱에 닿는 경로 {#fig-developers-wait-and-complete}

~~~mermaid
flowchart TB
  v1["접수 · 대기 목록 보관 · QBUF가 색인에 해당하는 Request에 버퍼를 붙여 pendingRequests_에 넣습니다."]
  v2["시작 · Camera에 제출 · streamOn이 Camera를 시작한 뒤 queueRequest를 호출합니다."]
  v1 --> v2
  v3["완료 · 결과 저장과 통지 · requestComplete가 결과 저장, eventfd 쓰기, reuse, 대기자 깨우기를 차례로 수행합니다."]
  v2 --> v3
  v4["회수 · 순환 색인 반환 · DQBUF가 결과를 상태 배열에 반영하고 currentBuf_의 항목을 돌려줍니다."]
  v3 --> v4
~~~

## 부분 실패와 두 해제 경로 {#release-and-errors}

`STREAMON`에서 두 번째 Request 제출만 실패하면 카메라는 실행 중이고 첫 Request도 대기 목록에 남을 수 있습니다. `STREAMON`을 다시 호출해 0을 받아도 남은 Request가 복구된 것은 아니므로 `STREAMOFF`와 해제 호출의 반환값을 확인합니다.

정상적인 재구성은 `STREAMOFF`, 모든 munmap, count 0의 `REQBUFS` 순으로 정리한 뒤 `S_FMT`과 새 버퍼 준비를 진행합니다. 매핑이나 실행 상태가 남으면 count 0의 `REQBUFS`는 `EBUSY`를 반환하며, `STREAMON` 전에 `QBUF`만 한 경우에도 `STREAMOFF`만으로 대기 목록이 비지 않습니다.

close는 이 해제를 대신하지 않습니다. 복제본이나 매핑이 남으면 파일 객체가 유지되고, 마지막 파일을 실행 중에 닫아도 정지가 보장되지 않으므로 먼저 명시적으로 정리합니다.

버퍼 할당 `REQBUFS`가 실패하면 같은 카메라의 모든 파일 디스크립터에서 버퍼 ioctl과 MMAP을 중단하고 프로세스를 다시 시작합니다. 정지와 재할당 뒤에도 이전 완료 기록이 남을 수 있으며 새 count가 더 작으면 내부 배열의 범위를 벗어날 위험이 있습니다. 재시작 시험에서는 버퍼 수를 유지하고 정지 전후 영상에 서로 다른 표식을 둡니다. 시험용 호환 계층에서 Request 제출 때 회차를 저장하고 requestComplete의 완료 기록과 updateBuffers에서 반영되는 색인을 추적합니다. 첫 `DQBUF`가 반환한 색인의 기록이 현재 회차이고 영상에도 새 표식이 보여야 통과입니다. 이전 기록이나 이전 표식이 나오면 실패이며 기록의 출처를 확인할 수 없으면 판정을 보류합니다.

### 두 번째 접수 실패의 잔존 상태 {#fig-developers-submit-failure-stop}

~~~mermaid
flowchart TB
  v1["시작 · Camera 시작 성공 · isRunning_이 참이 됩니다."]
  v2["1번째 · 첫 제출 성공 · 첫 Request는 Camera에 전달됩니다."]
  v1 --> v2
  v3["2번째 · 제출 오류 반환 · 실행 상태와 대기 목록의 두 항목이 그대로 남습니다."]
  v2 --> v3
  v4["재호출 · 성공처럼 보이는 응답 · STREAMON은 0을 반환하지만 남은 Request를 제출하지 않습니다."]
  v3 --> v4
  v5["정지 · 실행 상태 정리 · STREAMOFF가 대기 목록을 비우고 stop을 호출하며 결과 확인이 필요합니다."]
  v4 --> v5
~~~

[장치 Request와 대기 Request의 취소](request-cancel-reuse-developers.md#stop)
