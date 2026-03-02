## ZeroMQ PUB/SUB 서버 래퍼.
##
## Unity의 ZmqServer.cs에 대응하는 GDScript 구현체.
## godot_zeromq GDExtension을 사용하여 Python BT와 통신한다.
##
## 소켓 구성:
##   PUB tcp://*:5555 → Python SUB: 에이전트 상태 송신
##   SUB tcp://*:5556 ← Python PUB: 명령 수신
class_name ZmqServer
extends Node

# ── 설정 ──────────────────────────────────────────────────────────────────────

const PUBLISHER_ADDR := "tcp://*:5555"
const SUBSCRIBER_ADDR := "tcp://*:5556"

# ── 내부 상태 ──────────────────────────────────────────────────────────────────

var _publisher  # ZeroMQ PUB 소켓
var _subscriber # ZeroMQ SUB 소켓

## 가장 최근에 수신한 명령 JSON 문자열.
## null이면 아직 명령이 수신되지 않았음을 의미한다.
var latest_command: String = ""

## 소켓 초기화 완료 여부.
var is_ready: bool = false

# ── 생명주기 ──────────────────────────────────────────────────────────────────

func _ready() -> void:
	_initialize_sockets()

func _process(_delta: float) -> void:
	if not is_ready:
		return
	_poll_commands()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		_shutdown()

# ── 초기화 ────────────────────────────────────────────────────────────────────

## ZeroMQ 소켓을 초기화하고 각 주소에 바인딩한다.
func _initialize_sockets() -> void:
	if not ClassDB.class_exists("ZMQContext"):
		push_error("[ZmqServer] godot_zeromq GDExtension이 설치되지 않았습니다.")
		push_error("[ZmqServer] addons/godot_zeromq/INSTALL_GUIDE.txt 를 참고하세요.")
		return

	var context = ZMQContext.new()

	_publisher = context.socket(ZMQContext.PUB)
	_publisher.bind(PUBLISHER_ADDR)
	print("[ZmqServer] PUB 소켓 바인딩: %s" % PUBLISHER_ADDR)

	_subscriber = context.socket(ZMQContext.SUB)
	_subscriber.bind(SUBSCRIBER_ADDR)
	_subscriber.setsockopt_string(ZMQSocket.SUBSCRIBE, "")  # 모든 토픽 수신
	print("[ZmqServer] SUB 소켓 바인딩: %s" % SUBSCRIBER_ADDR)

	is_ready = true
	print("[ZmqServer] 초기화 완료. Python 클라이언트 연결 대기 중...")

# ── 종료 ──────────────────────────────────────────────────────────────────────

## 소켓을 안전하게 닫는다.
func _shutdown() -> void:
	print("[ZmqServer] 종료 중...")
	if _publisher:
		_publisher.close()
	if _subscriber:
		_subscriber.close()
	print("[ZmqServer] 종료 완료.")

# ── 공개 메서드 ───────────────────────────────────────────────────────────────

## 에이전트 상태 JSON을 Python으로 송신한다.
##
## [param json] 송신할 JSON 문자열
func publish_state(json: String) -> void:
	if not is_ready or not _publisher:
		return
	_publisher.send_string(json)

# ── 수신 ──────────────────────────────────────────────────────────────────────

## 비블로킹으로 SUB 소켓을 폴링하여 최신 명령을 갱신한다.
## _process()에서 매 프레임 호출된다.
func _poll_commands() -> void:
	if not _subscriber:
		return

	# 타임아웃 0: 즉시 반환 (블로킹 없음)
	var msg: String = _subscriber.recv_string(ZMQSocket.NOBLOCK)
	if msg and msg != "":
		latest_command = msg
