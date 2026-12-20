# libcamera SDD

[한국어](https://ttolsun.github.io/libcamera-sdd/) · [English](https://ttolsun.github.io/libcamera-sdd/en/) · [한영 원고 ZIP](https://ttolsun.github.io/libcamera-sdd/manuscripts.zip)

이 사이트의 정본은 [한국어 입문과 23장](publication/canonical/ko)입니다. [영문판](publication/canonical/en)은 같은 원고의 입문과 6장을 제공합니다. 언어를 바꾸면 같은 장의 같은 절로 이동합니다. 다운로드 메뉴에서 현재 페이지와 선택한 언어의 전체 문서를 PDF 또는 Markdown으로 받을 수 있습니다.

## 문서 갱신

- 분석 대상은 공개 libcamera 커밋 `9b18b4427c28a51ceb895f92847adc5f60cfbdfd`입니다. 자동 검토와 사람의 내용 승인은 구분합니다.
- [목차와 언어별 메뉴](publication/canonical/edition.json) 및 원고를 기준으로 갱신합니다. 이전 판의 영문으로 대체하지 않습니다. 같은 원고의 번역 대조가 끝난 페이지에만 영문을 추가합니다.
- [사이트 빌드](publication/canonical/render.py)는 camera-hal-sdd-generator 26ff469e의 Python 환경과 로컬 Mermaid 자산 및 PDF 렌더러를 사용합니다. 빈 출력 폴더에서 생성한 뒤 링크, 언어 전환, PDF와 무결성 검사를 확인합니다.

```sh
python publication/canonical/render.py publication/canonical build/site "$PROFILE" "$MERMAID_DIR"
```

소스 이력과 과거 검증 자료는 별도로 유지합니다. 사내 소스와 그로부터 파생된 자료는 이 저장소에 올리지 않습니다.
