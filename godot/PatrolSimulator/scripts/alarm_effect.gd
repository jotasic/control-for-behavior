## 알람 시각 효과: cmd_alarm 명령에 따라 화면을 점멸시킨다.
##
## Unity의 AlarmEffect.cs에 대응하는 GDScript 구현체.
## - cmd_alarm action=start: ColorRect를 blink_interval 주기로 점멸
## - cmd_alarm action=stop : 효과 중단 및 숨김
class_name AlarmEffect
extends CanvasLayer

# ── 설정 ──────────────────────────────────────────────────────────────────────

## ZMQ 서버 노드 참조
@export var tcp_server: TcpServer

## 점멸 주기 (초)
@export var blink_interval: float = 0.1

## 알람 색상
@export var alarm_color: Color = Color(1.0, 0.0, 0.0, 0.25)

# ── 내부 상태 ──────────────────────────────────────────────────────────────────

var _rect: ColorRect
var _blink_timer: float = 0.0
var _is_active: bool = false
var _last_command: String = ""

# ── 생명주기 ──────────────────────────────────────────────────────────────────

func _ready() -> void:
	# 화면 전체를 덮는 ColorRect 동적 생성
	_rect = ColorRect.new()
	_rect.color = alarm_color
	_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_rect.visible = false
	add_child(_rect)
	print("[AlarmEffect] 초기화 완료")

func _process(delta: float) -> void:
	_process_command()
	_update_blink(delta)

# ── 명령 처리 ─────────────────────────────────────────────────────────────────

## ZMQ 명령에서 cmd_alarm만 파싱하여 처리한다.
func _process_command() -> void:
	if not tcp_server:
		return

	var cmd := tcp_server.latest_command
	if cmd == "" or cmd == _last_command:
		return

	_last_command = cmd
	var parsed = JSON.parse_string(cmd)
	if not parsed or parsed.get("type", "") != "cmd_alarm":
		return

	var action: String = parsed.get("action", "")
	if action == "start":
		_is_active = true
		_blink_timer = 0.0
		print("[AlarmEffect] 알람 시작")
	elif action == "stop":
		_is_active = false
		_rect.visible = false
		print("[AlarmEffect] 알람 중단")

# ── 점멸 ──────────────────────────────────────────────────────────────────────

## blink_interval 주기로 ColorRect의 표시 여부를 토글한다.
func _update_blink(delta: float) -> void:
	if not _is_active:
		return

	_blink_timer += delta
	if _blink_timer >= blink_interval:
		_blink_timer = 0.0
		_rect.visible = not _rect.visible
