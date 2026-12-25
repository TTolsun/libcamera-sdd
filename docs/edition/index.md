# 문서 안내

이 문서는 공개 libcamera를 바탕으로 AI가 생성한 비공식 SDD입니다. 설명의 기준은 libcamera v0.8.0, 커밋 `9b18b442`로 고정되어 있습니다. 터미널에서 명령을 실행할 줄 알면 읽을 수 있습니다.

## 제품 소개 {#product-overview}

`libcamera`는 Linux, Android, ChromeOS에서 복잡한 카메라를 다루기 위한 오픈 소스 라이브러리입니다. 센서, 수신부, `ISP`처럼 함께 제어해야 하는 하드웨어의 차이를 감추고, 애플리케이션에 일관된 사용 방법을 제공하는 것이 설계 목적입니다. 다만 모든 장치의 지원을 뜻하지는 않으며, 지원 여부는 커널 드라이버, handler, 빌드 구성 같은 장치별 조건에 따라 달라집니다.

첫 확인은 카메라 목록에서 시작합니다. `cam -l`의 출력에 `Available cameras:`만 있고 항목이 없더라도, 이것만으로는 원인이나 미지원 여부를 확정할 수 없습니다. 카메라가 목록에 보이는지, 획득되는지, 프레임이 완료되는지를 차례로 나누어 확인해야 합니다.

## 주요 기능 {#key-features}

공식 요구사항은 카메라 열거와 연결·분리 알림, 한 카메라의 단일 프로세스 사용, 다중 스트림, 프레임별 제어, 기능 조회, `3A` 알고리즘을 다룹니다. 또한 네이티브 API 외에 `GStreamer`, `V4L2` 호환 계층, `Android Camera HAL`로 연결하는 경로가 있습니다. 이는 프로젝트가 밝힌 의도와 범위이며, 특정 장치에서 측정한 결과는 아닙니다. 가능한 스트림 조합과 제어 항목은 장치마다 확인해야 합니다.

하려는 일에 맞춰 해당 장부터 읽으시면 됩니다. 빈 목록과 첫 성공은 1장, handler의 선택과 수명은 2장, 외장 카메라의 알림과 열기는 3장에서 다룹니다. 원하는 스트림 조합은 4장, 센서 설정의 검증과 적용은 5장, 링크 활성화와 형식 협상은 6장에서 확인합니다.

## 전체 구조 {#architecture}

`libcamera`는 공통 API 뒤에서 카메라 관리, 장치별 처리, 영상 알고리즘의 책임을 나눕니다. 장치별 차이를 공통 부분과 분리하려는 구조입니다.

| 구성 요소 | 책임 |
|---|---|
| `CameraManager` | 카메라를 열거하고 관리하며, 커널 장치가 지원하면 연결과 분리를 알립니다. |
| `Camera` | 개별 카메라의 획득, 설정, 캡처에 쓰는 API를 제공합니다. |
| `Pipeline Handler` | 장치를 매칭하고, 장치별 파이프라인의 설정과 실행을 담당합니다. |
| `IPA` | 필요한 플랫폼에서 `3A` 등의 알고리즘으로 `ISP` 제어를 담당합니다. |

표는 책임을 구분한 것이며, 모든 요청이 네 구성 요소를 순서대로 거친다는 뜻은 아닙니다. 특히 `IPA`는 호스트 CPU가 `ISP`를 제어하는 플랫폼에만 필요하며, `ISP`가 내장된 센서는 `IPA` 모듈로 제어하지 않습니다.

## 고객사 적용 시작 {#vendor-path}

도입 후보 장치가 지원 범위에서 어디에 속하는지 먼저 분류하세요. 첫 성공은 `cam -l`의 카메라 항목, 획득 성공, 프레임 1개 완료를 각각 확인해 기록한 상태를 기준으로 삼습니다.

- [지원 표에 없는 장치나 빈 카메라 목록은 어떻게 판단할까요?](first-camera-check-vendors.md#reader-guide)
- [납품받은 공급사 handler의 시도 기록이 없으면 무엇을 볼까요?](pipeline-factory-handler-lifetime-vendors.md#reader-guide)
- [외장 카메라의 핫플러그 지원은 어디까지를 합격으로 볼까요?](hotplug-exclusive-access-vendors.md#reader-guide)
- [카메라가 늘어나도 같은 스트림 조합을 약속할 수 있을까요?](stream-candidates-pipeline-limits-vendors.md#reader-guide)
- [새 센서를 도입하려면 시연 영상 외에 어떤 자료를 받아야 할까요?](sensor-configuration-validation-vendors.md#reader-guide)
- [경로 설정 재시도 전에 장치의 어떤 상태를 확인해야 할까요?](media-links-format-negotiation-vendors.md#reader-guide)

## 개발자 코드 탐색 {#developer-path}

Debian/Ubuntu에서는 `g++`나 `clang`, `meson`(1.0.1 이상), `ninja-build`, `pkg-config`, `libyaml-dev`, `python3-yaml`, `python3-ply`, `python3-jinja2`와 `cam`용 `libevent-dev`를 설치하세요. `git clone`으로 받은 `libcamera`에서 `meson setup build`, `ninja -C build install` 뒤 `cam -l`로 목록을 확인하세요.

- [카메라 세션 생성 실패는 어느 단계부터 추적해야 할까요?](first-camera-check-developers.md#reader-guide)
- [카메라 ID가 모두 중복이면 같은 장치 매칭이 반복될까요?](pipeline-factory-handler-lifetime-developers.md#reader-guide)
- [콜백 등록 전에 외장 카메라가 빠지면 어디가 위험할까요?](hotplug-exclusive-access-developers.md#reader-guide)
- [요청한 스트림 일부가 사라지면 어떤 처리 순서를 봐야 할까요?](stream-candidates-pipeline-limits-developers.md#reader-guide)
- [적용은 성공인데 센서 형식이 다르면 어디부터 확인할까요?](sensor-configuration-validation-developers.md#reader-guide)
- [링크를 켠 뒤 형식 설정이 실패하면 무엇이 이미 바뀌었을까요?](media-links-format-negotiation-developers.md#reader-guide)

## 여섯 장의 범위

| 장 | 다루는 내용 | 읽고 나서 판단할 수 있는 것 |
|---|---|---|
| 1장 | For Vendors — 빈 카메라 목록의 지원 판단 조건과 대처 · For Developers — CameraManager 목록 생성과 획득 실패 경로 | `cam -l`의 빈 목록에서 알 수 있는 것과 알 수 없는 것을 구분합니다. 첫 성공은 '목록에 보임, 획득, 프레임 완료'의 세 단계로 나누어 확인합니다. |
| 2장 | For Vendors — 공급사 handler 도입의 판정 기준과 장치 인식 실패 대처 · For Developers — 팩토리 등록부터 match() 반복과 장치 반환까지의 추적 | 종료 코드가 0이어도 시도한 handler와 카메라 ID 목록을 함께 확인해야 하는지 판단합니다. 테스트가 있다는 사실과 해당 위험을 검증했다는 사실도 구분합니다. |
| 3장 | For Vendors — 외장 카메라 알림·분류 조건과 열기 실패 대처 · For Developers — CameraHalManager 알림·열기 흐름과 실패 원인 | `PRESENT` 알림은 카메라가 목록에 등록되었다는 뜻이며 열기 성공을 보장하지 않는다고 판단합니다. 알림을 받은 뒤의 열기 실패 처리, 재시도 여부, 사용자 안내는 제품에서 정해야 합니다. |
| 4장 | For Vendors — Raw·미리보기 동시 수신 조건과 중단 기준 · For Developers — 후보 생성·검증 순서와 스트림 배정 실패 추적 | `rkisp1`과 `imx8-isi`에서는 같은 카메라의 Raw 영상과 처리 영상 미리보기를 한 번에 받도록 구성할 수 없다고 판단합니다. 후보를 받았더라도 항목 수, 형식, 크기가 요청과 같은지 따로 확인해야 합니다. |
| 5장 | For Vendors — 새 보드 센서 도입의 지원 조건과 설정 실패 점검 · For Developers — pipeline handler의 센서 형식 선택·적용 순서와 실패 원인 | 센서가 지원 목록에 있다는 사실만으로 대상 보드의 통합이 끝났다고 볼 수 없다고 판단합니다. 커널 드라이버, helper와 센서 속성, tuning 파일, 영상 조건을 각각 확인해야 합니다. 시험이 성공한 것과 실제 설정 적용이 성공한 것도 구분합니다. |
| 6장 | For Vendors — 경로 설정 실패 시 상태 확인과 재시도 판단 · For Developers — 라우트 탐색·링크 활성화·형식 전파의 호출 추적 | 경로 탐색에 성공했다는 사실만으로 라우트, 링크, 형식이 올바르다고 볼 수 없다고 판단합니다. 세 값을 따로 확인하며, ISI의 `crossbar` 라우트는 획득이 성공한 뒤에, 링크와 형식은 `configure`가 성공한 뒤에 판정합니다. 요구하는 색 공간이 있다면 패드마다 별도로 비교합니다. |

3장은 공개 libcamera의 Android 어댑터를 정적으로 분석한 내용입니다. **실제 Android 기기에서는 시험하지 않았습니다.**

4장의 플랫폼 동작은 코드를 읽어 확인한 내용입니다. **실행이나 하드웨어로는 검증하지 않았습니다.**

5장에서는 공식 문서가 밝힌 요구사항과 실제 구현의 조건을 구분해서 읽어야 합니다. 공식 문서는 Selection API를 선택 사항으로 두되 앞으로 필수가 될 예정이라고 밝히지만, 구현의 조건은 더 엄격할 수 있습니다. **실제 센서의 동작은 검증하지 않았습니다.**

6장의 라우트 후보 선택, 링크 활성화, 형식 전파에 관한 설명은 구현 코드를 읽어 확인한 내용입니다. 공식 문서가 보장하는 동작이나 실행 결과로 받아들여서는 안 됩니다. **실제 센서의 동작은 검증하지 않았습니다.**

## 읽는 순서

1. 도입이나 지원 여부를 판단하는 분은 **For Vendors**를 읽으시면 됩니다.
2. 코드를 따라가며 원인을 좁히려는 분은 **For Developers**까지 읽으시면 됩니다.

## 근거의 종류

설명은 근거의 강도가 서로 다릅니다. 특히 공식 문서에 적힌 의도와 실제 구현의 동작은 구분해서 읽어야 합니다.

| 표현 | 뜻 |
|---|---|
| 실측 | libcamera v0.8.0을 WSL Ubuntu에서 실행해 출력을 확인했습니다. |
| 코드 경로 | 고정한 버전의 소스를 읽어 확인한 구현이며, 그 분기를 실행했다는 뜻은 아닙니다. |
| 공식 문서 | 프로젝트가 밝힌 지원 범위와 의도이며, 구현이나 실행 결과를 확인했다는 뜻은 아닙니다. |
| 미확인 | 이번 자료로는 결론을 내리지 않습니다. |

## 실험의 한계

실제 카메라 장치는 시험하지 않았습니다. 획득 성공, 캡처, 장치의 연결과 분리도 실행하지 않았습니다. 따라서 이 문서의 실행 결과만으로 특정 장치의 지원 여부나 정상 동작을 확정할 수 없습니다.

3장과 관련된 `hotplug-cameras` 시험과 `statemachine` 시험은 이번 WSL 환경에서 모두 건너뛰었으므로(SKIP 77), 통과한 것으로 볼 수 없습니다. 두 시험은 어댑터의 `PRESENT` 알림, ID 분류, 콜백 부재, 동시성, 열린 장치의 제거를 검증하는 시험도 아닙니다.

4장과 관련된 설정 시험인 `configuration_default`, `configuration_set`, `camera_reconfigure`도 모두 건너뛰었습니다(SKIP 77). 세 시험은 `vimc`를 대상으로 하므로, 통과하더라도 `rkisp1`이나 `imx8-isi`의 동작을 보증하지 않습니다.

5장과 관련된 `bayer-format` 시험은 통과했습니다. 다만 이 시험은 Bayer 형식의 처리를 확인하며, 센서에 설정이 적용되는지는 확인하지 않습니다. `camera-sensor` 시험은 건너뛰었으므로(SKIP 77), 통과한 것으로 볼 수 없습니다. 이 결과로는 `applyConfiguration`, 두 플랫폼의 `validate`와 `configure`, 프레임 시간을 확인할 수 없으며, 실제 센서와 보드의 동작도 검증되지 않았습니다.

6장과 관련된 `color-space` 시험은 통과했습니다. 다만 이 시험이 확인하려는 것은 `ColorSpace`와 문자열 사이의 변환입니다. `media_device_link_test`와 `test_formats`는 각각 건너뛰었으므로(SKIP 77), 통과한 것으로 볼 수 없습니다. 제공된 시험은 `MediaPipeline`의 `init`, `initLinks`, `configure`를 호출하지 않습니다. 따라서 라우트에 따른 후보 변화, 링크 활성화 실패 뒤의 상태, 색 공간만 다른 형식의 처리 결과는 시험으로 검증되지 않았으며, 실제 센서에서도 검증되지 않았습니다.
