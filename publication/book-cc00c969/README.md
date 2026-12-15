# 서로 다른 카메라에서 촬영 요청이 처리되기까지

[설계서 전체 읽기](../../docs/validation/book-cc00c969/book.md) · [Markdown 원문](https://ttolsun.github.io/libcamera-sdd/validation/book-cc00c969/book.md)

마지막 버퍼가 채워졌습니다. 이제 요청을 돌려받을 수 있을까요? 같은 버퍼를 다음 촬영에 바로 써도 될까요? [6장](../../docs/validation/book-cc00c969/book.md#chapter-06)과 [7장](../../docs/validation/book-cc00c969/book.md#chapter-07)을 이어 읽으면 두 질문의 답이 달라지는 조건을 비교할 수 있습니다.

| 지금 궁금한 것 | 먼저 읽을 곳 |
| --- | --- |
| 장치가 연결돼 있는데 카메라 목록이 비어 있다면? | [1~2장. 공통 인터페이스와 핸들러 선택](../../docs/validation/book-cc00c969/book.md#chapter-01) |
| 스트림을 설정했는데 버퍼 준비가 끝나지 않았다면? | [3~5장. 설정 검증과 장치 준비](../../docs/validation/book-cc00c969/book.md#chapter-03) |
| 프레임 번호가 같은데 센서 적용 시점이 다르다면? | [8~9장. 프레임 제어와 노출 통계](../../docs/validation/book-cc00c969/book.md#chapter-08) |
| Android와 GStreamer의 완료 처리에서 무엇을 확인할까? | [10~11장. 버퍼 연결과 결과 반환](../../docs/validation/book-cc00c969/book.md#chapter-10) |

## 읽을 때 참고할 범위

[공개 소스 cc00c969](https://github.com/TTolsun/libcamera-sdd/tree/cc00c9690257ca82f311a62af3a7c5d7056cfe3b)에서 [먼저 조사한 개념 26개와 목차](../architecture-cc00c969/README.md)를 사용했습니다. 이전 조사에서는 27개 파일을 읽었고 이번 장별 집필에서는 근거가 배정된 24개 파일의 일부를 다시 읽었습니다. 실제 센서 적용 시점이나 환경별 버퍼 소유권처럼 발췌로 설명하지 못한 부분은 설계서 첫머리에 질문으로 남겼습니다.

[생성기 PR #391](https://github.com/TTolsun/camera-hal-sdd-generator/pull/391)에서 전권 집필과 검토를 실행했습니다. 처음 두 실행은 그림 오류와 1장의 검토 미통과로 보류했습니다. 세 번째 실행에서는 Codex CLI의 gpt-6.1-terra와 high를 사용해 11개 장을 집필했습니다. 장별 독자 과제와 소스 대조를 총 26회 수행했고 장별 집필부터 첫 전권 검토까지 CLI를 91회 호출했습니다. 11장 모두 통과한 뒤 전권 검토에서 추가 수정이 필요한 문제는 발견되지 않았습니다.

Mermaid가 밑줄을 표시하는 방법을 검토자에게 알려 주도록 생성기를 바꾼 뒤, 같은 원고로 전권 검토와 9장의 독자 과제 및 소스 대조를 다시 수행했습니다. 설계 그림 한 개와 52개 절의 그림을 Edge에서 사이트의 Mermaid로 렌더링해 노드와 화살표 수를 확인했습니다. 이 페이지는 읽을 곳과 검토 범위를 안내하므로 별도 그림을 생략했습니다.

[검토 기록](verification.json)에는 장별 소스 범위와 검토 판정, 그림별 설명, 원고와 CLI 호출의 해시가 있습니다. 자동 검토 결과이며 사람 검토나 실제 장치 시험은 진행하지 않았습니다. 기존 사이트 본문과 구분해 별도 설계서로 공개합니다.
