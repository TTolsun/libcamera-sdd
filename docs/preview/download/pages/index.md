# 한눈에 보기

초안 · 검토 중

**초안** · 읽는 순서를 안내하는 초안입니다. 1·2장은 자동 검토를 통과했고 3·4장은 설계 검토가 남았습니다. [기존판에서 첫 화면 보기 ↗](https://ttolsun.github.io/libcamera-sdd/index.html)

이 문서는 Camera HAL을 처음 접하는 사람이 전체 구성을 빠르게 파악하도록 돕습니다. 외부 사용자가 처음 호출하는 API부터 장치 발견, 파이프라인 핸들러 매칭, 카메라 등록까지 각 장이 무엇을 다루는지 먼저 알려 주므로, 어느 장부터 읽을지 정할 수 있습니다.

## 도입을 검토할 때

도입을 검토하는 고객사는 1장에서 외부 사용자가 처음 호출하는 API를 찾으면 됩니다. 애플리케이션이 어떤 진입점으로 카메라를 쓰기 시작하는지 확인할 수 있고, 연동할 때 무엇을 먼저 맞춰야 하는지 판단하는 데 도움이 됩니다.

[1장](https://ttolsun.github.io/libcamera-sdd/preview/chapter-01.html)

## 처음 코드를 읽을 때

처음 코드를 읽는 개발자는 1장에서 본 호출이 2장의 CameraManager 책임 경계와 스레드로 이어지는지 확인하며 읽으면 좋습니다. 이어서 3장에서 장치 발견과 미디어 장치 열거를, 4장에서 파이프라인 핸들러 매칭과 카메라 등록을 읽으면 호출부터 등록까지 한 흐름으로 연결됩니다.

[2장](https://ttolsun.github.io/libcamera-sdd/preview/chapter-02.html) · [3장](https://ttolsun.github.io/libcamera-sdd/preview/chapter-03.html) · [4장](https://ttolsun.github.io/libcamera-sdd/preview/chapter-04.html)
