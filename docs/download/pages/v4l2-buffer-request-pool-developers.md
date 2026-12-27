# 호환 계층의 파일별 버퍼 제어 권한과 공유 Request 풀

검토용 문서

한 프로세스에서 카메라를 열어 A를 얻고, A를 dup한 뒤, 같은 장치를 다시 열어 B를 얻는다고 가정하겠습니다. fd는 셋이지만 파일 객체는 둘이고 버퍼와 Request 풀은 하나입니다. 파일별로 갈리는 것은 그 풀을 다룰 권한입니다.

<details open>
<summary>이 문서의 용어: Request, 프로세스, dup, fd 외 16개</summary>

- **Request**: Request는 촬영에 쓸 버퍼와 제어 값을 담아 카메라 큐에 제출하는 작업 단위입니다. `Camera::queueRequest`가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **프로세스**: 실행 중인 프로그램 하나입니다. 같은 프로그램을 두 번 실행하면 프로세스도 두 개가 됩니다.
- **dup**: dup은 이미 열린 대상을 함께 가리키는 새 fd를 만드는 호출입니다.
- **fd**: fd는 프로그램이 열어 둔 파일이나 장치를 가리키는 번호입니다.
- **eventfd**: 값을 쓰면 읽기 이벤트가 생기는 Linux의 fd이며, 시험에서 Fence 대용으로 씁니다.
- **V4L2**: Linux에서 프로그램이 카메라 같은 영상 장치를 제어하고 영상 데이터를 주고받을 때 사용하는 커널 인터페이스입니다.
- **파일 디스크립터**: 파일 디스크립터는 프로그램이 연 파일이나 장치를 가리키는 번호입니다. 예를 들어 DMA-BUF를 공유하거나 이미 열린 장치를 전달할 때 이 번호가 무엇을 가리키는지 확인하세요.
- **`QBUF`**: V4L2에서 버퍼를 큐에 넣도록 요청하는 동작입니다. 호환 계층은 버퍼를 Request에 담아 바로 제출하거나 시작 전까지 보관합니다.
- **`EBUSY`**: `EBUSY`는 현재 상태에서 Request를 처리할 수 없을 때 전달되는 오류입니다. Android 카메라 열기 경로에서는 카메라가 Available 상태가 아니거나 `PipelineHandler`가 카메라 획득에 실패했을 때 아래 계층에서 전달됩니다. V4L2 호환 계층에서는 예를 들어 버퍼 제어 권한이 없는 파일이 `QBUF`를 호출하거나, 더 높은 우선순위의 파일이 있는 상태에서 `S_FMT`을 호출하거나, 매핑이나 실행 상태가 남은 채 count 0의 `REQBUFS`를 호출할 때 받을 수 있습니다.
- **포맷**: 장치끼리 영상을 주고받을 때 맞춰야 하는 크기와 데이터 표현 방식입니다. 이어진 두 패드의 포맷이 맞아야 영상을 흘려보낼 수 있습니다.
- **`REQBUFS`**: `REQBUFS`는 영상 버퍼를 요청하는 호출이며, 개수를 0으로 지정하면 해제를 요청합니다.
- **ioctl**: ioctl은 프로그램이 장치에 설정이나 제어 요청을 보낼 때 쓰는 호출입니다.
- **`DQBUF`**: `DQBUF`는 처리가 끝난 영상 버퍼의 정보를 앱이 돌려받는 호출입니다.
- **`STREAMON`**: V4L2에서 영상 스트림의 시작을 요청하는 동작이며, 호환 계층은 Camera를 시작한 뒤 대기 중인 Request를 제출합니다.
- **`STREAMOFF`**: `STREAMOFF`는 영상 스트리밍을 멈춰 달라고 요청하는 호출입니다.
- **QUERYBUF**: QUERYBUF는 버퍼의 길이, 위치 값, 상태를 확인하는 호출입니다.
- **`S_FMT`**: V4L2에서 영상 포맷의 설정을 요청하는 동작이며, 호환 계층은 포맷을 확인한 뒤 Camera의 `configure()`로 적용합니다.
- **ENOMEM**: 필요한 메모리나 버퍼를 확보하지 못했음을 나타내는 오류 코드입니다.
- **`EAGAIN`**: `EAGAIN`은 논블로킹으로 연 장치에서 `DQBUF`로 가져올 영상이 아직 없을 때 받을 수 있는 오류입니다.
- **버퍼**: 데이터를 담아 두는 메모리 영역입니다. 영상 전체가 항상 하나의 버퍼에 담긴다고 가정하지 말고, 용도와 포맷에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [파일 객체와 참조 수의 변화](#d1-fig-developers-files-and-proxy)

## 세 fd와 공유 프록시

처음 열 함수는 `V4L2CompatManager::openat`입니다. 이 함수는 실제 장치를 열어 카메라 노드인지 확인합니다. 일치하면 실제 fd를 닫고 eventfd의 번호를 V4L2CameraFile에 연결한 뒤 eventfd를 반환합니다.

`V4L2CompatManager::dup`은 같은 파일 객체를 새 번호에 한 번 더 연결합니다. 다시 open하면 새 파일 객체를 만듭니다.

책임은 네 클래스에 나뉩니다.

V4L2CompatManager는 fd를 파일 객체에 대응시키고, V4L2CameraFile은 우선순위와 `nonBlocking`처럼 열기마다 다른 값을 가집니다. V4L2CameraProxy, 줄여서 프록시는 V4L2 상태와 버퍼를 다룰 권한인 `owner_`를 관리합니다. `V4L2Camera`는 Camera와 Request 풀을 다룹니다.

`V4L2Camera`의 `requestPool_`은 Request 객체를 소유합니다. 같은 클래스의 `pendingRequests_`는 그중 제출을 기다리는 객체를 가리키는 포인터 목록이며 객체를 소유하지 않습니다. 파일마다 `owner_` 여부는 달라도 이 풀은 함께 씁니다.

완료를 통지할 때는 파일 객체에 저장한 처음의 eventfd 번호를 씁니다. 원본 파일 디스크립터를 닫고 복제본만 남기면 닫힌 번호로 읽고 쓰게 됩니다. 번호가 재사용되면 다른 파일에 접근할 위험도 있습니다. 이는 코드를 읽고 내린 판단이며 실행으로 재현하지는 않았습니다.

### <a id="d1-fig-developers-files-and-proxy"></a>파일 객체와 참조 수의 변화

```mermaid
flowchart TB
  v1["A 열기 · 첫 파일 객체 생성 · 프록시의 refcount_가 1이 되고 이때 V4L2Camera의 open이 카메라를 획득합니다."]
  v2["A 복제 · 같은 객체 공유 · 복제 fd는 A의 파일 객체를 가리키며 refcount_는 1 그대로입니다."]
  v1 --> v2
  v3["B 열기 · 별도 객체 생성 · B는 새 파일 객체와 eventfd를 가지며 같은 프록시의 refcount_가 2가 됩니다."]
  v2 --> v3
```

## 파일 소유권의 획득과 해제

프록시는 fd 번호가 아니라 파일 객체의 주소를 `owner_`와 비교합니다. A가 소유자라면 A의 복제 fd도 통과합니다. B의 `QBUF`는 색인 검사를 통과한 뒤 `EBUSY`가 됩니다.

acquire를 부르는 곳은 두 곳입니다. `V4L2CameraProxy::vidioc_s_fmt`은 우선순위를 확인한 뒤 포맷을 검사하기 전에 부릅니다. 그래서 포맷 설정이 실패해도 소유권이 남을 수 있습니다. `V4L2CameraProxy::vidioc_reqbufs`는 count가 0보다 클 때 할당과 배열 작성을 마친 뒤 부릅니다.

release는 count 0의 `REQBUFS`와 파일 객체가 소멸할 때의 `V4L2CameraProxy::close`에서 호출됩니다.

주석과 코드도 구분해서 읽어야 합니다. 헤더 주석은 소유자가 없으면 누구나 ioctl을 부를 수 있다고 설명합니다. 하지만 `QBUF`, `DQBUF`, `STREAMON`은 호출 파일이 소유자여야 합니다. 반면 `STREAMOFF`는 소유자가 없으면 통과할 수 있고, QUERYBUF와 MMAP은 소유권을 검사하지 않습니다.

우선순위 검사는 `S_FMT`, `REQBUFS`, `STREAMON`, `STREAMOFF`에 있습니다. 높은 우선순위의 다른 파일이 있으면 소유자도 이 호출에서 `EBUSY`를 받을 수 있습니다.

| 값 | 관리하는 것 | 바뀌거나 끝나는 시점 |
| --- | --- | --- |
| shared_ptr | 파일 객체의 수명 | fd 항목과 매핑 항목의 참조가 모두 사라질 때 소멸 |
| `refcount_` | 카메라를 연 파일 객체 수 | 파일 객체의 열기와 소멸 |
| `owner_` | 버퍼를 다룰 파일 객체 | acquire와 release |

## 색인으로 연결한 풀의 생성

`V4L2CameraProxy::vidioc_reqbufs`는 count가 0보다 큰 요청에서 기존 풀이 있으면 먼저 해제합니다. 이 경로는 실행 상태나 남은 매핑을 검사하지 않습니다. 이어서 `V4L2Camera::configure`를 호출하고, 조정된 count를 `bufferCount_`에 저장한 뒤 `V4L2Camera::allocBuffers`를 부릅니다.

`V4L2Camera::allocBuffers`는 버퍼를 할당하고 Camera의 createRequest에 0부터 색인을 cookie로 넘깁니다. 만든 Request는 `requestPool_`이 소유합니다. 이후 프록시가 같은 개수의 v4l2_buffer 항목을 만듭니다.

색인 2라면 Request 풀의 세 번째 항목, 할당기의 세 번째 버퍼, V4L2 상태 배열의 세 번째 항목이 서로 대응합니다.

이 설계는 할당된 버퍼 수가 count와 같다고 가정하지만, 실제로 일치하는지는 여기서 확인되지 않았습니다.

Request 생성이 중간에 실패하면 요청 풀만 비우고 ENOMEM을 냅니다. 이미 할당한 버퍼는 해제하지 않습니다. 응답 count는 0이지만 `bufferCount_`에는 이전에 저장한 개수가 남습니다. 뒤이은 QUERYBUF나 `QBUF`는 색인 검사를 통과해 빈 상태 배열의 범위 밖을 읽을 수 있습니다.

| 실패 지점 | 남는 상태 | 주의할 다음 호출 |
| --- | --- | --- |
| configure | 기존 풀은 해제되고 기존 소유권은 유지 | 새 설정과 할당이 성공했다고 가정하지 않기 |
| 버퍼 할당 | `bufferCount_`는 남고 상태 배열은 비어 있음 | QUERYBUF와 `QBUF`의 범위 밖 접근 위험 |
| Request 생성 | 위 상태에 더해 할당한 버퍼도 남음 | 실패 응답의 count 0만 보고 내부 초기화로 판단하지 않기 |

## 접수와 완료의 연결

`STREAMON` 전의 `QBUF`는 `V4L2Camera::qbuf`에서 Request에 버퍼를 붙여 `pendingRequests_`에 보관합니다. 실행 중의 `QBUF`는 바로 제출합니다.

완료 콜백인 `V4L2Camera::requestComplete`는 cookie의 색인과 결과를 저장한 뒤 대기 중인 앱에 알립니다.

블로킹 `DQBUF`는 기다리기 전에 `proxyMutex_`의 잠금을 풉니다. 잠금을 쥔 채 기다리면 같은 프록시에 대한 `STREAMOFF` 같은 호출이 들어올 수 없기 때문입니다. `DQBUF`는 깨어난 뒤 실행 상태를 다시 확인합니다. 논블로킹 파일에서는 완료된 작업이 없으면 `EAGAIN`을 받습니다.

`DQBUF`는 완료된 색인을 직접 고르지 않고 `currentBuf_`를 순서대로 돌립니다. 색인 0부터 접수하고 같은 순서로 완료한다는 가정에 기대는 구조입니다. 순서가 어긋나면 반환 색인과 실제 완료가 다를 수 있습니다.

### Request 결과가 앱에 닿는 경로

```mermaid
flowchart TB
  v1["접수 · 대기 목록 보관 · QBUF가 색인에 해당하는 Request에 버퍼를 붙여 pendingRequests_에 넣습니다."]
  v2["시작 · Camera에 제출 · streamOn이 Camera를 시작한 뒤 queueRequest를 호출합니다."]
  v1 --> v2
  v3["완료 · 결과 저장과 통지 · requestComplete가 결과 저장, eventfd 쓰기, reuse, 대기자 깨우기를 차례로 수행합니다."]
  v2 --> v3
  v4["회수 · 순환 색인 반환 · DQBUF가 결과를 상태 배열에 반영하고 currentBuf_의 항목을 돌려줍니다."]
  v3 --> v4
```

## 부분 제출 실패와 정지

대기 Request 두 개 중 두 번째 제출만 실패한다고 가정하겠습니다. `V4L2Camera::streamOn`은 모든 제출이 성공한 뒤에야 `pendingRequests_`를 비웁니다. 중간에 반환하므로 이미 제출한 첫 Request도 목록에 남습니다. Camera는 시작되었고 `isRunning_`은 참입니다.

그래서 `STREAMON`을 다시 불러 0을 받아도 남은 Request가 제출되거나 복구된 것은 아닙니다.

Request의 reuse는 Request를 다시 제출 대기 상태로 돌리며, 기본 설정에서는 붙은 버퍼도 떼어 냅니다. 실행 중 `STREAMOFF`는 대기 목록을 비우고 stop을 호출하지만, 취소 콜백은 통지와 reuse 없이 끝납니다. 따라서 취소된 Request에는 버퍼가 남아 같은 색인의 다음 `QBUF`가 ENOMEM으로 실패할 수 있습니다.

실행 중이 아닐 때 `STREAMOFF`를 호출하면 풀 전체에 reuse를 호출하지만 `pendingRequests_`는 비우지 않습니다. `STREAMON` 전에 `QBUF`, `STREAMOFF`, `QBUF`를 차례로 호출하거나 시작에 실패한 뒤 정지하고 다시 접수하면 같은 Request가 목록에 중복됩니다. count가 0인 `REQBUFS`는 `pendingRequests_` 목록을 비웁니다.

stop이 실패하면 `isRunning_`은 참으로 남고 대기자를 깨우는 단계에 가지 못합니다. 그래도 대기 목록과 프록시의 버퍼 플래그는 이미 지워집니다.

`STREAMOFF`가 성공해도 완료 목록 `completedBuffers_`, 대기 여부를 정하는 `bufferAvailableCount_`, eventfd 값은 비우지 않습니다. 완료 목록과 `bufferAvailableCount_`는 count 0의 `REQBUFS` 뒤에도 남습니다. 재시작이나 재할당 뒤 이전 완료가 새 상태 배열에 반영될 수 있고, 새 count가 더 작으면 범위 밖 접근이 생길 수 있습니다.

### 두 번째 접수 실패의 잔존 상태

```mermaid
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
```

## 두 해제 경로와 변경 점검

count 0의 `REQBUFS`는 매핑이 남았거나 실행 중이면 `EBUSY`입니다. 통과하면 대기 목록, 요청 풀, 버퍼를 정리하고 프록시의 개수와 배열을 비운 뒤 소유권을 놓습니다.

close는 다릅니다. dup이나 매핑의 참조가 남으면 파일 객체가 아직 소멸하지 않습니다. 소유 파일이 소멸해도 다른 파일이 있으면 풀과 스트림은 유지됩니다.

마지막 파일 정리에서는 stop을 부르지 않고 요청 풀과 할당기를 지운 뒤 Camera를 release합니다. 대기 목록, `isRunning_`, 완료 기록, 프록시의 개수와 배열은 남습니다.

실행 중에 닫았다가 다시 열면 `STREAMON`이 시작 없이 0을 반환하고 count 0의 `REQBUFS`가 `EBUSY`가 될 수 있습니다. 실행 중의 release가 성공한다고 가정할 수도 없습니다. 대기 항목이 해제된 Request를 가리킬 수 있으므로 정상 종료를 close에만 맡기면 안 됩니다.

처음 열기의 획득 실패도 살펴야 합니다. 파일 생성자가 프록시 open의 반환값을 버려 앱의 open은 성공할 수 있습니다. 이 파일을 닫으면 부호 없는 정수인 `refcount_`가 0에서 줄어 최댓값이 되고, 바로 다음 open은 카메라 획득을 건너뜁니다.

이 닫기와 다시 열기의 오류 경로는 실기기 대신 시험 대역에 실패를 주입해 확인해 주세요.

관리자 map의 동시 접근과 `isRunning_`의 잠금 없는 읽기에 대한 안전성도 보장된 것으로 보지 않습니다.

| 변경 지점 | 함께 추적할 부분 | 회귀 시험 |
| --- | --- | --- |
| 파일 열기 | 프록시 open의 반환값, fd 항목, `refcount_` | 시험 대역에서 획득 실패 뒤 닫기와 다시 열기 |
| 풀 생성 | 할당기, 요청 풀, `bufferCount_`, 상태 배열 | createRequest 중간 실패 |
| 제출 시작 | `isRunning_`, 대기 목록, 붙은 버퍼 | 두 번째 `queueRequest` 실패 뒤 재시작 |
| 정지 | 두 `STREAMOFF` 분기, 대기 목록, 완료 목록, `bufferAvailableCount_`, eventfd | stop 실패, `STREAMON` 전 정지 뒤 재접수, 회수하지 않은 완료가 있는 정지와 재할당 뒤 시작 |
| 해제 | 매핑 참조, 대기 목록, `isRunning_`, 프록시 상태 | dup과 매핑이 남은 close, 실행 중 마지막 close 뒤 다시 열기 |

[가져오기 실패와 memoryType\_](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html#dev-import-failure) · [버퍼 완료와 순서대로 발신되는 Request 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html#order) · [장치 Request와 대기 Request의 취소 책임](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html#stop) · [호환 계층의 상태와 오류 변환](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-developers.html#error-conversion) · [V4L2 앱 연결](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-vendors.html)
