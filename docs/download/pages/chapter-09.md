# 임포트 준비 실패와 자원 회수 경계

정본 · 사람 검토 대기

## 개수 경계가 소스에서 확인되는 범위

제공된 소스에는 버퍼 개수 4를 기준으로 갈리는 분기가 없고, 확인되는 분기는 드라이버가 확보한 개수가 요청보다 적은지 하나뿐입니다.

```mermaid
flowchart TB
  v1["start 전달"]
  v2["요청 개수"]
  v3["확보 개수 비교"]
  v4["0개 재요청"]
  v5["ENOMEM 반환"]
  v6["캐시 생성"]
  v1 -->|"가공 없이 넘긴다"| v2
  v2 -->|"비교된다"| v3
  v3 -->|"부족하면 수행한다"| v4
  v4 -->|"뒤이어 반환한다"| v5
  v3 -->|"충분하면 진행한다"| v6
```

경로 시작 함수인 RkISP1Path::start는 받은 bufferCount를 그대로 importBuffers에 넘기고, 개수를 바꾸거나 검사하지 않습니다. 개수가 드라이버에 요청되는 requestBuffers에서는 확보 개수가 요청보다 적을 때 0개를 다시 요청해 되돌린 뒤 -ENOMEM을 반환하고, 이때 캐시는 만들어지지 않습니다. 비교는 적은 경우만 검사하므로 더 많이 확보되어도 실패하지 않으며, 캐시 크기는 확보 개수가 아니라 호출자가 넘긴 개수입니다. requestBuffers의 앞부분과 start의 호출부가 제공되지 않았기 때문에 0개와 초과 처리, 4의 출처, cam의 스트림별 최소 할당 수, 메인·self 경로와 dewarper가 넘기는 값은 확인하지 못했습니다. 그러므로 소스에 없다는 결론은 제공된 범위에 한정됩니다. 테스트에 나오는 4는 캐시 교체 시험에서 8개의 절반일 뿐 임포트 경계가 아닙니다. 직접 확인할 일은 requestBuffers 앞부분과 start 호출부를 찾아 4가 어디서 나오는지 보는 것입니다.

## 시작 호출의 갈림길

RkISP1Path::start는 실행 중이면 바로 거절하고, 임포트 준비가 실패하면 회수 없이 반환하며, streamOn이 실패할 때만 releaseBuffers를 호출합니다.

```mermaid
flowchart TB
  v1["start 진입"]
  v2["running#95; 검사"]
  v3["importBuffers"]
  v4["streamOn"]
  v5["releaseBuffers"]
  v6["running#95; true"]
  v7["EBUSY 반환"]
  v8["임포트 오류 반환"]
  v9["streamOn 오류 반환"]
  v1 -->|"먼저 검사한다"| v2
  v2 -->|"실행 중이면 끝낸다"| v7
  v2 -->|"아니면 호출한다"| v3
  v3 -->|"실패하면 회수 없이 반환한다"| v8
  v3 -->|"성공하면 호출한다"| v4
  v4 -->|"실패하면 호출한다"| v5
  v5 -->|"뒤이어 반환한다"| v9
  v4 -->|"성공하면 설정한다"| v6
```

상태는 두 곳에 나뉘어 있습니다. RkISP1Path에는 running\_와 반환값이 있고, V4L2VideoDevice에는 memoryType\_, cache\_, queuedBuffers\_, state\_가 있습니다. 임포트가 실패하면 running\_는 false로 남고 start는 releaseBuffers를 따로 부르지 않으므로, 장치 쪽 상태는 실패한 분기에 따라 달라집니다. 이미 cache\_가 있으면 memoryType\_을 바꾸기 전에 -EINVAL로 끝나서 memoryType\_과 캐시가 그대로입니다. 반대로 캐시가 없을 때 개수 요청이 실패하면 memoryType\_만 DMABUF로 바뀐 채 남고 캐시는 없습니다. streamOn이 실패하면 releaseBuffers가 cache\_를 비우고 0개를 요청하지만 memoryType\_을 되돌리지는 않습니다. 이 단계에서 드라이버에 요청하는 것은 개수뿐이어서 실제 프레임 버퍼는 이후 큐잉에서 제공됩니다. FrameBufferAllocator는 응용이 버퍼를 구하지 못할 때 쓰는 선택 사항이므로, 시작 전 할당과 외부 제공은 이 임포트 준비와 별개입니다. 직접 확인할 일은 cam이 할당 클래스를 어느 스트림에 쓰는지 소스에서 보는 것입니다.

## 임포트 실패 두 갈래와 memoryType\_

같은 EINVAL 계열 실패여도 기존 캐시 충돌에서는 memoryType\_이 그대로이고, 개수 요청 실패에서는 DMABUF로 바뀐 채 남습니다.

```mermaid
flowchart TB
  v1["importBuffers 진입"]
  v2["cache#95; 검사"]
  v3["EINVAL 반환"]
  v4["memoryType#95; DMABUF"]
  v5["requestBuffers"]
  v6["캐시 생성"]
  v7["오류 반환"]
  v1 -->|"먼저 검사한다"| v2
  v2 -->|"캐시가 있으면 진행한다"| v3
  v3 -->|"memoryType#95; 유지한 채 <br/>반환한다"| v7
  v2 -->|"없으면 대입한다"| v4
  v4 -->|"뒤이어 호출한다"| v5
  v5 -->|"실패하면 캐시 없이 반환한다"| v7
  v5 -->|"성공하면 만든다"| v6
```

allocateBuffers로 만든 MMAP 캐시가 남아 있으면 임포트는 -EINVAL로 거절되고 memoryType\_은 MMAP이며 캐시도 그대로입니다. 캐시가 없는 상태에서 요청이 실패하면 memoryType\_만 DMABUF로 남고 캐시는 없습니다. 두 경우 모두 시작 함수는 releaseBuffers를 따로 부르지 않습니다. 문서의 -EBUSY 설명은 이 구현의 -EINVAL과 다르므로 반환 코드는 구현을 기준으로 삼아야 합니다. 직접 확인할 일은 MMAP 캐시를 둔 장치에 임포트를 호출해 반환 코드를 보는 것입니다.

## 큐잉 검사 순서와 인덱스 반환

큐잉은 중지 중, 캐시 부재, 캐시 조회, 플레인 수, 연속성 순으로 거르고, 인덱스를 얻은 뒤의 실패는 가드가 인덱스를 캐시로 돌려준 다음 호출자에게 오류 코드를 반환합니다.

```mermaid
flowchart TB
  v1["queueBuffer 진입"]
  v2["Stopping 검사"]
  v3["캐시 부재 검사"]
  v4["캐시 인덱스 조회"]
  v5["플레인 검사"]
  v6["QBUF 호출"]
  v7["queuedBuffers#95; 기록"]
  v8["가드의 인덱스 반납"]
  v9["오류 반환"]
  v10["가드 해제"]
  v1 -->|"먼저 검사한다"| v2
  v2 -->|"Stopping이면 ESHUTDOWN으로 <br/>끝낸다"| v9
  v2 -->|"아니면 검사한다"| v3
  v3 -->|"없으면 ENOENT로 끝낸다"| v9
  v3 -->|"있으면 호출한다"| v4
  v4 -->|"음수면 가드 없이 반환한다"| v9
  v4 -->|"인덱스를 얻으면 진행한다"| v5
  v5 -->|"부족이나 비연속이면 반납한다"| v8
  v5 -->|"통과하면 호출한다"| v6
  v6 -->|"실패하면 반납한다"| v8
  v6 -->|"성공하면 기록한다"| v7
  v7 -->|"뒤이어 해제한다"| v10
  v8 -->|"반납한 뒤 오류 코드를 <br/>돌려준다"| v9
```

캐시가 없으면 Fatal 로그를 남기고 -ENOENT를 반환하는 코드가 있지만, Fatal 로그가 프로세스를 끝내는지는 로그 구현이 없어서 -ENOENT에 실제로 도달하는지는 확인하지 못했습니다. 플레인 수가 부족하면 -EINVAL이고, 플레인이 더 많아도 연속 버퍼이면 검사를 통과합니다. 캐시에서 인덱스를 얻은 직후에 만들어지는 가드는 플레인 검사나 QBUF가 실패할 때 인덱스를 캐시로 돌려주며, 호출자는 인덱스 반납과 별개로 오류 코드를 받습니다. 인덱스 조회 자체가 실패하면 가드가 아직 없으므로 반납할 것도 없습니다. 성공하면 queuedBuffers\_에 기록하고 가드를 해제하며, 큐가 비어 있었다면 알림을 켭니다. 완료된 버퍼는 dequeueBuffer가 캐시에 인덱스를 돌려주고 큐 항목을 지운 뒤 프레임 버퍼를 반환하고, bufferAvailable이 이를 bufferReady로 내보냅니다. DQBUF가 실패하거나 큐에 없는 인덱스이면 null을 반환해서 신호가 나가지 않습니다. 직접 확인할 일은 플레인이 하나 모자란 버퍼로 큐잉한 뒤 같은 버퍼를 다시 큐잉할 수 있는지 보는 것입니다.

## 정지에서 streamOff 실패가 남기는 상태

RkISP1Path::stop은 streamOff 결과와 상관없이 버퍼 관리를 회수하고 running\_을 false로 두지만, 장치의 state\_와 queuedBuffers\_는 ioctl이 실패하면 그대로 남아 캐시 없이 큐 기록만 남을 수 있습니다.

```mermaid
flowchart TB
  v1["stop 진입"]
  v2["running#95; 검사"]
  v3["streamOff 호출"]
  v4["state#95;와 큐 기록 잔존"]
  v5["releaseBuffers"]
  v6["running#95; false"]
  v7["조기 반환"]
  v1 -->|"먼저 검사한다"| v2
  v2 -->|"false면 끝낸다"| v7
  v2 -->|"true면 호출한다"| v3
  v3 -->|"ioctl이 실패하면 남긴다"| v4
  v3 -->|"성공해도 호출한다"| v5
  v4 -->|"경고만 남기고 호출한다"| v5
  v5 -->|"뒤이어 설정한다"| v6
```

running\_가 false이면 stop은 아무것도 하지 않습니다. 그래서 임포트가 -EINVAL로 실패해 running\_가 false로 남은 경우에는 기존 캐시가 이 경로에서 회수되지 않습니다. 실행 중일 때 streamOff는 스트리밍 중이 아니고 큐도 비어 있으면 0만 반환하고, ioctl이 실패하면 state\_ 변경과 큐 정리 전에 반환하므로 state\_는 Streaming, queuedBuffers\_는 그대로입니다. stop은 경고만 남기고 releaseBuffers를 호출해 cache\_를 비우고 0개를 요청하므로 캐시는 없는데 큐 기록만 남은 상태가 됩니다. 이때 dequeueBuffer는 DQBUF 뒤에 queuedBuffers\_에서 인덱스를 찾으면 cache\_를 null 검사 없이 사용하므로, 남은 기록과 일치하는 인덱스가 dequeue되면 null cache\_를 역참조할 수 있습니다. 드라이버가 실제로 그런 인덱스를 돌려주는지, 알림이 계속 켜져 dequeue가 호출되는지, 커널이 0개 요청을 받아들이는지는 소스로 확인하지 못했습니다. 직접 확인할 일은 streamOff를 실패시킨 뒤 DQBUF 경로가 호출되는지 추적하는 것입니다.

## 소스만으로 정할 수 없는 경계

열기 방식의 초기 설정과 실패 후 잔존 자원, 메인·self와 dewarper의 전달값은 제공된 범위 밖입니다.

생성자는 CAPTURE_MPLANE과 MMAP을 기본값으로 두고 state\_를 Stopped로 둡니다. 두 열기 방식이 방향과 메타데이터 유형, 초기 비활성 알림을 어떻게 정하는지, 초기화 실패 시 무엇이 남는지는 발췌가 생략되어 확인하지 못했습니다. 테스트는 vimc에서 allocateBuffers 8개와 시작·정지 성공, 캐시 조회만 덮고 임포트 오류와 큐 오류는 덮지 않습니다. 직접 확인할 일은 생략된 열기 구간과 start 호출부를 읽고, 임포트 실패 후 memoryType\_ 값을 확인하는 단위 테스트를 추가할지 정하는 것입니다.
