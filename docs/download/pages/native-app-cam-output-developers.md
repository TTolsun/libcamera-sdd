# cam의 촬영 완료와 파일 저장

검토용 문서

cam으로 한 장을 찍고 완료 줄까지 봤는데 저장하려던 폴더가 비어 있을 수 있습니다. 완료 줄은 Request 처리를 알릴 뿐이며 파일 저장의 성공까지 알려 주지는 않으므로, 오류 출력과 실제 파일을 따로 확인해야 합니다.

[설정과 Request 객체의 참조와 수명](https://ttolsun.github.io/libcamera-sdd/index.html#fig-objects) · [cam 세션의 준비와 정상 종료 순서](#d1-fig-developers-app-call-order)

## 앱의 호출 순서

처음 열 코드는 CameraSession입니다. 생성자가 카메라를 고른 뒤 acquire, generateConfiguration, validate를 수행하고, `CameraSession::start`가 설정 적용부터 Request 등록까지 이어 갑니다. `Camera::start`가 실패하면 싱크를 멈추고, 최초 `queueRequest`가 실패하면 카메라와 싱크를 모두 멈춥니다.

정상 촬영에서는 완료된 Request를 이벤트 루프의 processRequest가 처리합니다. 취소된 Request는 requestComplete가 무시합니다. 촬영 한도에 도달하면 다시 등록하지 않고 captureDone을 보냅니다. 정상 종료에서는 `Camera::stop`과 자원 정리를 마친 뒤 run이 반환하면서 세션 소멸자가 `Camera::release`를 호출해 카메라를 해제하고, 그다음에 `CameraManager::stop`을 호출합니다. 다만 여러 카메라 중 뒤의 세션이 시작에 실패하면 바로 반환하므로, 아래 종료 순서가 모든 실패 경로에 적용되지는 않습니다.

카메라 하나가 정상적으로 시작하고 종료하는 경우입니다.

### <a id="d1-fig-developers-app-call-order"></a>cam 세션의 준비와 정상 종료 순서

```mermaid
flowchart TB
  v1["구성 · 카메라 선택과 설정 검증 · CameraManager::start 뒤에 세션을 만들고 카메라를 점유합니다."]
  v2["준비 · 설정 적용과 자원 생성 · configure 뒤에 싱크를 설정하고 버퍼를 할당해 Request에 연결합니다."]
  v1 --> v2
  v3["시작 · 싱크와 카메라의 시작 · 싱크 start, Camera::start, queueRequest 순으로 호출합니다."]
  v2 --> v3
  v4["종료 · 촬영 정지와 자원 정리 · Camera::stop 뒤에 싱크, Request, 할당기를 차례로 정리합니다."]
  v3 --> v4
  v5["마감 · 카메라 관리자의 정지 · 세션 소멸자가 Camera::release를 호출한 뒤 마지막으로 CameraManager::stop을 호출합니다."]
  v4 --> v5
```

## 싱크의 버퍼 보유와 반환

싱크는 완료된 프레임을 화면이나 파일로 소비하는 객체입니다. processRequest가 `true`를 반환하면 cam은 한도가 남은 경우 곧바로 reuse의 `ReuseBuffers` 옵션으로 Request를 되살려 다시 등록합니다. `false`를 반환하면 싱크가 requestProcessed를 보낼 때까지 Request와 그 버퍼를 보유하며, 신호를 받은 sinkRelease가 다시 등록합니다.

FileSink는 쓰기를 마친 뒤 항상 `true`를 반환합니다. KMSSink는 다음 화면 완료 때 이전에 표시하던 Request를 돌려주며, 이미 대기 중인 화면이 있으면 새 Request를 보유하지 않고 `true`를 반환합니다. `KMSSink::stop`은 보유 객체를 정리하지만 requestProcessed를 보내지는 않습니다.

KMSSink가 화면 표시를 위해 Request를 받아들인 경우입니다.

### 화면 싱크의 Request 보유와 반환

```mermaid
flowchart TB
  v1["접수 · 화면 표시 요청 · processRequest가 false를 반환해 싱크가 Request를 보유합니다."]
  v2["표시 · 화면 적용 완료 · 해당 Request는 현재 화면의 버퍼로 남습니다."]
  v1 --> v2
  v3["교체 · 다음 화면의 완료 · 싱크가 이전 Request에 대해 requestProcessed를 보냅니다."]
  v2 --> v3
  v4["반환 · Request의 재등록 · 한도가 남아 있으면 sinkRelease를 거쳐 카메라에 다시 등록됩니다."]
  v3 --> v4
```

## 파일 출력의 준비 실패

setFilePattern이 오류를 반환하는 경우는 TIFF 지원 없이 빌드한 cam에 DNG 출력을 지정한 때입니다. 이때는 `CameraSession::start`가 중단되고 cam이 실패로 종료합니다.

이 단계는 폴더의 존재와 쓰기 권한을 검사하지 않습니다. 따라서 없는 폴더를 지정해도 촬영은 시작되고, 파일을 열 때 비로소 실패합니다. 버퍼를 읽기 위한 mapBuffer에는 반환값이 없으며 매핑 결과는 assert로 확인합니다.

## Request 완료 뒤의 쓰기 실패

FileSink의 writeBuffer는 반환값이 없는 함수입니다. 열기나 쓰기가 실패하면 표준 오류에 메시지를 남기지만, processRequest는 여전히 `true`를 반환합니다. 완료 줄, 촬영 횟수, 재등록, 종료 코드에는 이 실패가 반영되지 않으므로 종료 코드가 0이어도 파일이 없을 수 있습니다.

바이너리 출력에서 쓰기 오류나 부분 쓰기가 생기면 남은 플레인을 쓰지 않으며, 이미 만든 부분 파일도 지우지 않습니다. close의 결과는 확인하지 않습니다. bytesused가 매핑 크기보다 크면 경고를 내고 매핑 크기까지만 씁니다.

| 확인한 현상 | 먼저 볼 지점 |
| --- | --- |
| 파일이 없음 | `--file` 지정 여부, 실행 위치, failed to open file 메시지 |
| 파일이 작음 | write error 또는 payload size 메시지 |
| DNG나 PPM이 없음 | failed to write로 시작하는 메시지 |

## # 이름 규칙과 파일 열기

`--file`에 이름을 주지 않으면 frame-#.bin을 쓰고, 이름이 /로 끝나면 이 기본 이름을 덧붙입니다. 첫 번째 # 하나는 카메라와 스트림 이름, 6자리 이상의 순번으로 바뀝니다. 예를 들어 첫 카메라의 첫 스트림에서 순번이 0이면 frame-cam0-stream0-000000.bin이 됩니다.

도움말은 파일 이름의 #를 설명하지만 코드는 경로 전체에서 첫 #를 찾습니다. 폴더 이름에 #가 있으면 그곳이 바뀌어 의도한 폴더를 열지 못할 수 있습니다.

| 바이너리 출력 이름 | 파일을 여는 방식 |
| --- | --- |
| # 있음 | 같은 이름의 기존 내용을 비우고 다시 씀 |
| # 없음 | 기존 파일 뒤에 이어 씀 |

[통합 언어·버전과 저장 시험](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html#vendor-save-test) · [카메라 발견](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html) · [스트림 후보와 경로](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html) · [버퍼 할당과 등록](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html) · [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html) · [Request 취소와 재사용](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html)
