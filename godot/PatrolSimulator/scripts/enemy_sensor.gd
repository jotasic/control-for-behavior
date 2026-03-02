## 적 감지 센서.
##
## Area2D의 body_entered/body_exited 시그널로 "Enemy" 그룹의
## 오브젝트 진입/이탈을 감지하고 enemy_detected 플래그를 갱신한다.
##
## Unity의 EnemySensor.cs에 대응하는 GDScript 구현체.
class_name EnemySensor
extends Area2D

# ── 설정 ──────────────────────────────────────────────────────────────────────

## 감지 반경 (픽셀)
@export var detection_radius: float = 150.0

# ── 내부 상태 ──────────────────────────────────────────────────────────────────

## 현재 감지 영역 내에 있는 적 수.
var _enemy_count: int = 0

# ── 공개 인터페이스 ───────────────────────────────────────────────────────────

## 적이 감지되고 있는지 여부.
var enemy_detected: bool = false

# ── 생명주기 ──────────────────────────────────────────────────────────────────

func _ready() -> void:
	# CollisionShape2D를 런타임에 생성하여 detection_radius 적용
	var shape := CircleShape2D.new()
	shape.radius = detection_radius

	var col := CollisionShape2D.new()
	col.shape = shape
	add_child(col)

	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)

	print("[EnemySensor] 초기화 완료 (반경: %.1f)" % detection_radius)

# ── 시그널 핸들러 ─────────────────────────────────────────────────────────────

func _on_body_entered(body: Node2D) -> void:
	if body.is_in_group("Enemy"):
		_enemy_count += 1
		enemy_detected = true
		print("[EnemySensor] 적 감지: %s (총 %d)" % [body.name, _enemy_count])

func _on_body_exited(body: Node2D) -> void:
	if body.is_in_group("Enemy"):
		_enemy_count = max(0, _enemy_count - 1)
		enemy_detected = _enemy_count > 0
		print("[EnemySensor] 적 이탈: %s (남은 %d)" % [body.name, _enemy_count])
