# 같은 제어값을 두 번에 나눠 쓰는 이유

[8장 센서 제어](https://ttolsun.github.io/libcamera-sdd/chapter-08.html)에서 VBLANK와 EXPOSURE를 한 번에 넘기면 생길 수 있는 문제를 살펴보세요. 같은 호출에서 순서를 바꾸는 것과 호출 자체를 나누는 차이가 [변경 기록](https://github.com/TTolsun/libcamera-sdd/commit/96c0eb338e5e9168147538736b688601c00b87f9)에 남아 있습니다. 두 번으로 나누면 무엇을 보장할 수 있는지, 실제 적용 여부를 알려면 무엇을 더 확인해야 하는지도 설명합니다.

[2장](https://ttolsun.github.io/libcamera-sdd/chapter-02.html)은 카메라를 분리했는데도 드라이버 디렉터리가 남은 사례를, [4장](https://ttolsun.github.io/libcamera-sdd/chapter-04.html)은 고정 한계를 지웠다가 구형 커널 때문에 되돌린 변경을 다룹니다. [7장](https://ttolsun.github.io/libcamera-sdd/chapter-07.html)에서는 애플리케이션 가이드의 경고를 cam의 완료 처리와 함께 읽을 수 있습니다.

## 조사와 검토 범위

[기존 개요와 11장](../edited-cc00c969/README.md)을 바탕으로 [libcamera cc00c969](https://github.com/TTolsun/libcamera-sdd/commit/cc00c9690257ca82f311a62af3a7c5d7056cfe3b)에서 설계 이유를 다시 조사했습니다. 중복을 빼고 커밋 1,464건과 문서 51개를 검색해 변경 설명 111건과 문서 6개의 발췌를 선별했습니다. 전체 패치, 병합과 파일명 변경 이전 이력은 조사 범위에서 빠집니다.

8개 장은 변경 기록을, 7장은 개발자 가이드를 현재 코드와 대조해 설계 배경을 보탰습니다. 6장과 11장은 추가로 뒷받침할 별개 설계 이유를 확인하지 못해 새 절을 쓰지 않았습니다. 11장의 그림과 본문에 섞인 일본어 표현 두 곳은 교정했습니다. 추가한 9개 절 중 7개에는 그림을 넣었습니다. 3장과 4장의 그림 생략 이유는 [검토 기록](verification.json)에 남겼습니다.

[검토 기록](verification.json)은 각 장의 선택 근거, 조사 구간과 남은 범위, 자동 검토와 번역 기록의 해시를 담습니다. 기존 코드 색인의 선언과 정의 링크는 이전 색인 기준인 `adfa719f`를 가리킵니다. 공개 자료에 대한 자동 검토를 마쳤으며 사람의 승인과 실제 기기 검증은 별도입니다.

[설계서](https://ttolsun.github.io/libcamera-sdd/) · [English](https://ttolsun.github.io/libcamera-sdd/en/) · [Markdown](../../docs/download/full.md) · [PDF](../../docs/download/full.pdf) · [생성기 변경](https://github.com/TTolsun/camera-hal-sdd-generator/pull/394)
