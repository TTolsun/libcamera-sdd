# 자동 노출에서 수동으로 전환할 때 왜 밝기가 깜박일까요?

[8장](https://ttolsun.github.io/libcamera-sdd/chapter-08.html)에서는 센서 제어값을 쓰는 순서부터 살펴본 다음 이력으로 확인할 수 있는 범위를 다룹니다. [9장](https://ttolsun.github.io/libcamera-sdd/chapter-09.html)은 완료된 프레임의 노출값을 다음 요청에 복사했을 때와 값 없이 모드만 바꿨을 때를 비교합니다.

## 재기획 범위

[이전 판](../origins-cc00c969/README.md)의 목차와 설계 문서, 변경 이력을 대조해 질문을 골랐습니다. [설계 문서](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/Documentation/design/ae.rst)에서 출발해 [공개 제어 정의](https://github.com/TTolsun/libcamera-sdd/blob/cc00c9690257ca82f311a62af3a7c5d7056cfe3b/src/libcamera/control_ids_core.yaml)와 구현을 추가 조사했습니다. 설계 예시의 표와 본문에서 첫 수동값의 출처가 일치하지 않는 부분은 원고에 밝혔습니다.

[검증 기록](verification.json)에 검색 범위와 읽지 않은 구간, 절의 이동, 추가한 네 절의 그림 판단, 검토한 장과 번역 기록을 남겼습니다. [생성기 변경](https://github.com/TTolsun/camera-hal-sdd-generator/pull/395)을 이용한 공개 libcamera 자동 검토 결과입니다. 실제 기기에서 전환을 시험하지 않았으며 사람 검토는 대기 중입니다.
