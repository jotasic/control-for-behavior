## 씬 매니저: 싱글톤(Autoload)으로 등록되어 각 노드 참조를 관리한다.
##
## Unity의 GameManager.cs에 대응하는 GDScript 구현체.
## project.godot의 autoload 섹션에 등록되어 씬 전환 없이 유지된다.
extends Node

# ── 노드 참조 ─────────────────────────────────────────────────────────────────

var tcp_server: TcpServer
var patrol_agent: PatrolAgent
var enemy_sensor: EnemySensor
var alarm_effect: AlarmEffect

# ── 생명주기 ──────────────────────────────────────────────────────────────────

func _ready() -> void:
	# 씬이 완전히 로드된 후 노드를 탐색한다
	call_deferred("_find_nodes")

## 씬 내 노드를 자동으로 탐색하여 참조를 설정한다.
func _find_nodes() -> void:
	tcp_server   = _find_node(TcpServer)
	patrol_agent = _find_node(PatrolAgent)
	enemy_sensor = _find_node(EnemySensor)
	alarm_effect = _find_node(AlarmEffect)

	_log_connection_status()

# ── 유틸리티 ──────────────────────────────────────────────────────────────────

## 씬 트리에서 지정 타입의 첫 번째 노드를 탐색한다.
func _find_node(type) -> Node:
	var nodes := get_tree().get_nodes_in_group(type.get_class()) if type.has_method("get_class") else []
	if nodes.size() > 0:
		return nodes[0]
	# get_first_node_in_group 대신 get_tree 순회
	return _search_node(get_tree().root, type)

func _search_node(node: Node, type) -> Node:
	if is_instance_of(node, type):
		return node
	for child in node.get_children():
		var result = _search_node(child, type)
		if result:
			return result
	return null

## 각 컴포넌트의 연결 상태를 출력한다.
func _log_connection_status() -> void:
	print("[GameManager] ── 연결 상태 보고 ──")
	_log_component("TcpServer",   tcp_server)
	_log_component("PatrolAgent", patrol_agent)
	_log_component("EnemySensor", enemy_sensor)
	_log_component("AlarmEffect", alarm_effect)

	if tcp_server and tcp_server.is_ready:
		print("[GameManager] PUB 소켓 (상태 송신): tcp://*:5555")
		print("[GameManager] SUB 소켓 (명령 수신): tcp://*:5556")

	print("[GameManager] ─────────────────────")

func _log_component(name: String, node: Node) -> void:
	if node:
		print("[GameManager]   [%s] 연결됨 (OK)" % name)
	else:
		push_warning("[GameManager]   [%s] 연결 안 됨 (MISSING)" % name)
