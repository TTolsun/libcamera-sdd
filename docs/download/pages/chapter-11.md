# 요청 대기열과 완료 순서의 경계

정본 · 사람 검토 대기

## 대기열 맨 앞 요청과 장치 큐 한도

맨 앞 요청이 준비되지 않았다면 뒤 요청이 먼저 준비를 마쳐도 대기열에 남으며, doQueueRequests 경로에서 앞 요청을 건너뛰어 장치로 나가는 경우는 확인되지 않습니다.

```mermaid
flowchart TB
  v1["대기 요청 반복문"]
  v2["장치 큐가 한도에 참"]
  v3["맨 앞 요청 미준비"]
  v4["break: 뒤 요청도 대기"]
  v5["pop 후 doQueueRequest"]
  v1 -->|"큐 크기부터 검사"| v2
  v2 -->|"한도와 같음"| v4
  v2 -->|"여유 있음"| v3
  v3 -->|"prepared#95; 거짓"| v4
  v3 -->|"맨 앞이 준비됨"| v5
```

doQueueRequests 반복문은 한 번 돌 때마다 장치 큐 한도를 먼저 검사하고, 그다음에 맨 앞 요청 하나의 prepared\_만 검사합니다. 둘 중 하나라도 걸리면 break하므로, 준비를 마친 뒤 요청 B도 맨 앞 요청 A가 준비될 때까지 대기열에 남습니다. A가 준비된 경우에만 pop한 뒤 doQueueRequest로 넘깁니다.

한도 검사에는 끝났지만 아직 통지되지 않은 요청도 queuedRequests\_에 남아 있는 동안 포함됩니다. 그래서 A가 준비되었더라도 장치 큐가 가득 차 있으면 B는 나가지 않습니다. 사용 중인 핸들러의 maxQueuedRequestsDevice\_ 값은 이 자료에 없으므로 직접 확인하셔야 합니다.

300ms는 prepare에 넘기는 준비 제한 시간이며, 타이머는 펜스가 있을 때만 시작됩니다. 따라서 이 값은 앱에 요청 완료가 통지되는 시점과 무관합니다. 한편 PipelineHandler::stop은 대기 요청을 prepared\_ 검사 없이 취소해 doQueueRequest로 넘기지만, 이 요청은 취소 완료로 끝나므로 장치로 건너뛰는 경우가 아니며 자세한 내용은 4절에서 다룹니다.

## 준비 신호와 재처리

doQueueRequests 경로의 대기열 조건은 한 번만 검사하지 않고, 준비 완료 신호가 나오거나 요청이 완료될 때마다 처음부터 다시 검사합니다.

```mermaid
flowchart TB
  v1["prepare 호출"]
  v2["펜스 없음"]
  v3["펜스 대기"]
  v4["시간 초과 취소"]
  v5["prepared 신호"]
  v6["doQueueRequests 재검사"]
  v1 -->|"펜스 없음"| v2
  v1 -->|"펜스 있음"| v3
  v2 -->|"타이머 없이 내보냄"| v5
  v3 -->|"마지막 알림자 지워짐"| v5
  v3 -->|"시간 초과"| v4
  v4 -->|"취소 후 내보냄"| v5
  v5 -->|"신호가 연결됨"| v6
```

준비 완료 신호는 세 경우에 나갑니다. 펜스가 없으면 prepare가 타이머 없이 곧바로 내보내고, 펜스가 있으면 마지막 알림자가 지워질 때 타이머를 지우고 내보냅니다. 시간 초과가 나면 cancel로 요청 전체를 취소한 뒤 내보냅니다.

300ms는 앱에 요청 완료를 통지하는 기한이 아니라 펜스 대기 제한입니다. prepare가 펜스 알림자를 모두 등록한 뒤, 대기할 알림자가 남아 있고 제한 시간이 0이 아닐 때 타이머를 시작합니다. 앞 요청을 기다리는 중에도 이 요청의 펜스 대기는 끝날 수 있습니다. 이 제한은 취소가 일어나는 시점만 정하고 통지 시점은 정하지 않습니다.

시간 초과로 취소되면 대기 중인 버퍼에만 bufferCompleted가 곧바로 나갑니다. 그러나 요청 상태는 completeRequest가 불리기 전까지 Pending이므로, 앱에 대한 요청 완료 통지는 별도로 늦어집니다. 취소된 요청의 통지가 언제 나가는지는 3절과 4절에서 확인하시기 바랍니다.

준비 완료 신호는 doQueueRequests에 연결되어 한도 검사와 맨 앞 준비 검사를 같은 순서로 다시 돌립니다. 앞 요청이 아직 준비되지 않았다면 취소로 준비된 뒤 요청도 대기열에 남는데, 이 결론은 doQueueRequests 경로에만 해당합니다. PipelineHandler::stop은 대기 요청을 prepared\_ 검사 없이 취소해 doQueueRequest로 넘기는 예외이며, 4절에서 다룹니다.

## 버퍼 완료 신호와 요청 완료 통지의 분리

두 요청이 모두 장치 큐에 들어간 뒤 뒤 요청 B가 먼저 끝나면 버퍼 완료 신호는 바로 나가지만, 요청 완료 통지는 앞 요청 A가 끝날 때까지 보류되고 B는 한도에 계속 포함됩니다.

```mermaid
flowchart TB
  v1["B completeBuffer 호출"]
  v2["bufferCompleted 즉시 방출"]
  v3["B completeRequest 호출"]
  v4["맨 앞 A가 Pending"]
  v5["B는 큐에 남아 한도 점유"]
  v6["A 완료 후 A와 B 통지"]
  v1 -->|"버퍼 신호 먼저"| v2
  v1 -->|"핸들러가 직접 완료"| v3
  v3 -->|"통지 루프 시작"| v4
  v4 -->|"Pending이면 중단"| v5
  v5 -->|"A가 완료되면"| v6
```

이 상황은 앞 절의 펜스 지연과 달리 A와 B가 이미 장치 큐에 들어간 뒤에 생깁니다. 핸들러가 completeBuffer를 부르면 bufferCompleted 신호가 먼저 나가고, 그다음에 대기 버퍼 집합에서 버퍼가 빠집니다. completeBuffer가 참을 돌려줘도 요청은 자동으로 끝나지 않으므로, 핸들러가 completeRequest를 직접 불러야 상태가 RequestComplete 또는 RequestCancelled로 정해집니다.

B의 통지를 붙잡는 것은 completeRequest의 통지 루프입니다. 이 루프는 queuedRequests\_ 맨 앞부터 Pending이 아닌 요청만 통지하고, 맨 앞 A가 Pending이면 중단합니다. 그래서 B는 상태만 바뀐 채 목록에 남고, 이 목록 크기가 한도 검사에 쓰이므로 B가 남아 있는 동안 한 자리를 차지합니다.

A가 끝나면 A와 B가 연달아 통지되고, 그 뒤에 doQueueRequests가 불립니다. 취소와 정상 완료는 같은 신호로 나가므로 구독자가 요청의 status를 확인해야 구분할 수 있습니다.

뒤 요청의 버퍼 신호가 실제로 앞 요청 통지보다 먼저 앱에 도착하는지는 핸들러가 completeBuffer를 언제 부르는지에 달려 있어 소스로 확정되지 않습니다. 사용 중인 핸들러에서 completeBuffer와 completeRequest를 각각 어디서 부르는지 찾아보시기 바랍니다.

## 취소와 장치 큐 실패의 같은 완료 경로

이미 취소된 요청과 장치 큐 함수가 실패한 요청은 같은 completeRequest로 모이며, 그 요청의 통지는 앞선 요청이 Pending이면 그 뒤에서 기다립니다.

```mermaid
flowchart TB
  v1["doQueueRequests 경로"]
  v2["stop 경로"]
  v3["doQueueRequest 큐 등록"]
  v4["장치 큐 함수 실패"]
  v5["completeRequest"]
  v6["앞 요청 Pending이면 보류"]
  v1 -->|"맨 앞 준비, 여유 있음"| v3
  v2 -->|"검사 없이 직접 호출"| v3
  v3 -->|"취소 표시면 함수 생략"| v5
  v3 -->|"표시 없고 반환 비영"| v4
  v4 -->|"cancelRequest 호출"| v5
  v5 -->|"통지 루프 진행"| v6
```

doQueueRequests 경로에서 취소된 요청이 전달 단계에 들어가려면 먼저 대기열 맨 앞에서 준비되어 있고 장치 큐에 여유가 있어야 합니다. 반면 PipelineHandler::stop은 swap으로 가져온 대기 요청을 stopDevice 뒤에 cancel한 다음, prepared\_와 maxQueuedRequestsDevice\_ 검사 없이 doQueueRequest를 직접 부릅니다.

어느 경로로 들어오든 요청은 queuedRequests\_에 들어가 시퀀스 번호를 받은 뒤 취소 표시를 검사합니다. 따라서 이미 취소된 요청도 번호를 소비하고, 장치 큐 함수를 부르지 않은 채 completeRequest로 끝납니다. 표시가 없는데 장치 큐 함수가 0이 아닌 값을 돌려주면 cancelRequest가 취소한 뒤 완료하며, 이때 대기 중인 버퍼마다 버퍼 완료 신호가 먼저 나갑니다.

장치 큐 실패는 호출자에게 반환값으로 전달되지 않고, 버퍼 취소 신호와 RequestCancelled 상태로 관찰됩니다. 완료 뒤의 통지는 정상 요청과 같은 규칙을 따르므로, 앞 요청이 Pending이면 실패한 요청도 상태만 바뀐 채 큐에 남아 한도를 차지합니다.

FrameCancelled가 아닌 오류 상태의 버퍼는 요청을 취소로 만들지 않아 RequestComplete로 끝날 수 있습니다. stop 중에 통지된 요청은 status가 RequestCancelled인지 확인하시기 바랍니다.

## 설정 적용의 상태와 유효성 경계

설정은 상태가 허용되고 validate가 Valid를 돌려줄 때만 핸들러로 넘어가며, Adjusted와 Invalid는 같은 오류로 거절됩니다.

```mermaid
flowchart TB
  v1["상태 검사"]
  v2["음수 오류 반환"]
  v3["Stream 비우고 validate"]
  v4["-EINVAL 거절"]
  v5["핸들러 configure"]
  v6["핸들러 오류 반환"]
  v7["활성 Stream 목록 재구성"]
  v1 -->|"허용 상태 아님"| v2
  v1 -->|"허용 상태"| v3
  v3 -->|"Valid 아님"| v4
  v3 -->|"Valid"| v5
  v5 -->|"핸들러 오류"| v6
  v5 -->|"핸들러 성공"| v7
```

Camera는 상태와 유효성만 직접 판단하고 실제 스트림 구성은 핸들러에 맡깁니다. 상태가 Acquired나 Configured가 아니면 음수 오류를 그대로 돌려주며, 문서와 상태 테스트는 이를 -EACCES로 보여 줍니다. 허용되면 모든 StreamConfiguration의 Stream을 nullptr로 먼저 지운 뒤 validate를 호출하고, Valid가 아니면 Adjusted든 Invalid든 같은 -EINVAL로 거절합니다.

Stream을 지우는 변경은 설정 객체에 남으므로 거절된 뒤에도 유효합니다. 반면 activeStreams\_ 비우기는 핸들러 성공 뒤에 실행되므로, 거절되거나 핸들러가 오류를 돌려줄 때는 이전 활성 스트림이 유지됩니다. 핸들러 오류는 받은 값 그대로 반환됩니다.

핸들러가 성공한 뒤에는 활성 스트림 목록을 다시 채우며 Stream 연결을 확인합니다. 연결이 비어 있을 때 Fatal 로그 뒤 코드가 실행되는지는 확인되지 않으므로 반환값을 단정하지 않습니다. validate가 설정 객체에 남기는 다른 부작용과 rkisp1 핸들러 내부도 자료로 확인되지 않습니다.

사용 중인 핸들러의 configure가 모든 StreamConfiguration에 Stream을 연결하는지 확인하시기 바랍니다.

## 요청 생성과 제출의 검사 순서

요청은 Configured나 Running에서 만들 수 있지만 제출은 Running에서만 가능하며, 제출 검사는 상태, 소속, 요청 내용 순서로 이어집니다.

```mermaid
flowchart TB
  v1["Running 검사"]
  v2["소속 검사"]
  v3["요청 내용 검사"]
  v4["패치 후 핸들러 큐"]
  v5["거절 반환"]
  v1 -->|"Running이면"| v2
  v1 -->|"아니면 상태 오류"| v5
  v2 -->|"같은 카메라"| v3
  v2 -->|"다르면 -EXDEV"| v5
  v3 -->|"모두 통과"| v4
  v3 -->|"내용 문제 -EINVAL"| v5
```

createRequest는 Configured나 Running이 아니면 nullptr을 돌려주고, 만든 요청을 핸들러에 등록합니다. 제출은 Running이 아니면 첫 검사에서 상태 오류가 나며, 상태 테스트에서 Configured 상태에 직접 생성한 Request를 제출하면 -EACCES를 받습니다. 소속 검사까지 가지 못하므로 다른 카메라 요청 여부는 이 단계에서 드러나지 않습니다.

Running에서는 다른 카메라가 만든 요청이 -EXDEV로 거절됩니다. 이어서 Pending이 아닌 요청, 카메라의 제어 정보를 쓰지 않는 요청, 버퍼가 없는 요청, 활성 스트림이 아닌 버퍼를 담은 요청이 모두 -EINVAL로 거절됩니다.

모두 통과하면 patchControlList가 제어를 채웁니다. 카메라 controlInfo에 AnalogueGainMode나 ExposureTimeMode가 있고 요청에 아직 없을 때만 해당 제어가 추가됩니다. 그 뒤 PipelineHandler::queueRequest를 Queued 유형으로 부르지만, 이후 코드는 발췌에서 잘려 반환값은 확인되지 않습니다.

addBuffer는 stream이 null이면 -EINVAL, 펜스가 남은 버퍼나 같은 스트림의 중복이면 -EEXIST를 돌려주며, reuse 본문은 자료에 없습니다. 제출이 거절될 때는 반환 코드로 어느 검사에서 걸렸는지 구분하시기 바랍니다.

## cam의 요청 생성, 제출 제한, 취소 무시

cam은 생성 단계 실패를 즉시 반환하고, 제출 직전에 촬영 제한을 검사하며 스크립트가 있을 때만 제어값을 병합하고, 취소된 요청은 출력 없이 버립니다.

```mermaid
flowchart TB
  v1["queueRequest 래퍼"]
  v2["한도 도달 시 0 반환"]
  v3["스크립트 제어값 병합"]
  v4["카운터 증가 후 제출"]
  v5["requestComplete"]
  v6["취소 요청 버림"]
  v7["processRequest 예약"]
  v1 -->|"촬영 제한 도달"| v2
  v1 -->|"스크립트 있음"| v3
  v1 -->|"스크립트 없음"| v4
  v3 -->|"병합 뒤"| v4
  v4 -->|"완료 신호"| v5
  v5 -->|"RequestCancelled"| v6
  v5 -->|"그 외 상태"| v7
```

cam은 스트림마다 버퍼를 할당하고 할당된 개수의 최솟값으로 nbuffers를 줄인 뒤, i번째 요청에 모든 스트림의 i번째 버퍼를 넣습니다. 할당 실패와 요청 생성 실패는 -ENOMEM, 버퍼 추가 실패는 받은 오류 그대로 반환하며, 루프 중간에서 반환하면 앞서 만든 요청이 requests\_에 남습니다.

제출 래퍼는 촬영 제한에 도달하면 오류 없이 0을 반환합니다. 따라서 촬영 제한이 시작 루프의 제출 개수보다 작으면 남은 요청이 조용히 제출되지 않으며, 이것은 오류가 아닙니다. 사용 중인 옵션에서 capture 한도와 버퍼 개수 중 어느 쪽이 작은지 확인하시기 바랍니다.

제한 미만이면 스크립트가 있을 때만 해당 프레임 제어값을 OverwriteExisting으로 병합하고, 없으면 병합 없이 카운터를 올린 뒤 바로 제출합니다. 카운터는 제출 성공과 무관하게 오릅니다. 시작 루프에서 제출이 실패하면 카메라와 싱크를 멈추고 오류를 반환합니다.

취소된 요청은 출력도 카운트도 재제출도 없이 버려집니다. 나머지는 processRequest에서 정보 줄을 출력하며, 메타데이터 옵션이 켜져 있으면 제어 이름과 값을 줄마다 더 출력합니다. sink가 요청을 붙잡으면 requeue가 false여서 processRequest가 재제출하지 않고, sinkRelease가 나중에 reuse 후 queueRequest를 부릅니다.

한도에 도달하면 captureDone을 내보내고 재제출하지 않으며, 그 뒤 도착하는 요청은 출력 없이 반환됩니다. 재제출 경로는 반환값을 확인하지 않습니다. 캡처 테스트는 vimc 스트림 하나로 같은 흐름을 보며 완료 순서나 장치 큐 실패는 검사하지 않습니다.
