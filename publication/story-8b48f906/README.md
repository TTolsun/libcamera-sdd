# 문제와 대안에서 출발하는 libcamera 설계서

[이전 판](../concept-8b48f906/README.md)과 같은 [libcamera 소스](https://github.com/TTolsun/libcamera-sdd/commit/8b48f906ecdd66c3e00b24394856163a17320510)를 기준으로 개요와 11장 83개 절의 본문을 다시 썼습니다. 원래 근거에서 확인할 수 있는 설계 결정, 적용 조건과 한계를 따라 읽을 수 있도록 구성했습니다.

## 읽어 볼 설계 문제

- [9장 수동 노출 전환](https://ttolsun.github.io/libcamera-sdd/chapter-09.html#section-1)에서 완료된 프레임의 노출값을 복사할 때 밝기가 달라지는 이유를 살펴봅니다. Android와 Raspberry Pi의 기존 방식을 비교한 뒤, 전환 요청에서 값을 생략했을 때 어떤 결과를 확인할지 설명합니다.
- [8장 센서 제어](https://ttolsun.github.io/libcamera-sdd/chapter-08.html#section-5)에서 VBLANK와 EXPOSURE를 함께 쓸 때의 제약을 살펴보고, 제어 이력으로 실제 적용 여부를 어디까지 알 수 있는지 구분합니다.
- [11장 완료 통지](https://ttolsun.github.io/libcamera-sdd/chapter-11.html#section-4)에서는 공통 완료 순서와 Android 및 GStreamer의 처리 방식을 비교한 뒤 JPEG 출력 용량 문제를 다룹니다.

## 검증 범위

[생성기 변경](https://github.com/TTolsun/camera-hal-sdd-generator/pull/397)에서 원고와 기존 검토 기록을 재현하고 절 순서를 기획했습니다. 별도 CLI 검토에서 본문과 그림의 조건을 대조하고, 장 사이의 중복을 교정한 뒤 반복되는 그림 안내 문장을 한 번 더 점검했습니다. 번역은 최종 한국어 문단과 대조했습니다.

[검증 요약](verification.json)에 기준 커밋, 빌드 ID, 검토 결과와 산출물 검증 범위를 기록했습니다. 자동 검토 결과이며 사람의 승인이나 기기 동작 검증은 포함하지 않습니다.
