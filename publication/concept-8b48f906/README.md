# 설계 개념별 목차와 추가 탐색

[이전 판](../replan-cc00c969/README.md)의 11장에 [libcamera 변경 8b48f906](https://github.com/TTolsun/libcamera-sdd/commit/8b48f906ecdd66c3e00b24394856163a17320510)이 미치는 영향을 대조했습니다. GStreamer가 스트림의 버퍼를 모두 확보한 뒤 대기 중인 제어값을 소비하도록 바뀌었습니다. 기준판의 개요와 각 장에서 이 변경으로 무효가 된 설명이 있는지 별도로 검토했습니다.

## 새로 확인한 설계 문제

| 조사 회차 | 읽을 곳 | 판단할 수 있는 내용 |
|---|---|---|
| 1 | [Android 종료](https://ttolsun.github.io/libcamera-sdd/chapter-11.html#section-1) | 스트림을 먼저 해제하면 취소 중인 요청에 어떤 문제가 생기는가 |
| 1 | [IPU3 파라미터](https://ttolsun.github.io/libcamera-sdd/chapter-08.html#section-9) | 버퍼의 초기화와 프레임별 상태를 누가 관리하는가 |
| 2 | [JPEG 버퍼](https://ttolsun.github.io/libcamera-sdd/chapter-11.html#section-7) | 출력 공간이 부족할 때 무엇을 보장할 수 있고 어떤 처리가 제안됐는가 |
| 2 | [imx8-isi 파이프 배분](https://ttolsun.github.io/libcamera-sdd/chapter-03.html#section-7) | 카메라 수가 스트림 상한에 미치는 영향과 추가 검증 조건은 무엇인가 |

## 검토 범위

각 회차에 서로 다른 장의 질문 두 개를 선정했습니다. 각 문제는 세 차례 근거를 찾은 뒤 집필하고 독립 대조했습니다. 첫 회차에 추가한 설명을 포함해 다음 회차를 기획했습니다. [생성기 PR](https://github.com/TTolsun/camera-hal-sdd-generator/pull/396)과 [검증 기록](verification.json)에 조사 범위, 미선정 후보, 읽지 않은 구간, 절별 그림과 교정 사유, 한영판 검토 결과가 있습니다.

개요와 기존 장 주소, 메뉴 대분류는 유지했습니다. [4장](https://ttolsun.github.io/libcamera-sdd/chapter-04.html#section-2)은 두 번 나오던 RAW 크기 검증 그림을 한 절에 모았습니다. [9장](https://ttolsun.github.io/libcamera-sdd/chapter-09.html)은 자동 노출값을 복사했을 때 밝기가 달라지는 사례부터 시작합니다.

공개 소스에 대한 자동 검토 결과입니다. 실제 카메라 시험과 사내 HAL 검증은 포함하지 않으며 사람 검토는 대기 중입니다.
