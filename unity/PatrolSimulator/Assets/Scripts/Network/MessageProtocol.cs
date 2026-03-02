using UnityEngine;

namespace PatrolSimulator.Network
{
    /// <summary>
    /// Unity와 Python 간 ZeroMQ 통신에 사용되는 JSON 메시지 프로토콜 정의.
    /// JsonUtility를 통해 직렬화/역직렬화가 가능하도록 설계되었습니다.
    /// </summary>

    // ──────────────────────────────────────────────────────────────────────────
    // 공통 데이터 구조
    // ──────────────────────────────────────────────────────────────────────────

    /// <summary>
    /// 2D 위치 정보를 담는 데이터 클래스.
    /// JSON 필드명: x, y
    /// </summary>
    [System.Serializable]
    public class PositionData
    {
        /// <summary>X 좌표</summary>
        public float x;

        /// <summary>Y 좌표</summary>
        public float y;

        /// <summary>
        /// 기본 생성자.
        /// </summary>
        public PositionData() { }

        /// <summary>
        /// 좌표를 지정하는 생성자.
        /// </summary>
        /// <param name="x">X 좌표</param>
        /// <param name="y">Y 좌표</param>
        public PositionData(float x, float y)
        {
            this.x = x;
            this.y = y;
        }
    }

    // ──────────────────────────────────────────────────────────────────────────
    // Unity → Python 송신 메시지
    // ──────────────────────────────────────────────────────────────────────────

    /// <summary>
    /// Unity에서 Python으로 송신하는 에이전트 상태 메시지.
    /// PUB 소켓(포트 5555)을 통해 전송됩니다.
    ///
    /// JSON 예시:
    /// {"type":"state","position":{"x":0.0,"y":0.0},"enemy_detected":false,"arrived":false}
    /// </summary>
    [System.Serializable]
    public class StateMessage
    {
        /// <summary>메시지 타입 식별자. 항상 "state"</summary>
        public string type;

        /// <summary>에이전트의 현재 2D 위치</summary>
        public PositionData position;

        /// <summary>적 감지 여부</summary>
        public bool enemy_detected;

        /// <summary>목표 웨이포인트 도착 여부</summary>
        public bool arrived;
    }

    // ──────────────────────────────────────────────────────────────────────────
    // Python → Unity 수신 메시지
    // ──────────────────────────────────────────────────────────────────────────

    /// <summary>
    /// Python에서 Unity로 수신하는 명령 메시지.
    /// SUB 소켓(포트 5556)을 통해 수신됩니다.
    ///
    /// JSON 예시 (이동):
    /// {"type":"cmd_move","target":{"x":3.0,"y":0.0}}
    ///
    /// JSON 예시 (알람):
    /// {"type":"cmd_alarm","action":"start"}
    /// {"type":"cmd_alarm","action":"stop"}
    /// </summary>
    [System.Serializable]
    public class CommandMessage
    {
        /// <summary>
        /// 명령 타입.
        /// - "cmd_move": 이동 명령 (target 필드 사용)
        /// - "cmd_alarm": 알람 명령 (action 필드 사용)
        /// </summary>
        public string type;

        /// <summary>알람 명령의 동작. "start" 또는 "stop"</summary>
        public string action;

        /// <summary>이동 명령의 목표 위치</summary>
        public PositionData target;
    }

    // ──────────────────────────────────────────────────────────────────────────
    // 프로토콜 유틸리티
    // ──────────────────────────────────────────────────────────────────────────

    /// <summary>
    /// 메시지 직렬화/역직렬화 유틸리티 메서드를 제공하는 정적 클래스.
    /// </summary>
    public static class MessageProtocol
    {
        /// <summary>
        /// JSON 문자열을 CommandMessage로 역직렬화합니다.
        /// 파싱 실패 시 null을 반환합니다.
        /// </summary>
        /// <param name="json">Python으로부터 수신된 JSON 문자열</param>
        /// <returns>파싱된 CommandMessage, 실패 시 null</returns>
        public static CommandMessage ParseCommand(string json)
        {
            if (string.IsNullOrEmpty(json))
                return null;

            try
            {
                return JsonUtility.FromJson<CommandMessage>(json);
            }
            catch (System.Exception ex)
            {
                Debug.LogWarning($"[MessageProtocol] 명령 파싱 실패: {ex.Message}\n원본 JSON: {json}");
                return null;
            }
        }

        /// <summary>
        /// 에이전트 상태 정보를 JSON 문자열로 직렬화합니다.
        /// Python PUB 소켓을 통해 전송할 때 사용합니다.
        /// </summary>
        /// <param name="pos">에이전트의 현재 월드 좌표 (x, z를 2D x, y로 매핑)</param>
        /// <param name="enemyDetected">적 감지 여부</param>
        /// <param name="arrived">웨이포인트 도착 여부</param>
        /// <returns>직렬화된 JSON 문자열</returns>
        public static string CreateStateJson(Vector3 pos, bool enemyDetected, bool arrived)
        {
            // Unity의 3D 좌표에서 x, z를 2D 평면의 x, y로 매핑
            StateMessage state = new StateMessage
            {
                type = "state",
                position = new PositionData(pos.x, pos.z),
                enemy_detected = enemyDetected,
                arrived = arrived
            };

            return JsonUtility.ToJson(state);
        }
    }
}
