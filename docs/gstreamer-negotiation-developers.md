# GStreamer 출력과 샘플 수명

미리보기를 켰는데 상대쪽에서 영상 조건을 받아들였다는 응답만 오고 화면은 비어 있을 수 있습니다. 조건을 맞춘 뒤에도 카메라 시작과 Request 제출, 영상 전달이 이어져야 하기 때문입니다. 전달된 영상을 앱이 보관하면 화면을 끈 뒤에도 원본 메모리가 남을 수 있습니다.

[앱에서 카메라까지의 연결 경로](index.md#fig-stack) · [조정된 설정의 협상 순서](#fig-developers-adjusted-result-acceptance)
{: .chapter-route}

## 출력 조건의 조정과 수락 {#caps-configuration-conversion}

영상 포맷과 크기 같은 조건을 담은 caps를 각 연결 지점인 패드 뒤에 지정합니다. 카메라는 camera-name으로, 용도는 각 패드의 stream-role로 고르고 추가 출력에는 src_%u 요청 패드를 씁니다. 여러 패드의 framerate는 같은 값으로 지정합니다.

협상의 중심인 gst_libcamera_src_negotiate는 패드마다 상대가 지원하는 조건을 조회하고 후보를 스트림 설정으로 옮깁니다. 너비와 높이가 모두 고정된 후보를 범위 후보보다 우선하므로 원하는 크기가 분명하면 둘 다 지정합니다. 포맷 이름은 그대로 같지 않을 수 있으며 GStreamer의 RGB는 libcamera의 BGR888에 대응합니다.

검증 결과가 `Adjusted`이면 카메라에 조정된 설정을 적용한 뒤 상대의 수락을 확인합니다. 앞 패드에 새 조건을 전달한 뒤 다른 패드에서 거절될 수 있고, 거절해도 카메라가 이전 설정으로 돌아간다고 보장되지 않습니다. 수락 뒤에도 버퍼 준비와 촬영이 남으므로 모든 패드에 허용된 조건의 영상이 계속 도착하는지 확인합니다.

검증이 출력 설정을 삭제해 패드보다 적게 남기면 이후 접근의 동작이 정의되지 않아 정상적인 오류 통지도 보장되지 않습니다. 필요한 출력 수가 검증 뒤에도 유지되는 조합만 지원하고 실제 장치에서 확인합니다.

### 조정된 설정의 협상 순서 {#fig-developers-adjusted-result-acceptance}

~~~mermaid
flowchart TB
  v1["검증 · 설정 후보 조정 · validate가 요청한 값의 일부를 바꿉니다."]
  v2["설정 · 카메라 설정 적용 · Camera::configure가 조정된 설정을 적용합니다."]
  v1 --> v2
  v3["조회 · 패드 수락 확인 · 각 패드의 수락 여부를 조회합니다. 앞 패드에 전달한 뒤 뒤 패드가 거절할 수 있습니다."]
  v2 --> v3
  v4["전달 · caps 이벤트 전송 · 수락 조회 직후 해당 패드에 새 caps를 보내고 다음 패드에서 조회와 전달을 반복합니다."]
  v3 --> v4
  v5["할당 · 버퍼와 풀 준비 · 할당에 성공해야 협상이 끝납니다."]
  v4 --> v5
~~~

[미리보기와 RAW의 허용 조건](stream-candidates-pipeline-limits-vendors.md#vendor-basics)

## 재협상 실패와 Request {#runtime-renegotiation-failure}

영상이 흐르는 중 조건 변경이 요청돼도 곧바로 카메라를 멈추지는 않습니다. 현재 조건으로 상대를 조회한 결과가 비었거나 첫 구조가 현재와 다를 때 카메라를 멈추고 대기 중인 Request를 정리한 뒤 다시 협상합니다.

최초 협상에 실패하면 오류를 알리고 작업을 멈춘 뒤 반환합니다. 실행 중 재협상에 실패하면 오류와 작업 중지를 요청해도 같은 반복에서 `Camera::start`와 촬영 한 건을 묶은 Request의 제출까지 진행합니다. 시작 반환값을 확인하지 않으므로 호출만 보고 재시작 성공으로 판단하면 안 됩니다.

`GstLibcameraSrcState::queueRequest`는 패드마다 버퍼를 미리 마련하는 풀에서 버퍼를 얻습니다. 하나라도 부족하면 이미 얻은 버퍼를 놓고 기다릴 수 있으며, 노출 시간 같은 대기 중인 촬영 제어 값은 남아 재시도에 쓰입니다. 모든 버퍼를 확보한 뒤에야 제어 값을 Request에 옮기고 대기 목록에서 소비합니다. Request 생성에 실패하면 자원 오류를 알리고 멈춥니다. `Camera::queueRequest`가 제출을 거절해도 반환값을 확인하지 않으므로 제어 값이 자동으로 재시도된다고 기대하면 안 됩니다. 영상이 없으면 제출 거부 로그와 완료 신호를 함께 살펴보고, 오류가 나면 검증된 조건으로 파이프라인을 다시 구성하며 필요한 제어 값을 다시 설정합니다.

### 재협상 실패 뒤의 같은 반복 {#fig-developers-runtime-renegotiation-failure}

~~~mermaid
flowchart TB
  v1["중지 · 캡처 중지 · 카메라를 멈추고 완료 큐를 비웁니다."]
  v2["실패 · 오류와 중지 요청 · 오류를 알리고 작업 중지를 요청합니다."]
  v1 --> v2
  v3["시작 · 카메라 시작 호출 · 반환값을 확인하지 않습니다."]
  v2 --> v3
  v4["제출 · Request 생성과 제출 · 작업 함수가 계속 실행됩니다."]
  v3 --> v4
~~~

[설정 조정과 적용 전 재검증](stream-candidates-pipeline-limits-developers.md#dev-configure-revalidation)

## 샘플 보관과 원본 버퍼 인계 {#sample-source-memory}

앱이 받은 샘플은 영상 버퍼인 GstBuffer를 가리키고, 버퍼에는 영상 메모리인 GstMemory가 연결됩니다. 원본 경로에서는 이 메모리가 카메라 프레임의 각 구획을 감싸므로 샘플을 오래 보관하면 재사용할 프레임이 줄어 새 Request가 기다릴 수 있습니다.

Request를 만들 때 RequestWrap의 `attachBuffer()`는 프레임 버퍼를 Request에 넣고 나중에 찾을 GstBuffer 포인터를 cookie에 보관합니다. 완료 후 `processRequest()`는 `detachBuffer()`로 포인터를 꺼내고 cookie를 비웁니다. 취소되거나 버퍼 부족으로 제출되지 않은 Request는 RequestWrap이 남은 버퍼 참조를 해제합니다.

영상의 줄 간 바이트 간격이 맞지 않고 받는 쪽의 영상 메타 지원이 확인되지 않으며 포맷이 ENCODED가 아니면 별도 풀에 복사합니다. 복사 뒤에는 원본 버퍼의 참조를 놓으므로 복사본 보관이 원본을 붙잡지 않습니다. 오래 보관할 영상은 앱 소유의 별도 메모리에 복사한 뒤 원본 샘플을 해제하고, 사용하는 복사 API가 메모리까지 복제하는지 확인합니다.

### Request 사이의 GstBuffer 포인터 인계 {#fig-developers-cookie-buffer-handoff}

~~~mermaid
flowchart TB
  v1["획득 · 풀에서 버퍼 확보 · GstBuffer에 프레임의 모든 플레인 메모리가 붙습니다."]
  v2["제출 전 · attachBuffer 호출 · cookie가 GstBuffer 포인터를 보관합니다."]
  v1 --> v2
  v3["완료 · requestCompleted 처리 · RequestWrap이 완료 큐로 이동합니다."]
  v2 --> v3
  v4["처리 · detachBuffer 호출 · 포인터를 넘겨받고 cookie를 0으로 바꿉니다."]
  v3 --> v4
~~~

## 종료 뒤 참조 반환과 읽기 한계 {#null-retention-limits}

소스 요소를 NULL 상태로 내리면 카메라를 멈추고 풀과 소스가 가진 할당자 참조를 해제합니다. 보관 중인 샘플의 메모리가 할당자를 계속 참조할 수 있으므로 NULL 전환만으로 원본 메모리가 회수됐다고 판단하지 않습니다.

프레임의 메모리 구획이 모두 반환되어야 해당 프레임을 다시 쓸 수 있습니다. 버퍼 껍데기가 풀에 돌아오거나 마지막 구획이 반환되는 일은 재사용 준비를 뜻할 수 있지만 실제 메모리 해제와는 다릅니다. 다른 샘플이나 버퍼가 같은 메모리를 보관하는지도 확인합니다.

기존 시험은 샘플을 보관한 채 NULL로 전환한 뒤 해제할 때 충돌이 없는지만 확인하며 전환 뒤 픽셀을 읽거나 회수량을 측정하지 않습니다. 제품에서는 필요한 종료 후 읽기와 픽셀 보존을 별도로 시험합니다. 회수는 모든 보유자의 참조 해제를 확인한 뒤 장치에서 유효성을 확인한 사용량 지표로 여러 차례 비교합니다.

### 보관 샘플이 남은 종료 순서 {#fig-developers-null-retention-limits}

~~~mermaid
flowchart TB
  v1["NULL · 소스 요소 정리 · 샘플의 메모리가 할당자를 계속 참조합니다."]
  v2["해제 · 마지막 샘플 참조 종료 · 다른 보유자가 없으면 메모리가 반환됩니다."]
  v1 --> v2
  v3["정리 · 할당자 dispose · 큐의 FrameWrap을 삭제합니다."]
  v2 --> v3
  v4["최종 · 할당자 finalize · 버퍼 할당자 다음에 관리자 참조를 삭제합니다."]
  v3 --> v4
~~~

[부분 신호 뒤 Fence 회수](stream-candidates-pipeline-limits-vendors.md#vendor-partial-signal)
