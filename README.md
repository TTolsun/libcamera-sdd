# Camera HAL SDD

[한국어](https://ttolsun.github.io/libcamera-sdd/) · [English](https://ttolsun.github.io/libcamera-sdd/en/)

## For Vendors

고객사 개발자께서는 먼저 제품 구조와 첫 프레임에서 기본 제공 동작과 보드 확장의 경계를 확인해 주십시오. 그다음에는 필요한 기능을 고르시면 됩니다. 장치를 연결한다면 Pipeline Handler와 Sensor 항목을, 영상 출력과 Memory를 맞춘다면 Stream 설정과 외부 Buffer 항목을, 제품 플랫폼에 붙인다면 요청 처리와 Android 카메라 항목을 읽어 주십시오. 모든 장을 차례대로 읽지 않으셔도 됩니다.

- [제품 구조와 첫 Frame](https://ttolsun.github.io/libcamera-sdd/first-camera-check-vendors.html)
- [새 보드의 핸들러와 IPA](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-vendors.html)
- [새 Sensor 연결과 튜닝](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-vendors.html)
- [출력 조합과 Stream 설정](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-vendors.html)
- [외부 Buffer와 Fence](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-vendors.html)
- [Request 처리와 중지·복구](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-vendors.html)
- [Android 카메라 알림과 열기](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-vendors.html)
- [기존 V4L2 Application의 libcamera 연결](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-vendors.html)

## For Developers

처음 합류하셨다면 한 Frame을 따라가 보시기를 권합니다. 카메라 발견과 첫 프레임에서 출발해 Stream 후보와 경로 배정을 살피고, Buffer 할당과 등록을 거쳐 Request 제출과 완료까지 이어서 읽으시면 전체 흐름이 잡힙니다. 나머지 장은 이 흐름에서 궁금한 지점이 생기거나 중지와 오류를 다루게 될 때 찾아 읽으시면 됩니다.

- [카메라 발견과 첫 Frame](https://ttolsun.github.io/libcamera-sdd/first-camera-check-developers.html)
- [Handler 선택과 장치 점유](https://ttolsun.github.io/libcamera-sdd/pipeline-factory-handler-lifetime-developers.html)
- [연결 알림과 카메라 사용권](https://ttolsun.github.io/libcamera-sdd/hotplug-exclusive-access-developers.html)
- [설정 우선순위와 재현 가능한 지연 측정](https://ttolsun.github.io/libcamera-sdd/runtime-diagnostics-developers.html)
- [빌드 선택과 변경 책임의 코드 색인](https://ttolsun.github.io/libcamera-sdd/build-contribution-code-index-developers.html)
- [Stream 후보와 경로 배정](https://ttolsun.github.io/libcamera-sdd/stream-candidates-pipeline-limits-developers.html)
- [Sensor Mode의 선택과 적용](https://ttolsun.github.io/libcamera-sdd/sensor-configuration-validation-developers.html)
- [Media Link와 Format 전파](https://ttolsun.github.io/libcamera-sdd/media-links-format-negotiation-developers.html)
- [Buffer 할당과 등록](https://ttolsun.github.io/libcamera-sdd/buffer-planes-import-developers.html)
- [Fence 대기와 회수](https://ttolsun.github.io/libcamera-sdd/fence-ownership-developers.html)
- [Request 제출과 완료](https://ttolsun.github.io/libcamera-sdd/request-queue-completion-developers.html)
- [cam의 촬영 완료와 파일 저장](https://ttolsun.github.io/libcamera-sdd/native-app-cam-output-developers.html)
- [Request 취소와 재사용](https://ttolsun.github.io/libcamera-sdd/request-cancel-reuse-developers.html)
- [재설정 실패 후의 Request 유효성](https://ttolsun.github.io/libcamera-sdd/reconfigure-request-validation-developers.html)
- [호환 계층의 파일별 Buffer 제어 권한과 공유 Request 풀](https://ttolsun.github.io/libcamera-sdd/v4l2-buffer-request-pool-developers.html)
- [Android 요청 기술자와 스트림별 결과 수명](https://ttolsun.github.io/libcamera-sdd/android-hal-request-lifetime-developers.html)
- [IPA 로드와 격리 경계](https://ttolsun.github.io/libcamera-sdd/ipa-loading-isolation-developers.html)
- [센서 제어의 적용 지연과 프레임 이력](https://ttolsun.github.io/libcamera-sdd/frame-control-history-developers.html)
- [ISP 통계·매개변수와 Request 완료의 합류](https://ttolsun.github.io/libcamera-sdd/isp-completion-conditions-developers.html)
- [자동 노출 값의 결정과 전환](https://ttolsun.github.io/libcamera-sdd/auto-exposure-isp-features-developers.html)
- [GStreamer caps와 스트림 재협상](https://ttolsun.github.io/libcamera-sdd/gstreamer-negotiation-developers.html)
- [GStreamer 샘플이 유지하는 메모리의 수명](https://ttolsun.github.io/libcamera-sdd/gstreamer-memory-lifetime-developers.html)

## 발행 절차

공개 libcamera 커밋 `9b18b4427c28a51ceb895f92847adc5f60cfbdfd` 기준입니다. 자동 검토와 사람의 승인을 구분합니다. 통합한 고객사용 문서의 기존 HTML 주소는 해당 언어의 새 절로 연결합니다.

[생성기의 판본 빌드 안내](https://github.com/TTolsun/camera-hal-sdd-generator/tree/main/examples/libcamera/reader-edition)를 따라 빌드합니다. 공개 저장소에서 `python publication/check_edition.py`로 문서와 이동 경로를 확인합니다. PR 병합 후 GitHub Pages가 main의 docs 디렉터리를 발행합니다. 배포본의 파일과 해시를 대조합니다.

사내 소스와 그로부터 파생된 자료는 이 저장소에 올리지 않습니다.
