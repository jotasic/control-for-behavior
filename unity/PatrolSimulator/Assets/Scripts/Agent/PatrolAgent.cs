using System.Collections.Generic;
using UnityEngine;
using PatrolSimulator.Network;

namespace PatrolSimulator.Agent
{
    /// <summary>
    /// Python BT로부터 수신한 명령에 따라 이동하고, 현재 상태를 주기적으로 송신하는 순찰 에이전트.
    ///
    /// 동작 방식:
    /// - Update: ZmqServer.LatestCommand를 파싱하여 cmd_move 명령 처리 및 이동 수행
    /// - FixedUpdate: 현재 위치, 적 감지 여부, 도착 여부를 ZmqServer.PublishState로 송신
    /// </summary>
    [RequireComponent(typeof(EnemySensor))]
    public class PatrolAgent : MonoBehaviour
    {
        // ──────────────────────────────────────────────────────────────────────
        // Inspector 설정 필드
        // ──────────────────────────────────────────────────────────────────────

        [Header("ZeroMQ 연결")]
        [Tooltip("씬의 ZmqServer 컴포넌트 참조")]
        [SerializeField] private ZmqServer zmqServer;

        [Header("이동 설정")]
        [Tooltip("에이전트 이동 속도 (Unity 단위/초)")]
        [SerializeField] private float moveSpeed = 3.0f;

        [Tooltip("웨이포인트 도착 판정 거리 임계값")]
        [SerializeField] private float arrivalThreshold = 0.1f;

        [Header("웨이포인트")]
        [Tooltip("순찰 경로의 웨이포인트 Transform 목록")]
        [SerializeField] private List<Transform> waypoints = new List<Transform>();

        // ──────────────────────────────────────────────────────────────────────
        // 내부 상태 필드
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>현재 이동 목표 위치 (cmd_move 명령으로 갱신)</summary>
        private Vector3 _targetPosition;

        /// <summary>이동 목표가 설정된 상태인지 여부</summary>
        private bool _hasTarget;

        /// <summary>목표 지점 도착 여부</summary>
        private bool _hasArrived;

        /// <summary>마지막으로 처리한 명령 문자열 (중복 처리 방지)</summary>
        private string _lastProcessedCommand;

        /// <summary>EnemySensor 컴포넌트 참조 (같은 GameObject에 부착)</summary>
        private EnemySensor _enemySensor;

        // ──────────────────────────────────────────────────────────────────────
        // 공개 프로퍼티
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>현재 이동 목표 위치</summary>
        public Vector3 TargetPosition => _targetPosition;

        /// <summary>목표 지점 도착 여부</summary>
        public bool HasArrived => _hasArrived;

        // ──────────────────────────────────────────────────────────────────────
        // Unity 생명주기
        // ──────────────────────────────────────────────────────────────────────

        private void Awake()
        {
            // EnemySensor는 RequireComponent로 보장됨
            _enemySensor = GetComponent<EnemySensor>();

            // ZmqServer가 Inspector에서 연결되지 않은 경우 자동 탐색
            if (zmqServer == null)
            {
                zmqServer = FindObjectOfType<ZmqServer>();
                if (zmqServer == null)
                {
                    Debug.LogError("[PatrolAgent] ZmqServer를 찾을 수 없습니다. Inspector에서 연결하거나 씬에 추가하세요.");
                }
            }

            // 초기 위치를 목표로 설정
            _targetPosition = transform.position;
        }

        private void Start()
        {
            Debug.Log($"[PatrolAgent] 순찰 에이전트 시작. 웨이포인트 수: {waypoints.Count}");
        }

        /// <summary>
        /// 매 프레임 명령을 파싱하고 목표 지점을 향해 이동합니다.
        /// </summary>
        private void Update()
        {
            // ZmqServer 준비 확인
            if (zmqServer == null || !zmqServer.IsReady)
                return;

            // 최신 명령 처리
            ProcessLatestCommand();

            // 목표를 향해 이동
            if (_hasTarget)
            {
                MoveTowardsTarget();
            }
        }

        /// <summary>
        /// 고정 주기(0.02초)마다 현재 상태를 Python으로 송신합니다.
        /// 물리 연산 주기와 맞추어 일정한 간격으로 상태를 전송합니다.
        /// </summary>
        private void FixedUpdate()
        {
            if (zmqServer == null || !zmqServer.IsReady)
                return;

            PublishCurrentState();
        }

        // ──────────────────────────────────────────────────────────────────────
        // 명령 처리
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// ZmqServer.LatestCommand를 파싱하여 적절한 명령을 처리합니다.
        /// cmd_move 타입만 처리하며, 중복 명령은 건너뜁니다.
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
            if (cmd == null)
                return;

            // 명령 타입에 따른 처리
            switch (cmd.type)
            {
                case "cmd_move":
                    HandleMoveCommand(cmd);
                    break;

                // cmd_alarm은 AlarmEffect에서 처리
                case "cmd_alarm":
                    break;

                default:
                    Debug.LogWarning($"[PatrolAgent] 알 수 없는 명령 타입: {cmd.type}");
                    break;
            }
        }

        /// <summary>
        /// 이동 명령(cmd_move)을 처리합니다.
        /// 수신된 2D 좌표(x, y)를 Unity 3D 좌표(x, z)로 변환하여 목표로 설정합니다.
        /// </summary>
        /// <param name="cmd">파싱된 이동 명령 메시지</param>
        private void HandleMoveCommand(CommandMessage cmd)
        {
            if (cmd.target == null)
            {
                Debug.LogWarning("[PatrolAgent] cmd_move 명령에 target 필드가 없습니다.");
                return;
            }

            // Python의 2D 좌표(x, y)를 Unity의 3D 좌표(x, 현재 y, z)로 변환
            _targetPosition = new Vector3(
                cmd.target.x,
                transform.position.y, // Y축(높이)은 현재 값 유지
                cmd.target.y          // Python의 y → Unity의 z
            );

            _hasTarget = true;
            _hasArrived = false;

            Debug.Log($"[PatrolAgent] 이동 목표 설정: ({_targetPosition.x:F2}, {_targetPosition.z:F2})");
        }

        // ──────────────────────────────────────────────────────────────────────
        // 이동 처리
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// 목표 위치를 향해 MoveTowards로 일정 속도로 이동합니다.
        /// 도착 판정 거리(arrivalThreshold) 이하가 되면 도착 처리합니다.
        /// </summary>
        private void MoveTowardsTarget()
        {
            // 현재 위치에서 목표 위치로 한 프레임에 이동할 거리 계산
            float step = moveSpeed * Time.deltaTime;
            transform.position = Vector3.MoveTowards(
                transform.position,
                _targetPosition,
                step
            );

            // 도착 판정
            float distanceToTarget = Vector3.Distance(transform.position, _targetPosition);
            if (distanceToTarget <= arrivalThreshold)
            {
                if (!_hasArrived)
                {
                    _hasArrived = true;
                    _hasTarget = false;
                    Debug.Log($"[PatrolAgent] 목표 지점 도착: ({_targetPosition.x:F2}, {_targetPosition.z:F2})");
                }
            }
        }

        // ──────────────────────────────────────────────────────────────────────
        // 상태 송신
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// 현재 에이전트 상태(위치, 적 감지, 도착 여부)를 JSON으로 직렬화하여 Python에 송신합니다.
        /// </summary>
        private void PublishCurrentState()
        {
            bool enemyDetected = _enemySensor != null && _enemySensor.IsEnemyDetected();

            string stateJson = MessageProtocol.CreateStateJson(
                transform.position,
                enemyDetected,
                _hasArrived
            );

            zmqServer.PublishState(stateJson);
        }

        // ──────────────────────────────────────────────────────────────────────
        // 디버그 시각화
        // ──────────────────────────────────────────────────────────────────────

        /// <summary>
        /// Scene 뷰에서 현재 이동 목표와 웨이포인트를 시각적으로 표시합니다.
        /// </summary>
        private void OnDrawGizmos()
        {
            // 현재 이동 목표 표시
            if (_hasTarget)
            {
                Gizmos.color = Color.blue;
                Gizmos.DrawSphere(_targetPosition, 0.2f);
                Gizmos.DrawLine(transform.position, _targetPosition);
            }

            // 웨이포인트 표시
            Gizmos.color = Color.yellow;
            foreach (Transform wp in waypoints)
            {
                if (wp != null)
                    Gizmos.DrawWireSphere(wp.position, 0.3f);
            }
        }
    }
}
