"""Python 내부 ZMQ 소켓 주소 상수.

GodotBridge(허브)가 양쪽 소켓을 bind하고,
BT Task들이 connect하는 구조.

소켓 흐름:
    Bridge PUB  :5557 ─상태──▶ Task SUB    (fan-out: 1 PUB → N SUB)
    Bridge PULL :5558 ◀─명령── Task PUSH   (fan-in:  N PUSH → 1 PULL)

명령 채널에 PUB/SUB 대신 PUSH/PULL을 사용하는 이유:
    - PUB/SUB는 "fan-out" 패턴 전용
    - 역방향(PUB→binding SUB)은 slow joiner로 첫 메시지 유실 발생
    - PUSH/PULL은 fan-in에 적합하고 연결 즉시 메시지 전달 보장
"""

# Bridge → Task: Godot에서 수신한 상태 브로드캐스트 (PUB/SUB)
STATE_PUB_ADDR = "tcp://*:5557"
STATE_SUB_ADDR = "tcp://localhost:5557"

# Task → Bridge: BT가 생성한 명령 수집 (PUSH/PULL)
CMD_PULL_ADDR = "tcp://*:5558"
CMD_PUSH_ADDR = "tcp://localhost:5558"
