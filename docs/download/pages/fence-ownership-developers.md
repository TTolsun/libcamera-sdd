# Fence 대기와 회수

검토용 문서

완료된 Buffer를 다시 등록하려는데 이전 Fence가 남아 있어 addBuffer()가 거절할 수 있습니다. Fence는 앞선 작업이 끝났음을 알리는 신호이므로, 지금 누가 소유하는지 알아야 안전하게 정리할 수 있습니다.

<details open>
<summary>이 문서의 용어: Fence, Request, FrameBuffer, EEXIST 외 7개</summary>

- **Fence**: Fence는 앞선 작업이 끝났는지 알 수 있도록 준비 신호를 File Descriptor로 감싼 Object입니다. Buffer에 기존 Fence가 남아 있으면 Request::addBuffer()가 -EEXIST를 반환할 수 있습니다. Buffer를 다시 등록할 때 남아 있는 Fence를 확인하세요.
- **Request**: Request는 촬영에 쓸 Buffer와 Control 값을 담아 카메라 Queue에 제출하는 작업 단위입니다. Camera::queueRequest가 0을 반환해도 촬영 처리가 끝난 것은 아닙니다. 완료 결과는 따로 확인하세요.
- **FrameBuffer**: FrameBuffer는 Frame을 담는 각 Plane의 Memory 배치와 촬영이 끝난 뒤의 Metadata를 함께 가진 Object입니다. 저장 영역의 배치와 촬영 결과는 서로 다른 정보이므로 각각 확인하세요.
- **EEXIST**: 이미 존재하는 항목 때문에 작업을 거절할 때 쓰는 오류 코드입니다.
- **libcamera**: Linux, Android, ChromeOS에서 구조가 복잡한 카메라를 다루기 위한 Open Source Library입니다.
- **Buffer**: 데이터를 담아 두는 Memory 영역입니다. 영상 전체가 항상 하나의 Buffer에 담긴다고 가정하지 말고, 용도와 Format에 따라 어떤 부분을 저장하고 전달하는지 확인하세요.
- **fd**: fd는 프로그램이 열어 둔 파일이나 장치를 가리키는 번호입니다.
- **Thread**: Process 안에서 작업을 순서대로 실행하는 흐름입니다. 한 Process에 여러 개가 있을 수 있습니다.
- **File Descriptor**: File Descriptor는 프로그램이 연 파일이나 장치를 가리키는 번호입니다. 예를 들어 DMA-BUF를 공유하거나 이미 열린 장치를 전달할 때 이 번호가 무엇을 가리키는지 확인하세요.
- **UniqueFD**: fd 하나를 단독으로 소유하고 소멸할 때 닫는 Object입니다.
- **std::unique_ptr**: Object 하나를 단독으로 소유하는 C++ 스마트 Pointer입니다.

다른 용어는 [용어집](https://ttolsun.github.io/libcamera-sdd/glossary.html)에서 찾을 수 있습니다.

</details>

Request::addBuffer()는 검사를 통과하고 Fence가 유효할 때 그 소유권을 FrameBuffer로 옮기며, -EEXIST로 거절하면 새로 전달한 Fence는 호출자에게 남습니다. PipelineHandler::queueRequest()는 Request를 Queue에 넣고 prepare()를 호출해 Fence를 감시합니다. 신호가 오면 Library가 Fence를 닫고 준비된 Request를 순서에 따라 장치에 제출하며, 대기가 만료된 Request는 장치에 보내지 않고 취소합니다. 만료나 취소 뒤 Buffer에 남은 Fence는 releaseFence()로 회수하고 앞선 Buffer 사용이 끝났는지 확인해야 합니다.

[설정과 Request Object의 참조와 수명 · Request](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [신호와 만료의 완료 경로](#d1-fig-dev-signal-cancel)

[외부 Buffer와 Fence](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-vendors.html)

## Fence를 둘러싼 Object와 정상 흐름

libcamera에서 FrameBuffer는 영상 Buffer를 나타내고, Request는 Stream별 Buffer와 Control 값을 담습니다. Stream은 영상 출력 하나이며, Application은 Buffer에 선택적으로 Fence를 붙여 등록합니다. 장치별 처리를 맡는 Pipeline Handler는 Fence 준비가 성공한 Request를 장치에 제출하고, 대기 시간이 만료되어 취소된 Request는 장치에 제출하지 않고 완료합니다.

정상 동작의 순서는 다음과 같습니다.

1. Application이 fd로 Fence를 만듭니다.
2. Buffer를 Request에 등록하면 Fence가 Buffer로 옮겨집니다.
3. Application이 Request를 카메라의 Queue에 넣습니다.
4. Fence에 신호가 오면 Library가 Fence를 닫습니다.
5. 모든 Fence에 신호가 오면 Request를 Queue 순서에 따라 장치에 제출합니다.
6. 처리가 끝나면 Application은 Request 완료 Callback(미리 등록해 두면 상태가 바뀔 때 호출되는 Function)을 받습니다.

## Buffer 등록 검사와 조건부 이동

`Request` Object의 `addBuffer()`는 Stream과 Buffer, 선택적으로 Fence를 받아 Buffer를 Request에 등록합니다. 성공하면 `0`을 반환하고, 거절하면 음수 오류 값을 반환합니다.

### 검사와 등록의 순서

1. Stream Pointer `stream`이 null(아무 Object도 가리키지 않는 값)이면, 값이 올바르지 않다는 뜻의 오류 `-EINVAL`을 반환합니다.
2. Buffer에 Fence가 남아 있으면, 이미 있는 항목 때문에 거절한다는 뜻의 오류 `-EEXIST`를 반환합니다.
3. Request가 Stream별 Buffer를 담는 `bufferMap_`에 같은 Stream이 이미 있으면 `-EEXIST`를 반환합니다.
4. Buffer에 Request를 설정하고, 완료되지 않은 Buffer의 모음인 `pending_`에 넣습니다.
5. Fence가 null이 아니고 유효한 fd를 가지면 Buffer의 `setFence()` Function으로 Fence를 옮깁니다. 그 뒤 `0`을 반환합니다.

남은 Fence를 검사하는 이유는 코드 주석에 적혀 있듯이 오래된 Fence를 기다리지 않기 위해서입니다. 거절한 경우에는 `bufferMap_`, `pending_`, Fence가 바뀌지 않습니다.

```
Stream이 null이면 EINVAL로 거절
Buffer에 Fence가 남았으면 EEXIST로 거절
같은 Stream이 등록돼 있으면 EEXIST로 거절
Buffer를 Request에 등록
Fence가 유효하면 Buffer로 이동
0 반환
```

### 소유권이 옮겨지는 조건

`std::unique_ptr`는 Object 하나를 단독으로 소유하는 C++ 스마트 Pointer입니다. `addBuffer()`의 Fence Argument 타입은 `std::unique_ptr<Fence> &&`입니다. 여기에 넘길 때 쓰는 `std::move()`는 이동을 허용하는 형변환일 뿐이며, 그 자체로는 이동하지 않습니다.

실제 이동은 Function 안의 `setFence(std::move(fence))`에 도달해야 일어납니다. 따라서 `-EEXIST`를 받으면 호출자의 `fence` Variable은 비지 않고 계속 Fence를 소유합니다.

### addBuffer의 거절과 수락 경로

Buffer 등록 성공과 Fence 이동은 별도 조건입니다.

```mermaid
flowchart TB
  v1["Request · 입력 검사"]
  v2["Request · EINVAL 반환"]
  v3["Request · EEXIST 반환"]
  v4["Request · Buffer 등록"]
  v5["FrameBuffer · Fence 소유와 0 반환"]
  v6["Request · 이동 없이 0 반환"]
  v1 -->|"Stream 없음"| v2
  v1 -->|"기존 항목 있음"| v3
  v1 -->|"검사 통과"| v4
  v4 -->|"isValid 참"| v5
  v4 -->|"Fence 없음 또는 무효"| v6
```

### 이동하지 않는 경우와 입력의 한계

호출 Argument 자리에서 `std::make_unique<Fence>()`로 만든 임시 Object가 이동되지 않으면, 전체 식이 끝날 때 파괴되고 유효한 fd는 닫힙니다.

null이거나 무효인 Fence를 넘겨도 `0`을 받을 수 있습니다. 이때 Buffer는 Fence 감시 없이 처리됩니다.

주석은 `-EINVAL`을 Buffer가 유효한 Stream을 참조하지 않는 경우라고 적었지만, 구현은 `stream`이 null인 경우만 거릅니다. Buffer Pointer `buffer`의 null 검사는 없습니다.

Request는 Buffer의 Pointer만 저장합니다. 따라서 호출자는 Request 완료 Callback까지 Buffer를 유지해야 합니다.

`setFence()`를 검사보다 앞으로 옮기면 실패한 호출에서도 호출자가 소유권을 잃습니다. Fence의 유효성을 확인하는 `isValid()` 조건을 바꾸면 `0`을 반환한 뒤의 소유자가 달라집니다.

## Fence 감시와 Request 타이머

`PipelineHandler`는 Pipeline Handler의 기반 Class입니다. 이 Class의 `queueRequest()`는 Request를 Queue `waitingRequests_`에 넣고 `prepare(300ms)`를 호출합니다. `prepare()`는 Request를 장치에 넘길 준비를 위해 Fence 대기를 설정합니다.

### 감시자와 타이머의 생성

1. `pending_`에서 Fence가 있는 Buffer마다 `EventNotifier`를 만듭니다. 이 Object는 fd에 읽기 이벤트가 생기면 알려 주는 감시자입니다.
2. 감시자가 없으면 준비 상태 `prepared_`를 켜고, 준비가 끝났음을 알리는 `prepared` Signal을 바로 내보냅니다. 이때 시간 값은 쓰이지 않습니다.
3. 감시자가 있고 시간 값이 `0ms`가 아니면, 정해 둔 시간이 지났을 때 알려 주는 `Timer`를 시작합니다.

`prepare()`는 신호를 기다리며 호출 Thread(작업을 순서대로 실행하는 흐름)를 막지 않고 반환합니다. 타이머를 Constructor가 아닌 `prepare()`에서 만드는 이유는 Pipeline Handler Thread에 묶기 위해서입니다.

```
Request를 Queue에 추가
Fence가 있는 Buffer마다 감시자 생성
감시자가 없으면 바로 준비 완료 알림
감시자가 있으면 300ms 타이머 시작
신호를 기다리지 않고 반환
```

### prepare의 감시 분기

타이머는 감시자가 있을 때에만 시작됩니다.

```mermaid
flowchart TB
  v1["PipelineHandler · prepare 호출"]
  v2["Request · prepared 즉시 발생"]
  v3["Request · 신호와 Timer 대기"]
  v1 -->|"Fence 없음"| v2
  v1 -->|"Fence 있음"| v3
```

`prepared` Signal은 `doQueueRequests()` Function으로 연결됩니다. 이 Function은 Queue 순서대로 Request를 처리하며, 맨 앞 Request가 준비되지 않았으면 멈춥니다.

### 시간 제한의 범위

타이머는 Request 하나에 한 개이며, 일부 Fence에만 신호가 와도 다시 시작하지 않습니다. `300ms`는 Fence 대기에만 적용되고 장치 처리 시간에는 적용되지 않습니다.

`prepare()`에 `0ms`를 넘기면 타이머가 없습니다. 이 경우에는 Fence에 신호가 오거나 Request가 취소되기 전까지 대기합니다.

타이머를 만드는 위치를 옮길 때에는 실행 Thread를 함께 검토해야 합니다. 시간 값을 바꾸면 Fence 신호를 만드는 쪽과의 계약도 바뀝니다.

## 신호, 만료, 취소의 상태 변화

감시 중인 Request는 마지막 Fence에 신호가 오거나 타이머가 만료되면 `prepared` Signal을 내보냅니다.

### Fence에 신호가 도착한 경우

`notifierActivated()`는 감시자가 신호를 알렸을 때 해당 Buffer 하나를 처리합니다.

1. Buffer의 `releaseFence()` Function으로 Fence를 꺼냅니다. 반환값을 버리므로 Fence가 파괴되고 fd가 닫힙니다.
2. 해당 감시자를 지웁니다.
3. 감시자가 남았으면 타이머를 유지한 채 반환합니다.
4. 마지막 신호이면 타이머를 지우고 `prepared`를 내보냅니다.

Fence 신호는 `pending_`의 Buffer 수를 줄이지 않습니다. Buffer 완료는 `completeBuffer()` Function이 따로 처리합니다.

### 시간이 만료된 경우

`timeout()`은 타이머가 만료되면 실행되는 Function입니다. 감시자를 지우고, Request를 취소하는 `cancel()`을 거쳐 `prepared`를 내보냅니다.

`cancel()`이 호출하는 `doCancelRequest()`는 `pending_`의 모든 Buffer를 취소하고, Buffer마다 `bufferCompleted` Signal을 발생시킵니다. Fence 신호를 이미 받은 Buffer와 Fence가 없는 Buffer도 포함됩니다.

### Request 상태가 확정되는 시점

`cancel()`은 앞에서 설명한 Buffer 취소와 `bufferCompleted` Signal 발생을 바로 수행합니다. 그리고 Request에 취소 표시 `cancelled_`를 남긴 뒤 `pending_`, 감시자, 타이머를 비웁니다. 다만 Request의 완료 상태는 이 Function에서 확정하지 않습니다. 완료 상태는 다음 순서로 확정됩니다.

1. `doQueueRequests()`가 Queue 순서에 따라 Request를 꺼냅니다.
2. Request 하나를 넘겨받는 `doQueueRequest()`는 취소 표시가 있으면 장치 제출 없이 `completeRequest()`를 호출합니다.
3. 이 과정에서 `Private::complete()` Function이 Request 상태를 취소됨을 뜻하는 `RequestCancelled`로 설정합니다.

따라서 만료 처리와 상태 확정은 서로 다른 시점일 수 있습니다.

### <a id="d1-fig-dev-signal-cancel"></a>신호와 만료의 완료 경로

만료 처리와 Request 상태 확정은 서로 다른 시점일 수 있습니다.

만료 시 Buffer를 취소하고 prepared를 내보냅니다. 이후 취소된 Request의 Queue 차례가 오면 장치 제출을 생략하고 RequestCancelled를 확정하므로 두 시점은 다를 수 있습니다.

```mermaid
flowchart TB
  v1["Request · Fence 감시"]
  v2["Request · Fence 닫기와 prepared"]
  v3["Request · Buffer 취소와 prepared"]
  v4["PipelineHandler · RequestCancelled 확정"]
  v1 -->|"마지막 신호"| v2
  v1 -->|"만료"| v3
  v3 -->|"장치 제출 생략"| v4
```

### 취소 원인에 따른 Fence 잔존

Capture를 멈추는 `stop()` Function도 대기 Request를 취소할 때 `releaseFence()`를 호출하지 않습니다. 그래서 신호가 없던 Fence는 Buffer에 남습니다.

반면 장치 제출에 실패해 취소된 Request는 Fence 대기를 이미 마친 상태입니다. 취소 상태만으로 Fence가 남았는지 판단하지 말고 `releaseFence()`의 반환값을 확인해야 합니다.

## Fence 회수와 Request 재사용

회수는 Buffer에 남은 Fence를 Application이 꺼내 가져오는 일입니다. `FrameBuffer`의 `releaseFence()`는 Fence의 `std::unique_ptr`를 호출자에게 옮깁니다. 다시 호출하면 null을 반환합니다.

### 반환값과 fd의 소유

`UniqueFD`는 fd 하나를 단독으로 소유하고, 소멸할 때 닫는 Object입니다. Fence는 fd를 이 Object에 담아 보관합니다. 어떤 Function을 쓰는지에 따라 fd를 닫는 책임이 다음과 같이 달라집니다.

| 코드 | 결과 |
| --- | --- |
| `releaseFence()`의 반환값 보관 | 호출자가 Fence를 소유합니다. |
| `releaseFence()`의 반환값 버림 | Fence가 파괴되고 fd가 닫힙니다. |
| `Fence::release()` | `UniqueFD`를 반환하며, 그 Object가 사라질 때 fd가 닫힙니다. |
| `UniqueFD::release()` | 닫지 않고 정수 fd를 넘기므로 호출자가 닫아야 합니다. |
| `fd().get()` | 빌린 번호이므로 따로 닫으면 안 됩니다. |

회수는 Fence를 신호하는 일이 아닙니다. 앞선 작업이 Buffer 사용을 끝냈다는 보장도 없습니다. 다시 기다리려면 회수한 Fence를 새 등록에 넘길 수 있습니다.

`releaseFence()`에는 대기 중인 Buffer의 회수를 막는 검사가 없습니다. 감시 중인 fd가 닫히지 않도록 Request가 완료된 뒤에 호출해야 합니다.

### 재사용 방식

완료된 Request를 초기화하는 기본 reuse()는 Buffer 목록을 비우므로, 미리 보관한 Buffer를 addBuffer()로 다시 등록해야 합니다. 남은 Fence는 등록 전에 회수해야 합니다. ReuseBuffers를 선택하면 addBuffer() 검사를 거치지 않고 Buffer가 다시 들어가 남은 Fence를 다음 prepare()에서 감시하지만, 소스의 사용 규칙은 Fence를 사용할 때 ReuseBuffers를 쓰지 않도록 명시합니다.

### 재사용 방식별 Fence 검사

ReuseBuffers는 addBuffer의 잔존 Fence 검사를 거치지 않습니다.

```mermaid
flowchart TB
  v1["Application · reuse 선택"]
  v2["Application · 회수 뒤 addBuffer"]
  v3["Request · 검사 없이 Buffer 재투입"]
  v4["Request · 남은 Fence 재감시"]
  v1 -->|"Buffer 목록 비움"| v2
  v1 -->|"Buffer 목록 유지"| v3
  v3 -->|"Fence 잔존"| v4
```

### ReuseBuffers 사용의 제한

`ReuseBuffers` 뒤에는 같은 Stream의 Buffer가 이미 있습니다. 그래서 Fence를 회수한 뒤 `addBuffer()`를 호출해도 `-EEXIST`를 받습니다. 코드 주석도 Fence를 쓸 때에는 이 값을 쓰지 말라고 안내합니다.

`reuse()`에 Fence 해제를 추가하면 fd를 닫는 시점과 책임자가 바뀝니다.

## 결과별 Fence 소유자

Fence의 소유자는 등록과 대기의 결과에 따라 정해집니다.

| 결과 | 코드 지점 | 소유자 | 닫기·회수 책임 |
| --- | --- | --- | --- |
| 등록 성공 | `addBuffer()`의 `setFence()` | Buffer | Library의 대기 처리로 넘어갑니다. |
| 등록 실패 | `addBuffer()`의 조기 반환 | Argument로 넘긴 Object | 호출자가 정리합니다. 임시 Object는 자동으로 파괴됩니다. |
| 신호 | `notifierActivated()` | 없음 | Library가 `releaseFence()`로 꺼내 닫습니다. |
| 만료 | `timeout()` | Buffer | Application이 회수합니다. |

Fence를 만들 때 File Descriptor의 소유권은 UniqueFD에서 Fence로 이동하고, 등록이 실패해도 원래 UniqueFD로 돌아가지 않습니다. 등록이 성공하고 Fence가 유효하면 Fence를 소유한 std::unique_ptr가 Buffer로 이동하며 Fence Object 자체는 복사하거나 이동하지 않습니다.

## <a id="d1-dev-fence-test"></a>Fence 시험 코드의 검사 범위

`FenceTest`는 Fence 처리를 검사하는 시험 Class입니다. Fence 대용으로 `eventfd` 두 개를 만듭니다. `eventfd`는 값을 쓰면 읽기 이벤트가 생기는 Linux의 fd입니다.

만료 시나리오는 다음 항목을 검사하도록 작성되어 있습니다.

- `addBuffer()`가 `0`을 반환합니다.
- 만료된 Request의 상태가 `RequestCancelled`입니다.
- `releaseFence()`가 유효한 Fence를 반환합니다.
- 회수한 fd 번호가 처음과 같습니다.

### 신호 시나리오가 도달하지 않는 분기

신호 시나리오는 의도한 경로를 지나지 않습니다. 원인은 두 시나리오에 쓰는 완료 번호에 있습니다. 완료 번호는 Request가 몇 번째로 완료되었는지를 1부터 센 값입니다.

시험은 Buffer 수를 `nbuffers_`에 담습니다. 만료를 검사할 완료 번호인 `expiredRequestId_`는 `nbuffers_`와 같은 값입니다. 신호를 검사할 완료 번호인 `signalledRequestId_`는 그 두 배입니다.

Fence를 붙이는 코드는 Request를 다시 Queue에 넣는 `requestRequeue()` Function 안에 있습니다. 이 코드는 완료 번호가 `signalledRequestId_ - nbuffers_`일 때 Fence를 붙입니다. 이 값을 계산하면 `nbuffers_`이므로 `expiredRequestId_`와 같습니다.

그런데 시험의 Request 완료 Callback은 완료 번호가 `expiredRequestId_`이면 만료 검사를 하고 바로 Function을 끝냅니다. 이 번호에서는 `requestRequeue()`가 호출되지 않습니다. 따라서 Fence를 붙이는 조건이 맞는 순간에 그 조건을 확인하는 코드가 실행되지 않습니다.

결과적으로 두 번째 fd인 `eventFd2_`는 Fence로 옮겨지지 않고, 시험의 타이머는 그 fd에 값을 쓰기만 합니다. 그래서 신호 처리를 고친 뒤 이 시험이 통과해도 수정한 경로가 검증되었다고 보기는 어렵습니다.

신호 처리를 수정할 때에는 Fence를 붙이는 분기에 도달하는 시험과 완료 횟수를 확인하는 단언(기대한 조건이 맞는지 검사하는 코드)을 먼저 보강해야 합니다.

### 그 밖의 검사 한계

`requestRequeue()`는 `addBuffer()`와 `queueRequest()`의 반환값을 확인하지 않습니다.

시험의 반복문은 시간 제한으로 끝나도 완료 횟수를 확인하지 않습니다. 그러므로 통과 결과만으로 만료 검사가 수행되었다고 볼 수 없습니다.

등록 실패, 임시 Object, 일부 Fence에만 신호가 온 경우, 정지에 따른 취소, 재등록, `ReuseBuffers`는 검사하지 않습니다.

## Fence 처리 변경의 영향과 회귀 시험

| 확인할 것 | 이 장에서 볼 내용 |
| --- | --- |
| 책임을 나눈 효과 | 신호가 도착한 Fence는 Library가 닫고 만료까지 신호가 없는 Fence는 Buffer에 남으므로, 닫기 오류와 회수 누락을 경로별로 나누어 점검할 수 있습니다. |
| 처음 열 코드 | `notifierActivated()`에서 Fence를 닫고 감시자를 지우는 순서를 먼저 확인한 다음, `FenceTest`의 Fence 부착 조건을 살펴봅니다. |
| 변경 예시 | 신호 처리를 바꾸기 전에 시험이 Fence 부착 분기에 도달하도록 조건을 고치고, `addBuffer()`와 `queueRequest()`의 반환값 및 완료 횟수를 확인하는 단언을 추가합니다. |
| 영향 범위 | 마지막 신호를 판단하는 방식을 바꾸면 타이머 해제와 `prepared` Signal의 시점이 달라져, Queue에서 뒤에 있는 Request의 처리에도 영향을 줄 수 있습니다. |
| 회귀 시험 | 두 Buffer 중 하나의 Fence만 신호하는 시험을 추가해, 요청이 `RequestCancelled`가 되고 완료 뒤 `releaseFence()`가 신호된 Buffer에서는 null, 다른 Buffer에서는 남은 Fence를 반환하는지 확인하기를 제안합니다. |

[해당 절부터 읽기](#d1-dev-fence-test)
