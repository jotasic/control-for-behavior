## 순찰 에이전트: Python BT의 cmd_move 명령을 받아 이동하고 상태를 송신한다.
##
## Unity의 PatrolAgent.cs에 대응하는 GDScript 구현체.
## - Python → cmd_move 수신 → 목표 위치 갱신 → 이동
## - 매 물리 프레임: 상태(위치, 적 감지, 도착 여부) → ZMQ PUB 송신
class_name PatrolAgent
extends CharacterBody2D

# ── 설정 ──────────────────────────────────────────────────────────────────────

## ZMQ 서버 노드 참조
@export var zmq_server: ZmqServer

## 이동 속도 (픽셀/초)
@export var move_speed: float = 150.0

## 도착 판정 반경 (픽셀)
@export var arrival_threshold: float = 5.0

## 월드 좌표 ↔ BT 좌표 스케일 (픽셀/유닛)
## BT의 Waypoint(10.0, 10.0) → Godot 화면 좌표로 변환할 때 사용
@export var world_scale: float = 50.0

# ── 내부 상태 ──────────────────────────────────────────────────────────────────

var _target: Vector2 = Vector2.ZERO
var _arrived: bool = false
var _last_command: String = ""
var _enemy_sensor: EnemySensor

# ── 생명주기 ──────────────────────────────────────────────────────────────────

func _ready() -> void:
	_enemy_sensor = get_node_or_null("EnemySensor")
	if not _enemy_sensor:
		push_warning("[PatrolAgent] EnemySensor 노드를 찾을 수 없습니다.")
	print("[PatrolAgent] 초기화 완료")

func _physics_process(delta: float) -> void:
	_process_command()
	_move(delta)
	_publish_state()

# ── 명령 처리 ─────────────────────────────────────────────────────────────────

## ZMQ에서 수신한 최신 명령을 파싱하여 적용한다.
func _process_command() -> void:
	if not zmq_server:
		return

	var cmd := zmq_server.latest_command
	if cmd == "" or cmd == _last_command:
		return

	_last_command = cmd
	var parsed = JSON.parse_string(cmd)
	if not parsed or not parsed.has("type"):
		return

	if parsed["type"] == "cmd_move" and parsed.has("target"):
		# BT 좌표(유닛) → Godot 화면 좌표(픽셀) 변환
		var t = parsed["target"]
		_target = Vector2(t.get("x", 0.0), t.get("y", 0.0)) * world_scale
		_arrived = false

# ── 이동 ──────────────────────────────────────────────────────────────────────

## 목표 위치를 향해 이동한다. 도착하면 arrived 플래그를 세운다.
func _move(delta: float) -> void:
	if _arrived:
		velocity = Vector2.ZERO
		move_and_slide()
		return

	var diff := _target - global_position
	if diff.length() <= arrival_threshold:
		_arrived = true
		velocity = Vector2.ZERO
	else:
		velocity = diff.normalized() * move_speed

	move_and_slide()

# ── 상태 송신 ─────────────────────────────────────────────────────────────────

## 현재 에이전트 상태를 ZMQ PUB 소켓으로 Python에 송신한다.
func _publish_state() -> void:
	if not zmq_server:
		return

	# Godot 화면 좌표(픽셀) → BT 좌표(유닛) 변환
	var pos := global_position / world_scale
	var enemy_detected := _enemy_sensor.enemy_detected if _enemy_sensor else false

	var state := {
		"type": "state",
		"position": {"x": pos.x, "y": pos.y},
		"enemy_detected": enemy_detected,
		"arrived": _arrived
	}

	zmq_server.publish_state(JSON.stringify(state))
