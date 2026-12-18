# From Camera Device to Frame Result

Review copy

How can we prepare the next capture while the component receiving the capture result holds on to the request?

## Contents

1. Why is no camera created after a device is found?
2. Why requesting two streams can leave one stream or cause configuration to fail
3. Why can negotiation fail after a configuration is adjusted?
4. The connection succeeded, but do the color spaces match?
5. Why are there still no buffers after preparing the capture device?
6. Why isn't the request queued again as soon as capture finishes?
7. Why a buffer cannot be added to a new request after completion when a fence remains
8. Why are pending requests canceled after the device stops?
9. Why isn't an external camera reported as soon as it's detected?
10. Why isn't my capture request in the camera queue yet?
11. Why don't I get a proxy for a module with a valid signature?
12. Why not look up controls by request sequence when statistics arrive?
13. Why is the request still incomplete after the buffers return?

## Source revision

`9b18b4427c28a51ceb895f92847adc5f60cfbdfd`

Automated checks only. Human review pending.
