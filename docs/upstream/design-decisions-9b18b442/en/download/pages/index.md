# libcamera design from device discovery to capture completion

Review copy

Examines conditional behavior and failure boundaries across the common interface, provider-specific implementations, callers, and tests.

## Contents

1. Can the search find another device when the first is in use?
2. Why is the camera missing from the list when one sensor succeeds?
3. Why can opening a camera or requesting buffers fail after it appears?
4. Why a viewfinder request can produce Raw or two streams can disappear
5. Why does one stream disappear when I request RAW and processed images together?
6. Why requests can be rejected after a restart even when adjusted caps are accepted
7. Why configuration fails at an intermediate pad after finding a path
8. Why can't you immediately determine the valid frame range after changing the format and size?
9. Why can't I queue a buffer I've prepared?
10. Why doesn't the request wait on the new fence even though it was passed in?
11. Why is there no completion notification when a later request finishes first?
12. Can a request complete if frame generation fails?
13. Can a request pass validation after configuration fails?
14. Why can restarting succeed after a failed start?
15. Requesting version 1 may return no IPA proxy
16. Which sensor values are used when the request is 7 but the statistics are 9?
17. Why does the manual frame value differ after copying a completed exposure value?
18. Why hasn't request 10's control been applied to frame 9 yet?
19. Can a request be missing a buffer even after all buffers are acquired?
20. Why isn't the same request queued again after capture completes?
21. Does the request complete if two streams write to the same file and one plane write fails?
22. After stopping, have the JPEG request's result and buffers all been returned?
23. When is a sample's memory freed after the pipeline is shut down?

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
