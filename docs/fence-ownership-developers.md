# Fence 대기와 소유권 이전

미리보기 한 프레임을 담을 버퍼를 다시 넘겼는데도 카메라가 곧바로 처리하지 않을 수 있습니다. 앞선 작업이 아직 버퍼를 쓰고 있을 수 있어서, libcamera는 그 작업의 끝을 알리는 Fence를 기다린 뒤 Request를 장치에 넘깁니다.

[설정과 Request 객체의 참조와 수명](index.md#fig-objects) · [addBuffer의 거절과 수락 경로](#fig-dev-add-buffer)
{: .chapter-route}

## 버퍼 등록과 조건부 소유권 이동 {#dev-add-buffer}

Request는 한 번의 촬영에 필요한 출력별 버퍼와 제어 값을 담습니다. `Request::addBuffer()`는 스트림, 곧 영상 출력에 버퍼를 연결하며 선택적으로 Fence도 받습니다. 스트림이 null이면 `-EINVAL`을, 버퍼에 Fence가 남았거나 같은 스트림이 이미 등록됐으면 `-EEXIST`를 반환합니다.

검사를 통과하면 버퍼가 등록되지만, Fence가 있고 파일 디스크립터가 유효할 때만 `setFence()`가 Fence의 소유권을 `FrameBuffer`로 옮깁니다. 따라서 0을 받았어도 Fence 없이 처리될 수 있습니다. 거절된 호출에서는 호출자가 넘긴 Fence의 소유권을 유지합니다.

`std::move()`는 이동을 허용할 뿐 자체로 소유권을 옮기지 않습니다. 호출 자리에서 만든 임시 Fence가 이동되지 않으면 식이 끝날 때 파괴됩니다. Request는 버퍼 포인터만 저장하므로 호출자는 완료 콜백까지 버퍼를 유지해야 합니다.

### addBuffer의 거절과 수락 경로 {#fig-dev-add-buffer}

~~~mermaid
flowchart TB
  v1["Request · 입력 검사"]
  v2["Request · EINVAL 반환"]
  v3["Request · EEXIST 반환"]
  v4["Request · 버퍼 등록"]
  v5["FrameBuffer · Fence 소유와 0 반환"]
  v6["Request · 이동 없이 0 반환"]
  v1 -->|"스트림 없음"| v2
  v1 -->|"기존 항목 있음"| v3
  v1 -->|"검사 통과"| v4
  v4 -->|"isValid 참"| v5
  v4 -->|"Fence 없음 또는 무효"| v6
~~~

[부분 신호 뒤 Fence 회수](stream-candidates-pipeline-limits-vendors.md#vendor-partial-signal)

## Fence 감시와 Request 타이머 {#dev-prepare-timeout}

앱이 Request를 큐에 넣으면 장치별 처리를 맡는 `PipelineHandler::queueRequest()`가 `waitingRequests_`에 Request를 넣고 prepare(300ms)를 호출합니다. `prepare()`는 완료되지 않은 버퍼 중 Fence가 있는 것마다 파일 디스크립터의 읽기 이벤트를 알리는 EventNotifier를 만듭니다.

감시할 Fence가 없으면 준비 완료를 바로 알립니다. 감시자가 있으면 요청당 타이머 하나를 시작하고 기다리는 동안 호출 스레드를 막지 않고 반환합니다. 일부 Fence에 신호가 와도 타이머는 다시 시작하지 않으며 300ms는 장치 처리 시간이 아닌 Fence 대기에 적용됩니다.

`prepare()`에 0ms를 직접 넘기면 타이머 없이 신호나 취소를 기다립니다. 준비 완료 알림을 받은 `doQueueRequests()`는 큐 순서대로 진행하다가 맨 앞 Request가 준비되지 않았으면 멈춥니다. 앞선 Request의 대기는 뒤따르는 요청의 제출에도 영향을 줍니다.

### prepare의 감시 분기 {#fig-dev-prepare-timeout}

~~~mermaid
flowchart TB
  v1["PipelineHandler · prepare 호출"]
  v2["Request · prepared 즉시 발생"]
  v3["Request · 신호와 Timer 대기"]
  v1 -->|"Fence 없음"| v2
  v1 -->|"Fence 있음"| v3
~~~

## 신호 도착과 만료 및 취소 {#dev-signal-cancel}

Fence에 신호가 오면 `notifierActivated()`가 해당 버퍼에서 `releaseFence()`로 Fence를 꺼내 닫고 감시자를 지웁니다. 마지막 감시자까지 없어지면 타이머를 지우고 준비 완료를 알립니다. Fence 신호만으로 버퍼가 완료되는 것은 아니며 `completeBuffer()`가 버퍼 완료를 따로 처리합니다. 준비된 Request가 장치에서 처리를 마치면 앱은 Request 완료 콜백으로 결과를 확인합니다.

시간이 만료되면 `timeout()`은 감시자를 지우고 `cancel()`을 거쳐 준비 완료를 알립니다. 이때 pending_에 남은 모든 버퍼가 취소되고 각각 `bufferCompleted` 신호가 발생하며, 이미 Fence 신호를 받은 버퍼와 Fence가 없는 버퍼도 포함됩니다.

요청의 최종 상태는 그 자리에서 확정되지 않습니다. 큐에서 차례가 오면 `doQueueRequest()`가 장치 제출을 건너뛰고 `completeRequest()`를 호출하며 `Private::complete()`가 `RequestCancelled`로 설정합니다. `stop()`으로 대기 Request를 취소해도 신호가 오지 않은 Fence는 버퍼에 남을 수 있습니다.

### 신호와 만료의 완료 경로 {#fig-dev-signal-cancel}

~~~mermaid
flowchart TB
  v1["Request · Fence 감시"]
  v2["Request · Fence 닫기와 prepared"]
  v3["Request · 버퍼 취소와 prepared"]
  v4["PipelineHandler · RequestCancelled 확정"]
  v1 -->|"마지막 신호"| v2
  v1 -->|"만료"| v3
  v3 -->|"장치 제출 생략"| v4
~~~

## 남은 Fence 회수와 버퍼 재사용 {#dev-release-reuse}

Request가 완료된 뒤 `FrameBuffer::releaseFence()`를 호출하면 남은 Fence의 소유권을 가져오며 다시 호출하면 null을 받습니다. 회수 자체가 앞선 버퍼 사용의 종료를 보장하지는 않습니다. 감시 중인 파일 디스크립터가 닫히지 않도록 대기 중에는 회수하지 않습니다.

기본 `reuse()`는 버퍼 목록을 비우므로 남은 Fence를 회수하고 `addBuffer()`로 버퍼를 다시 등록할 수 있습니다. 다시 기다려야 한다면 회수한 Fence를 새 등록에 넘길 수 있습니다. `ReuseBuffers`는 버퍼를 그대로 연결하고 남은 Fence를 다음 `prepare()`에서 다시 감시하지만 `addBuffer()`의 검사를 건너뛰므로 Fence를 쓸 때는 기본 `reuse()`를 선택합니다.

코드를 처음 살펴볼 때는 `notifierActivated()`에서 Fence가 닫히는 순서부터 확인하고 FenceTest의 Fence 부착 조건으로 이어가면 됩니다. 제공된 시험은 신호 시나리오에서 Fence를 붙이는 분기에 도달하지 않으므로 통과만으로 신호 처리 경로를 검증했다고 판단할 수 없습니다.

### 재사용 방식별 Fence 검사 {#fig-dev-release-reuse}

~~~mermaid
flowchart TB
  v1["앱 · reuse 선택"]
  v2["앱 · 회수 뒤 addBuffer"]
  v3["Request · 검사 없이 버퍼 재투입"]
  v4["Request · 남은 Fence 재감시"]
  v1 -->|"버퍼 목록 비움"| v2
  v1 -->|"버퍼 목록 유지"| v3
  v3 -->|"Fence 잔존"| v4
~~~

[늦은 완료 통지와 버퍼 재사용](request-cancel-reuse-developers.md#reuse-fence)
