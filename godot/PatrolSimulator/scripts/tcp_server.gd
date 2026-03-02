## TCP 서버: Python BT와 통신하는 Godot 측 서버.
##
## Godot가 서버(bind)이고 Python이 클라이언트(connect)다.
## 프로토콜: 개행 구분 JSON (Newline-delimited JSON)
##   수신: {"type": "cmd_move", ...}\n  또는  {"type": "cmd_alarm", ...}\n
##   송신: {"type": "state", ...}\n
class_name TcpServer
extends Node

# ── 설정 ──────────────────────────────────────────────────────────────────────

const PORT := 6000

# ── 내부 상태 ──────────────────────────────────────────────────────────────────

var _server: TCPServer
var _peer: StreamPeerTCP
var _buffer: String = ""

## 가장 최근에 수신한 명령 JSON 문자열.
var latest_command: String = ""

## Python 클라이언트 연결 및 서버 초기화 완료 여부.
var is_ready: bool = false

# ── 생명주기 ──────────────────────────────────────────────────────────────────

func _ready() -> void:
	_server = TCPServer.new()
	var err := _server.listen(PORT)
	if err != OK:
		push_error("[TcpServer] 포트 %d 바인딩 실패 (에러: %d)" % [PORT, err])
		return
	is_ready = true
	print("[TcpServer] 포트 %d 에서 Python 클라이언트 대기 중..." % PORT)

func _process(_delta: float) -> void:
	if not is_ready:
		return
	_accept_connection()
	_receive_data()

# ── 연결 수락 ─────────────────────────────────────────────────────────────────

## 대기 중인 연결 요청을 수락한다. 한 번에 하나의 클라이언트만 허용한다.
func _accept_connection() -> void:
	if _peer and _peer.get_status() == StreamPeerTCP.STATUS_CONNECTED:
		return
	if _server.is_connection_available():
		_peer = _server.take_connection()
		print("[TcpServer] Python 클라이언트 연결됨")

# ── 데이터 수신 ───────────────────────────────────────────────────────────────

## 수신 버퍼를 폴링하여 개행 단위로 JSON 명령을 파싱한다.
func _receive_data() -> void:
	if not _peer or _peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		return

	var available := _peer.get_available_bytes()
	if available <= 0:
		return

	var result := _peer.get_data(available)
	if result[0] != OK:
		return

	_buffer += result[1].get_string_from_utf8()

	# 개행 단위로 메시지 분리
	while "\n" in _buffer:
		var idx := _buffer.find("\n")
		var line := _buffer.substr(0, idx).strip_edges()
		_buffer = _buffer.substr(idx + 1)
		if line != "":
			latest_command = line

# ── 공개 메서드 ───────────────────────────────────────────────────────────────

## 에이전트 상태 JSON을 Python으로 송신한다.
##
## [param json] 송신할 JSON 문자열
func publish_state(json: String) -> void:
	if not _peer or _peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		return
	var data := (json + "\n").to_utf8_buffer()
	_peer.put_data(data)
