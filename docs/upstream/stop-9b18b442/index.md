# 정지 중 취소한 대기 요청의 완료 경로 진단

정지 중 대기 요청은 취소 표시를 한 뒤 doQueueRequest를 거쳐 순번을 받고 완료 처리 대상에 들어갑니다. 취소 분기에서 장치 제출 함수는 호출하지 않으며, 완료 신호는 요청을 완료 처리한 시점과 선두 요청의 상태에 따라 구분해서 확인해야 합니다.

## 확인 순서

```mermaid
flowchart TD
  S1["1. 정지 시작"]
  S2["2. 대기 요청 분리"]
  S1 --> S2
  S3["3. 취소 요청 등록"]
  S2 --> S3
  S4["4. 선두부터 완료 신호"]
  S3 --> S4
```

## 1. 정지 시작

성공 경로에서 Camera&#58;&#58;stop()은 상태를 CameraStopping으로 바꾸고 PipelineHandler&#58;&#58;stop()을 동기 호출합니다. 카메라가 실행 중이 아니면 바로 0을 반환하며, 접근 검사에 실패하면 오류를 반환합니다.

[src/libcamera/camera.cpp#L1445-L1469](https://github.com/TTolsun/libcamera-sdd/blob/9b18b4427c28a51ceb895f92847adc5f60cfbdfd/src/libcamera/camera.cpp#L1445)

## 2. 대기 요청 분리

PipelineHandler&#58;&#58;stop()은 대기 요청들을 별도 큐로 옮긴 뒤 stopDevice()를 호출합니다. 이는 stopDevice() 안에서 completeRequest()가 호출될 때 대기 요청이 다시 큐에 들어가지 않게 하려는 조치입니다. stopDevice()가 돌아온 후 별도 큐의 요청을 앞에서부터 꺼내 취소 표시를 합니다.

[src/libcamera/pipeline_handler.cpp#L367-L399](https://github.com/TTolsun/libcamera-sdd/blob/9b18b4427c28a51ceb895f92847adc5f60cfbdfd/src/libcamera/pipeline_handler.cpp#L367)

## 3. 취소 요청 등록

취소 표시한 대기 요청 하나를 doQueueRequest()에 넘기면 queuedRequests_에 추가하고 순번을 부여합니다. 취소된 요청은 completeRequest()를 호출한 뒤 반환하므로 queueRequestDevice()에 전달하지 않습니다. 취소되지 않은 요청은 queueRequestDevice()로 전달하며, 그 호출이 오류를 반환하면 cancelRequest()를 호출합니다.

[src/libcamera/pipeline_handler.cpp#L367-L399](https://github.com/TTolsun/libcamera-sdd/blob/9b18b4427c28a51ceb895f92847adc5f60cfbdfd/src/libcamera/pipeline_handler.cpp#L367) · [src/libcamera/pipeline_handler.cpp#L483-L502](https://github.com/TTolsun/libcamera-sdd/blob/9b18b4427c28a51ceb895f92847adc5f60cfbdfd/src/libcamera/pipeline_handler.cpp#L483)

## 4. 선두부터 완료 신호

completeRequest()는 전달받은 요청을 완료 처리한 뒤 queuedRequests_의 선두부터 확인합니다. 선두가 RequestPending이면 반복을 멈추므로, 뒤에 있는 요청을 완료 처리한 것만으로 그 요청의 완료 신호가 즉시 발생한다고 볼 수 없습니다. 선두가 pending이 아니면 대기 중인 버퍼가 없음을 확인하고 큐에서 제거한 뒤 requestCompleted 신호를 발생시킵니다. 이어서 doQueueRequests()를 호출합니다. 정지 처리가 돌아오면 Camera&#58;&#58;stop()은 남은 요청이 없음을 확인하고 상태를 CameraConfigured로 바꿉니다.

[src/libcamera/pipeline_handler.cpp#L584-L604](https://github.com/TTolsun/libcamera-sdd/blob/9b18b4427c28a51ceb895f92847adc5f60cfbdfd/src/libcamera/pipeline_handler.cpp#L584) · [src/libcamera/camera.cpp#L1481-L1489](https://github.com/TTolsun/libcamera-sdd/blob/9b18b4427c28a51ceb895f92847adc5f60cfbdfd/src/libcamera/camera.cpp#L1481) · [src/libcamera/camera.cpp#L1445-L1469](https://github.com/TTolsun/libcamera-sdd/blob/9b18b4427c28a51ceb895f92847adc5f60cfbdfd/src/libcamera/camera.cpp#L1445)

## 이 근거로 확인할 수 없는 범위

제공된 코드만으로는 stopDevice() 내부의 완료 순서나 장치 동작, 취소 시 버퍼의 구체적인 처리와 반환 시점, 신호 수신자가 실행되는 시점과 스레드를 확정할 수 없습니다. doQueueRequests()의 내부 동작과 각 요청이 실제로 언제 완료 신호를 받는지도 이 발췌만으로는 확정할 수 없습니다.
