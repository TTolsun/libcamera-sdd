# Android 요청 기술자와 스트림별 결과 수명

검토용 문서

사진을 찍자 셔터 알림이 왔고 촬영 한 건을 나타내는 libcamera Request도 완료되었는데, JPEG 결과는 아직 기다리는 중일 수 있습니다. 공개 libcamera의 Android 어댑터는 필요한 후처리가 끝나고 앞서 접수한 Request의 결과를 보낼 수 있어야 이 결과를 전달합니다.

요청 기술자 `Camera3RequestDescriptor`는 Request 하나의 출력별 버퍼 정보와 상태를 기록해 아직 끝나지 않은 출력을 확인합니다. 출력 스트림에 딸린 작업 스레드 `PostProcessorWorker`는 JPEG 변환 같은 후처리를 맡으며, 대기 중인 출력이 모두 끝나야 기술자가 결과를 보낼 수 있는 상태가 됩니다.

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [요청 기술자의 생성과 해제 과정](#d1-fig-developers-descriptor-ownership)

## 요청 기술자의 소유 관계와 해제 시점

processCaptureRequest는 Android 요청을 받으면 기술자를 만듭니다. 기술자는 출력별 버퍼 정보와 설정, libcamera Request, 결과 메타데이터를 보관합니다. Request의 cookie에는 기술자 주소가 담겨 있어서 완료 콜백이 같은 기술자를 다시 찾습니다.

기술자가 가리키는 모든 메모리를 소유하는 것은 아닙니다. Android 버퍼 핸들은 전달받은 것을 가리키고, 내부 버퍼는 CameraStream의 풀에서 빌립니다.

정상 흐름에서는 processCaptureRequest가 기술자를 `descriptors_` 큐에 넣고 `Camera::queueRequest`의 반환값을 확인하지 않은 채 0을 반환합니다. 요청이 즉시 거부되면 완료를 기다리는 해당 기술자와 순서대로 보내야 할 후속 결과가 대기할 수 있습니다. 완료된 기술자는 sendCaptureResults가 큐에서 꺼내 `process_capture_result`를 호출한 뒤 해제합니다. 뒤에서 설명할 stop은 결과 콜백 없이 큐를 비우는 별도 경로입니다.

요청이 정상으로 접수되고 후처리가 필요한 경우입니다.

### <a id="d1-fig-developers-descriptor-ownership"></a>요청 기술자의 생성과 해제 과정

```mermaid
flowchart TB
  v1["접수 · 기술자 생성 · 출력 정보와 Request를 담아 큐에 보관합니다."]
  v2["캡처 완료 · 기술자 재확인 · cookie로 찾은 기술자는 후처리가 남아 있으면 대기합니다."]
  v1 --> v2
  v3["후처리 끝 · 완료 표시 · 대기 중인 출력이 모두 끝나면 전달할 수 있는 상태가 됩니다."]
  v2 --> v3
  v4["전달 · 콜백 후 해제 · 큐 맨 앞에서 결과를 보낸 뒤 기술자를 해제합니다."]
  v3 --> v4
```

## 스트림 종류별 버퍼 공급과 Fence 책임

Android 출력이 모두 libcamera 스트림과 일대일로 대응하지는 않습니다. Direct는 Android 버퍼를 캡처에 바로 쓰고, Internal과 Mapped는 캡처한 원본을 읽어 Android 목적지 버퍼에 결과를 씁니다. JPEG는 같은 크기의 비JPEG 구성이 있으면 Mapped가 되고, 없으면 NV12 구성을 추가한 Internal이 됩니다.

Mapped의 원본인 Direct 출력이 이번 요청에 없으면 내부 버퍼를 빌려 원본 libcamera 스트림에 넣습니다. Fence는 버퍼를 사용해도 되는 시점을 알리는 신호입니다. Direct의 acquire Fence는 Request에 넘기고, 완료 뒤 `FrameBuffer`에 남아 있으면 회수해 release_fence로 돌려줍니다.

Internal과 Mapped의 목적지 Fence는 `CameraStream::process`가 worker에 작업을 넣기 전에 최대 300 ms를 기준으로 poll하여 기다립니다. 성공하면 닫고, 실패하면 남은 Fence를 release_fence로 반환합니다.

| 종류 | 캡처 원본과 목적지 | 목적지 Fence 처리 |
| --- | --- | --- |
| Direct | Android 버퍼에 바로 캡처합니다. | Request에 넘기고 남은 Fence를 회수합니다. |
| Internal | 내부 버퍼를 읽어 Android 버퍼에 씁니다. | 후처리 전에 어댑터가 기다립니다. |
| Mapped | Direct 원본이나 대신 넣은 내부 버퍼를 읽어 Android 버퍼에 씁니다. | 후처리 전에 어댑터가 기다립니다. |

## JPEG 후처리의 성공과 실패 경로

Request가 정상 완료되면 어댑터는 셔터를 알리고 결과 메타데이터를 만든 뒤 후처리를 시작합니다. PostProcessorJpeg는 인코딩에 성공하면 목적지 버퍼에 JPEG 크기 정보를 기록하고 ANDROID_JPEG_SIZE를 추가합니다.

원본을 찾지 못하거나 Fence 대기, 목적지 준비, 인코딩에서 실패가 확인되면 해당 버퍼를 오류로 표시하고 CAMERA3_MSG_ERROR_BUFFER를 알립니다. 빌린 내부 버퍼는 Fence 대기나 목적지 준비가 실패한 때와 후처리 완료 통지를 받은 때에 성공과 실패를 가리지 않고 풀에 반환합니다. 반면 원본을 찾지 못한 분기에는 내부 버퍼를 풀에 반환하는 호출이 없습니다.

성공 상태가 JPEG 데이터의 온전함까지 보장하지는 않습니다. libjpeg 경로의 jpeg_mem_dest는 공간이 부족하면 다른 메모리를 다시 할당할 수 있어 출력이 원래 버퍼에 쓰이지 않습니다. 현재 코드에서는 이 상황을 실패로 바꾸는 검사가 보이지 않습니다. ChromeOS 빌드의 JEA 인코더는 경로가 다르므로 따로 확인해야 합니다.

libcamera Request가 정상 완료된 Request를 전제로 합니다.

### JPEG 출력의 후처리 흐름

```mermaid
flowchart TB
  v1["완료 · 셔터 알림 · 후처리 결과보다 먼저 촬영 시점을 알립니다."]
  v2["준비 · 원본과 목적지 확인 · 목적지 Fence를 기다리고 버퍼를 준비합니다."]
  v1 --> v2
  v3["인코딩 · worker의 JPEG 변환 · 작업 스레드가 원본을 읽어 JPEG를 만듭니다."]
  v2 --> v3
  v4["통지 · 버퍼 상태 반영 · 확인된 실패는 버퍼 오류가 되고 남은 작업이 없으면 기술자가 완료됩니다."]
  v3 --> v4
```

## 접수 순서를 따르는 Android 결과 전달

JPEG가 필요한 Request A를 접수한 뒤 미리보기만 필요한 Request B를 접수했다고 가정하겠습니다. B가 먼저 완료되어도 A의 후처리가 남아 있으면 B의 결과는 큐에서 기다립니다. 반면 B의 셔터는 B의 캡처 완료를 처리할 때 알리므로 A의 결과보다 먼저 도착할 수 있습니다.

오류의 범위에 따라서도 결과가 달라집니다. Request가 정상 완료되지 않으면 CAMERA3_MSG_ERROR_REQUEST를 알리고 모든 출력 버퍼를 오류로 반환하며, 이 경로에서는 셔터와 후처리를 실행하지 않습니다.

후처리 버퍼 하나가 실패하면 그 버퍼만 오류로 바꾸고 다른 버퍼는 각자의 상태를 유지합니다. 기술자 전체에도 오류가 표시되어 partial_result는 1로 설정되지 않습니다. 두 오류 결과 모두 큐의 순서에 따라 전달됩니다.

A와 B 순서로 접수했고 두 캡처가 모두 성공한 경우입니다.

### 먼저 끝난 요청이 기다리는 순서

```mermaid
flowchart TB
  v1["접수 · A 다음 B · 두 기술자가 접수 순서대로 큐에 놓입니다."]
  v2["A 완료 · A 셔터와 후처리 · A는 JPEG 변환이 끝나기를 기다립니다."]
  v1 --> v2
  v3["B 완료 · B 셔터 · B는 완료되었지만 결과는 A 뒤에 머뭅니다."]
  v2 --> v3
  v4["A 종료 · A와 B 전달 · A의 결과를 보낸 다음 B의 결과를 보냅니다."]
  v3 --> v4
```

## 정지 중 후처리의 수명 위험

flush는 실행 중인 카메라의 상태를 Flushing으로 바꾸고 camera\_의 stop을 호출합니다. `CameraStream::flush`는 호출하지 않으므로, flush가 반환했다는 사실만으로 모든 후처리 결과가 전달되었다고 판단할 수 없습니다.

`CameraDevice::stop`은 close와 새 스트림 구성에서 호출됩니다. 카메라를 멈춘 뒤 descriptors\_를 비우고 streams\_를 해제합니다. worker의 종료 대기는 스트림을 해제하는 과정에 있고, 내부 버퍼 해제도 그 대기보다 앞섭니다.

따라서 후처리가 실행 중이면 이미 해제된 기술자 정보나 내부 버퍼에 접근할 가능성이 있습니다. 코드 읽기에 따른 판단이며 실행으로 재현한 결함은 아닙니다. 종료 경로를 바꿀 때는 작업 접수 차단, 실행 중인 작업의 종료, 결과 처리, 기술자와 버퍼 해제의 순서를 확인해야 합니다.

Flushing 중 새로 접수한 Request는 요청 오류로 완료합니다. 이때 Direct 버퍼의 Fence를 Request에서 회수하거나 빌린 내부 버퍼를 풀에 반환하는 호출은 보이지 않으므로 함께 시험해야 합니다. 일반 Request 실패 경로도 내부 버퍼 반환을 확인할 대상입니다.

후처리 작업이 남은 상태에서 stop을 호출한 경우를 코드 순서로 나타냅니다.

### stop의 자원 해제 순서

```mermaid
flowchart TB
  v1["1 · 카메라 정지 · camera_의 stop을 호출합니다."]
  v2["2 · 기술자 큐 비우기 · 큐의 기술자는 결과 콜백 없이 해제됩니다."]
  v1 --> v2
  v3["3 · 내부 버퍼 해제 · 스트림 소멸자가 내부 버퍼와 할당기를 먼저 정리합니다."]
  v2 --> v3
  v4["4 · worker 종료 대기 · 그 뒤 멤버를 해제하면서 작업 스레드가 끝나기를 기다립니다."]
  v3 --> v4
```

[Android 필수 출력과 JPEG 오류 결과의 인수 시험](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html#vendor-android-results) · [연결 알림과 사용권](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-developers.html) · [스트림 후보와 경로](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html) · [버퍼 할당과 등록](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) · [Fence 대기와 회수](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html) · [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) · [Request 취소와 재사용](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html)
