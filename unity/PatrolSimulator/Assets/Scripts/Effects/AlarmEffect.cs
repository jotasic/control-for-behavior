using UnityEngine;
using PatrolSimulator.Network;

namespace PatrolSimulator.Effects
{
    /// <summary>
    /// Python BT로부터 수신한 cmd_alarm 명령에 따라 Light를 제어하는 알람 효과 컴포넌트.
    ///
    /// 동작 방식:
    /// - cmd_alarm action="start": alarmLight 활성화 + 주기적 점멸 시작
    /// - cmd_alarm action="stop": alarmLight 비활성화 + 점멸 중지
    /// </summary>
    public class AlarmEffect : MonoBehaviour
    {
        // ──────────────────────────────────────────────────────────────────────
        // Inspector 설정 필드
        // ──────────────────────────────────────────────────────────────────────

        [Header("ZeroMQ 연결")]
        [Tooltip("씬의 ZmqServer 컴포넌트 참조")]
        [SerializeField] private ZmqServer zmqServer;

        [Header("알람 Light")]
        [Tooltip("알람 시 점멸할 Light 컴포넌트 (Inspector에서 연결 필요)")]
        [SerializeField] private Light alarmLight;

        [Header("점멸 설정")]
        [Tooltip("점멸 주기 (초). 0.1 = 초당 10회 점멸")]
        [SerializeField] private float blinkInterval = 0.1f;

        [Tooltip("알람 활성화 시 Light 색상")]
        [SerializeField] private Color alarmColor = Color.red;

        // ──────────────────────────────────────────────────────────────────────
        // 내부 상태 필드
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>알람 활성화 여부</summary>
        private bool _isAlarmActive;

        /// <summary>마지막 점멸 전환 시각</summary>
        private float _lastBlinkTime;

        /// <summary>마지막으로 처리한 명령 문자열 (중복 처리 방지)</summary>
        private string _lastProcessedCommand;

        // ──────────────────────────────────────────────────────────────────────
        // 공개 프로퍼티
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>현재 알람 활성화 상태</summary>
        public bool IsAlarmActive => _isAlarmActive;

        // ──────────────────────────────────────────────────────────────────────
        // Unity 생명주기
        // ──────────────────────────────────────────────────────────────────────

        private void Awake()
        {
            // ZmqServer 자동 탐색
            if (zmqServer == null)
            {
                zmqServer = FindObjectOfType<ZmqServer>();
                if (zmqServer == null)
                {
                    Debug.LogError("[AlarmEffect] ZmqServer를 찾을 수 없습니다.");
                }
            }

            // alarmLight 검증
            if (alarmLight == null)
            {
                Debug.LogWarning("[AlarmEffect] alarmLight가 연결되지 않았습니다. Inspector에서 Light를 연결하세요.");
            }

            // 초기 상태: 알람 비활성화
            SetAlarmState(false);
        }

        /// <summary>
        /// 매 프레임 명령을 파싱하고 알람 상태에 따라 Light를 점멸합니다.
        /// </summary>
        private void Update()
        {
            if (zmqServer == null || !zmqServer.IsReady)
                return;

            // 명령 처리
            ProcessLatestCommand();

            // 알람 점멸 처리
            if (_isAlarmActive)
            {
                UpdateBlink();
            }
        }

        private void OnDestroy()
        {
            // 종료 시 Light 비활성화
            SetAlarmState(false);
        }

        // ──────────────────────────────────────────────────────────────────────
        // 명령 처리
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// ZmqServer.LatestCommand를 파싱하여 cmd_alarm 명령을 처리합니다.
        /// </summary>
        private void ProcessLatestCommand()
        {
            string rawCommand = zmqServer.LatestCommand;

            // 새 명령이 없거나 이미 처리한 명령인 경우 건너뜀
            if (string.IsNullOrEmpty(rawCommand) || rawCommand == _lastProcessedCommand)
                return;

            _lastProcessedCommand = rawCommand;

            // JSON 파싱
            CommandMessage cmd = MessageProtocol.ParseCommand(rawCommand);
            if (cmd == null || cmd.type != "cmd_alarm")
                return;

            // action에 따른 알람 상태 전환
            switch (cmd.action)
            {
                case "start":
                    if (!_isAlarmActive)
                    {
                        SetAlarmState(true);
                        Debug.Log("[AlarmEffect] 알람 시작.");
                    }
                    break;

                case "stop":
                    if (_isAlarmActive)
                    {
                        SetAlarmState(false);
                        Debug.Log("[AlarmEffect] 알람 정지.");
                    }
                    break;

                default:
                    Debug.LogWarning($"[AlarmEffect] 알 수 없는 알람 action: {cmd.action}");
                    break;
            }
        }

        // ──────────────────────────────────────────────────────────────────────
        // 알람 제어
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// 알람 상태를 설정합니다.
        /// 활성화 시 Light 색상을 alarmColor로 설정하고, 비활성화 시 Light를 끕니다.
        /// </summary>
        /// <param name="active">활성화 여부</param>
        private void SetAlarmState(bool active)
        {
            _isAlarmActive = active;

            if (alarmLight == null)
                return;

            if (active)
            {
                // 알람 색상 설정 후 활성화
                alarmLight.color = alarmColor;
                alarmLight.enabled = true;
                _lastBlinkTime = Time.time;
            }
            else
            {
                // 비활성화 시 Light를 끔
                alarmLight.enabled = false;
            }
        }

        /// <summary>
        /// blinkInterval 주기마다 Light의 enabled 상태를 전환하여 점멸 효과를 구현합니다.
        /// </summary>
        private void UpdateBlink()
        {
            if (alarmLight == null)
                return;

            // 마지막 전환 이후 blinkInterval이 경과했으면 토글
            if (Time.time - _lastBlinkTime >= blinkInterval)
            {
                alarmLight.enabled = !alarmLight.enabled;
                _lastBlinkTime = Time.time;
            }
        }
    }
}
